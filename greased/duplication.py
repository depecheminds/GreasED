"""Assistant « Dupliquer une disquette ».

Quatre étapes guidées, dans le même lecteur :
  1. lire l'original dans une image de secteurs temporaire (format choisi page « Lire ») ;
  2. contrôler la disquette de destination : elle tourne et n'est pas protégée ;
  3. écrire l'image (gw vérifie chaque piste en relisant) ;
  4. relire la copie et la comparer à l'original, piste par piste.

On passe par une image de secteurs, et pas par un flux : c'est la seule façon pour gw de
vérifier l'écriture. Les disquettes protégées contre la copie ne relèvent donc pas de cet
assistant (il le dit, plutôt que de produire une copie qui ne marchera pas).

La logique pure (comparaison, compte rendu) est en tête de fichier et testable sans matériel ;
la classe DuplicationMixin enchaîne les étapes dans l'interface.
"""
import datetime
import os
import shutil
import tempfile

from . import analyse, bilan_lecteur, commandes, formats, geometrie, machines
from .langue import _, _f, date_lisible

OK, ALERTE, ERREUR, NON_TESTE, INFO = (bilan_lecteur.OK, bilan_lecteur.ALERTE, bilan_lecteur.ERREUR,
                                       bilan_lecteur.NON_TESTE, bilan_lecteur.INFO)


# -- Logique pure ------------------------------------------------------------------------------
def pistes_differentes(original, copie, cylindres, faces):
    """Compare deux images brutes de secteurs piste par piste.
    Renvoie la liste des (cylindre, face) qui diffèrent, ou None si la comparaison par piste n'a
    pas de sens (tailles différentes ou non multiples du nombre de pistes)."""
    with open(original, "rb") as f:
        a = f.read()
    with open(copie, "rb") as f:
        b = f.read()
    pistes = cylindres * faces
    if not pistes or len(a) != len(b) or len(a) % pistes:
        return None
    taille = len(a) // pistes
    return [(i // faces, i % faces) for i in range(pistes)
            if a[i * taille:(i + 1) * taille] != b[i * taille:(i + 1) * taille]]


def comparaison_par_piste_possible(ext):
    """Images brutes (une piste après l'autre) : .adf, .st, .img… ; pas les formats compressés ou
    avec en-têtes (.msa, .dsk, .imd…), comparés alors en entier."""
    return formats.categorie(ext) == formats.SECTEURS and ext.lower() != ".msa"


def point_lecture(sortie):
    titre = _("Lecture de l'original")
    manque = analyse.secteurs_illisibles(sortie)
    if not manque:
        return bilan_lecteur.point("lecture", titre, OK, _("Tous les secteurs de l'original ont été lus."))
    manquants, total = manque
    return bilan_lecteur.point(
        "lecture", titre, ALERTE,
        _f("{0} secteurs sur {1} n'ont pas pu être lus sur l'original : ils seront vides sur la copie.",
           manquants, total),
        _("Essayez de relire l'original après avoir nettoyé la tête, ou avec davantage de passages "
          "(options avancées de la page « Lire »)."))


def point_destination(tourne, protegee):
    titre = _("Disquette de destination")
    if not tourne:
        return bilan_lecteur.point("destination", titre, ERREUR, _("La disquette de destination ne tourne pas."),
                                   _("Vérifiez qu'elle est bien insérée et que le volet est du bon côté."))
    if protegee:
        return bilan_lecteur.point("destination", titre, ERREUR, _("La disquette de destination est protégée."),
                                   _("Déplacez l'onglet de protection (3½\" : fenêtre fermée ; 5¼\" : encoche "
                                     "découverte)."))
    return bilan_lecteur.point("destination", titre, OK, _("Elle tourne et l'écriture est autorisée."))


def point_ecriture(reussi, sortie):
    titre = _("Écriture et vérification")
    if reussi:
        return bilan_lecteur.point("ecriture", titre, OK,
                                   _("Chaque piste a été écrite puis relue par Greaseweazle."))
    return bilan_lecteur.point("ecriture", titre, ERREUR, _("L'écriture a échoué : voir le journal."),
                               _("Essayez une autre disquette de destination ; si l'échec revient, lancez le "
                                 "bilan de santé du lecteur."))


def point_comparaison(differences, par_piste):
    titre = _("Comparaison avec l'original")
    if differences is None:
        return bilan_lecteur.point("comparaison", titre, NON_TESTE,
                                   _("La copie n'a pas pu être comparée (relecture impossible)."))
    if not differences:
        return bilan_lecteur.point("comparaison", titre, OK,
                                   _("La copie relue est identique à l'original, piste par piste.")
                                   if par_piste else _("La copie relue est identique à l'original."))
    if not par_piste:
        return bilan_lecteur.point("comparaison", titre, ERREUR, _("La copie relue diffère de l'original."))
    liste = ", ".join(f"{c}.{h}" for c, h in differences[:12]) + ("…" if len(differences) > 12 else "")
    return bilan_lecteur.point("comparaison", titre, ERREUR,
                               _f("{0} piste(s) diffèrent de l'original : {1} (piste.face).",
                                  len(differences), liste),
                               _("Réessayez avec une autre disquette de destination : la surface de celle-ci "
                                 "est peut-être fatiguée à ces endroits."))


def synthese(points):
    pire = max((p["niveau"] for p in points), key=lambda n: bilan_lecteur.GRAVITE[n], default=OK)
    if pire == ERREUR:
        return ERREUR, _("La copie n'est pas fiable : voir les points en rouge.")
    if pire in (ALERTE, NON_TESTE):
        return ALERTE, _("La copie est faite, mais un point est à vérifier.")
    return OK, _("Copie réussie : la nouvelle disquette est identique à l'original.")


class _Valeur:
    """Valeur réglable comme une variable Tk (get/set), sans fenêtre : le pas de tête d'une copie."""

    def __init__(self, v=""):
        self.v = v

    def get(self):
        return self.v

    def set(self, v):
        self.v = v


# -- Enchaînement dans l'interface -------------------------------------------------------------
class DuplicationMixin:
    """Méthodes ajoutées à l'application (voir interface.Application)."""

    def dupliquer_disquette(self, original_en_place=False):
        """Copie guidée : l'utilisateur n'a qu'à insérer l'original, puis la destination quand on la demande.
        Par défaut, le format est trouvé automatiquement (« Examiner la disquette »), puis la copie enchaîne."""
        from .composants import Dialogue
        if not self._gw_pret():
            return
        lecteur = self.l_drive.get()
        nom = self.l_profil_cb.get()
        if not original_en_place:
            texte = _f("GreasED va copier une disquette sur une autre, avec le lecteur {0}. Tout s'enchaîne :\n\n"
                       "  1. il trouve le format de l'original (rien n'est écrit) et vous le montre ;\n"
                       "  2. il lit l'original ;\n"
                       "  3. il vous demande d'insérer la disquette de destination, vérifie qu'elle n'est "
                       "pas protégée, puis l'écrit en contrôlant chaque piste ;\n"
                       "  4. il relit la copie et la compare avec l'original.\n\n"
                       "Vous n'avez qu'à changer de disquette quand il vous le demande.\n\n"
                       "⚠ Tout le contenu de la disquette de destination sera remplacé.\n\n"
                       "Insérez maintenant la disquette ORIGINALE (par prudence, protégez-la en écriture), "
                       "puis cliquez sur « Commencer ».", lecteur)
            autres = [c for c in self.ORDRE_LECTEURS if c != lecteur and c in self.lecteurs
                      and self.lecteurs[c]["etat"] != "absent"]
            if autres:
                texte += "\n\n" + _f("Ce n'est pas le bon lecteur ? Annulez, puis choisissez le lecteur {0} en haut "
                                     "de l'accueil (ou dans la colonne de gauche).", ", ".join(autres))
            boutons = [(_("Annuler"), None)]
            if nom:
                texte += "\n\n" + _f("Vous connaissez déjà le format ? Celui choisi sur la page Lire est « {0} » : "
                                     "« Garder ce format » saute la recherche.", self.l_profil_cb.cb_format.get())
                boutons.append((_("Garder ce format"), "garder"))
            boutons.append((_("Commencer"), "examen"))
            choix = Dialogue(self.racine, _("Dupliquer une disquette"), texte, boutons=tuple(boutons)).resultat
            if choix == "examen":
                suite = lambda: self.dupliquer_disquette(original_en_place=True)
                suite.copie = True
                self._suite_examen_prochaine = suite
                self.examiner_disquette()
                return
            if choix != "garder":
                return
        # le fichier intermédiaire doit être une image de secteurs (pour vérifier et comparer la copie) ;
        # il est interne à la duplication : le « Type d'image » de la page Lire n'a pas à être changé.
        ext = self._ext_lecture()
        if formats.categorie(ext) not in (formats.SECTEURS, formats.SECTEURS_PLUS):
            ext = machines.extension_conseillee(nom)
            if formats.categorie(ext) not in (formats.SECTEURS, formats.SECTEURS_PLUS):
                ext = ".img"
        # Pas de tête fixé une fois pour toute la copie : le champ de la page Lire est remis à vide après chaque
        # lancement, et l'écriture (étape 3, plusieurs fenêtres plus tard) le relisait vide : un original Apple II
        # lu en double pas était recopié en pas simple sur un lecteur 80 pistes, illisible sur la machine.
        pas = _Valeur(self.l_pas.get())
        if not self._pas_pour_format_40_pistes(lecteur, nom, pas, self.l_cyl):
            return
        dossier = tempfile.mkdtemp(prefix="greased-copie-")
        self._dup = {"lecteur": lecteur, "profil": nom, "pas": pas.get(), "ext": ext, "dossier": dossier, "points": [],
                     "original": os.path.join(dossier, "original" + ext),
                     "copie": os.path.join(dossier, "copie" + ext)}
        self._afficher_details(True)
        self.journaliser(_("Dupliquer une disquette : lecture de l'original."), "titre")
        self._dup_lire(self._dup["original"], _("Copie 1/4 : lecture de l'original"), self._dup_original_lu)

    def _dup_lire(self, cible, titre, suite):
        try:
            args = commandes.lire(self.prefixe, cible, self._dup["lecteur"], self._dup["profil"],
                                  self.l_revs.get(), self.l_retries.get(), self.l_seek.get(),
                                  self.l_cyl.get(), self.l_faces.get(), self._dup["pas"],
                                  self.l_raw.get(), self.var_device.get(), self.l_densel.get(),
                                  self.l_reverse.get(), self.l_hard.get(), self.l_fake.get())
        except commandes.ErreurParametre as err:
            from .composants import info
            self._dup_nettoyer()
            return info(self.racine, _("Réglage à corriger"), str(err))
        self.executer(args, titre, apres=suite)

    def _dup_original_lu(self, code, sortie):
        from .composants import question
        if self._dernier_arret or code != 0 or not os.path.exists(self._dup["original"]):
            return self._dup_fin(arrete=self._dernier_arret,
                                 message=_("L'original n'a pas pu être lu : voir le journal."))
        p = point_lecture(sortie)
        if p["niveau"] != OK:
            # quelques secteurs manquent : une deuxième lecture les récupère souvent (zone fragile) ;
            # si ce sont exactement les mêmes, une protection anti-copie devient plus probable.
            self._dup["essais"] = self._dup.get("essais", 1)
            from .composants import Dialogue
            choix = Dialogue(self.racine, _("Dupliquer une disquette"),
                             p["resume"] + "\n\n" + _f(
                                 "Lecture n° {0}. Une nouvelle lecture récupère souvent ces secteurs quand la "
                                 "disquette est juste fragile à cet endroit. Si les mêmes secteurs manquent à "
                                 "chaque fois, c'est plus probablement une protection anti-copie : la copie ne "
                                 "fonctionnera sans doute pas, gardez plutôt une archive flux .scp de l'original.\n\n"
                                 "• Relire l'original : laissez l'original dans le lecteur.\n"
                                 "• Copier quand même : retirez l'original et insérez la disquette de "
                                 "DESTINATION (son contenu sera entièrement remplacé).", self._dup["essais"]),
                             boutons=((_("Annuler"), None), (_("Relire l'original"), "relire"),
                                      (_("Copier quand même"), "copier")), danger=True).resultat
            if choix == "relire":
                self._dup["essais"] += 1
                return self._dup_lire(self._dup["original"], _("Copie 1/4 : nouvelle lecture de l'original"),
                                      self._dup_original_lu)
            if choix != "copier":
                return self._dup_fin(arrete=True)
            self._dup["points"].append(p)
        else:
            self._dup["points"].append(p)
            texte = p["resume"] + "\n\n" + _("Retirez l'original et insérez la disquette de DESTINATION.\n\n"
                                              "⚠ Son contenu sera entièrement remplacé.")
            if not question(self.racine, _("Dupliquer une disquette"), texte, oui=_("Écrire la copie"), danger=True):
                return self._dup_fin(arrete=True)
        self._dup_controler_destination()

    def _dup_controler_destination(self):
        # contrôle de la destination : elle tourne ? elle n'est pas protégée ?
        self.executer(commandes.rpm(self.prefixe, self._dup["lecteur"], 2, self.var_device.get()),
                      _("Copie 2/4 : contrôle de la disquette de destination"), apres=self._dup_rpm)

    def _dup_rpm(self, code, sortie):
        if self._dernier_arret:
            return self._dup_fin(arrete=True)
        self._dup["tourne"] = bool(analyse.vitesse_mediane(sortie))
        self.executer(commandes.broche(self.prefixe, self._dup["lecteur"], 28, self.var_device.get()),
                      _("Copie 2/4 : protection de la destination"), apres=self._dup_protection)

    def _dup_protection(self, code, sortie):
        haut = analyse.niveau_broche(sortie)
        p = point_destination(self._dup.get("tourne"), haut is False)
        if p["niveau"] == ERREUR:
            from .composants import Dialogue
            if Dialogue(self.racine, _("Dupliquer une disquette"),
                        p["resume"] + "\n\n" + (p.get("conseil") or "") + "\n\n" +
                        _("L'original est déjà lu : corrigez la disquette de destination (ou prenez-en une "
                          "autre), puis cliquez sur « Vérifier à nouveau » pour continuer la copie."),
                        boutons=((_("Annuler la copie"), False), (_("Vérifier à nouveau"), True))).resultat:
                return self._dup_controler_destination()
            self._dup["points"].append(p)
            return self._dup_fin()
        self._dup["points"].append(p)
        try:
            args = commandes.ecrire(self.prefixe, self._dup["original"], self._dup["lecteur"], self._dup["profil"],
                                    self.l_cyl.get(), self.l_faces.get(), self._dup["pas"],
                                    device=self.var_device.get())
        except commandes.ErreurParametre as err:
            self._dup["points"].append(point_ecriture(False, str(err)))
            return self._dup_fin()
        self.executer(args, _("Copie 3/4 : écriture et vérification"), apres=self._dup_ecrit)

    def _dup_ecrit(self, code, sortie):
        if self._dernier_arret:
            return self._dup_fin(arrete=True)
        reussi = code == 0 and not analyse.echec_detecte(sortie)
        self._dup["points"].append(point_ecriture(reussi, sortie))
        if not reussi:
            return self._dup_fin()
        self._dup_lire(self._dup["copie"], _("Copie 4/4 : relecture et comparaison"), self._dup_copie_lue)

    def _dup_copie_lue(self, code, sortie):
        d = self._dup
        if self._dernier_arret:
            return self._dup_fin(arrete=True)
        par_piste = comparaison_par_piste_possible(d["ext"])
        differences = None
        if code == 0 and os.path.exists(d["copie"]):
            if par_piste:
                cyls, faces = geometrie.GEOMETRIE_V123.get(d["profil"], (0, 0))
                differences = pistes_differentes(d["original"], d["copie"], cyls, faces)
                if differences is None:      # géométrie inattendue : comparaison globale
                    par_piste = False
            if not par_piste:
                with open(d["original"], "rb") as a, open(d["copie"], "rb") as b:
                    differences = [] if a.read() == b.read() else [(0, 0)]
        d["points"].append(point_comparaison(differences, par_piste))
        self._dup_fin()

    def _dup_nettoyer(self):
        d = getattr(self, "_dup", None)
        if d:
            shutil.rmtree(d["dossier"], ignore_errors=True)
        self._dup = None        # plus de duplication en cours (les lectures normales réaffichent leurs fenêtres)

    def _dup_fin(self, arrete=False, message=None):
        from .composants import FenetreBilan, info
        d = self._dup
        self._dup_nettoyer()
        if arrete:
            self.journaliser(_("Duplication interrompue."), "alerte")
            return
        if message:
            self.journaliser(message, "erreur")
            return info(self.racine, _("Dupliquer une disquette"), message)
        niveau, phrase = synthese(d["points"])
        self.var_statut.set(_("Duplication : ") + phrase)
        self.journaliser(_("Duplication : ") + phrase, {"ok": "ok", "alerte": "alerte"}.get(niveau, "erreur"))
        date = date_lisible(datetime.date.today().isoformat())
        rapport = "\n".join([_f("Duplication — lecteur {0} — {1}", d["lecteur"], date), phrase, ""] +
                            [f"[{p['niveau']}] {p['titre']} : {p['resume']}" for p in d["points"]])
        FenetreBilan(self.racine, d["lecteur"], date, d["points"], titre=_("Dupliquer une disquette"),
                     entete=_f("Lecteur {0} — copie du {1}", d["lecteur"], date), synthese=(niveau, phrase),
                     rapport=rapport)

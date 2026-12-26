"""Page « Écrire une disquette » : choix de l'image, écriture, séries, images de test."""

from ..langue import _, _f
import os
import re
import tkinter as tk
from tkinter import filedialog, ttk
from .. import inventaire, analyse, commandes, execution, formats
from .. import serie as serie_ecr
from ..composants import Bouton, CARTE, Dialogue, placer, GRIS, SelecteurProfil, aide_repliable, etape, explication, info, question, schema_repliable


class EcritureMixin:
    """Page « Écrire une disquette » : choix de l'image, écriture, séries, images de test."""

    # -- Onglet Écrire ------------------------------------------------------------------
    def _onglet_ecrire(self):
        p = self._page(_("Écrire une disquette"), _("Copie un fichier image sur une disquette."))
        alerte = tk.Frame(p, background="#fef2f2", highlightthickness=1, highlightbackground="#fecaca")
        alerte.pack(fill="x", pady=(0, 16))
        ttk.Label(alerte, text=_("⚠  L'écriture efface et remplace définitivement le contenu actuel de la "
                  "disquette."), style="Danger.TLabel", padding=(14, 10)).pack(anchor="w")

        c = etape(p, 1, _("Choisir le fichier image à écrire"))
        self.e_fichier = tk.StringVar()
        f = ttk.Frame(c)
        f.grid(row=0, column=0, columnspan=2, sticky="we")
        ttk.Entry(f, textvariable=self.e_fichier).pack(side="left", fill="x", expand=True)
        Bouton(f, icone="dossier", text=_("Parcourir…"), command=self._choisir_fichier_ecriture).pack(side="left", padx=(6, 0))
        self.e_fichier_aide = explication(c, _("Formats acceptés : toutes les images que Greaseweazle sait "
                                          "lire (.scp, .hfe, .img, .adf, .st, .d64…). Un .ipf exige en "
                                          "plus la bibliothèque CAPS."))
        self.e_fichier_aide.grid(row=1, column=0, columnspan=2, sticky="we", pady=(6, 0))
        self.e_fichier.trace_add("write", lambda *a: self._fichier_ecriture_change())
        f = ttk.Frame(c)
        f.grid(row=2, column=0, columnspan=2, sticky="we", pady=(8, 0))
        Bouton(f, icone="ecrire", text=_("Écrire une série d'images…"), command=self._choisir_serie).pack(side="left")
        explication(f, _("Plusieurs images, une disquette chacune : GreasED vous demande d'insérer la "
                    "suivante et attend votre clic avant chaque écriture.")).pack(
            side="left", fill="x", expand=True, padx=(10, 0))
        f = ttk.Frame(c)
        f.grid(row=3, column=0, columnspan=2, sticky="we", pady=(8, 0))
        Bouton(f, icone="image_test", text=_("Fabriquer une image de test…"), command=self._image_de_test).pack(side="left")
        explication(f, _("Une disquette PC, Apple II, Apple IIGS ou Commodore 64, fabriquée par GreasED sans aucun "
                    "logiciel dedans : pour vérifier qu'un lecteur écrit bien, ou comparer deux lecteurs. Sur les "
                    "modèles PC et IIGS, chaque secteur porte son adresse (« C05 H1 S3 »).")).pack(side="left", fill="x", expand=True, padx=(10, 0))
        self.e_serie_cadre = ttk.Frame(c)
        self.e_serie_cadre.grid(row=4, column=0, columnspan=2, sticky="we", pady=(6, 0))
        self.serie = None

        self.e_drive = tk.StringVar()
        c = etape(p, 2, _("Choisir le lecteur"))
        self._selecteur_lecteur(c, 0, self.e_drive)
        aide_repliable(c, _("Comment savoir quel lecteur choisir ?"),
                       _("Même repérage que pour la lecture : A après la torsade du câble PC, B avant ; "
                       "0 ou 1 pour un bus Shugart.")).grid(row=1, column=0, columnspan=2, sticky="we", pady=(6, 0))
        schema_repliable(c, _("Voir le schéma de branchement")).grid(row=2, column=0, columnspan=2,
                                                                  sticky="we", pady=(2, 0))

        c = etape(p, 3, _("Type de disquette (profil de format)"))
        self.e_profil_cb = SelecteurProfil(c)
        self.e_profil_cb.grid(row=0, column=0, columnspan=2, sticky="we")
        self.e_profil_aide = explication(c, "")
        self.e_profil_aide.grid(row=1, column=0, columnspan=2, sticky="we", pady=(6, 0))
        self.e_profil_cb.bind("<<ComboboxSelected>>", lambda e: self._maj_fichier_ecriture())

        a = self._cadre_avance(p)
        self.e_cyl, self.e_faces, self.e_pas = tk.StringVar(), tk.StringVar(), tk.StringVar(value="1")
        self.e_retries, self.e_noverify = tk.StringVar(), tk.BooleanVar()
        self.e_preerase, self.e_eraseempty = tk.BooleanVar(), tk.BooleanVar()
        self.e_reverse, self.e_densel = tk.BooleanVar(), tk.StringVar()
        self._champs_pistes(a, 0, self.e_cyl, self.e_faces, self.e_pas)
        self._champ(a, 3, _("Nouvelles tentatives :"), self.e_retries,
                    _("Vide = 3. Nombre de réécritures d'une piste dont la vérification échoue."))
        self._case(a, 4, _("Effacer chaque piste avant de l'écrire (--pre-erase)"), self.e_preerase,
                   _("Recommandé pour une disquette qui a déjà servi à un autre format ou si la "
                   "vérification échoue. Rallonge un peu l'opération."))
        self._case(a, 5, _("Effacer les pistes vides (--erase-empty)"), self.e_eraseempty,
                   _("Efface aussi les pistes que l'image ne contient pas, pour ne laisser aucune trace "
                   "de l'ancien contenu."))
        self._case(a, 6, _("Ne pas vérifier (--no-verify)"), self.e_noverify,
                   _("Déconseillé : sans relecture, vous ne saurez pas si l'écriture a réussi."))
        self._case(a, 7, _("Inverser les pistes (--reverse)"), self.e_reverse,
                   _("Pour écrire la face B d'une disquette « flippy »."))
        self._champ_densel(a, 8, self.e_densel)
        self.e_hard = tk.BooleanVar()
        self._case(a, 9, _("Secteurs matériels (--hard-sectors)"), self.e_hard,
                   _("Pour les disquettes « hard-sectored » (North Star, Micropolis…). Cochée "
                   "automatiquement quand vous choisissez un tel format."))
        self.e_fake = tk.StringVar()
        self._champ_index_fictif(a, 10, self.e_fake, ecriture=True)
        self.e_effacer_double = tk.BooleanVar(value=True)
        self._case(a, 11, _("Double pas : effacer toute la disquette avant d'écrire (recommandé)"),
                   self.e_effacer_double,
                   _("Avec un lecteur 80 pistes, l'écriture d'un format 40 pistes ne passe que sur une piste "
                     "sur deux : les anciennes pistes intermédiaires restent et peuvent gêner le lecteur "
                     "d'origine, dont la tête est plus large. L'effacement complet ajoute environ une minute."))

        c = etape(p, 4, _("Avant d'écrire"))
        self.e_compris = tk.BooleanVar(value=False)     # conservé pour compatibilité ; la confirmation
        # explicite se fait dans le récapitulatif final (case à cocher obligatoire), une seule fois.
        explication(c, _("Vérifiez que la disquette n'est pas protégée en écriture et qu'elle ne contient "
                    "rien d'important. Conseil : lisez-la d'abord vers un fichier .scp pour en garder "
                    "une copie. Avant d'écrire, GreasED récapitule tout et vous demande de confirmer "
                    "l'effacement.")).grid(row=0, column=0, columnspan=2, sticky="we")
        boutons, self.e_resume = self._cd_courant.pied()
        b = Bouton(boutons, icone="ecrire", text=_("Écrire sur la disquette  →"), style="Danger.TButton",
                       command=self.lancer_ecriture)
        b.pack(side="right")
        self.boutons_action.append(b)
        self.e_drive.trace_add("write", lambda *a: self._maj_fichier_ecriture())
        self.e_compris.trace_add("write", lambda *a: self._maj_fichier_ecriture())
        self._section_effacer(p, None, self.e_drive)

    def _choisir_fichier_ecriture(self):
        f = filedialog.askopenfilename(parent=self.racine, title=_("Choisir l'image à écrire"),
                                       initialdir=self.config.get("dossier_ecriture") or
                                       self.config.get("dossier_lecture", os.path.expanduser("~")),
                                       filetypes=self._types_fichiers_image())
        if f:
            self.config["dossier_ecriture"] = os.path.dirname(f)
            f = self._depuis_archive(f)
            if not f:
                return
            self._annuler_serie()
            self.e_fichier.set(f)

    def _deviner_profil(self, chemin):
        """Profil probable d'une image, d'après son extension et sa taille (ou None)."""
        ext = formats.extension(chemin)
        taille = self._taille(chemin)
        if formats.categorie(ext) in (formats.FLUX, formats.PISTES) or ext.lower() in formats.ECRITURE_SANS_PROFIL:
            return ""
        if ext.lower() in (".do", ".po", ".dsk") and taille == formats.TAILLE_APPLE_140:
            # Apple II : l'ordre des secteurs se lit dans le contenu (un .dsk peut être dans les deux ordres,
            # et un mauvais profil donne une disquette qui ne démarre pas)
            profil, certain = formats.profil_apple(chemin)
            self._ordre_apple_incertain = not certain
            if profil:
                return profil
        if ext.lower() == ".dsk":
            try:
                with open(chemin, "rb") as f:
                    sig = f.read(16)
            except OSError:
                sig = b""
            if sig[:8] == b"MV - CPC" or sig[:16] == b"EXTENDED CPC DSK":
                return ""          # Amstrad CPC (DSK / EDSK) : le fichier décrit lui-même ses pistes
        if ext.lower() == ".po" and taille == formats.octets_attendus("mac.800"):
            return "mac.800"       # .po de 800 Ko : disquette 3½" Apple (IIGS, ProDOS), pas un 5¼" 140 Ko
        if ext in formats.PROFIL_PAR_DEFAUT:
            return formats.PROFIL_PAR_DEFAUT[ext]
        if ext in (".st", ".msa"):
            return {368640: "atarist.360", 409600: "atarist.400", 450560: "atarist.440",
                    819200: "atarist.800", 901120: "atarist.880"}.get(taille, "atarist.720")
        if ext in (".img", ".ima"):
            return {1474560: "ibm.1440", 737280: "ibm.720", 1228800: "ibm.1200", 368640: "ibm.360",
                    1720320: "ibm.dmf", 2949120: "ibm.2880", 327680: "ibm.320", 184320: "ibm.180",
                    163840: "ibm.160"}.get(taille)
        return None

    def _fichier_ecriture_change(self):
        self._profil_devine = None
        self._ordre_apple_incertain = None
        serie_en_cours = getattr(self, "serie", None) is not None and self.serie.rang > 0
        if os.path.isfile(self.e_fichier.get()) and not serie_en_cours:  # en série, le profil reste celui choisi
            p = self._deviner_profil(self.e_fichier.get())
            if p is not None:
                self.e_profil_cb.set(p)
                if p == "mac.800" and formats.extension(self.e_fichier.get()).lower() == ".po":
                    self.e_profil_cb.restaurer("apple2", p)    # .po 800 Ko : disquette Apple IIGS, pas Mac
                self._profil_devine = p
        self._maj_fichier_ecriture()

    def _maj_fichier_ecriture(self):
        if hasattr(self, "e_resume"):
            f = self.e_fichier.get().strip()
            fmt = self.e_profil_cb.cb_format.get() if f else ""
            texte = (_f('{0}  →  lecteur {1}  ·  {2}', os.path.basename(f), self.e_drive.get(), fmt) if f
                     else _("Choisissez l'image à écrire (étape 1)."))
            if f and getattr(self, "serie", None) is not None:
                texte = _f('Série de {0} images (n° {1} : {2})  →  lecteur {3}  ·  {4}', len(self.serie),
                           min(self.serie.numero(), len(self.serie)), os.path.basename(f), self.e_drive.get(), fmt)
            self.e_resume.configure(text=texte, foreground=GRIS)
        ext = formats.extension(self.e_fichier.get())
        nom = self.e_profil_cb.get()
        if hasattr(self, "e_hard") and nom is not None:
            self.e_hard.set(commandes.secteurs_materiels(nom))
        if not ext:
            self.e_profil_aide.configure(text=_("Choisissez d'abord le fichier image."))
            return
        cat = formats.categorie(ext)
        if cat is None:
            self.e_profil_aide.configure(text=_f('⚠ Extension {0} non reconnue par Greaseweazle.', ext))
            return
        lignes = [f"{formats.CATEGORIES[cat][0]} ({ext}) — {formats.RESUMES[cat]}"]
        if cat in (formats.FLUX, formats.PISTES):
            lignes.append(_("Profil : facultatif. Laissez « Aucun profil » pour écrire le flux tel quel "
                          "(recommandé). Un profil re-décode et réencode les pistes."))
        elif ext.lower() in formats.AUTO_FORMAT:
            lignes.append(_f("Profil : facultatif. Ce fichier indique lui-même son format ({0}) : Greaseweazle "
                             "le détecte seul. Vous pouvez laisser le profil vide.", formats.AUTO_FORMAT[ext.lower()]))
        elif ext.lower() in formats.ECRITURE_SANS_PROFIL:
            lignes.append(_("Profil : facultatif. Ce fichier décrit lui-même chaque piste (nombre et taille des "
                            "secteurs) : Greaseweazle n'a pas besoin de profil pour l'écrire. Choisir le profil de la "
                            "machine reste possible : il limite l'écriture aux pistes de ce format."))
        elif ext in formats.PROFIL_PAR_DEFAUT:
            lignes.append(_f('Profil : facultatif. Sans choix, Greaseweazle utilise « {0} ».', formats.PROFIL_PAR_DEFAUT[ext]))
        else:
            lignes.append(_("Format : OBLIGATOIRE pour ce type d'image, car le fichier ne dit pas comment "
                          "les secteurs sont organisés sur la disquette. Choisissez l'ordinateur cible "
                          "puis le format ci-dessus."))
        if nom is not None and nom == getattr(self, "_profil_devine", None):
            lignes.append(_("✔ Format présélectionné d'après le fichier : vérifiez qu'il correspond "
                          "bien à la disquette et à la machine cible."))
        lignes += self._ligne_taille_image(self.e_fichier.get().strip(), nom)
        self.e_profil_aide.configure(text="\n".join(lignes))

    def _ligne_taille_image(self, chemin, nom):
        """Taille du fichier, comparée à celle qu'attend le format choisi (13/12/2026 : la taille de
        AppleIIgsKarate.po, sorti d'un .zip, n'apparaissait nulle part avant l'écriture)."""
        taille = self._taille(chemin) if chemin else None
        if not taille:
            return []
        ecart = formats.taille_incoherente(chemin, nom) if nom else None
        if ecart:
            return [_f("⚠ Taille du fichier : {0}, alors que ce format attend {1} : ce fichier ne correspond sans "
                       "doute pas à ce format.", formats._ko(ecart[0]), formats._ko(ecart[1]))]
        attendu = formats.octets_attendus(nom) if nom else None
        if attendu and taille == attendu:
            return [_f("✔ Taille du fichier : {0}, celle qu'attend ce format.", formats._ko(taille))]
        return [_f("Taille du fichier : {0}.", formats._ko(taille))]

    @staticmethod
    def _taille(chemin):
        try:
            return os.path.getsize(chemin)
        except OSError:
            return None

    def lancer_ecriture(self, protection_lue=False):
        if not self._gw_pret():
            return
        if not protection_lue and not self._verifier_adresse(self.e_drive):
            return
        if not protection_lue:
            # relire l'onglet de protection d'abord : prévenir avant les confirmations plutôt qu'après
            self._protection_lue = None
            return self._verifier_protection(self.e_drive.get(),
                                             suite=lambda: self.lancer_ecriture(protection_lue=True))
        if self._protection_lue == (self.e_drive.get(), True) and self.serie is None:
            if Dialogue(self.racine, _("Disquette protégée en écriture"),
                        _f("La disquette du lecteur {0} est protégée en écriture : rien ne peut y être écrit.\n\n"
                           "Si c'est un original, gardez-la protégée et prenez une autre disquette. Sinon, "
                           "retirez-la et déplacez l'onglet : 3½\" : taquet fermé (on ne voit plus à travers) ; "
                           "5¼\" : encoche découverte (retirez l'autocollant).\n\n"
                           "Ensuite, cliquez sur « Vérifier à nouveau » : l'écriture continue si la disquette "
                           "n'est plus protégée.", self.e_drive.get()),
                        boutons=((_("Annuler"), False), (_("Vérifier à nouveau"), True))).resultat:
                self.racine.after(100, self.lancer_ecriture)
            return
        nom = self.e_profil_cb.get()
        if nom is None:
            return info(self.racine, _("Profil manquant"), _("Choisissez l'ordinateur d'origine, puis le format de la disquette."))
        if self.serie is None and not self.e_densel.get().strip() and self._vitesse_a_verifier_avant(nom):
            return
        if self.serie is not None:
            if self.serie.terminee():
                return info(self.racine, _("Série terminée"), _("Cette série est terminée. Choisissez une "
                            "nouvelle série ou une image."))
            self.e_fichier.set(self.serie.courant())
        if not self._pas_pour_format_40_pistes(self.e_drive.get(), nom, self.e_pas, self.e_cyl,
                                               image=self.e_fichier.get().strip()):
            return
        # Le pas de tête est lu MAINTENANT : _pas_pour_format_40_pistes remet le champ à vide dès que la boucle
        # d'événements reprend la main (fenêtre de confirmation). Une série ou une étape suivante qui relisait le
        # champ écrivait alors un format 40 pistes en pas simple sur un lecteur 80 pistes : piste 1 de l'image
        # entre les pistes 0 et 1 de l'Apple II, qui lit « piste 2 » à la place de la piste 1 (//c, 21/12/2026).
        pas = self.e_pas.get()
        self._pas_ecriture = pas
        try:
            args = self._commande_ecriture(nom, pas)
        except commandes.ErreurParametre as err:
            return info(self.racine, _("Réglage à corriger"), str(err))
        chemin = args[-1]
        # Double pas avec un lecteur 80 pistes : effacer d'abord les 80 pistes (les pistes intermédiaires
        # gardent sinon l'ancien contenu). Pas pour une série : chaque disquette demanderait son effacement.
        effacer_avant = (pas.strip() not in ("", "1") and self.e_effacer_double.get()
                         and self.serie is None)
        alertes = self._alertes_lecteur(self.e_drive.get(), nom, pas, self.e_profil_cb._entree_courante(nom),
                                        ecriture=True)
        if self.vitesse_fixe_360(self.e_drive.get()) and formats.vitesse_profil(nom) == 300 \
                and not self.e_densel.get().strip():
            alertes.append(_f("Le lecteur {0} tourne toujours à 360 tours/min (vitesse fixe, vue au bilan), alors "
                              "que ce format est prévu pour 300. L'écriture peut réussir ici et échouer sur la "
                              "machine d'origine. Si vous avez un autre lecteur qui tourne à 300, préférez-le ; "
                              "sinon, essayez d'abord sur une disquette sans valeur.", self.e_drive.get()))
        alerte_pas = self._alerte_pas_simple(nom, pas)
        if alerte_pas:
            alertes.append(alerte_pas)
        douteux = getattr(self, "_modele_douteux", {}).get(self.e_drive.get())
        if douteux:
            alertes.append(_f("Le lecteur {0} n'est peut-être plus celui décrit dans « Mes lecteurs » ({1}). Ses "
                              "réglages mémorisés ne sont pas appliqués : si vous avez changé de lecteur, "
                              "indiquez le nouveau dans « Mes lecteurs ».", self.e_drive.get(), douteux))
        auto = "" if self.e_densel.get().strip() else self._densel_effectif(self.e_drive.get(), nom, "")
        ecart = formats.taille_incoherente(chemin, nom) if nom and self.serie is None else None
        if ecart:
            alertes.append(_f("Taille de l'image : {0}, alors que le format « {1} » attend {2}. Ce fichier ne "
                              "correspond sans doute pas à ce format : la disquette écrite serait incomplète ou "
                              "illisible. Vérifiez l'ordinateur d'origine et le format.",
                              formats._ko(ecart[0]), nom, formats._ko(ecart[1])))
        if getattr(self, "_ordre_apple_incertain", None) and nom == self._profil_devine:
            alertes.append(_("Apple II : ni catalogue DOS 3.3 ni volume ProDOS reconnu dans l'image (souvent un jeu "
                             "protégé ou une disquette de démarrage particulière). GreasED a choisi l'ordre le plus "
                             "courant ; si la disquette ne démarre pas, réécrivez-la avec l'autre format Apple II "
                             "(DOS 3.3 ↔ ProDOS)."))
        recap = "\n".join([
            _("Vous allez ÉCRIRE sur une disquette."),
            "",
        ] + ([_("⚠ À vérifier avant de lancer :")] + ["  • " + a for a in alertes] + [""] if alertes else []) + [
            _f('CONSÉQUENCE : tout le contenu actuel de la disquette du lecteur {0} sera définitivement effacé et remplacé. Cette opération ne peut pas être annulée.', self.e_drive.get()),
            "",
            _f('Image écrite : {0}', chemin) if self.serie is None else
            _f("Série de {0} images, à partir de la n° {1} : {2}. Le même lecteur, le même profil et les mêmes options servent pour toutes.", len(self.serie), self.serie.numero(), os.path.basename(chemin)),
            "" if self.serie is None else
            _("Avant de commencer : protégez vos originaux en écriture (3½\" : taquet ouvert ; 5¼\" : encoche couverte) et rangez-les à l'écart. Greaseweazle refuse d'écrire sur une disquette protégée : c'est votre meilleure sécurité."),
            _f('Lecteur : {0}', self.e_drive.get()),
            _f('Profil : {0}', nom or _('aucun (celui de l’image ou par défaut)')),
            _f('Vérification après écriture : {0}', _('NON') if self.e_noverify.get() else _('oui')),
        ] + self._ligne_pas_de_tete(nom, pas) + self._ligne_broche_2(nom) + ([_f("Vitesse : {0} tours/min, comme ce format le demande (broche 2 = {1}, réglée par GreasED : "
                 "lecteur à double vitesse).", formats.vitesse_profil(nom), auto)] if auto else []) + ([_("Avant l'écriture : effacement complet de la disquette (80 pistes, les deux faces), car "
                "l'écriture se fait en double pas.")] if effacer_avant else []) + [
            "",
            _("Résultat attendu : la disquette contiendra une copie de l'image. Chaque piste est relue "
            "pour vérification ; le journal signale les pistes en échec."),
            "",
            _("Commande exécutée :"),
            execution.texte_commande(args),
        ])
        if not question(self.racine, _("Confirmer l'écriture sur la disquette"), recap,
                        oui=_("Effacer et écrire"), danger=True,
                        case=_("Oui, je veux effacer cette disquette et y écrire l'image.")):
            return
        self.e_compris.set(False)
        self._taille_carte(self.e_profil_cb, nom)
        if self.serie is not None:
            return self._ecrire_serie(nom)
        if effacer_avant:
            effacement = commandes.effacer(self.prefixe, self.e_drive.get(), self.var_device.get(), True, "0-79", "0-1")
            return self.executer(effacement, _("Effacement de la disquette avant écriture"),
                                 apres=lambda code, _s: self.executer(
                                     args, _("Écriture de la disquette"),
                                     apres=lambda c, so, n=nom: self._noter_ecriture(n, c, so), reessai_index=True)
                                 if code == 0 else None, reessai_index=True)
        self.executer(args, _("Écriture de la disquette"), apres=lambda c, so, n=nom: self._noter_ecriture(n, c, so),
                      reessai_index=True)

    def _vitesse_a_verifier_avant(self, nom):
        """Format à 300 tours/min sur un 5¼" haute densité dont on ne sait pas encore s'il passe à 300 : écrit à
        360, le format tient encore sur un PC 360 Ko, mais pas toujours (piste Apple II pleine). Le 2e TEAC
        FD-55GFR a écrit du PC 360 Ko à 359 tr/min faute de vérification (17/12/2026). True = on s'en occupe."""
        code = self.e_drive.get()
        if formats.vitesse_profil(nom) != 300 or self.double_vitesse(code) or self.vitesse_fixe_360(code) \
                or not self._double_vitesse_a_verifier(code):
            return False
        choix = Dialogue(self.racine, _("Vitesse du lecteur à vérifier"),
                         _f("Ce format est prévu pour 300 tours/min. Le lecteur {0} est un 5¼\" haute densité : il "
                            "tourne à 360 pour les disquettes 1,2 Mo, et normalement à 300 pour les disquettes "
                            "double densité, mais GreasED ne l'a pas encore vérifié pour ce lecteur.\n\n"
                            "« Vérifier d'abord » mesure sa vitesse deux fois (une dizaine de secondes, rien n'est "
                            "écrit), retient le résultat, puis reprend l'écriture à la bonne vitesse. Recommandé : "
                            "écrite à 360 tours/min, une disquette peut se relire ici et échouer sur la machine "
                            "d'origine.", code),
                         boutons=((_("Annuler"), None), (_("Écrire sans vérifier"), "ecrire"),
                                  (_("Vérifier d'abord"), "verifier"))).resultat
        if choix == "verifier":
            self.tester_double_vitesse(code, suite=lambda: self.racine.after(100, lambda: self.lancer_ecriture(True)))
            return True
        return choix != "ecrire"

    def _noter_ecriture(self, profil, code, sortie):
        """Écriture vérifiée réussie ou ratée : notée dans l'inventaire pour ce lecteur et ce format (étiquettes)."""
        if self.e_noverify.get() or not profil or self._dernier_arret:
            return
        if re.search(r"All tracks verified", sortie):
            ok = True
        elif re.search(r"Failed to verify Track", sortie):
            ok = False
        else:
            return
        if inventaire.noter_ecriture(self.config, self.e_drive.get(), profil, ok):
            execution.enregistrer_config(self.config)

    def _ligne_pas_de_tete(self, nom, pas):
        """Format de 40 pistes ou moins : le récapitulatif dit en clair le pas de tête utilisé. Un pas simple sur un
        lecteur 80 pistes donne une disquette « vérifiée » par gw mais illisible sur la machine d'origine : la
        ligne permet de le voir avant d'écrire."""
        cyls = commandes._cyl_profil(nom) if nom else formats.cylindres_image(self.e_fichier.get().strip())
        if not cyls or cyls > 42:
            return []
        if pas.strip() not in ("", "1"):
            return [_f("Double pas : OUI (pas de tête {0}). Ce format n'a que {1} pistes et le lecteur en a 80 : "
                       "la tête saute une piste sur deux, pour les placer là où le lecteur d'origine les lira.",
                       pas.strip(), cyls)]
        return [_f("Double pas : NON. Juste avec un lecteur 40 pistes (5¼\" 360 Ko, Apple II) ; faux avec un "
                   "lecteur 80 pistes (5¼\" 1,2 Mo, 3½\") : ce format n'a que {0} pistes.", cyls)]

    def _ligne_broche_2(self, nom):
        """Broche 2 (densité / vitesse) dite en clair pour les formats à 300 tr/min des micros 8 bits."""
        v = formats.vitesse_profil(nom) if nom else None
        if not v:
            return []
        choisi = self.e_densel.get().strip()
        if choisi:
            return [_f("Broche 2 (vitesse) : {0}, choisie dans les options avancées.", choisi)]
        auto = self._densel_effectif(self.e_drive.get(), nom, "")
        if auto:
            return []        # déjà dit par la ligne « Vitesse : … réglée par GreasED »
        return [_f("Broche 2 (vitesse) : non réglée. Le lecteur tourne à sa vitesse habituelle ; ce format "
                   "demande {0} tours/min.", v)]

    def _alerte_pas_simple(self, nom, pas):
        """Format 40 pistes écrit en pas simple : juste sur un vrai lecteur 40 pistes, désastreux sur un 80 pistes.
        La vérification de gw ne le voit pas (elle relit aux mêmes positions) : seule la connaissance du lecteur
        protège. Alerte en tête du récapitulatif tant que le modèle déclaré ne confirme pas « 40 pistes »."""
        cyls = commandes._cyl_profil(nom) if nom else formats.cylindres_image(self.e_fichier.get().strip())
        if not cyls or cyls > 42 or pas.strip() not in ("", "1") or (self.e_cyl.get() or "").strip():
            return None
        from .. import base_lecteurs
        code = self.e_drive.get()
        fiche = base_lecteurs.chercher(str(self.config.get("nom_lecteur", {}).get(code) or ""),
                                       self.config.get("modeles_perso"))
        if fiche and fiche.get("pistes") == 40:
            return None
        return _f("Écriture en pas simple (lecteur {0} noté 40 pistes). Si c'est en fait un lecteur 80 pistes "
                  "(5¼\" 1,2 Mo ou 720 Ko, tous les 3½\"), la vérification réussira quand même ici, mais la machine "
                  "d'origine ne lira que la piste 0 (« piste 2 » trouvée à la place de la piste 1). Dans le doute, "
                  "annulez, insérez une disquette d'origine de ce format et lancez « Examiner la disquette » : "
                  "GreasED reconnaît alors un lecteur 80 pistes et le retient. Ou indiquez son modèle dans « Mes "
                  "lecteurs ».", code)

    def _commande_ecriture(self, nom, pas=None):
        return commandes.ecrire(self.prefixe, self.e_fichier.get(), self.e_drive.get(), nom,
                                self.e_cyl.get(), self.e_faces.get(), self.e_pas.get() if pas is None else pas,
                                self.e_noverify.get(), self.e_retries.get(), self.e_preerase.get(),
                                self.e_eraseempty.get(), self.var_device.get(),
                                self._densel_effectif(self.e_drive.get(), nom, self.e_densel.get()),
                                self.e_reverse.get(), self.e_hard.get(), self.e_fake.get())

    # -- Écriture en série ---------------------------------------------------------------------
    def _image_de_test(self):
        """Fabrique une image PC à secteurs étiquetés (module images_test) et la choisit pour l'écriture."""
        from .. import images_test
        fen = tk.Toplevel(self.racine, background=CARTE)
        fen.title(_("Fabriquer une image de test"))
        fen.transient(self.racine)
        cadre = ttk.Frame(fen, padding=14)
        cadre.pack(fill="both", expand=True)
        explication(cadre, _("Choisissez le format de la disquette à tester. GreasED crée le fichier dans votre "
                    "dossier de lecture, puis le choisit ici : il ne reste qu'à écrire, avec la confirmation "
                    "habituelle. Prenez une disquette que vous pouvez effacer."), wraplength=560).pack(fill="x")
        choix = tk.StringVar(value="ibm.720")
        for profil, libelle in images_test.libelles():
            ttk.Radiobutton(cadre, text=libelle, value=profil, variable=choix).pack(anchor="w", pady=1)
        resultat = {}

        def creer():
            dossier = self.l_dossier.get().strip() or os.path.expanduser("~")
            try:
                resultat["chemin"] = images_test.fabriquer(choix.get(), dossier)
            except OSError as err:
                info(fen, _("Image non créée"), _f("Impossible d'écrire dans {0} : {1}", dossier, err))
                return
            fen.destroy()

        barre = ttk.Frame(cadre)
        barre.pack(fill="x", pady=(12, 0))
        Bouton(barre, icone="image_test", text=_("Créer l'image"), style="Primaire.TButton", command=creer).pack(side="right")
        ttk.Button(barre, text=_("Annuler"), command=fen.destroy).pack(side="right", padx=(0, 6))
        placer(fen, self.racine)
        fen.grab_set()
        self.racine.wait_window(fen)
        if resultat.get("chemin"):
            self.e_fichier.set(resultat["chemin"])
            self.journaliser(_f("Image de test créée : {0}", resultat["chemin"]), "ok")

    def _choisir_serie(self):
        fichiers = filedialog.askopenfilenames(parent=self.racine, title=_("Choisir les images de la série"),
                                               initialdir=self.config.get("dossier_ecriture") or
                                               self.config.get("dossier_lecture", os.path.expanduser("~")),
                                               filetypes=self._types_fichiers_image())
        if not fichiers:
            return
        self.serie = serie_ecr.SerieEcriture(sorted(fichiers, key=lambda f: os.path.basename(f).lower()))
        self.config["dossier_ecriture"] = os.path.dirname(fichiers[0])
        self.e_fichier.set(self.serie.courant())
        self._maj_cadre_serie()
        self.journaliser(_f("Série de {0} images préparée : le profil choisi à l'étape 3 servira pour toutes.",
                            len(self.serie)), "info")

    def _annuler_serie(self):
        self.serie = None
        self._maj_cadre_serie()

    def _maj_cadre_serie(self):
        for w in self.e_serie_cadre.winfo_children():
            w.destroy()
        if self.serie is None:
            return self._maj_fichier_ecriture()
        lignes = self.serie.lignes()
        if len(lignes) > 12:
            debut = max(0, min(self.serie.rang - 3, len(lignes) - 12))
            lignes = (["…"] if debut else []) + lignes[debut:debut + 12] + (
                ["…"] if debut + 12 < len(lignes) else [])
        ttk.Label(self.e_serie_cadre, text="\n".join(lignes), style="Aide.TLabel", justify="left").pack(anchor="w")
        self._maj_fichier_ecriture()
        Bouton(self.e_serie_cadre, icone="arreter", text=_("Annuler la série"), command=self._annuler_serie).pack(anchor="w", pady=(4, 0))

    def _ecrire_serie(self, nom):
        self.e_fichier.set(self.serie.courant())
        try:
            args = self._commande_ecriture(nom, getattr(self, "_pas_ecriture", None))
        except commandes.ErreurParametre as err:
            return info(self.racine, _("Réglage à corriger"), str(err))
        self._maj_cadre_serie()
        self._serie_active = True
        self.executer(args, _f("Écriture de la disquette n° {0} sur {1}", self.serie.numero(), len(self.serie)),
                      apres=lambda code, sortie: self._apres_ecriture_serie(nom, sortie))

    def _apres_ecriture_serie(self, nom, sortie):
        self._serie_active = False
        self._noter_ecriture(nom, 0, sortie)
        s = self.serie
        if self._dernier_arret:
            self._maj_cadre_serie()
            return self._fin_serie(_("Série arrêtée."))
        if re.search(r"Write Protected", sortie):
            s.noter(serie_ecr.PROTEGEE)
            texte = _f("La disquette insérée pour la n° {0} est protégée en écriture : c'est peut-être un original. Rien n'a été écrit.\n\nRetirez-la et insérez une disquette vierge non protégée.", s.numero())
        elif self._dernier_echec:
            s.noter(serie_ecr.ECHEC)
            fiches = analyse.diagnostiquer(sortie)
            texte = _f("L'écriture de la n° {0} ({1}) a échoué.", s.numero(), os.path.basename(s.courant()))
            if fiches:
                texte += "\n\n" + _("Causes possibles :") + "\n" + "\n".join("  • " + f["titre"] for f in fiches)
            texte += "\n\n" + _("Vous pouvez réessayer avec une autre disquette, passer à l'image suivante (celle-ci sera notée « à refaire »), ou arrêter.")
        else:
            s.noter(serie_ecr.OK)
            if not s.avancer():
                self._maj_cadre_serie()
                return self._fin_serie(_("Série terminée."))
            self._maj_cadre_serie()
            fait = (_f("Disquette n° {0} écrite, sans vérification possible (image de flux).", s.numero() - 1)
                    if re.search(r"Reason: Verify unavailable", sortie)
                    else _f("Disquette n° {0} écrite et vérifiée.", s.numero() - 1))
            return self._demander_suivante(nom, fait)
        self._maj_cadre_serie()
        choix = Dialogue(self.racine, _("Série : problème"), texte, hauteur=12,
                         boutons=((_("Arrêter la série"), None), (_("Passer à la suivante"), "passer"),
                                  (_("Réessayer"), "reessayer"))).resultat
        if choix == "reessayer":
            return self._demander_suivante(nom, None)
        if choix == "passer":
            if not s.avancer():
                self._maj_cadre_serie()
                return self._fin_serie(_("Série terminée."))
            self._maj_cadre_serie()
            return self._demander_suivante(nom, None)
        self._fin_serie(_("Série arrêtée."))

    def _demander_suivante(self, nom, entete):
        s = self.serie
        texte = ((entete + "\n\n") if entete else "") + _f(
            "Insérez une disquette vierge (ou à effacer) pour la n° {0} sur {1} :\n{2}\n\nSon contenu actuel sera effacé dès que vous cliquerez.",
            s.numero(), len(s), os.path.basename(s.courant()))
        choix = Dialogue(self.racine, _("Série : disquette suivante"), texte, hauteur=10,
                         boutons=((_("Arrêter la série"), None),
                                  (_f("Écrire la disquette n° {0}", s.numero()), "ecrire"))).resultat
        if choix == "ecrire":
            self._ecrire_serie(nom)
        else:
            self._fin_serie(_("Série arrêtée."))

    def _fin_serie(self, titre):
        bilan = self.serie.bilan()
        self.journaliser(titre + " " + bilan.replace("\n", " "), "titre")
        Dialogue(self.racine, titre, bilan, hauteur=12)

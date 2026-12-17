"""Bilan de santé d'un lecteur : vérification complète, rédigé pour un débutant.

Chaque étape donne un « point » : un feu (vert, orange, rouge), une phrase qui dit ce qui a été
vérifié et, si besoin, quoi faire. Ce module ne lance rien : il interprète les sorties de gw que
l'interface lui transmet, ce qui le rend testable sans matériel.
"""
import re
from . import analyse
from .langue import _, _f, nombre

OK, ALERTE, ERREUR, NON_TESTE, INFO = "ok", "alerte", "erreur", "non_teste", "info"
GRAVITE = {OK: 0, INFO: 0, NON_TESTE: 1, ALERTE: 2, ERREUR: 3}


def point(cle, titre, niveau, resume, conseil=""):
    return {"cle": cle, "titre": titre, "niveau": niveau, "resume": resume, "conseil": conseil}


def point_reponse(reussi, sortie):
    titre = _("Le lecteur répond")
    if reussi:
        return point("reponse", titre, OK, _("Le lecteur obéit aux ordres et sa tête retrouve la piste 0."))
    return point("reponse", titre, ERREUR,
                 _("Le lecteur ne répond pas, ou sa tête ne retrouve pas la piste 0."),
                 _("Vérifiez l'alimentation et le sens de la nappe, puis lancez « Lecteur pas trouvé ? ». "
                   "Si la tête est grippée, « Exercer la tête » peut aider."))


def _conseil_vitesse(ecart):
    """Vitesse stable mais décalée = réglage ; vitesse qui varie = frottement ou usure. Le Toshiba FDD 5623A0K
    (12/12/2026) tournait à 293,4 tr/min à 0,03 % près : le conseil « disquette qui frotte, courroie » ne
    convenait pas (et ce lecteur est à entraînement direct, sans courroie)."""
    if ecart <= 0.5:
        return _("La vitesse est très stable, seulement décalée : c'est un réglage, pas une usure (une disquette "
                 "qui frotte ou une courroie fatiguée la feraient varier d'un tour à l'autre). Beaucoup de "
                 "lecteurs ont un potentiomètre de vitesse sur la carte moteur ; on l'ajuste avec le stroboscope "
                 "du plateau ou la « Mesure longue de la vitesse » de GreasED. Un écart constant gêne rarement la "
                 "lecture : n'y touchez que si vous écrivez des disquettes pour une autre machine.")
    return _("La vitesse varie d'un tour à l'autre : essayez une autre disquette (une disquette qui frotte freine "
             "le disque). Si le défaut persiste, le moteur ou la courroie du lecteur est à réviser.")


def point_vitesse(sortie, fiche=None, double=None, fixe=None):
    titre = _("Vitesse de rotation")
    if "No Index" in sortie or not analyse.stabilite_vitesse(sortie):
        return point("vitesse", titre, ERREUR, _("Aucun trou d'index détecté : pas de disquette, levier ouvert, ou disque qui ne tourne pas."),
                     _("Vérifiez qu'une disquette est bien insérée et, sur un 5¼\", que le levier est fermé. Si "
                       "le disque ne tourne pas, vérifiez l'alimentation 12 V et la courroie."))
    mediane = analyse.vitesse_mediane(sortie)
    if not analyse.vitesse_plausible(mediane):
        return point("vitesse", titre, ERREUR,
                     _f("Vitesse impossible ({0} tr/min) : le signal d'index est parasité.", nombre(mediane, 0)),
                     analyse.texte_index_parasite(mediane))
    if analyse.index_double_probable(sortie):
        return point("vitesse", titre, ERREUR,
                     _f("{0} tr/min, et la mesure glisse : deux lecteurs envoient sans doute leur index en même "
                        "temps.", nombre(mediane, 0)), analyse.texte_index_double(mediane))
    lent, rapide, ecart = analyse.stabilite_vitesse(sortie)
    attendue = 360 if mediane >= 330 else 300
    derive = abs(mediane - attendue) / attendue * 100
    niveau = OK
    if derive > 3 or ecart > 1.5:
        niveau = ERREUR
    elif derive > 1.5 or ecart > 0.5:
        niveau = ALERTE
    resume = base = _f("{0} tours par minute (attendu : {1}), régularité {2}.", nombre(mediane, 1), attendue,
                       _("excellente") if ecart <= 0.5 else _("moyenne") if ecart <= 1.5 else _("mauvaise"))
    conseil = ""
    if niveau != OK:
        conseil = _conseil_vitesse(ecart)
        if derive > 1.5:
            # « un point à surveiller »… sans dire lequel ni pourquoi (Toshiba à 293,3 tr/min, 12/12/2026)
            resume += " " + _f("Écart {0}{1} % : un peu {2}, au-delà des ±1,5 % que tolèrent la plupart des "
                               "fiches de fabricants.", "+" if mediane >= attendue else "−", nombre(derive, 1),
                               _("rapide") if mediane >= attendue else _("lent"))
    # Comparaison avec la fiche technique du modèle indiqué dans « Mes lecteurs »
    prevues = sorted({int(v) for v in re.findall(r"\b(300|360)\b", str((fiche or {}).get("rpm") or ""))})
    if prevues:
        tol = fiche.get("tolerance_pct")
        if attendue in prevues and tol:
            # tolérance du constructeur, annoncée à l'utilisateur : elle remplace les seuils génériques
            resume = base
            signe = "+" if mediane >= attendue else "−"
            if derive <= tol:
                resume += " " + _f("Écart {0}{1} % : dans la tolérance du {2} (±{3} %).", signe,
                                   nombre(derive, 1), fiche["modele"], nombre(tol, 1))
                if ecart <= 1.5 and niveau != OK:
                    niveau, conseil = OK, ""
            else:
                niveau = ERREUR if derive > 2 * tol else ALERTE
                resume += " " + _f("Écart {0}{1} % : hors de la tolérance du {2} (±{3} %).", signe,
                                   nombre(derive, 1), fiche["modele"], nombre(tol, 1))
                conseil = _conseil_vitesse(ecart)
        elif attendue in prevues:
            resume += " " + _f("La fiche du {0} prévoit bien {1} tours par minute.", fiche["modele"], attendue)
        else:
            niveau = ERREUR if niveau == ERREUR else ALERTE
            resume = _f("{0} tours par minute, alors que la fiche du {1} prévoit {2}.", nombre(mediane, 1),
                        fiche["modele"], " / ".join(str(v) for v in prevues))
            conseil = _("Soit les cavaliers de vitesse du lecteur ne sont pas sur la position d'origine, soit le "
                        "modèle choisi dans « Mes lecteurs » n'est pas le bon (vérifiez l'étiquette du lecteur).")
    if double and attendue == 300:
        # le bilan a réglé la broche 2 comme Lire et Écrire le feront pour une disquette double densité
        resume += " " + _("Mesurée comme pour vos disquettes double densité ; le lecteur passe seul à 360 pour "
                          "les 1,2 Mo (double vitesse).")
    elif double:
        resume += " " + _("Double vitesse attendue, mais le lecteur n'a pas changé de vitesse : refaites « Double "
                          "vitesse ? » (page Lecteurs).")
    elif fixe and all(r and abs(r - 360) <= 11 for r in fixe):
        # 5¼" HD qui ignore la broche 2 (cavalier de vitesse fixe) : rien de cassé, mais l'écriture DD en pâtit
        resume += " " + _("Vitesse fixe : le lecteur reste à 360 même pour les disquettes double densité.")
        niveau = ALERTE if niveau == OK else niveau          # orange : le « Que faire ? » doit être vu
        conseil = (conseil + "\n\n" if conseil else "") + _(
            "La lecture fonctionne quand même. Pour écrire des disquettes double densité (PC 360 Ko, Apple II…), "
            "préférez un autre lecteur, ou réglez celui-ci en double vitesse : sur un TEAC FD-55GFR, un cavalier "
            "sur « I » (documentation TEAC), lecteur débranché. Refaites ensuite le bilan.")
    elif prevues == [300, 360] and attendue == 360:
        # 2e TEAC FD-55GFR, 17/12/2026 : « 359 (attendu : 360) » avec une DD déroutait. Au repos, Greaseweazle
        # laisse la broche 2 haute ; un lecteur à double vitesse tourne alors à 360, quelle que soit la disquette.
        resume += " " + _("Lecteur à double vitesse, mesuré au repos. Sa vitesse pour les disquettes double "
                          "densité : bouton « Double vitesse ? » (page Lecteurs).")
    return point("vitesse", titre, niveau, resume, conseil)


def point_course(reussi):
    titre = _("Déplacement de la tête")
    if reussi:
        return point("course", titre, OK, _("La tête parcourt toute la disquette, du bord au centre, et revient."))
    return point("course", titre, ERREUR, _("La tête n'a pas pu faire l'aller-retour complet."),
                 _("Lancez « Balayer toute la course » en écoutant le lecteur : un à-coup signale un point dur. "
                   "Nettoyez et graissez légèrement les rails de la tête."))


def point_tetes(sortie, simple_face=False):
    titre = _("Têtes de lecture")
    lues = re.findall(r"^T(\d+)\.\d+: ", sortie or "", re.M)
    if "FATAL ERROR" in (sortie or "") or "Command Failed" in (sortie or ""):
        # Texas Peripherals, 12/12/2026 : lecture arrêtée au cylindre 10 (« Track0 signal asserted »), et le bilan
        # concluait « elle capte bien le signal, du bord au centre » sur la seule piste 0.
        cyl = sorted({int(c) for c in lues})
        return point("tetes", titre, ALERTE,
                     _f("Lecture interrompue : la tête n'a pas pu aller plus loin (pistes lues : {0}).",
                        ", ".join(str(c) for c in cyl) if cyl else _("aucune")),
                     _("Le résultat ne dit rien des têtes : c'est le déplacement de la tête qui a échoué. Réglez "
                       "d'abord le point « Déplacement de la tête », puis refaites le bilan."))
    niveau, texte = analyse.verdict_surface(sortie, simple_face)
    if simple_face and niveau == "ok":
        debut = _("La tête de lecture fonctionne (lecteur simple face : une seule tête).")
        if analyse.zones_vides(sortie, True):
            # même correction que pour deux têtes : pistes 20 et 29 vides sur le Tandon TM50-1 (12/12/2026)
            return point("tetes", titre, OK, debut + " " + _("Elle capte bien le signal là où la disquette est "
                                                             "écrite ; certaines pistes testées sont vides."))
        return point("tetes", titre, OK, debut + " " + _("Elle capte bien le signal, du bord au centre."))
    premiere = texte.split("\n", 1)[0].lstrip("✔⚠✖ ").strip()
    if niveau == "ok":
        if analyse.zones_vides(sortie, simple_face):
            # « du bord au centre » serait faux : une partie des pistes testées est vide (12/12/2026, TEAC)
            return point("tetes", titre, OK, premiere + " " + _("Elles captent bien le signal là où la disquette "
                                                                "est écrite ; certaines pistes testées sont vides."))
        return point("tetes", titre, OK, premiere + " " + _("Elles captent bien le signal, du bord au centre."))
    import re as _re
    nombres = [int(n) for n in _re.findall(r"^T\d+\.\d+: (?:Raw )?Flux \((\d+) flux", sortie or "", _re.M)]
    if nombres and max(nombres) < 1000:
        # Aucune transition nulle part (Shugart SA400L, 12/12/2026) : ce n'est ni une tête sale ni une disquette
        # usée, la tête ne rapporte rien du tout.
        return point("tetes", titre, ERREUR,
                     _("La tête ne rapporte aucun signal : zéro transition magnétique sur toutes les pistes testées."),
                     _("Dans l'ordre : nettoyez la tête (coton-tige et alcool isopropylique) — sur un lecteur resté "
                       "longtemps sans servir, un dépôt peut suffire à ne plus rien lire du tout ; vérifiez que la tête "
                       "se pose sur la disquette (sur les lecteurs anciens, cavalier ou position « HL », électroaimant "
                       "de chargement : on doit entendre un « clac » quand le voyant s'allume) ; puis le câble de la "
                       "tête et l'électronique de lecture."))
    # Le verdict détaillé (lecteur simple face, disquette écrite d'un côté…) vaut mieux qu'un conseil générique.
    explication = " ".join(l.strip() for l in texte.split("\n\n", 1)[0].split("\n")[1:]
                           if l.strip() and not l.lstrip().startswith(("✔", "⚠", "✖")))
    return point("tetes", titre, ALERTE if niveau == "alerte" else ERREUR, premiere,
                 explication or (_("Nettoyez la tête (coton-tige et alcool isopropylique) et refaites le bilan avec "
                                   "une disquette bien remplie. « Disquette ou lecteur ? » aide à savoir si c'est la "
                                   "disquette qui est en cause.") if simple_face else
                                 _("Nettoyez les têtes (coton-tige et alcool isopropylique) et refaites le bilan "
                                   "avec une disquette double face bien remplie. « Disquette ou lecteur ? » aide à "
                                   "savoir si c'est la disquette qui est en cause.")))


def point_protection(sortie):
    titre = _("Protection de la disquette")
    haut = analyse.niveau_broche(sortie)
    if haut is None:
        return point("protection", titre, NON_TESTE,
                     _("Votre appareil n'a pas indiqué l'état de la protection (firmware ancien ?)."))
    if haut:
        return point("protection", titre, INFO, _("Écriture autorisée sur la disquette insérée."))
    return point("protection", titre, INFO,
                 _("La disquette insérée est protégée en écriture (normal pour un original)."))


def non_teste(cle, titre, raison):
    return point(cle, titre, NON_TESTE, raison)


def synthese(points):
    """(niveau global, phrase de conclusion)."""
    pire = max((p["niveau"] for p in points), key=lambda n: GRAVITE[n], default=OK)
    def lesquels(niveau):
        return ", ".join(p["titre"].lower() for p in points if p["niveau"] == niveau)
    if pire == ERREUR:
        return ERREUR, _f("Le lecteur a un problème : {0}. Voir les points en rouge ci-dessous.", lesquels(ERREUR))
    if pire == ALERTE:
        n = sum(1 for p in points if p["niveau"] == ALERTE)
        # « mais lequel ? » (12/12/2026) : on le nomme
        return ALERTE, (_f("Le lecteur fonctionne, mais un point est à surveiller : {0}.", lesquels(ALERTE)) if n == 1
                        else _f("Le lecteur fonctionne, mais {0} points sont à surveiller : {1}.", n, lesquels(ALERTE)))
    if pire == NON_TESTE:
        return ALERTE, _("Le bilan n'a pas pu être fait en entier : voir les points en gris.")
    return OK, _("Votre lecteur est en bon état. Il est prêt pour lire et écrire des disquettes.")


def texte_rapport(points, lecteur, date):
    """Compte rendu en texte, à copier ou à joindre à un signalement."""
    marque = {OK: "[OK]", ALERTE: "[À SURVEILLER]", ERREUR: "[PROBLÈME]", NON_TESTE: "[NON TESTÉ]", INFO: "[INFO]"}
    niveau, phrase = synthese(points)
    lignes = [_f("Bilan de santé du lecteur {0} — {1}", lecteur, date), marque[niveau] + " " + phrase, ""]
    for p in points:
        lignes.append(f"{marque[p['niveau']]} {p['titre']} : {p['resume']}")
        if p["conseil"]:
            lignes.append("    → " + p["conseil"])
    lignes += ["", _("Ces résultats sont des indices, pas un diagnostic certain.")]
    return "\n".join(lignes)

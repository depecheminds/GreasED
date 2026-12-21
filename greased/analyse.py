"""Interprétation de la sortie de Greaseweazle : progression, traduction, dépannage.

Les motifs ci-dessous correspondent aux messages imprimés par Greaseweazle v1.23
(tools/read.py, write.py, convert.py, info.py, update.py, usb.py).
"""

from . import langue
from .langue import _, _f
import re

ACK_FR = {
    "Bad Command": _("commande refusée par l'appareil"),
    "No Index": _("aucun signal d'index (No Index)"),
    "Track 0 not found": _("piste 0 introuvable (Track 0 not found)"),
    "Flux Overflow": _("débordement du flux (Flux Overflow)"),
    "Flux Underflow": _("manque de flux (Flux Underflow)"),
    "Disk is Write Protected": _("disquette protégée en écriture"),
    "No drive unit selected": _("aucun lecteur sélectionné"),
    "No bus type (eg. Shugart, IBM/PC) specified": _("type de bus non indiqué"),
    "Invalid unit number": _("numéro de lecteur invalide"),
    "Invalid pin": _("broche invalide"),
    "Invalid cylinder": _("cylindre invalide"),
    "Out of SRAM": _("mémoire de l'appareil insuffisante"),
    "Out of Flash": _("mémoire flash insuffisante"),
}


def _traduire_ack(texte):
    for en, fr in ACK_FR.items():
        if en in texte:
            return fr
    return texte


def _intervalle_vers_nombre(ensemble):
    total = 0
    for m in ensemble.split(","):
        m = m.strip()
        if not m or m == "<none>":
            continue
        if "-" in m:
            a, b = m.split("-")[:2]
            b = b.split("/")[0]
            total += int(b) - int(a) + 1
        else:
            total += 1
    return total


def compter_pistes(spec):
    """« c=0-79:h=0-1 » → 160. Renvoie None si la spécification est illisible."""
    m_c = re.search(r"c=([\d,\-/]+|<none>)", spec)
    m_h = re.search(r"h=([\d,\-]+|<none>)", spec)
    if not m_c:
        return None
    try:
        cyl = _intervalle_vers_nombre(m_c.group(1))
        faces = _intervalle_vers_nombre(m_h.group(1)) if m_h else 2
    except ValueError:
        return None
    return cyl * faces or None


_RE_PISTE = re.compile(r"^T(\d+)\.(\d+)(?:\s*(?:<-|->)\s*Drive\s+\d+\.\d+)?:\s*(.*)$")


class Progression:
    """Suit l'avancement à partir des lignes « Reading/Writing/Converting » et « Tc.h: »."""

    def __init__(self):
        self.total = None
        self.vues = set()

    def lire_ligne(self, ligne):
        m = re.match(r"^(Reading|Writing|Converting|Erasing)\s+(c=[^,\s]+)", ligne)
        if m:
            self.total = compter_pistes(m.group(2))
            return
        m = _RE_PISTE.match(ligne)
        if m:
            self.vues.add((int(m.group(1)), int(m.group(2))))

    @property
    def fraction(self):
        if not self.total:
            return None
        return min(len(self.vues) / self.total, 1.0)

    def texte(self):
        if self.total:
            return _f('{0} / {1} pistes', min(len(self.vues), self.total), self.total)
        if self.vues:
            return _f('{0} pistes traitées', len(self.vues))
        return ""


def niveau_broche(sortie):
    """« Pin 28 is Low (0v) » → False, « … High (5v) » → True ; None si gw n'a pas répondu ainsi
    (firmware trop ancien : « Command Failed: Invalid pin »)."""
    m = re.search(r"Pin \d+ is (High|Low)", sortie or "")
    return None if m is None else m.group(1) == "High"


def etat_piste(ligne):
    """(cylindre, face, état) pour une ligne « Tc.h: … », sinon None.

    États :
      « ok »        piste lue du premier coup ;
      « relue »     tous les secteurs lus, mais après une ou plusieurs relectures ;
      « partiel »   lecture en cours de reprise (des secteurs manquent pour l'instant) ;
      « incomplet » abandon avec une partie des secteurs seulement ;
      « echec »     abandon sans aucun secteur lu, ou vérification d'écriture impossible ;
      « fait »      écrite, effacée, convertie, ou flux capturé sans décodage."""
    s = ligne.strip()
    m = re.search(r"Failed to verify Track (\d+)\.(\d+)", s)
    if m:
        return int(m.group(1)), int(m.group(2)), "echec"
    m = _RE_PISTE.match(s)
    if not m:
        return None
    c, h, reste = int(m.group(1)), int(m.group(2)), m.group(3)
    if reste.startswith("Giving up"):
        etat = "incomplet"
    elif "Verify Failure" in reste or reste.startswith("WARNING"):
        etat = "partiel"
    else:
        sec = re.search(r"\((\d+)/(\d+) sectors\)", reste)
        if sec:
            if sec.group(1) != sec.group(2):
                etat = "partiel"
            else:
                etat = "relue" if "(Retry #" in reste else "ok"
        elif reste.startswith(("Raw Flux", "Flux")):
            etat = "ok"
        else:
            etat = "fait"
    return c, h, etat


def secteurs_piste(ligne):
    """(cylindre, face, secteurs lus, secteurs attendus) d'une ligne de décodage, sinon None."""
    m = _RE_PISTE.match(ligne.strip())
    if not m:
        return None
    sec = re.search(r"\((\d+)/(\d+) sectors\)", m.group(3))
    if not sec:
        return None
    return int(m.group(1)), int(m.group(2)), int(sec.group(1)), int(sec.group(2))


class SuiviPistes:
    """État final de chaque piste, en tenant compte des lignes successives d'une même piste."""

    def __init__(self):
        self.etats = {}
        self.secteurs = {}   # (c, h) -> (lus, attendus) d'après la dernière lecture
        self.relues = set()

    def lire_ligne(self, ligne):
        """Met à jour et renvoie (c, h, état) pour la piste concernée, sinon None."""
        p = etat_piste(ligne)
        if not p:
            return None
        c, h, etat = p
        sp = secteurs_piste(ligne)
        if sp:
            self.secteurs[(c, h)] = sp[2:]
        if "(Retry #" in ligne:
            self.relues.add((c, h))
        if etat == "incomplet" and self.secteurs.get((c, h), (1, 1))[0] == 0:
            etat = "echec"
        if etat == "ok" and (c, h) in self.relues:
            etat = "relue"
        self.etats[(c, h)] = etat
        return c, h, etat

    def compte(self):
        v = list(self.etats.values())
        return {e: v.count(e) for e in ("ok", "relue", "partiel", "incomplet", "echec", "fait")}


PROFILS_GCR = ("apple2.", "commodore.1541", "commodore.1571", "mac.")


def support(sortie, rpm=None, famille=None, profil=None):
    """Caractéristiques de la disquette déduites des mesures de Greaseweazle.

    Renvoie un dict : densite (« SD », « DD », « HD », « ED »), flux_ms (transitions
    magnétiques par milliseconde, médiane des premières pistes), rpm (mesuré ou déduit de la
    durée des tours), faces (« double », « simple » ou None si inconnu), pistes (dernière
    piste contenant des secteurs, ou None), taille (« 5¼ », « 3½ », « 3 » pour les disquettes
    Amstrad / Spectrum +3, « 5¼ ou 3 », ou None si indéterminé). famille et profil (facultatifs)
    sont ceux choisis pour la lecture : ils aident à reconnaître une disquette 3".
    raison (explication de la taille). None si aucune mesure n'est disponible."""
    revs = None
    m = re.search(r"^Reading \S+ revs=([\d.]+)", sortie, re.M)
    if m:
        # « revs=1.1 » (formats Apple II, Mac…) : 1,1 tour par lecture. Arrondir à 1 faisait prendre 1,1 tour
        # pour un seul et afficher 327 tr/min au lieu de 360 (constaté le 5/12/2026).
        revs = float(m.group(1))
    debits, periodes = [], []
    for m in re.finditer(r"^T(\d+)\.(\d+)(?: <- \w+ [\d.]+)?:.*?\((\d+) flux in ([\d.]+)ms\)(.*)$", sortie, re.M):
        c, n, ms, reste = int(m.group(1)), int(m.group(3)), float(m.group(4)), m.group(5)
        if ms <= 0 or c > 20 or "Retry" in reste:
            continue
        debits.append(n / ms)
        if revs and revs < 2:
            # Au-delà d'un tour, gw capture davantage que « revs » tours (amorce avant l'index) : 3 tours du Teac
            # à 360 tr/min durent 560 ms et non 500, d'où « 320 tr/min » affiché (constaté le 6/12/2026).
            periodes.append(ms / revs)
    if not debits:
        return None
    debits.sort()
    flux_ms = debits[len(debits) // 2]
    densite = "SD" if flux_ms < 150 else "DD" if flux_ms < 300 else "HD" if flux_ms < 600 else "ED"
    codage = None
    if (profil or "").startswith(PROFILS_GCR):
        # Apple II, Commodore, Macintosh : codage GCR, ni FM ni MFM. Son débit de transitions ressemble à de la
        # simple densité, mais ce sont des disquettes double densité (constaté : « SD » affiché pour l'Apple II).
        codage, densite = "GCR", "DD"
    if rpm is None and periodes:
        periodes.sort()
        p = periodes[len(periodes) // 2]
        if 140 < p < 220:           # un tour : 200 ms à 300 tours/min, 166 ms à 360
            rpm = 60000 / p
    secteurs = {}
    for m in re.finditer(r"^T(\d+)\.(\d+)(?: <- \w+ [\d.]+)?: .*?\((\d+)/(\d+) sectors\)", sortie, re.M):
        cle = (int(m.group(1)), int(m.group(2)))
        secteurs[cle] = max(secteurs.get(cle, 0), int(m.group(3)))
    faces = pistes = None
    if secteurs:
        avec = {k for k, v in secteurs.items() if v > 0}
        if any(h == 1 for _ign, h in secteurs):
            faces = "double" if any(h == 1 for _ign, h in avec) else "simple"
        pistes = max((c for c, _ign in avec), default=None)
    taille, raison = None, _("la taille (3½\", 5¼\" ou 3\") ne peut pas être déduite de ces mesures")
    probable = False
    trois_pouces = famille == "cpc" or (profil or "").startswith("zx.3dos.ss")
    if codage == "GCR":
        # Apple II et Commodore 1541/1571 n'existent qu'en 5¼", Macintosh 400/800 Ko qu'en 3½".
        mac = (profil or "").startswith("mac.")
        taille = "3½" if mac else "5¼"
        raison = _("format Macintosh : disquette 3½\"") if mac else _("format Apple II ou Commodore : disquette 5¼\"")
    elif rpm and abs(rpm - 360) <= 9:
        taille, raison = "5¼", _("le disque tourne à 360 tours/min (lecteur 5¼\" haute densité)")
    elif rpm and abs(rpm - 300) <= 8 and densite == "HD":
        taille, raison = "3½", _("haute densité à 300 tours/min : disquette 3½\"")
    elif trois_pouces and densite in ("SD", "DD"):
        taille, raison = "3", (_("format choisi pour Amstrad CPC / PCW ou Spectrum +3, machines à disquettes "
                               "3\" ; sauf si vous utilisez un lecteur 3½\" ou 5¼\" externe"))
        probable = True
    elif pistes is not None and pistes <= 42 and densite in ("SD", "DD"):
        taille, raison = "5¼ ou 3", (_f('format 40 pistes (pistes 0 à {0}) en double densité : disquette 5¼" ou 3" (Amstrad), les deux tournent à 300 tours/min', pistes))
    elif (pistes is not None and pistes >= 76 and densite == "DD" and rpm and abs(rpm - 300) <= 8):
        taille, raison = "3½", (_("80 pistes en double densité à 300 tours/min : presque toujours une 3½\", "
                                "les 5¼\" 80 pistes en double densité étant rares"))
        probable = True
    return {"densite": densite, "flux_ms": flux_ms, "rpm": rpm, "faces": faces, "pistes": pistes,
            "taille": taille, "raison": raison, "probable": probable, "codage": codage}


def texte_support(sup):
    noms = {"SD": _("simple densité (SD)"), "DD": _("double densité (DD)"), "HD": _("haute densité (HD)"),
            "ED": _("extra-haute densité (ED)")}
    morceaux = [noms[sup["densite"]]]
    if sup.get("codage") == "GCR":
        morceaux = [_("double densité, codage GCR")]
    if sup["faces"]:
        morceaux.append(_("double face") if sup["faces"] == "double" else _("une seule face utilisée"))
    if sup["pistes"] is not None:
        morceaux.append(_f('{0} pistes utilisées', sup['pistes'] + 1))
    if sup["taille"]:
        taille = _(sup["taille"]) + '"'
        morceaux.append(_f("{0} probable", taille) if sup.get("probable") else taille)
    else:
        morceaux.append(_("3½\", 5¼\" ou 3\""))
    return ", ".join(morceaux)


def stabilite_vitesse(sortie):
    """(plus lente, plus rapide, écart en %) d'après une mesure gw rpm --nr N, sinon None."""
    vites = [float(x) for x in re.findall(r"^Rate: ([\d.]+) rpm", sortie, re.M)]
    if len(vites) < 2:
        return None
    lent, rapide = min(vites), max(vites)
    return lent, rapide, (rapide - lent) / ((rapide + lent) / 2) * 100


def verdict_stabilite(sortie):
    st = stabilite_vitesse(sortie)
    if not st:
        return None, _("Pas assez de mesures (disquette insérée ?).")
    lent, rapide, ecart = st
    def fr(x, n=1):
        return langue.nombre(x, n)
    base = _f("Vitesse entre {0} et {1} tours/min, soit {2} % d'écart. ", fr(lent), fr(rapide), fr(ecart, 2))
    if ecart <= 0.5:
        return "ok", base + _("Rotation très régulière : moteur et disquette en bon état.")
    if ecart <= 1.5:
        return "alerte", base + (_("Rotation un peu irrégulière mais encore acceptable. Si des lectures échouent, "
                                 "essayez une autre disquette (une disquette qui frotte freine le disque)."))
    return "erreur", base + (_("Rotation irrégulière : moteur fatigué, courroie (lecteurs anciens) ou disquette "
                             "qui frotte. Essayez une autre disquette ; si l'écart persiste, le moteur du "
                             "lecteur est à réviser."))


def bilan_surface(sortie):
    """Signal magnétique moyen par face (transitions par ms) lors d'un test de surface."""
    faces = {}
    for m in re.finditer(r"^T(\d+)\.(\d+):.*?\((\d+) flux in ([\d.]+)ms\)", sortie, re.M):
        c, h, n, ms = int(m.group(1)), int(m.group(2)), int(m.group(3)), float(m.group(4))
        if ms > 0:
            faces.setdefault(h, {})[c] = n / ms
    return faces


SEUIL_BRUIT = 0.45      # en dessous : du bruit (mesuré sur du bruit simulé : 25 à 36 %)
SEUIL_SIGNAL = 0.60     # au-dessus : un enregistrement (archives réelles : 54 à 100 %, Apple II à 360 tr/min le plus bas)
MARQUE_REGULARITE = "GreasED-regularite"


def ligne_regularites(regs):
    """Ligne ajoutée à la sortie de gw après un test de surface, lue ensuite par regularites()."""
    return MARQUE_REGULARITE + " " + " ".join(f"{h}={v:.3f}" for h, v in sorted(regs.items()))


def regularites(sortie):
    """{face: régularité} si la ligne de mesure est présente dans la sortie, sinon {}."""
    m = re.search(r"^" + MARQUE_REGULARITE + r"((?: \d+=[\d.]+)+)\s*$", sortie or "", re.M)
    if not m:
        return {}
    return {int(h): float(v) for h, v in re.findall(r"(\d+)=([\d.]+)", m.group(1))}


def flux_par_tour(sortie):
    """Transitions lues par tour sur la première piste d'une sortie « Tn.h: Raw Flux (N flux in T ms) »,
    ramenées à 200 ms (un tour à 300 tr/min), ou None. Ramené au temps : un index manqué double la durée."""
    m = re.search(r"^T\d+\.\d+: (?:Raw )?Flux \((\d+) flux in ([\d.]+)ms\)", sortie or "", re.M)
    if not m or float(m.group(2)) <= 0:
        return None
    return int(m.group(1)) * 200.0 / float(m.group(2))


def no_index_avant_toute_piste(sortie):
    """« No Index » alors qu'aucune piste n'a encore été lue, écrite ou effacée : on peut recommencer sans
    risque, rien n'a changé sur la disquette."""
    return bool(re.search(r"No Index", sortie or "")) and not re.search(
        r"^T\d+\.\d+(?: -> Drive \d+\.\d+)?: (?:Raw Flux|Flux|Writing Track|Erasing Track|Apple2|IBM|"
        r"Amiga|Commodore)", sortie or "", re.M)


SEUIL_PISTE_EFFACEE = 2000      # transitions par tour : au-dessous, la piste ne porte plus d'enregistrement


def verdict_ecriture(avant, apres):
    """Test « Le lecteur écrit-il ? » : la piste 0 lue, effacée, relue. (niveau, texte).
    Cas réel (21/12/2026) : 43 638 transitions avant et après l'effacement, avec deux lecteurs et deux nappes :
    le Greaseweazle n'écrivait plus rien, alors que tout se lisait normalement."""
    a, b = flux_par_tour(avant), flux_par_tour(apres)
    if a is None or b is None:
        return "erreur", _("La piste n'a pas pu être lue : le test n'a pas abouti. Vérifiez qu'une disquette est "
                           "insérée et qu'elle tourne, puis recommencez.")
    if a < SEUIL_PISTE_EFFACEE:
        return "alerte", _("La piste 0 était déjà vide avant l'effacement : le test ne peut pas conclure. "
                           "Recommencez avec une disquette déjà écrite (n'importe laquelle, sans valeur).")
    if b < SEUIL_PISTE_EFFACEE or b <= 0.1 * a:
        return "ok", _f("✔ Le lecteur écrit : la piste 0 portait {0} transitions par tour, il n'en reste que {1} "
                        "après l'effacement. La commande d'écriture arrive bien jusqu'à la tête.",
                        langue.nombre(a, 0), langue.nombre(b, 0))
    return "erreur", _f("✖ Rien n'a été écrit : {0} transitions par tour avant l'effacement, {1} après. L'ancien "
                        "contenu est intact.\n\nLa lecture marche, mais l'ordre d'écriture n'arrive pas jusqu'à "
                        "la tête. Dans l'ordre :\n"
                        "  • disquette protégée ? (5¼\" : encoche couverte ; 3½\" : taquet ouvert) ;\n"
                        "  • rebranchez la nappe aux deux bouts, fil rouge sur la broche 1, sans décalage ;\n"
                        "  • essayez une autre nappe, puis un autre lecteur ;\n"
                        "  • si rien ne change avec deux lecteurs et deux nappes : c'est la sortie écriture du "
                        "Greaseweazle (broche 24). Mettez son firmware à jour, puis contactez le vendeur.",
                        langue.nombre(a, 0), langue.nombre(b, 0))


def verdict_surface(sortie, simple_face=False):
    """Résultat du test de surface pour un débutant : la conclusion d'abord, les chiffres ensuite.
    simple_face : lecteur à une seule tête (Tandon TM100-1…) déclaré par l'utilisateur, la face 1 est ignorée.
    Renvoie (niveau, texte)."""
    faces = bilan_surface(sortie)
    if simple_face:
        faces = {h: v for h, v in faces.items() if h == 0}
    if not faces:
        return "erreur", _("Aucune piste n'a pu être lue : voir le journal.")
    nom = {0: _("la tête du bas"), 1: _("la tête du haut")}
    # La meilleure piste et non la moyenne, comme pour la régularité : une zone jamais écrite de la disquette
    # faisait passer une bonne tête pour « faible » (12/12/2026 : Toshiba, face 0 à 168 en piste 0 mais 3 et 7
    # dans des zones vides, moyenne 60). La question est « cette tête sait-elle lire un enregistrement ? ».
    moyennes, etats = {}, {}
    for h, valeurs in faces.items():
        moyennes[h] = max(valeurs.values())
        etats[h] = "ok" if moyennes[h] >= 150 else "alerte" if moyennes[h] >= 30 else "erreur"
    vides = zones_vides(sortie, simple_face)
    conseil_nettoyage = _("Nettoyez la tête (coton-tige et alcool isopropylique), puis refaites le test avec une "
                          "disquette double face bien remplie. L'outil « Disquette ou lecteur ? » aide à savoir "
                          "si c'est la disquette ou le lecteur.")
    lignes = []
    regs = regularites(sortie)
    if simple_face:
        regs = {h: v for h, v in regs.items() if h == 0}
    # du bruit compte autant de transitions qu'un enregistrement : la régularité les départage
    # Une tête sous le seuil du bruit est signalée même si l'autre n'est pas parfaite : l'ancienne règle
    # exigeait plus de 60 % sur l'autre face, et un bilan réel (11/12/2026 : 56 % et 39 %) concluait
    # « les deux têtes fonctionnent » sous un histogramme qui disait le contraire.
    bruit = [h for h in sorted(faces) if h in regs and regs[h] < SEUIL_BRUIT]
    douteux = [h for h in sorted(faces) if h in regs and SEUIL_BRUIT <= regs[h] < SEUIL_SIGNAL]
    muettes = [h for h in sorted(faces) if etats[h] == "erreur" and h not in bruit]
    faibles = [h for h in sorted(faces) if etats[h] == "alerte" and h not in bruit]
    desequilibre = (len(moyennes) == 2 and not muettes and not faibles and not bruit
                    and min(moyennes.values()) < 0.5 * max(moyennes.values()))

    def lignes_douteux():
        for h in douteux:
            lignes.append(_f("⚠ {0} lit un signal peu net ({1} %).", nom[h].capitalize(),
                             round(100 * regs[h])))

    if bruit and len(bruit) == len(faces):
        niveau = "erreur"
        lignes.append(_("✖ Aucune tête ne reconnaît d'enregistrement : le signal lu n'est que du bruit."))
        lignes.append(_("Causes possibles : disquette vierge ou jamais formatée, têtes très encrassées, ou "
                        "disquette abîmée. Refaites le test avec une autre disquette, bien remplie, après "
                        "avoir nettoyé les têtes."))
    elif bruit:
        # Une tête lit, l'autre ne lit que du bruit : le plus souvent un lecteur simple face (Tandon TM100-1)
        # ou une disquette écrite d'un seul côté (Apple II, Commodore 1541). Pas « un problème » d'office
        # (bilan du Tandon, 11/12/2026) : une alerte qui explique.
        niveau = "alerte"
        for h in bruit:
            lignes.append(_f("⚠ {0} ne lit que du bruit : aucun enregistrement reconnaissable.",
                             nom[h].capitalize()))
        lignes_douteux()
        lignes.append(_("C'est normal si le lecteur est simple face (Tandon TM100-1, lecteurs Apple II ou "
                        "Commodore 1541…) ou si la disquette n'est écrite que d'un côté (Apple II, Commodore 64, "
                        "Atari 8 bits…). Sinon, la tête est encrassée ou abîmée : nettoyez-la et refaites le test "
                        "avec une disquette PC double face bien remplie."))
    elif muettes:
        niveau = "erreur"
        for h in muettes:
            lignes.append(_f("✖ {0} ne capte presque rien.", nom[h].capitalize()))
        lignes.append(_("Causes possibles : tête très encrassée ou abîmée, ou cette face de la disquette est "
                        "vierge.") + " " + conseil_nettoyage)
    elif faibles or desequilibre or douteux:
        niveau = "alerte"
        if faibles:
            for h in faibles:
                lignes.append(_f("⚠ {0} capte un signal faible.", nom[h].capitalize()))
        elif desequilibre:
            h = min(moyennes, key=moyennes.get)
            lignes.append(_f("⚠ {0} capte nettement moins bien que l'autre.", nom[h].capitalize()))
        lignes_douteux()
        lignes.append(_("Causes possibles : tête encrassée ou usée, disquette simple face, ou face abîmée.")
                      + " " + conseil_nettoyage)
    else:
        niveau = "ok"
        if len(faces) == 2:
            lignes.append(_("✔ Les deux têtes de lecture fonctionnent."))
        else:
            lignes.append(_f("✔ {0} fonctionne.", nom[min(faces)].capitalize()))
        lignes.append(_("Le signal magnétique de la disquette est bien capté, du bord jusqu'au centre. "
                        "Le lecteur est prêt pour lire des disquettes."))
    if vides:
        lignes.append(_("Certaines zones de la disquette sont presque vides (jamais écrites ou effacées) : ce n'est "
                        "pas un défaut de la tête, qui lit bien ailleurs.") + " " + "; ".join(
            _f("{0} : pistes {1}", nom[h][:1].upper() + nom[h][1:], ", ".join(str(c) for c in cs))
            for h, cs in sorted(vides.items())) + ".")
    # le détail chiffré, pour qui veut comparer plus tard
    lignes += ["", _("Détail (nombre de transitions magnétiques par milliseconde ; au-dessus de 150, c'est bon) :")]
    for h in sorted(faces):
        cyls = sorted(faces[h])
        reperes = ([_("bord"), _("milieu"), _("centre")] if len(cyls) == 3
                   else [_f("piste {0}", c) for c in cyls])
        lignes.append("  " + nom[h].capitalize() + " : " + ", ".join(
            f"{r} {round(faces[h][c])}" for r, c in zip(reperes, cyls)))
    if regs:
        lignes.append(_("Régularité du signal (un enregistrement donne plus de 60 %, du bruit moins de 45 %) :"))
        for h in sorted(regs):
            lignes.append(f"  {nom.get(h, h)} : {round(100 * regs[h])} %")
    return niveau, "\n".join(lignes)


class SurveillanceSignal:
    """Pendant une lecture : le signal capté s'effondre-t-il au fil des pistes ? (tête qui
    s'encrasse sur une disquette moisie ou qui perd son oxyde). Une seule alerte par lecture."""

    def __init__(self):
        self.valeurs, self.alerte = [], False
        self.inattendus, self.alerte_pas = [], False

    def ligne(self, ligne):
        # Mauvais pas de tête : prévenir dès trois cylindres, plutôt qu'au bout de trois minutes de relectures
        # vaines (lecture du 12/12/2026 : disquette du Toshiba 80 pistes relue en double pas par le TEAC).
        if not self.alerte_pas and "Ignoring unexpected sector" in ligne:
            self.inattendus.append(ligne.strip())
            decale = pas_de_tete_decale("\n".join(self.inattendus))
            if decale:
                self.alerte_pas = True
                return (texte_pas_de_tete_decale(decale[0]) + " " +
                        _("Vous pouvez arrêter la lecture (■ Arrêter) : la suite ne se lira pas mieux."))
        m = re.search(r"^T\d+\.\d+:.*?\((\d+) flux in ([\d.]+)ms\)", ligne.strip())
        if not m or self.alerte or float(m.group(2)) <= 0:
            return None
        self.valeurs.append(int(m.group(1)) / float(m.group(2)))
        v = self.valeurs
        if len(v) < 16:
            return None
        debut = sum(sorted(v[:8])[2:]) / 6          # sans les deux plus faibles (pistes vierges)
        recent = sum(v[-10:]) / 10
        if debut >= 150 and recent < 0.25 * debut:
            self.alerte = True
            return _("Le signal capté s'effondre depuis quelques pistes. Si la disquette est moisie ou perd "
                     "sa couche magnétique, la tête s'encrasse : arrêtez la lecture, nettoyez la tête, et "
                     "vérifiez la surface de la disquette avant de continuer. (Si ces pistes sont simplement "
                     "vierges, par exemple un format 40 pistes lu sur 80, ignorez ce message.)")
        return None


def face_faible(sortie):
    """Lecture brute : la face du haut donne-t-elle beaucoup moins de signal que celle du bas ?
    Renvoie un message (indice, pas diagnostic) ou None."""
    b = bilan_surface(sortie)
    if not b.get(0) or not b.get(1):
        return None
    m0 = sum(b[0].values()) / len(b[0])
    m1 = sum(b[1].values()) / len(b[1])
    if m0 < 150 or m1 >= 0.3 * m0:
        return None
    return _f("La face du haut donne beaucoup moins de signal que celle du bas ({0} % en moyenne). "
              "Disquette simple face, ou tête du haut sale ou abîmée : comparez avec une disquette connue "
              "(outil « Disquette ou lecteur ? »).", round(100 * m1 / m0))


def comparer_surfaces(suspecte, temoin):
    """« Disquette ou lecteur ? » : compare le signal de la disquette qui pose problème à celui
    d'une disquette témoin lue dans le même lecteur. Renvoie (niveau, texte, coupable) où coupable
    vaut "disquette", "lecteur" ou None (rien d'anormal côté matériel)."""
    def moyennes(sortie):
        return {h: sum(v.values()) / len(v) for h, v in bilan_surface(sortie).items() if v}
    s, t = moyennes(suspecte), moyennes(temoin)
    if not t:
        return "erreur", _("La disquette témoin n'a pas pu être lue non plus. Le lecteur (ou son "
                           "branchement, son alimentation) est le premier suspect : lancez « Vérifier "
                           "l'installation » et « Test de surface rapide »."), "lecteur"
    faibles = sorted(h for h, v in t.items() if v < 150)
    if faibles:
        return "erreur", _f("Même la disquette témoin donne un signal faible sur la face {0} : la tête de "
                            "cette face est le premier suspect. Nettoyez-la (coton-tige et alcool "
                            "isopropylique), puis refaites le test.", ", ".join(map(str, faibles))), "lecteur"
    lignes, en_cause = [], []
    for h in sorted(t):
        part = round(100 * s.get(h, 0) / t[h])
        lignes.append(_f("Face {0} : la disquette à tester donne {1} % du signal de la témoin.", h, part))
        if part < 50:
            en_cause.append(h)
    if en_cause:
        lignes.append(_f("Le lecteur lit bien la témoin : c'est la disquette à tester qui est en cause "
                         "(face {0}). Surface usée, moisissure ou démagnétisation sont les causes "
                         "habituelles ; une face jamais écrite donne aussi peu de signal.",
                         ", ".join(map(str, en_cause))))
        return "alerte", "\n".join(lignes), "disquette"
    lignes.append(_("Les deux disquettes donnent un signal comparable : le lecteur et la surface semblent "
                    "en bon état. Si la lecture échoue encore, le problème vient plutôt du contenu "
                    "(quelques secteurs abîmés, protection contre la copie, mauvais profil) : essayez "
                    "« Examiner la disquette », puis davantage de passages dans les options avancées."))
    return "ok", "\n".join(lignes), None


def motif_regulier(sortie):
    """Secteurs manquants regroupés : même nombre de secteurs perdus sur au moins 3 pistes d'une
    petite zone (quelques trous admis), le reste de la disquette étant lu. Renvoie un texte, sinon None."""
    abandons = [(int(m.group(1)), int(m.group(2)), int(m.group(3)))
                for m in re.finditer(r"^T(\d+)\.(\d+): Giving up: (\d+) sectors missing", sortie, re.M)]
    if len(abandons) < 3:
        return None
    manquants = {n for _ign, _ign, n in abandons}
    rangs = sorted(c * 2 + h for c, h, _ign in abandons)
    etendue = rangs[-1] - rangs[0] + 1
    groupe = etendue <= 2 * len(abandons) and etendue <= 16
    pistes = len(set(re.findall(r"^T(\d+\.\d+):", sortie, re.M)))
    if len(manquants) == 1 and groupe and pistes >= 4 * len(abandons):
        n = manquants.pop()
        premier, dernier = min(abandons), max(abandons)
        return (_f('Les secteurs manquants sont regroupés : {0} secteur(s) sur chacune de {1} pistes voisines (de la piste {2} face {3} à la piste {4} face {5}), le reste de la disquette étant lu sans erreur. Deux explications possibles : une protection anti-copie volontaire, ou une petite zone abîmée de la disquette. Si une nouvelle lecture donne exactement les mêmes secteurs manquants, la protection devient plus probable ; si le résultat change, penchez pour une zone fragile (nettoyer les têtes, essayer un autre lecteur, augmenter les nouveaux essais). Dans les deux cas, conservez une archive flux .scp, qui enregistre ces pistes telles quelles.', n, len(abandons), premier[0], premier[1], dernier[0], dernier[1]))
    return None


def plage_pistes(ligne):
    """(cylindre maximal, liste des faces) d'après « Reading/Writing/… c=…:h=… »."""
    m = re.match(r"^(Reading|Writing|Converting|Erasing)\s+(c=[^,\s]+)", ligne.strip())
    if not m:
        return None
    spec = m.group(2)
    mc = re.search(r"c=([\d,\-/]+)", spec)
    mh = re.search(r"h=([\d,\-]+)", spec)
    if not mc:
        return None
    nombres = [int(x) for x in re.findall(r"\d+", re.sub(r"/\d+", "", mc.group(1)))]
    faces = [0, 1]
    if mh:
        f = mh.group(1)
        faces = [0, 1] if "-" in f or "," in f else [int(f)]
    return (max(nombres) if nombres else 79), faces


def traduire(ligne):
    """Traduit une ligne de gw en français. Renvoie (texte, niveau) ou None.

    niveau : « info », « ok », « alerte » ou « erreur »."""
    s = ligne.strip()
    if not s:
        return None

    m = re.match(r"^T(\d+)\.(\d+): IBM: WARNING: Track is ([\d.]+)% too long", s)
    if m:
        return (_f("Piste {0}, face {1} : trop remplie ({2} % de la longueur d'une piste).",
                   m.group(1), m.group(2), langue.nombre(float(m.group(3)), 0)), "alerte")
    m = re.match(r"^Reading (c=\S+) revs=([\d.]+)", s)
    if m:
        tours = langue.nombre(float(m.group(2)), 1) if "." in m.group(2) else m.group(2)
        return (_f('Lecture de {0}, {1} rotation(s) par piste.', _spec_fr(m.group(1)), tours), "info")
    m = re.match(r"^Writing (c=\S+)", s)
    if m:
        return (_f('Écriture de {0}.', _spec_fr(m.group(1))), "info")
    m = re.match(r"^Converting (c=\S+) -> (c=\S+)", s)
    if m:
        return (_f('Conversion de {0} vers {1}.', _spec_fr(m.group(1)), _spec_fr(m.group(2))), "info")
    m = re.match(r"^Erasing (c=[^,\s]+)", s)
    if m:
        return (_f('Effacement de {0}.', _spec_fr(m.group(1))), "info")
    m = re.match(r"^Format (\S+)$", s)
    if m:
        return (_f('Profil de format : {0}', m.group(1)), "info")

    m = _RE_PISTE.match(s)
    if m:
        cyl, face, reste = m.group(1), m.group(2), m.group(3)
        p = _f('Piste {0}, face {1} : ', cyl, face)
        if reste.startswith("Giving up"):
            n = re.search(r"(\d+) sectors missing", reste)
            return (p + _f('piste incomplète, {0} secteur(s) illisible(s) après les relectures.', n.group(1) if n else '?'), "erreur")
        if reste.startswith("Ignoring unexpected sector"):
            # une ligne par secteur étranger, à chaque relecture : des milliers de « traitée » noyaient l'alerte
            # « mauvais pas de tête » (12/12/2026) ; le détail reste dans les « Détails techniques »
            return None
        if reste.startswith("WARNING: Out of range"):
            return (p + _("hors du profil choisi — piste copiée sans décodage ou ignorée."), "alerte")
        if reste.startswith("Erasing Track"):
            return (p + "effacement.", "info")
        if reste.startswith("Writing Track"):
            r = re.search(r"Verify Failure: Retry #(\d+)", reste)
            if r:
                return (p + _f('échec de vérification, nouvelle tentative n° {0}.', r.group(1)), "alerte")
            return (p + _("écriture."), "info")
        sec = re.search(r"\((\d+)/(\d+) sectors\)", reste)
        essai = re.search(r"\(Retry #(\d+)\.(\d+)\)", reste)
        if sec:
            bons, tot = int(sec.group(1)), int(sec.group(2))
            txt = p + _f('{0}/{1} secteurs lus', bons, tot)
            if essai:
                txt += _f(' (nouvelle tentative {0}.{1})', essai.group(1), essai.group(2))
            return (txt + ".", "ok" if bons == tot else "alerte")
        if reste.startswith("Raw Flux") or reste.startswith("Flux"):
            nb = re.match(r"(?:Raw )?Flux \((\d+) flux", reste)
            if nb and int(nb.group(1)) < 1000:
                # « 0 flux in 0.00ms » présenté comme « flux capturé » (Shugart SA400L, 12/12/2026)
                return (p + _f("aucun signal lu ({0} transition(s)).", nb.group(1)), "erreur")
            return (p + _("flux capturé."), "ok")
        if "Converted to" in reste:
            return (p + _("convertie en secteurs matériels."), "info")
        return (p + _("traitée."), "info")

    m = re.match(r"^Found (\d+) sectors of (\d+) \((\d+)%\)", s)
    if m:
        niveau = "ok" if m.group(1) == m.group(2) else "alerte"
        return (_f('Bilan : {0} secteurs trouvés sur {1} ({2} %).', m.group(1), m.group(2), m.group(3)), niveau)
    if s == "All tracks verified":
        return (_("Toutes les pistes écrites ont été vérifiées."), "ok")
    m = re.match(r"^(?:No tracks verified|(\d+) tracks verified; (\d+) tracks \*not\* verified) "
                 r"\(Reason: Verify (unavailable|disabled)\)", s)
    if m:
        if m.group(3) == "disabled":
            return (_("Vérification désactivée : l'écriture n'a pas été relue."), "alerte")
        if m.group(1):
            return (_f("{0} pistes vérifiées, {1} pistes impossibles à vérifier avec ce type d'image.",
                       m.group(1), m.group(2)), "alerte")
        return (_("Aucune piste n'a pu être vérifiée : avec une image de flux (.scp, .hfe…), Greaseweazle "
                  "écrit sans pouvoir relire pour contrôler."), "alerte")
    m = re.match(r"^Command Failed: (.*)$", s)
    if m:
        return (_f('Échec de la commande : {0}.', _traduire_ack(m.group(1))), "erreur")
    m = re.match(r"^Track0 signal absent after seek to cylinder (\d+)", s)
    if m:
        return (_("La tête a été ramenée vers la piste 0, mais le lecteur ne signale pas y être arrivé "
                "(capteur de piste 0 muet)."), "erreur")
    if re.match(r'^\d\. Try "gw reset"', s):
        return (_("Conseil de Greaseweazle : réinitialiser l'appareil pour recalibrer la tête."), "info")
    if re.match(r"^\d\. If the error persists try slowing down seek", s):
        return (_("Conseil de Greaseweazle : si l'erreur persiste, ralentir le déplacement de la tête "
                "(bouton dans « Vérifier l'installation »)."), "info")
    if re.match(r'^eg\. "gw delays', s):
        return None
    if s.startswith("** FATAL ERROR"):
        return (_("Erreur fatale signalée par Greaseweazle (détail ci-dessous et dans la sortie brute)."), "erreur")
    if "Cannot find the Greaseweazle device" in s:
        return (_("Appareil Greaseweazle introuvable."), "erreur")
    m = re.search(r"Unknown format '([^']*)'", s)
    if m:
        return (_f('Profil de format « {0} » inconnu de cette version de Greaseweazle.', m.group(1)), "erreur")
    m = re.search(r"Unrecognised file suffix '([^']*)'", s)
    if m:
        return (_f('Extension de fichier « {0} » non reconnue.', m.group(1)), "erreur")
    m = re.search(r"Failed to verify Track (\d+)\.(\d+)", s)
    if m:
        return (_f('Impossible de vérifier la piste {0}, face {1}.', m.group(1), m.group(2)), "erreur")
    m = re.search(r"(\d+) missing sectors in input image", s)
    if m:
        return (_f("{0} secteur(s) manquant(s) dans l'image source.", m.group(1)), "erreur")
    if s.startswith("ERROR: Device is in Firmware Update Mode"):
        return (_("L'appareil est en mode mise à jour du firmware : seule la mise à jour est possible."), "erreur")
    if s.startswith("ERROR: Device is not in Firmware Update Mode"):
        return (_("L'appareil n'est pas en mode mise à jour du firmware."), "erreur")
    m = re.match(r"^ERROR: Device firmware version ([\d.]+) is unsupported", s)
    if m:
        return (_f("Le firmware {0} de l'appareil n'est pas pris en charge par ces outils : mettez-le à jour.", m.group(1)), "erreur")
    m = re.match(r"^\*\*\* New firmware version ([\d.]+) is available", s)
    if m:
        return (_f('Une nouvelle version du firmware ({0}) est disponible.', m.group(1)), "alerte")
    m = re.match(r"^Downloading latest firmware: (\S+)", s)
    if m:
        return (_f('Téléchargement du firmware : {0}', m.group(1)), "info")
    m = re.match(r"^Updating (.*) to version (\d+(?:\.\d+)*)", s)
    if m:
        return (_f("Mise à jour vers la version {0} en cours… Ne débranchez pas l'appareil.", m.group(2)), "alerte")
    if s.startswith("** UPDATE FAILED"):
        return (_("ÉCHEC DE LA MISE À JOUR : relancez-la sans débrancher l'appareil."), "erreur")
    if s.startswith("** SKIPPING UPDATE"):
        return (_("Mise à jour non effectuée (détail ci-dessous et dans la sortie brute)."), "alerte")
    if s.startswith("** Unplug device and remove the Update Jumper"):
        return (_("Débranchez l'appareil et retirez le cavalier de mise à jour."), "alerte")
    if s == "Done.":
        return (_("Terminé."), "ok")
    if "GitHub API Rate Limit" in s:
        return (_("GitHub limite temporairement les requêtes : réessayez plus tard."), "alerte")
    m = re.match(r"^Drive reports (\d+) hard sectors", s)
    if m:
        return (_f('Le lecteur signale {0} secteurs matériels.', m.group(1)), "info")
    m = re.match(r"^(FASTEST|SLOWEST|Ar\.Mean|Median):\s*(.*)$", s)
    if m:
        lib = {"FASTEST": _("Plus rapide"), "SLOWEST": _("Plus lente"),
               "Ar.Mean": _("Moyenne"), "Median": _("Médiane")}[m.group(1)]
        return (_f("{0} : {1}", lib, _vitesse_fr(m.group(2))), "info")
    if _RE_RPM.search(s):
        return (_f('Mesure : {0}', _vitesse_fr(s)), "info")
    if s == "***":
        return None
    m = re.match(r"^Pass (\d+):\s*([\d ]*)$", s)
    if m:
        return (_f('Passage de nettoyage n° {0} terminé.', int(m.group(1)) + 1), "info")
    m = re.match(r"^Time elapsed: ([\d.]+) seconds", s)
    if m:
        return (_f('Durée : {0} s', langue.nombre(float(m.group(1)), 2)), "info")
    return None


_RE_RPM = re.compile(r"Rate:\s*([\d.]+)\s*rpm\s*;\s*Period:\s*([\d.]+)\s*ms")


def _vitesse_fr(t):
    m = _RE_RPM.search(t)
    if m:
        return _f('{0} tours/min (un tour en {1} ms)', langue.nombre(float(m.group(1))),
                  langue.nombre(float(m.group(2))))
    return t if langue.LANGUE == "en" else t.replace("rpm", "tours/min").replace(".", ",")


def vitesse_mediane(sortie):
    """Vitesse de rotation (tours/min) d'après « gw rpm » : médiane si présente, sinon moyenne
    des mesures. None si aucune mesure."""
    m = re.search(r"^Median:\s*Rate:\s*([\d.]+)", sortie, re.M)
    if m:
        return float(m.group(1))
    valeurs = [float(x) for x in re.findall(r"Rate:\s*([\d.]+)\s*rpm", sortie)]
    return sum(valeurs) / len(valeurs) if valeurs else None


VITESSE_MIN, VITESSE_MAX = 240, 400       # 300 ou 360 attendus ; 407 et 539 tr/min vus le 11/12/2026


def meme_vitesse(a, b):
    """Deux vitesses égales à 0,5 % près : sans doute le même lecteur, ou deux lecteurs réglés pareil."""
    return abs(a - b) <= 0.005 * b


def vitesse_plausible(rpm):
    """Un lecteur de disquettes tourne à 300 ou 360 tours/min. Hors de 240–400, la « vitesse » vient d'un signal
    d'index parasité, pas de la rotation (4297 et 4696 tr/min affichés tels quels le 11/12/2026, après
    l'ajout d'un second lecteur sur le câble)."""
    return rpm is not None and VITESSE_MIN <= rpm <= VITESSE_MAX


def texte_index_parasite(rpm):
    return _f("{0} tours/min mesurés : impossible pour un lecteur de disquettes (300 ou 360 attendus). Le signal "
              "d'index est parasité, ce n'est pas la vraie rotation. Causes habituelles avec deux lecteurs sur le "
              "même câble : les deux lecteurs sélectionnés en même temps (cavaliers DS0 à DS3, câble avec ou sans "
              "croisement), ou un lecteur qui répond aux deux adresses. Sinon : capteur d'index défaillant ou "
              "faux contact. Essayez chaque lecteur seul sur le câble.", langue.nombre(rpm, 0))


def index_double_probable(sortie):
    """Vitesse plausible mais fausse : loin de 300 et de 360, et qui glisse dans un seul sens d'une mesure à
    l'autre. C'est ce que donnent deux lecteurs qui envoient leur index en même temps (deux disques au même
    régime, décalés : le décalage dérive lentement) — 409 → 418 et 394 → 399 tr/min le 11/12/2026."""
    vites = [float(x) for x in re.findall(r"^Rate: ([\d.]+) rpm", sortie, re.M)]
    if len(vites) < 2:
        return False
    med = sorted(vites)[len(vites) // 2]
    attendue = 360 if med >= 330 else 300
    if abs(med - attendue) / attendue < 0.05:
        return False
    ecarts = [b - a for a, b in zip(vites, vites[1:])]
    monotone = all(e > 0 for e in ecarts) or all(e < 0 for e in ecarts)
    return monotone and (max(vites) - min(vites)) / med > 0.008


def texte_index_double(rpm):
    return _f("{0} tours/min, loin des 300 ou 360 attendus, et la mesure glisse régulièrement d'un tour à "
              "l'autre : c'est la signature de deux lecteurs qui envoient leur signal d'index en même temps "
              "(deux disques qui tournent, décalés). Le plus souvent, un lecteur reste actif sans être "
              "sélectionné : cavaliers DS0 à DS3 ou MX, ou câble. Essayez chaque lecteur seul sur le câble. "
              "Plus rarement : une courroie qui patine.", langue.nombre(rpm, 0))


def verdict_vitesse(rpm):
    """(niveau, texte) : comparaison avec les vitesses nominales 300 et 360 tours/min."""
    if not vitesse_plausible(rpm):
        return "erreur", texte_index_parasite(rpm)
    def fr(x, fmt):
        t = format(x, fmt)
        return t if langue.LANGUE == "en" else t.replace(".", ",")
    for nominal, quoi in ((300, _("lecteur 3½\", 3\" ou 5¼\" double densité")), (360, _("lecteur 5¼\" haute densité"))):
        ecart = (rpm - nominal) / nominal * 100
        if abs(ecart) <= 1.5:
            return "ok", _f('{0} tours/min — normal pour un {1} (écart {2} %).', fr(rpm, '.1f'), quoi, fr(ecart, '+.1f'))
        if abs(ecart) <= 2.5:
            # même seuil que le bilan de santé, qui le signalait « à surveiller » quand la vérification disait
            # « normal » (Toshiba à −2,2 %, 12/12/2026) ; le lecteur reste utilisable
            return "ok", _f('{0} tours/min — utilisable pour un {1}, mais un peu {2} (écart {3} %) : le bilan de '
                            'santé le signalera.', fr(rpm, '.1f'), quoi, _("rapide") if ecart > 0 else _("lent"),
                            fr(ecart, '+.1f'))
    return "alerte", (_f('{0} tours/min — vitesse inhabituelle (attendu : 300 ou 360). Courroie, moteur ou réglage de vitesse à vérifier.', fr(rpm, '.1f')))


def _proche(rpm, nominal, tolerance=3.0):
    return rpm is not None and abs(rpm - nominal) / nominal * 100 <= tolerance


def niveaux_double_vitesse(rpm_h, rpm_l):
    """{"300": niveau, "360": niveau} si le lecteur suit la broche 2, sinon None."""
    if _proche(rpm_h, 300) and _proche(rpm_l, 360):
        return {"300": "H", "360": "L"}
    if _proche(rpm_h, 360) and _proche(rpm_l, 300):
        return {"300": "L", "360": "H"}
    return None


def verdict_double_vitesse(rpm_h, rpm_l):
    """(niveau, texte) : vitesses mesurées avec la broche 2 haute (H) puis basse (L).
    Un lecteur 5¼" à double vitesse tourne à 300 dans un sens, 360 dans l'autre."""
    def fr(x):
        t = format(x, ".1f")
        return t if langue.LANGUE == "en" else t.replace(".", ",")
    if rpm_h is None or rpm_l is None or not (vitesse_plausible(rpm_h) and vitesse_plausible(rpm_l)):
        return "erreur", _("La vitesse n'a pas pu être mesurée deux fois. Vérifiez qu'une disquette est insérée "
                           "et que le lecteur choisi est le bon, puis recommencez.")
    mesures = _f('Broche 2 haute (H) : {0} tours/min. Broche 2 basse (L) : {1} tours/min.', fr(rpm_h), fr(rpm_l))
    if _proche(rpm_h, 300) and _proche(rpm_l, 360) or _proche(rpm_h, 360) and _proche(rpm_l, 300):
        lent = "H" if _proche(rpm_h, 300) else "L"
        rapide = "L" if lent == "H" else "H"
        return "ok", (mesures + "\n\n" + _f(
            "Double vitesse : le lecteur suit le signal de densité. GreasED s'en souvient pour ce lecteur : Lire "
            "et Écrire règlent seuls la broche 2, « Broche 2 = {0} » pour les disquettes double densité (PC 360 Ko, "
            "Apple II…, 300 tours/min) et « Broche 2 = {1} » pour les haute densité 1,2 Mo (360 tours/min). Un "
            "réglage choisi vous-même dans les options avancées reste prioritaire. Le bilan de santé, lui, "
            "mesure la vitesse au repos.", lent, rapide)).replace(
            "Broche 2 = ", "Broche\u00a02\u00a0=\u00a0").replace("Pin 2 = ", "Pin\u00a02\u00a0=\u00a0").replace(
            "« ", "«\u00a0").replace(" »", "\u00a0»")
    if _proche(rpm_h, 360) and _proche(rpm_l, 360):
        return "alerte", (mesures + "\n\n" + _(
            "Vitesse fixe de 360 tours/min : le lecteur ignore le signal de densité. La lecture reste possible "
            "(Greaseweazle mesure le temps réel), mais l'écriture d'une disquette double densité prévue pour "
            "300 tours/min n'est pas garantie : essayez d'abord sur une disquette sans valeur, ou utilisez un "
            "autre lecteur. Sur un TEAC FD-55GFR, la double vitesse se règle avec le cavalier « I » "
            "(documentation TEAC) : lecteur débranché, posez un cavalier sur I, puis refaites ce test."))
    if _proche(rpm_h, 300) and _proche(rpm_l, 300):
        return "ok", (mesures + "\n\n" + _(
            "Vitesse fixe de 300 tours/min : c'est normal pour un lecteur 3½\" ou un lecteur 5¼\" double "
            "densité. Un lecteur 5¼\" haute densité réglé ainsi ne pourra pas lire ni écrire les disquettes "
            "1,2 Mo."))
    return "alerte", (mesures + "\n\n" + _(
        "Ces vitesses ne correspondent à aucun réglage connu (300 ou 360 tours/min). Faites une mesure longue "
        "pour vérifier la régularité, et faites réviser le lecteur si l'écart persiste."))


def _spec_fr(spec):
    c = re.search(r"c=([^:]+)", spec)
    h = re.search(r"h=([^:]+)", spec)
    morceaux = []
    if c:
        morceaux.append(_f('cylindres {0}', c.group(1)))
    if h:
        morceaux.append(_f('face(s) {0}', h.group(1)))
    st = re.search(r"step=(\d+)", spec)
    if st:
        morceaux.append(_f('pas de tête {0}', st.group(1)))
    return ", ".join(morceaux) or spec


def analyser_info(sortie):
    """Extrait les informations de « gw info » sous forme de liste (libellé, valeur)."""
    noms = {"Host Tools": _("Version des outils"), "Port": "Port", "Model": _("Modèle"),
            "MCU": _("Microcontrôleur"), "Firmware": "Firmware", "Serial": _("N° de série"),
            "USB": "USB", "Bootloader": _("Chargeur d'amorçage")}
    resultat = []
    appareil_absent = False
    for ligne in sortie.splitlines():
        if ligne.strip() == "Not found":
            appareil_absent = True
        m = re.match(r"^\s*([A-Za-z .]+):\s+(.+)$", ligne)
        if m and m.group(1).strip() in noms:
            resultat.append((noms[m.group(1).strip()], m.group(2).strip()))
    return resultat, appareil_absent


# --- Aide au dépannage -----------------------------------------------------------

DEPANNAGE = [
    {
        "motifs": [r"No Index"],
        "titre": _("« No Index » — aucun signal d'index"),
        "causes": [
            _("Aucune disquette dans le lecteur, ou disquette mal insérée."),
            _("Le moteur ne tourne pas : alimentation du lecteur absente ou insuffisante."),
            _("Mauvais lecteur choisi (A au lieu de B, ou bus Shugart 0/1 au lieu de A/B)."),
            _("Câble nappe inversé ou mal enfiché (le fil rouge correspond à la broche 1)."),
            _("Face B d'une disquette retournée : la pochette n'a souvent qu'un trou d'index, qui n'est "
              "plus en face du capteur."),
        ],
        "actions": [
            _("Insérez une disquette, vérifiez l'alimentation 5 V/12 V du lecteur."),
            _("Indice utile : si un lecteur 3½\" fonctionne sur le même montage mais qu'un 5¼\" ne tourne pas, "
              "vérifiez d'abord le 12 V (connecteur Molex) : un 3½\" n'utilise que le 5 V, alors que le moteur "
              "d'un 5¼\" a besoin du 12 V."),
            _("Pour la face B d'une disquette « flippy », utilisez « Index simulé » (options avancées)."),
            _("Lancez « Vérifier l'installation » : elle essaie aussi l'autre lecteur et montre le schéma "
            "de branchement (A en bout de nappe après la torsade, B au milieu)."),
            _("Repère : lecteur de PC sur nappe droite (sans torsade) → B ; lecteur d'Amiga, d'Atari ou "
              "ancien réglé sur DS0 → 0. L'outil « Lecteur pas trouvé ? » essaie toutes les adresses."),
        ],
    },
    {
        "motifs": [r"Track 0 not found", r"Track0 signal absent"],
        "titre": _("« Track 0 not found » — piste 0 introuvable"),
        "causes": [
            _("Lecteur non alimenté ou mauvais lecteur sélectionné."),
            _("Câble inversé ou mal branché."),
            _("Capteur de piste 0 sale, tête bloquée ou mécanique grippée."),
            _("Moteur de la tête trop lent pour la vitesse de déplacement demandée."),
        ],
        "actions": [
            _("Vérifiez le câblage et l'alimentation, puis la lettre de lecteur (schéma dans « Vérifier "
            "l'installation »)."),
            _("Écoutez si la tête se déplace au lancement ; nettoyez et lubrifiez légèrement les rails si besoin."),
            _("Essayez de ralentir le déplacement de la tête (bouton dans « Vérifier l'installation »)."),
            _("Si aucune lettre ne fonctionne, la nappe est souvent à l'envers : la broche 1 de l'appareil "
              "doit aller à la broche 1 du lecteur. « Lecteur pas trouvé ? » essaie toutes les adresses."),
        ],
    },
    {
        "motifs": [r"Flux Overflow"],
        "titre": _("« Flux Overflow » — débordement de flux"),
        "causes": [
            _("Le transfert USB n'arrive pas à suivre : câble ou concentrateur USB de mauvaise qualité."),
            _("Ordinateur très chargé, ou logiciel de sécurité qui inspecte le port série."),
        ],
        "actions": [
            _("Branchez l'appareil directement sur l'ordinateur avec un câble court."),
            _("Fermez les programmes gourmands et réessayez."),
        ],
    },
    {
        "motifs": [r"Flux Underflow"],
        "titre": _("« Flux Underflow » — manque de flux pendant l'écriture"),
        "causes": [
            _("Les données n'arrivent pas assez vite à l'appareil (USB, concentrateur, charge du PC)."),
        ],
        "actions": [
            _("Branchez l'appareil directement sur l'ordinateur, sans concentrateur, et réessayez."),
        ],
    },
    {
        "motifs": [r"Verify Failure", r"Failed to verify Track"],
        "et": [r"--fake-index"],
        "titre": _("Face B : l'écriture n'a rien changé (ou la vérification échoue)"),
        "causes": [
            _("Avec un index simulé, la lecture fonctionne mais certains lecteurs refusent d'écrire : ils "
              "ne se déclarent « prêts » qu'après avoir vu de vraies impulsions d'index. L'index simulé ne "
              "trompe que Greaseweazle, pas le lecteur. C'est une explication probable, pas une certitude."),
            _("Dans ce cas, même avec « Ne pas vérifier », rien n'est écrit : l'ancien contenu reste sur la disquette."),
        ],
        "actions": [
            _("Percez un second trou d'index dans la pochette (disquette « flippy » véritable) pour écrire la "
              "face B sans index simulé."),
            _("Ou utilisez un lecteur qui peut ignorer le capteur d'index (certains Teac FD-55, par exemple "
              "le FD-55BV, ont un cavalier pour cela)."),
            _("Ne lisez pas la face B avec la tête du dessous : sur beaucoup de lecteurs elle est décalée de "
              "quelques pistes. Retournez la disquette."),
        ],
    },
    {
        "motifs": [r"Verify Failure", r"Failed to verify Track"],
        "et": [r"Format mac\."],
        "titre": _("Disquette Mac ou Apple IIGS (codage GCR Apple) : la vérification échoue"),
        "causes": [
            _("Le codage GCR à débit variable des disquettes 3½\" Apple passe mal sur beaucoup de lecteurs PC, "
              "surtout sur les pistes les plus intérieures ou les plus extérieures, même quand le lecteur écrit "
              "parfaitement les formats PC. C'est la cause la plus fréquente, avant la disquette."),
            _("Cas réels (banc GreasED, décembre 2026) : un Sony MPF920 échouait vers les pistes 64-65, un "
              "Panasonic JU-256A dès la piste 0 ; un Mitsumi D359M3 a écrit les 160 pistes sans problème."),
        ],
        "actions": [
            _("Essayez un autre lecteur 3½\" avec la même disquette : c'est le test qui tranche. Les lecteurs Teac "
              "et Toshiba sont réputés les plus tolérants (avis de la communauté)."),
            _("Pour vérifier que la disquette et le lecteur sont bons : écrivez une image de test PC 720 Ko "
              "(« Fabriquer une image de test… »). Si elle passe, c'est bien le format Apple sur ce lecteur."),
            _("Utilisez une vraie disquette DD (un seul trou)."),
        ],
    },
    {
        "motifs": [r"Verify Failure", r"Failed to verify Track"],
        "titre": _("« Verify Failure » — l'écriture n'a pas pu être vérifiée"),
        "causes": [
            _("Disquette usée, rayée ou de mauvaise qualité."),
            _("Densité inadaptée : disquette HD formatée en DD, ou l'inverse (trou de densité)."),
            _("Têtes de lecture sales."),
            _("Format double densité écrit sur une disquette HD dans un lecteur 1,44 Mo : le lecteur voit le "
              "trou HD et passe en haute densité. Cause très fréquente avec les formats de micros 8 bits."),
            _("Profil ne correspondant pas au contenu de l'image, ou profil personnel trop rempli (trop de "
              "secteurs pour la piste)."),
            _("Échec dès la première piste, à chaque tentative : le lecteur n'écrit pas, ou écrit trop "
              "faiblement, même s'il lit correctement (circuit d'écriture, tête fatiguée, mauvais contact de la "
              "disquette contre la tête, ou, sur un lecteur ancien, réglage de ses cavaliers ou de son « shunt »). "
              "Pour trancher : relisez la piste 0 avec un autre lecteur. Ancien contenu intact = rien n'a été "
              "écrit ; quelques secteurs seulement = écriture trop faible (cas réel : Tandon TM100-1)."),
        ],
        "actions": [
            _("Vérifiez d'abord qu'une disquette connue se lit bien avec ce lecteur : si la lecture échoue, "
              "l'écriture ne pourra jamais être vérifiée."),
            _("Pour savoir si c'est le lecteur ou la disquette : écrivez la même image sur la même disquette "
              "avec un autre lecteur. S'il réussit, la disquette est bonne et c'est le premier lecteur qui "
              "n'écrit pas."),
            _("Pour un format double densité : prenez une disquette DD (720 Ko) ou masquez le trou HD avec un adhésif."),
            _("Pour séparer matériel et réglages : écrivez une image PC standard (profil ibm.720 ou ibm.1440) "
              "sur la même disquette. Si elle échoue aussi, c'est la disquette ou le lecteur ; sinon, c'est "
              "le profil."),
            _("Essayez une autre disquette et nettoyez les têtes ; l'outil « Disquette ou lecteur ? » aide à trancher."),
            _("Activez « Effacer chaque piste avant de l'écrire » dans les options avancées."),
        ],
    },
    {
        "motifs": [r"Reason: Verify unavailable"],
        "titre": _("Écriture non vérifiée (image de flux ou de pistes)"),
        "causes": [
            _("Une image de flux (.scp, .raw…) ou de pistes (.hfe, .dmk…) décrit les pistes telles quelles, pas "
              "des secteurs : Greaseweazle l'écrit mais ne peut pas la relire pour comparer. Une écriture ratée "
              "passe alors sans message."),
            _("Si la disquette n'a pas changé du tout : mauvais lecteur sélectionné (le signal part vers une "
              "autre adresse), onglet de protection, ou lecteur qui n'écrit pas (essayez un autre lecteur)."),
        ],
        "actions": [
            _("Quand elle existe, préférez une image de secteurs (.adf, .img, .st…) : chaque piste est alors "
              "vérifiée."),
            _("Contrôlez le résultat : « Examiner la disquette » doit reconnaître le format attendu, ou relisez "
              "la disquette et essayez l'image dans un émulateur."),
            _("Si rien n'a changé, lancez « Lecteur pas trouvé ? » : un lecteur d'Amiga ou d'Atari se trouve "
              "souvent en 0, pas en A."),
        ],
    },
    {
        "motifs": [r"Write Protected"],
        "titre": _("Disquette protégée en écriture"),
        "causes": [_("La languette de protection est en position « protégée ».")],
        "actions": [_("Fermez le trou de protection (3½\") ou retirez l'adhésif/ajoutez-en un selon le modèle (5¼\").")],
    },
    {
        "motifs": [r"Cannot find the Greaseweazle device", r"Appareil Greaseweazle introuvable"],
        "titre": _("Appareil introuvable"),
        "causes": [
            _("Greaseweazle non branché, ou câble USB uniquement destiné à la charge."),
            _("Pilote/port non reconnu ; sous Linux, droits d'accès au port manquants (règle udev)."),
            _("Le port est utilisé par un autre programme."),
            _("Le voyant de la carte clignote en boucle : l'autotest au démarrage a échoué. 1 clignotement : "
              "soudures douteuses (broches PC13 à PC15) ; 2 : carte non reconnue, chargez le dernier firmware ; "
              "3 : l'oscillateur ne démarre pas ; 4 : microcontrôleur non reconnu (puce contrefaite possible)."),
        ],
        "actions": [
            _("Essayez le câble USB avec un autre appareil : beaucoup de câbles ne servent qu'à charger."),
            _("Rebranchez l'appareil puis cliquez sur « Détecter l'appareil »."),
            _("Si plusieurs appareils sont branchés, indiquez le port (ex. COM3) dans le champ prévu."),
        ],
    },
    {
        "motifs": [r"ClearCommError", r"WriteFile failed", r"ReadFile failed", r"unpack requires a buffer",
                   r"returned no data", r"Input/output error", r"device disconnected"],
        "titre": _("Appareil perdu pendant l'opération"),
        "causes": [
            _("Le lecteur a tiré trop de courant en démarrant : le port USB a décroché et l'appareil a "
              "redémarré. Cause fréquente quand le lecteur est alimenté par l'USB."),
            _("Câble USB fatigué, concentrateur (hub), ou port USB peu puissant (façade du PC, portable)."),
        ],
        "actions": [
            _("Alimentez le lecteur par une alimentation externe (5 V, et 12 V pour un 5¼\")."),
            _("Branchez l'appareil directement sur un port USB à l'arrière du PC, sans concentrateur ; essayez "
              "un autre câble ou un autre port."),
            _("Puis cliquez sur « Détecter l'appareil » et relancez l'opération."),
        ],
    },
    {
        "motifs": [r"Permission denied", r"Access is denied", r"PermissionError"],
        "titre": _("Accès au port refusé"),
        "causes": [
            _("Sous Linux : l'utilisateur n'a pas le droit d'ouvrir le port (règle udev non installée)."),
            _("Sous Windows : le port est déjà ouvert par un autre programme."),
        ],
        "actions": [
            _("Sous Windows : fermez les autres programmes qui utilisent l'appareil (autre interface "
              "Greaseweazle, terminal série, émulateur), puis débranchez et rebranchez-le."),
            _("Sous Linux : ajoutez votre utilisateur au groupe « dialout » (sudo usermod -aG dialout $USER), "
              "puis fermez et rouvrez votre session ; ou installez la règle udev indiquée dans le wiki "
              "Greaseweazle."),
        ],
    },
    {
        "motifs": [r"Device or resource busy", r"Errno 16\b"],
        "titre": _("Port occupé (Linux)"),
        "causes": [
            _("Un autre programme tient le port. Sous Linux, c'est souvent ModemManager, qui prend l'appareil "
              "pour un modem et le teste à chaque branchement, au point parfois de le faire décrocher."),
            _("Plus rarement, un ancien logiciel KryoFlux installé avec ses propres règles de périphérique."),
        ],
        "actions": [
            _("Demandez à ModemManager d'ignorer l'appareil : ajoutez dans un fichier de règles udev (par "
              "exemple /etc/udev/rules.d/49-greaseweazle.rules) la ligne suivante, puis rebranchez l'appareil :"),
            'ATTRS{manufacturer}=="Keir Fraser", ATTRS{product}=="Greaseweazle", ENV{ID_MM_PORT_IGNORE}="1"',
            _("Ou, si vous n'utilisez pas de modem : sudo systemctl disable --now ModemManager"),
        ],
    },
    {
        "motifs": [r"EDSK: Track \d+\.\d+ is too long"],
        "titre": _("Image DSK : une piste ne peut pas être écrite"),
        "causes": [
            _("Cette piste contient plus de données qu'une vraie piste de disquette ne peut en contenir, même "
              "en supprimant tous les intervalles entre secteurs (« GAP3=0 » dans le message). Souvent, c'est "
              "une protection contre la copie que le format DSK ne décrit qu'approximativement, ou une image "
              "mal construite. Ce n'est pas un défaut de votre matériel."),
        ],
        "actions": [
            _("Cherchez une autre version de l'image : de préférence une copie de flux (.scp, .hfe, .ipf) "
              "faite à partir de l'original, ou une version du logiciel sans protection."),
            _("Le numéro de piste du message indique laquelle pose problème : si c'est la seule, le reste de "
              "l'image est probablement sain."),
        ],
    },
    {
        "motifs": [r"IBM: WARNING: Track is [\d.]+% too long"],
        "titre": _("Piste trop remplie pour le format choisi"),
        "causes": [
            _("Les secteurs demandés dépassent la longueur d'une piste : profil personnel trop ambitieux "
              "(trop de secteurs, débit trop bas), ou image qui ne correspond pas au profil."),
        ],
        "actions": [
            _("Vérifiez le profil : nombre de secteurs (secs), taille (bps) et débit (rate : 250 en double "
              "densité, 500 en haute densité)."),
            _("Écrite telle quelle, la piste risque de déborder sur son propre début : la vérification "
              "échouera probablement."),
        ],
    },
    {
        "motifs": [r"Macintosh GCR \(0/\d+ sectors\)", r"Macintosh GCR.*Giving up"],
        "titre": _("Disquette Mac 400/800 Ko illisible"),
        "causes": [
            _("Les disquettes Mac 400/800 Ko utilisent un codage particulier (GCR) que certains lecteurs de "
              "PC lisent mal : rien n'est forcément abîmé. C'est un problème connu, qui dépend du modèle de "
              "lecteur."),
        ],
        "actions": [
            _("Essayez un autre lecteur 3½\". Le Sony MPF920 est souvent cité comme lisant bien les "
              "disquettes Mac."),
            _("Gardez l'image de flux (.scp) : elle pourra être décodée plus tard avec un meilleur lecteur ou "
              "un autre logiciel."),
        ],
    },
    {
        "motifs": [r"sectors missing", r"Giving up"],
        "titre": _("Secteurs illisibles"),
        "causes": [
            _("Disquette abîmée, moisie ou démagnétisée."),
            _("Profil de format inadapté au contenu réel de la disquette."),
            _("Têtes sales ou mal alignées."),
        ],
        "actions": [
            _("Augmentez « Nouvelles tentatives » et « Repositionnements de tête »."),
            _("Faites une archive flux (.scp) : elle garde tout, même les secteurs douteux, pour une analyse ultérieure."),
        ],
    },
    {
        "motifs": [r"Unknown format"],
        "titre": _("Profil inconnu"),
        "causes": [_("Le profil choisi n'existe pas dans la version de Greaseweazle installée.")],
        "actions": [_("Cliquez sur « Actualiser » pour relire la liste des profils disponibles.")],
    },
    {
        "motifs": [r"Firmware Update Mode", r"firmware version .* is unsupported"],
        "titre": _("Problème de firmware"),
        "causes": [_("Firmware trop ancien pour ces outils, ou appareil resté en mode mise à jour.")],
        "actions": [_("Utilisez « Mettre à jour le firmware » dans Appareil Greaseweazle.")],
    },
    {
        "motifs": [r"Out of range for format"],
        "titre": _("Pistes hors du profil"),
        "causes": [_("La disquette ou l'image contient plus de pistes que le profil choisi n'en décrit.")],
        "actions": [_("Vérifiez le profil ; ces pistes sont souvent vides et peuvent être ignorées.")],
    },
]


def diagnostiquer(texte):
    """Renvoie les fiches de dépannage dont un motif apparaît dans le texte."""
    fiches = []
    for fiche in DEPANNAGE:
        if any(re.search(m, texte, re.I) for m in fiche["motifs"]) and \
                all(re.search(m, texte, re.I) for m in fiche.get("et", [])):
            fiches.append(fiche)
    return fiches


def texte_fiche(fiche):
    lignes = [fiche["titre"], _("Causes possibles (à vérifier, ce n'est pas un diagnostic certain) :")]
    lignes += [f"  • {c}" for c in fiche["causes"]]
    lignes.append(_("Que faire :"))
    lignes += [f"  • {a}" for a in fiche["actions"]]
    return "\n".join(lignes)


def echec_detecte(texte):
    """Échec réel de l'opération (les secteurs illisibles sont traités à part)."""
    return bool(re.search(r"\*\* FATAL ERROR|Command Failed:|^ERROR:|UPDATE FAILED", texte, re.M))


def conseil_sans_index(reponse):
    """Pistes quand la tête répond mais que l'index manque, selon ce que l'utilisateur a vu (oui / non / ?)."""
    if reponse == "oui":
        return _("Le moteur fonctionne : la panne est plutôt du côté de la détection du trou d'index.\n\n"
                 "Pistes possibles, de la plus simple à la plus longue :\n"
                 "  1. Essayez une autre disquette, étiquette vers le haut.\n"
                 "  2. Lecteur éteint, dépoussiérez la LED et le capteur d'index, de part et d'autre du disque.\n"
                 "  3. La LED d'index est faible ou morte, ou le capteur est mal aligné : cela se mesure.\n\n"
                 "Le câble et l'adresse sont peu probables, puisque la tête obéit.")
    if reponse == "non":
        return _("Le lecteur reçoit bien les ordres (la tête répond), mais son moteur ne tourne pas.\n\n"
                 "Pistes possibles :\n"
                 "  1. La disquette est mal enfoncée ou le levier ouvert : certains lecteurs ne démarrent pas.\n"
                 "  2. Sur un 5¼\", le 12 V manque ou est trop faible (connecteur Molex).\n"
                 "  3. Lecteur éteint, la courroie est détendue, collante ou tombée, ou le moteur est grippé.\n"
                 "  4. Sur un lecteur ancien, un cavalier commande le moteur autrement : voir sa fiche ou son manuel.")
    return _("Ce n'est pas grave. Pour le savoir, lecteur éteint, collez un petit repère de papier sur la poulie ou "
             "le volant, sous le lecteur, puis refaites le test : le repère bouge si le moteur tourne.\n\n"
             "En attendant, essayez une autre disquette, bien enfoncée, levier fermé.")


def absence_de_secteurs(texte):
    """Aucun secteur lu : « muet » (le lecteur n'envoie aucun signal), « format » (signal bien présent, mais pas
    celui du format choisi), sinon None. Les deux cas donnaient le même message (demande du 18/12/2026)."""
    m = None
    for m in re.finditer(r"Found (\d+) sectors of (\d+)", texte):
        pass
    if not m or int(m.group(1)):
        return None
    mesures = [(int(f), float(t)) for f, t in re.findall(r"\((\d+) flux in ([\d.]+)ms\)", texte)]
    if not mesures:
        return None
    if all(f < 1000 for f, _t in mesures):
        return "muet"
    denses = sum(1 for f, t in mesures if t and f / t >= 50)
    return "format" if denses >= 0.8 * len(mesures) else None


def texte_absence_de_secteurs(cas):
    if cas == "muet":
        return _("Le lecteur n'a envoyé presque aucun signal : ce n'est pas une question de format.\n\n"
                 "Causes possibles : disquette vierge ou à l'envers, tête qui ne se pose pas sur la disquette, tête "
                 "très encrassée, ou panne de l'électronique de lecture. Essayez d'abord une autre disquette, dont "
                 "vous savez qu'elle contient des données.")
    return _("Le lecteur capte bien un signal, mais aucun secteur n'est reconnu dans le format choisi.\n\n"
             "Causes possibles : mauvais format (essayez « Examiner »), disquette d'une autre machine, pas de tête "
             "inadapté (40 ou 80 pistes), face jamais écrite, ou signal de mauvaise qualité.")


def secteurs_illisibles(texte):
    """(manquants, total) d'après le bilan « Found X sectors of Y », ou None si tout est lu."""
    m = None
    for m in re.finditer(r"Found (\d+) sectors of (\d+)", texte):
        pass
    if m and int(m.group(1)) < int(m.group(2)):
        return int(m.group(2)) - int(m.group(1)), int(m.group(2))
    n = len(re.findall(r"Giving up", texte))
    return (n, None) if n else None


def zones_vides(sortie, simple_face=False):
    """{face: [pistes presque vides]} lors d'un test de surface : moins de 20 % du signal de la meilleure piste
    de la face, pour une face qui lit bien ailleurs (au moins 150 transitions par ms)."""
    faces = bilan_surface(sortie)
    if simple_face:
        faces = {h: v for h, v in faces.items() if h == 0}
    vides = {}
    for h, valeurs in faces.items():
        meilleure = max(valeurs.values())
        if meilleure >= 150:
            cs = sorted(c for c, v in valeurs.items() if v < 0.2 * meilleure)
            if cs:
                vides[h] = cs
    return vides


def pas_de_tete_decale(texte):
    """Lecture faite avec le mauvais pas de tête, reconnue aux numéros de piste des secteurs « inattendus » :
    « double » : au cylindre n, la disquette porte la piste 2n (écrite pas à pas par un lecteur 80 pistes, lue
    en sautant une piste sur deux) ; « moitie » : au cylindre n, elle porte la piste n/2 (disquette 40 pistes lue
    pas à pas par un lecteur 80 pistes). Renvoie (sens, nombre de cylindres concernés) ou None.
    Cas réel : 12/12/2026, disquette écrite par un Toshiba 80 pistes, relue par un TEAC en double pas."""
    vus = {}
    for c, x in re.findall(r"^T(\d+)\.\d: Ignoring unexpected sector C:(\d+)", texte or "", re.M):
        c, x = int(c), int(x)
        if c > 0:
            vus.setdefault(c, set()).add(x)
    double = sum(1 for c, xs in vus.items() if 2 * c in xs)
    moitie = sum(1 for c, xs in vus.items() if c // 2 in xs and c // 2 != c)
    if double >= 3 and double >= moitie:
        return "double", double
    if moitie >= 3:
        return "moitie", moitie
    return None


def texte_pas_de_tete_decale(sens):
    if sens == "double":
        return _("Au cylindre n, la disquette porte la piste 2n : elle a été écrite par un lecteur 80 pistes qui "
                 "avançait d'un cran par piste, alors que cette lecture sautait une piste sur deux. Ce n'est pas "
                 "une disquette abîmée. Relisez-la sans sauter de piste : répondez « 40 pistes » à la question "
                 "du lecteur le temps de cette lecture, ou lisez-la dans le lecteur qui l'a écrite.")
    return _("Au cylindre n, la disquette porte la piste n/2 : c'est une disquette 40 pistes lue par un lecteur 80 "
             "pistes sans sauter de piste. Ce n'est pas une disquette abîmée. Indiquez « 80 pistes » pour ce "
             "lecteur dans « Mes lecteurs » : GreasED sautera une piste sur deux.")


def face_1_muette(texte):
    """Vrai si la face 0 est lue (au moins 90 % des secteurs) et la face 1 entièrement illisible, sur
    toutes les pistes : signe d'un lecteur simple face (une seule tête), d'une tête du haut sale ou
    défectueuse, ou d'une disquette enregistrée sur une seule face (cas réel : Tandon TM100, 6/12/2026)."""
    g = grille_secteurs(texte)
    f0 = [ok for (c, h), secs in g.items() if h == 0 for ok in secs]
    f1 = [ok for (c, h), secs in g.items() if h == 1 for ok in secs]
    return bool(f0 and f1) and not any(f1) and sum(f0) >= 0.9 * len(f0)


def grille_secteurs(texte):
    """Lit la grille que gw affiche à la fin d'une lecture ou d'une conversion décodée :

        Cyl-> 0         1
        H. S: 0123456789012…
        0. 0: ..X.........
        0. 1: ............

    Renvoie {(cylindre, face): [True/False par secteur]} — True = secteur trouvé —, ou {} s'il
    n'y a pas de grille (copie flux, écriture). Les secteurs sont dans l'ordre de leur numéro,
    pas dans leur ordre physique sur la piste. Le nombre de secteurs peut varier d'une piste à
    l'autre (Commodore, Macintosh) : gw laisse alors la case vide."""
    lignes = texte.splitlines()
    debut = None
    for i, ligne in enumerate(lignes):
        if ligne.startswith("Cyl-> ") and i + 1 < len(lignes) and lignes[i + 1].startswith("H. S: "):
            debut = i
    if debut is None:
        return {}
    dizaines, unites = lignes[debut][6:], lignes[debut + 1][6:]
    cyls, diz = [], 0
    for k, u in enumerate(unites):
        if k < len(dizaines) and dizaines[k].isdigit():
            diz = int(dizaines[k])
        if not u.isdigit():
            break
        cyls.append(diz * 10 + int(u))
    grille = {}
    for ligne in lignes[debut + 2:]:
        m = re.match(r"^(\d+)\.\s*(\d+): (.*)$", ligne)
        if not m:
            break
        h, sec, cases = int(m.group(1)), int(m.group(2)), m.group(3)
        for k, c in enumerate(cyls):
            car = cases[k] if k < len(cases) else " "
            if car in ".X":
                pistes = grille.setdefault((c, h), [])
                pistes.extend([True] * (sec - len(pistes)))  # au cas où une ligne manquerait
                pistes.append(car == ".")
    return grille



MARQUE_ILLISIBLE = b"-=[BAD SECTOR]=-"


def octets_marques_illisibles(chemin):
    """Octets d'une image de secteurs remplis par Greaseweazle avec « -=[BAD SECTOR]=- » (secteurs absents),
    comptés par blocs de 128 octets. Un tel secteur peut venir d'une ancienne archive « recodée » : gw convert
    le relit alors comme un secteur valide et annonce 100 %, à tort (constaté le 5/12/2026). 0 si illisible."""
    try:
        with open(chemin, "rb") as f:
            d = f.read(64 * 1024 * 1024)
    except OSError:
        return 0
    bloc = MARQUE_ILLISIBLE * 8
    return 128 * sum(1 for i in range(0, len(d) - 127, 128) if d[i:i + 128] == bloc)


def flux_minimum(sortie):
    """Plus petit nombre de transitions lues sur une piste (lignes « Tn.h: Raw Flux (N flux… »), ou None."""
    nombres = [int(n) for n in re.findall(r"^T\d+\.\d+: (?:Raw )?Flux \((\d+) flux", sortie or "", re.M)]
    return min(nombres) if nombres else None


def protection_probable(sortie):
    """Vrai si les secteurs manquants tiennent presque tous dans des pistes entièrement illisibles, alors que
    les autres pistes sont complètes. Une tête sale ou une surface abîmée donnent au contraire des secteurs
    perdus un peu partout. Simple indice, tiré de la grille de Greaseweazle : rien n'est décodé."""
    grille = grille_secteurs(sortie)
    if not grille:
        return False
    vides = [v for v in grille.values() if v and not any(v)]
    partielles = [v for v in grille.values() if v and any(v) and not all(v)]
    manquants = sum(v.count(False) for v in grille.values())
    dans_vides = sum(len(v) for v in vides)
    return bool(vides) and manquants > 0 and dans_vides / manquants >= 0.9 and len(partielles) <= 2

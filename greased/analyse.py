"""Interprétation de la sortie de Greaseweazle : progression, traduction, dépannage.

Les motifs ci-dessous correspondent aux messages imprimés par Greaseweazle v1.23
(tools/read.py, write.py, convert.py, info.py, update.py, usb.py).
"""

import re

ACK_FR = {
    "Bad Command": "commande refusée par l'appareil",
    "No Index": "aucun signal d'index (No Index)",
    "Track 0 not found": "piste 0 introuvable (Track 0 not found)",
    "Flux Overflow": "débordement du flux (Flux Overflow)",
    "Flux Underflow": "manque de flux (Flux Underflow)",
    "Disk is Write Protected": "disquette protégée en écriture",
    "No drive unit selected": "aucun lecteur sélectionné",
    "No bus type (eg. Shugart, IBM/PC) specified": "type de bus non indiqué",
    "Invalid unit number": "numéro de lecteur invalide",
    "Invalid pin": "broche invalide",
    "Invalid cylinder": "cylindre invalide",
    "Out of SRAM": "mémoire de l'appareil insuffisante",
    "Out of Flash": "mémoire flash insuffisante",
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
            return f"{min(len(self.vues), self.total)} / {self.total} pistes"
        if self.vues:
            return f"{len(self.vues)} pistes traitées"
        return ""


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
    m = re.search(r"^Reading \S+ revs=(\d+)", sortie, re.M)
    if m:
        revs = int(m.group(1))
    debits, periodes = [], []
    for m in re.finditer(r"^T(\d+)\.(\d+):.*?\((\d+) flux in ([\d.]+)ms\)(.*)$", sortie, re.M):
        c, n, ms, reste = int(m.group(1)), int(m.group(3)), float(m.group(4)), m.group(5)
        if ms <= 0 or c > 20 or "Retry" in reste:
            continue
        debits.append(n / ms)
        if revs:
            periodes.append(ms / revs)
    if not debits:
        return None
    debits.sort()
    flux_ms = debits[len(debits) // 2]
    densite = "SD" if flux_ms < 150 else "DD" if flux_ms < 300 else "HD" if flux_ms < 600 else "ED"
    if rpm is None and periodes:
        periodes.sort()
        p = periodes[len(periodes) // 2]
        if 140 < p < 220:           # un tour : 200 ms à 300 tours/min, 166 ms à 360
            rpm = 60000 / p
    secteurs = {}
    for m in re.finditer(r"^T(\d+)\.(\d+): .*?\((\d+)/(\d+) sectors\)", sortie, re.M):
        cle = (int(m.group(1)), int(m.group(2)))
        secteurs[cle] = max(secteurs.get(cle, 0), int(m.group(3)))
    faces = pistes = None
    if secteurs:
        avec = {k for k, v in secteurs.items() if v > 0}
        if any(h == 1 for _ign, h in secteurs):
            faces = "double" if any(h == 1 for _ign, h in avec) else "simple"
        pistes = max((c for c, _ign in avec), default=None)
    taille, raison = None, "la taille (3½\", 5¼\" ou 3\") ne peut pas être déduite de ces mesures"
    probable = False
    trois_pouces = famille == "cpc" or (profil or "").startswith("zx.3dos.ss")
    if rpm and abs(rpm - 360) <= 9:
        taille, raison = "5¼", "le disque tourne à 360 tours/min (lecteur 5¼\" haute densité)"
    elif rpm and abs(rpm - 300) <= 8 and densite == "HD":
        taille, raison = "3½", "haute densité à 300 tours/min : disquette 3½\""
    elif trois_pouces and densite in ("SD", "DD"):
        taille, raison = "3", ("format choisi pour Amstrad CPC / PCW ou Spectrum +3, machines à disquettes "
                               "3\" ; sauf si vous utilisez un lecteur 3½\" ou 5¼\" externe")
        probable = True
    elif pistes is not None and pistes <= 42 and densite in ("SD", "DD"):
        taille, raison = "5¼ ou 3", (f"format 40 pistes (pistes 0 à {pistes}) en double densité : disquette "
                                     "5¼\" ou 3\" (Amstrad), les deux tournent à 300 tours/min")
    elif (pistes is not None and pistes >= 76 and densite == "DD" and rpm and abs(rpm - 300) <= 8):
        taille, raison = "3½", ("80 pistes en double densité à 300 tours/min : presque toujours une 3½\", "
                                "les 5¼\" 80 pistes en double densité étant rares")
        probable = True
    return {"densite": densite, "flux_ms": flux_ms, "rpm": rpm, "faces": faces, "pistes": pistes,
            "taille": taille, "raison": raison, "probable": probable}


def texte_support(sup):
    noms = {"SD": "simple densité (SD)", "DD": "double densité (DD)", "HD": "haute densité (HD)",
            "ED": "extra-haute densité (ED)"}
    morceaux = [noms[sup["densite"]]]
    if sup["faces"]:
        morceaux.append("double face" if sup["faces"] == "double" else "une seule face utilisée")
    if sup["pistes"] is not None:
        morceaux.append(f"{sup['pistes'] + 1} pistes utilisées")
    if sup["taille"]:
        morceaux.append(f"{sup['taille']}\"" + (" probable" if sup.get("probable") else ""))
    else:
        morceaux.append("3½\", 5¼\" ou 3\"")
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
        return None, "Pas assez de mesures (disquette insérée ?)."
    lent, rapide, ecart = st
    def fr(x, n=1):
        return f"{x:.{n}f}".replace(".", ",")
    base = f"Vitesse entre {fr(lent)} et {fr(rapide)} tours/min, soit {fr(ecart, 2)} % d'écart. "
    if ecart <= 0.5:
        return "ok", base + "Rotation très régulière : moteur et disquette en bon état."
    if ecart <= 1.5:
        return "alerte", base + ("Rotation un peu irrégulière mais encore acceptable. Si des lectures échouent, "
                                 "essayez une autre disquette (une disquette qui frotte freine le disque).")
    return "erreur", base + ("Rotation irrégulière : moteur fatigué, courroie (lecteurs anciens) ou disquette "
                             "qui frotte. Essayez une autre disquette ; si l'écart persiste, le moteur du "
                             "lecteur est à réviser.")


def bilan_surface(sortie):
    """Signal magnétique moyen par face (transitions par ms) lors d'un test de surface."""
    faces = {}
    for m in re.finditer(r"^T(\d+)\.(\d+):.*?\((\d+) flux in ([\d.]+)ms\)", sortie, re.M):
        c, h, n, ms = int(m.group(1)), int(m.group(2)), int(m.group(3)), float(m.group(4))
        if ms > 0:
            faces.setdefault(h, {})[c] = n / ms
    return faces


def verdict_surface(sortie):
    """Texte en français : chaque face lit-elle un signal ? Une tête faible ou muette ?"""
    faces = bilan_surface(sortie)
    if not faces:
        return "erreur", "Aucune piste n'a pu être lue : voir le journal."
    lignes, niveaux, moyennes = [], [], {}
    for h in sorted(faces):
        valeurs = faces[h]
        moy = sum(valeurs.values()) / len(valeurs)
        moyennes[h] = moy
        detail = ", ".join(f"piste {c} : {round(v)}" for c, v in sorted(valeurs.items()))
        if moy >= 150:
            etat, niv = "signal normal", "ok"
        elif moy >= 30:
            etat, niv = "signal faible", "alerte"
        else:
            etat, niv = "presque aucun signal", "erreur"
        niveaux.append(niv)
        lignes.append(f"Face {h} (tête {'du bas' if h == 0 else 'du haut'}) : {etat} — {detail} "
                      "transitions par milliseconde.")
    if len(moyennes) == 2 and min(moyennes.values()) < 0.5 * max(moyennes.values()):
        faible = min(moyennes, key=moyennes.get)
        lignes.append(f"La face {faible} donne nettement moins de signal que l'autre : sa tête est "
                      "peut-être encrassée ou usée (nettoyage conseillé), ou cette face de la disquette est "
                      "vierge ou abîmée. Refaites le test avec une disquette double face bien remplie.")
        niveaux.append("alerte")
    elif all(n == "ok" for n in niveaux):
        lignes.append("Les deux têtes lisent un signal sur toute la largeur de la disquette (pistes "
                      "extérieures, milieu et intérieures).")
    niveau = "erreur" if "erreur" in niveaux else "alerte" if "alerte" in niveaux else "ok"
    return niveau, "\n".join(lignes)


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
        return (f"Les secteurs manquants sont regroupés : {n} secteur(s) sur chacune de {len(abandons)} "
                f"pistes voisines (de la piste {premier[0]} face {premier[1]} à la piste {dernier[0]} "
                f"face {dernier[1]}), le reste de la disquette étant lu sans erreur. Deux explications "
                "possibles : une protection anti-copie volontaire, ou une petite zone abîmée de la "
                "disquette. Si une nouvelle lecture donne exactement les mêmes secteurs manquants, la "
                "protection devient plus probable ; si le résultat change, penchez pour une zone fragile "
                "(nettoyer les têtes, essayer un autre lecteur, augmenter les nouveaux essais). Dans les "
                "deux cas, conservez une archive flux .scp, qui enregistre ces pistes telles quelles.")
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

    m = re.match(r"^Reading (c=\S+) revs=(\d+)", s)
    if m:
        return (f"Lecture de {_spec_fr(m.group(1))}, {m.group(2)} rotation(s) par piste.", "info")
    m = re.match(r"^Writing (c=\S+)", s)
    if m:
        return (f"Écriture de {_spec_fr(m.group(1))}.", "info")
    m = re.match(r"^Converting (c=\S+) -> (c=\S+)", s)
    if m:
        return (f"Conversion de {_spec_fr(m.group(1))} vers {_spec_fr(m.group(2))}.", "info")
    m = re.match(r"^Erasing (c=[^,\s]+)", s)
    if m:
        return (f"Effacement de {_spec_fr(m.group(1))}.", "info")
    m = re.match(r"^Format (\S+)$", s)
    if m:
        return (f"Profil de format : {m.group(1)}", "info")

    m = _RE_PISTE.match(s)
    if m:
        cyl, face, reste = m.group(1), m.group(2), m.group(3)
        p = f"Piste {cyl}, face {face} : "
        if reste.startswith("Giving up"):
            n = re.search(r"(\d+) sectors missing", reste)
            return (p + f"piste incomplète, {n.group(1) if n else '?'} secteur(s) illisible(s) "
                    "après les relectures.", "erreur")
        if reste.startswith("WARNING: Out of range"):
            return (p + "hors du profil choisi — piste copiée sans décodage ou ignorée.", "alerte")
        if reste.startswith("Erasing Track"):
            return (p + "effacement.", "info")
        if reste.startswith("Writing Track"):
            r = re.search(r"Verify Failure: Retry #(\d+)", reste)
            if r:
                return (p + f"échec de vérification, nouvelle tentative n° {r.group(1)}.", "alerte")
            return (p + "écriture.", "info")
        sec = re.search(r"\((\d+)/(\d+) sectors\)", reste)
        essai = re.search(r"\(Retry #(\d+)\.(\d+)\)", reste)
        if sec:
            bons, tot = int(sec.group(1)), int(sec.group(2))
            txt = p + f"{bons}/{tot} secteurs lus"
            if essai:
                txt += f" (nouvelle tentative {essai.group(1)}.{essai.group(2)})"
            return (txt + ".", "ok" if bons == tot else "alerte")
        if reste.startswith("Raw Flux") or reste.startswith("Flux"):
            return (p + "flux capturé.", "ok")
        if "Converted to" in reste:
            return (p + "convertie en secteurs matériels.", "info")
        return (p + "traitée.", "info")

    m = re.match(r"^Found (\d+) sectors of (\d+) \((\d+)%\)", s)
    if m:
        niveau = "ok" if m.group(1) == m.group(2) else "alerte"
        return (f"Bilan : {m.group(1)} secteurs trouvés sur {m.group(2)} ({m.group(3)} %).", niveau)
    if s == "All tracks verified":
        return ("Toutes les pistes écrites ont été vérifiées.", "ok")
    m = re.match(r"^Command Failed: (.*)$", s)
    if m:
        return (f"Échec de la commande : {_traduire_ack(m.group(1))}.", "erreur")
    m = re.match(r"^Track0 signal absent after seek to cylinder (\d+)", s)
    if m:
        return ("La tête a été ramenée vers la piste 0, mais le lecteur ne signale pas y être arrivé "
                "(capteur de piste 0 muet).", "erreur")
    if re.match(r'^\d\. Try "gw reset"', s):
        return ("Conseil de Greaseweazle : réinitialiser l'appareil pour recalibrer la tête.", "info")
    if re.match(r"^\d\. If the error persists try slowing down seek", s):
        return ("Conseil de Greaseweazle : si l'erreur persiste, ralentir le déplacement de la tête "
                "(bouton dans « Vérifier l'installation »).", "info")
    if re.match(r'^eg\. "gw delays', s):
        return None
    if s.startswith("** FATAL ERROR"):
        return ("Erreur fatale signalée par Greaseweazle (détail ci-dessous et dans la sortie brute).", "erreur")
    if "Cannot find the Greaseweazle device" in s:
        return ("Appareil Greaseweazle introuvable.", "erreur")
    m = re.search(r"Unknown format '([^']*)'", s)
    if m:
        return (f"Profil de format « {m.group(1)} » inconnu de cette version de Greaseweazle.", "erreur")
    m = re.search(r"Unrecognised file suffix '([^']*)'", s)
    if m:
        return (f"Extension de fichier « {m.group(1)} » non reconnue.", "erreur")
    m = re.search(r"Failed to verify Track (\d+)\.(\d+)", s)
    if m:
        return (f"Impossible de vérifier la piste {m.group(1)}, face {m.group(2)}.", "erreur")
    m = re.search(r"(\d+) missing sectors in input image", s)
    if m:
        return (f"{m.group(1)} secteur(s) manquant(s) dans l'image source.", "erreur")
    if s.startswith("ERROR: Device is in Firmware Update Mode"):
        return ("L'appareil est en mode mise à jour du firmware : seule la mise à jour est possible.", "erreur")
    if s.startswith("ERROR: Device is not in Firmware Update Mode"):
        return ("L'appareil n'est pas en mode mise à jour du firmware.", "erreur")
    m = re.match(r"^ERROR: Device firmware version ([\d.]+) is unsupported", s)
    if m:
        return (f"Le firmware {m.group(1)} de l'appareil n'est pas pris en charge par ces outils : mettez-le à jour.", "erreur")
    m = re.match(r"^\*\*\* New firmware version ([\d.]+) is available", s)
    if m:
        return (f"Une nouvelle version du firmware ({m.group(1)}) est disponible.", "alerte")
    m = re.match(r"^Downloading latest firmware: (\S+)", s)
    if m:
        return (f"Téléchargement du firmware : {m.group(1)}", "info")
    m = re.match(r"^Updating (.*) to version (\d+(?:\.\d+)*)", s)
    if m:
        return (f"Mise à jour vers la version {m.group(2)} en cours… Ne débranchez pas l'appareil.", "alerte")
    if s.startswith("** UPDATE FAILED"):
        return ("ÉCHEC DE LA MISE À JOUR : relancez-la sans débrancher l'appareil.", "erreur")
    if s.startswith("** SKIPPING UPDATE"):
        return ("Mise à jour non effectuée (détail ci-dessous et dans la sortie brute).", "alerte")
    if s.startswith("** Unplug device and remove the Update Jumper"):
        return ("Débranchez l'appareil et retirez le cavalier de mise à jour.", "alerte")
    if s == "Done.":
        return ("Terminé.", "ok")
    if "GitHub API Rate Limit" in s:
        return ("GitHub limite temporairement les requêtes : réessayez plus tard.", "alerte")
    m = re.match(r"^Drive reports (\d+) hard sectors", s)
    if m:
        return (f"Le lecteur signale {m.group(1)} secteurs matériels.", "info")
    m = re.match(r"^(FASTEST|SLOWEST|Ar\.Mean|Median):\s*(.*)$", s)
    if m:
        lib = {"FASTEST": "Plus rapide", "SLOWEST": "Plus lente",
               "Ar.Mean": "Moyenne", "Median": "Médiane"}[m.group(1)]
        return (f"{lib} : {_vitesse_fr(m.group(2))}", "info")
    if _RE_RPM.search(s):
        return (f"Mesure : {_vitesse_fr(s)}", "info")
    if s == "***":
        return None
    m = re.match(r"^Pass (\d+):\s*([\d ]*)$", s)
    if m:
        return (f"Passage de nettoyage n° {int(m.group(1)) + 1} terminé.", "info")
    m = re.match(r"^Time elapsed: ([\d.]+) seconds", s)
    if m:
        return (f"Durée : {m.group(1).replace('.', ',')} s", "info")
    return None


_RE_RPM = re.compile(r"Rate:\s*([\d.]+)\s*rpm\s*;\s*Period:\s*([\d.]+)\s*ms")


def _vitesse_fr(t):
    m = _RE_RPM.search(t)
    if m:
        return f"{float(m.group(1)):.1f} tours/min (un tour en {float(m.group(2)):.1f} ms)".replace(".", ",")
    return t.replace("rpm", "tours/min").replace(".", ",")


def vitesse_mediane(sortie):
    """Vitesse de rotation (tours/min) d'après « gw rpm » : médiane si présente, sinon moyenne
    des mesures. None si aucune mesure."""
    m = re.search(r"^Median:\s*Rate:\s*([\d.]+)", sortie, re.M)
    if m:
        return float(m.group(1))
    valeurs = [float(x) for x in re.findall(r"Rate:\s*([\d.]+)\s*rpm", sortie)]
    return sum(valeurs) / len(valeurs) if valeurs else None


def verdict_vitesse(rpm):
    """(niveau, texte) : comparaison avec les vitesses nominales 300 et 360 tours/min."""
    def fr(x, fmt):
        return format(x, fmt).replace(".", ",")
    for nominal, quoi in ((300, "lecteur 3½\", 3\" ou 5¼\" double densité"), (360, "lecteur 5¼\" haute densité")):
        ecart = (rpm - nominal) / nominal * 100
        if abs(ecart) <= 2.5:
            return "ok", f"{fr(rpm, '.1f')} tours/min — normal pour un {quoi} (écart {fr(ecart, '+.1f')} %)."
    return "alerte", (f"{fr(rpm, '.1f')} tours/min — vitesse inhabituelle (attendu : 300 ou 360). Courroie, "
                      "moteur ou réglage de vitesse à vérifier.")


def _spec_fr(spec):
    c = re.search(r"c=([^:]+)", spec)
    h = re.search(r"h=([^:]+)", spec)
    morceaux = []
    if c:
        morceaux.append(f"cylindres {c.group(1)}")
    if h:
        morceaux.append(f"face(s) {h.group(1)}")
    st = re.search(r"step=(\d+)", spec)
    if st:
        morceaux.append(f"pas de tête {st.group(1)}")
    return ", ".join(morceaux) or spec


def analyser_info(sortie):
    """Extrait les informations de « gw info » sous forme de liste (libellé, valeur)."""
    noms = {"Host Tools": "Version des outils", "Port": "Port", "Model": "Modèle",
            "MCU": "Microcontrôleur", "Firmware": "Firmware", "Serial": "N° de série",
            "USB": "USB", "Bootloader": "Chargeur d'amorçage"}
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
        "titre": "« No Index » — aucun signal d'index",
        "causes": [
            "Aucune disquette dans le lecteur, ou disquette mal insérée.",
            "Le moteur ne tourne pas : alimentation du lecteur absente ou insuffisante.",
            "Mauvais lecteur choisi (A au lieu de B, ou bus Shugart 0/1 au lieu de A/B).",
            "Câble nappe inversé ou mal enfiché (le fil rouge correspond à la broche 1).",
        ],
        "actions": [
            "Insérez une disquette, vérifiez l'alimentation 5 V/12 V du lecteur.",
            "Lancez « Vérifier l'installation » : elle essaie aussi l'autre lecteur et montre le schéma "
            "de branchement (A en bout de nappe après la torsade, B au milieu).",
        ],
    },
    {
        "motifs": [r"Track 0 not found", r"Track0 signal absent"],
        "titre": "« Track 0 not found » — piste 0 introuvable",
        "causes": [
            "Lecteur non alimenté ou mauvais lecteur sélectionné.",
            "Câble inversé ou mal branché.",
            "Capteur de piste 0 sale, tête bloquée ou mécanique grippée.",
            "Moteur de la tête trop lent pour la vitesse de déplacement demandée.",
        ],
        "actions": [
            "Vérifiez le câblage et l'alimentation, puis la lettre de lecteur (schéma dans « Vérifier "
            "l'installation »).",
            "Écoutez si la tête se déplace au lancement ; nettoyez et lubrifiez légèrement les rails si besoin.",
            "Essayez de ralentir le déplacement de la tête (bouton dans « Vérifier l'installation »).",
        ],
    },
    {
        "motifs": [r"Flux Overflow"],
        "titre": "« Flux Overflow » — débordement de flux",
        "causes": [
            "Le transfert USB n'arrive pas à suivre : câble ou concentrateur USB de mauvaise qualité.",
            "Ordinateur très chargé, ou logiciel de sécurité qui inspecte le port série.",
        ],
        "actions": [
            "Branchez l'appareil directement sur l'ordinateur avec un câble court.",
            "Fermez les programmes gourmands et réessayez.",
        ],
    },
    {
        "motifs": [r"Flux Underflow"],
        "titre": "« Flux Underflow » — manque de flux pendant l'écriture",
        "causes": [
            "Les données n'arrivent pas assez vite à l'appareil (USB, concentrateur, charge du PC).",
        ],
        "actions": [
            "Branchez l'appareil directement sur l'ordinateur, sans concentrateur, et réessayez.",
        ],
    },
    {
        "motifs": [r"Verify Failure", r"Failed to verify Track"],
        "titre": "« Verify Failure » — l'écriture n'a pas pu être vérifiée",
        "causes": [
            "Disquette usée, rayée ou de mauvaise qualité.",
            "Densité inadaptée : disquette HD formatée en DD, ou l'inverse (trou de densité).",
            "Têtes de lecture sales.",
            "Profil ne correspondant pas au contenu de l'image.",
        ],
        "actions": [
            "Essayez une autre disquette et nettoyez les têtes.",
            "Activez « Effacer chaque piste avant de l'écrire » dans les options avancées.",
        ],
    },
    {
        "motifs": [r"Write Protected"],
        "titre": "Disquette protégée en écriture",
        "causes": ["La languette de protection est en position « protégée »."],
        "actions": ["Fermez le trou de protection (3½\") ou retirez l'adhésif/ajoutez-en un selon le modèle (5¼\")."],
    },
    {
        "motifs": [r"Cannot find the Greaseweazle device", r"Appareil Greaseweazle introuvable"],
        "titre": "Appareil introuvable",
        "causes": [
            "Greaseweazle non branché, ou câble USB uniquement destiné à la charge.",
            "Pilote/port non reconnu ; sous Linux, droits d'accès au port manquants (règle udev).",
            "Le port est utilisé par un autre programme.",
        ],
        "actions": [
            "Rebranchez l'appareil puis cliquez sur « Détecter l'appareil ».",
            "Si plusieurs appareils sont branchés, indiquez le port (ex. COM3) dans le champ prévu.",
        ],
    },
    {
        "motifs": [r"Permission denied", r"Access is denied", r"PermissionError"],
        "titre": "Accès au port refusé",
        "causes": [
            "Sous Linux : l'utilisateur n'a pas le droit d'ouvrir le port (règle udev non installée).",
            "Sous Windows : le port est déjà ouvert par un autre programme.",
        ],
        "actions": ["Installez la règle udev indiquée dans le wiki Greaseweazle, ou fermez l'autre programme."],
    },
    {
        "motifs": [r"sectors missing", r"Giving up"],
        "titre": "Secteurs illisibles",
        "causes": [
            "Disquette abîmée, moisie ou démagnétisée.",
            "Profil de format inadapté au contenu réel de la disquette.",
            "Têtes sales ou mal alignées.",
        ],
        "actions": [
            "Augmentez « Nouvelles tentatives » et « Repositionnements de tête ».",
            "Faites une archive flux (.scp) : elle garde tout, même les secteurs douteux, pour une analyse ultérieure.",
        ],
    },
    {
        "motifs": [r"Unknown format"],
        "titre": "Profil inconnu",
        "causes": ["Le profil choisi n'existe pas dans la version de Greaseweazle installée."],
        "actions": ["Cliquez sur « Actualiser » pour relire la liste des profils disponibles."],
    },
    {
        "motifs": [r"Firmware Update Mode", r"firmware version .* is unsupported"],
        "titre": "Problème de firmware",
        "causes": ["Firmware trop ancien pour ces outils, ou appareil resté en mode mise à jour."],
        "actions": ["Utilisez « Mettre à jour le firmware » dans Appareil et outils."],
    },
    {
        "motifs": [r"Out of range for format"],
        "titre": "Pistes hors du profil",
        "causes": ["La disquette ou l'image contient plus de pistes que le profil choisi n'en décrit."],
        "actions": ["Vérifiez le profil ; ces pistes sont souvent vides et peuvent être ignorées."],
    },
]


def diagnostiquer(texte):
    """Renvoie les fiches de dépannage dont un motif apparaît dans le texte."""
    fiches = []
    for fiche in DEPANNAGE:
        if any(re.search(m, texte, re.I) for m in fiche["motifs"]):
            fiches.append(fiche)
    return fiches


def texte_fiche(fiche):
    lignes = [fiche["titre"], "Causes possibles (à vérifier, ce n'est pas un diagnostic certain) :"]
    lignes += [f"  • {c}" for c in fiche["causes"]]
    lignes.append("Que faire :")
    lignes += [f"  • {a}" for a in fiche["actions"]]
    return "\n".join(lignes)


def echec_detecte(texte):
    """Échec réel de l'opération (les secteurs illisibles sont traités à part)."""
    return bool(re.search(r"\*\* FATAL ERROR|Command Failed:|^ERROR:|UPDATE FAILED", texte, re.M))


def secteurs_illisibles(texte):
    """(manquants, total) d'après le bilan « Found X sectors of Y », ou None si tout est lu."""
    m = None
    for m in re.finditer(r"Found (\d+) sectors of (\d+)", texte):
        pass
    if m and int(m.group(1)) < int(m.group(2)):
        return int(m.group(2)) - int(m.group(1)), int(m.group(2))
    n = len(re.findall(r"Giving up", texte))
    return (n, None) if n else None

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
    États : « ok » (lue), « partiel » (secteurs manquants / nouvelle tentative),
    « echec », « fait » (écrite, effacée, convertie ou flux capturé)."""
    s = ligne.strip()
    m = re.search(r"Failed to verify Track (\d+)\.(\d+)", s)
    if m:
        return int(m.group(1)), int(m.group(2)), "echec"
    m = _RE_PISTE.match(s)
    if not m:
        return None
    c, h, reste = int(m.group(1)), int(m.group(2)), m.group(3)
    if reste.startswith("Giving up"):
        etat = "echec"
    elif "Verify Failure" in reste or reste.startswith("WARNING"):
        etat = "partiel"
    else:
        sec = re.search(r"\((\d+)/(\d+) sectors\)", reste)
        if sec:
            etat = "ok" if sec.group(1) == sec.group(2) else "partiel"
        elif reste.startswith(("Raw Flux", "Flux")):
            etat = "ok"
        else:
            etat = "fait"
    return c, h, etat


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
            return (p + f"abandon, {n.group(1) if n else '?'} secteur(s) illisible(s).", "erreur")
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
    for nominal, quoi in ((300, "lecteur 3½\" ou 5¼\" double densité"), (360, "lecteur 5¼\" haute densité")):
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
        "motifs": [r"Track 0 not found"],
        "titre": "« Track 0 not found » — piste 0 introuvable",
        "causes": [
            "Lecteur non alimenté ou mauvais lecteur sélectionné.",
            "Câble inversé ou mal branché.",
            "Capteur de piste 0 sale, tête bloquée ou mécanique grippée.",
        ],
        "actions": [
            "Vérifiez le câblage et l'alimentation, puis la lettre de lecteur (schéma dans « Vérifier "
            "l'installation »).",
            "Écoutez si la tête se déplace au lancement ; nettoyez et lubrifiez légèrement les rails si besoin.",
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

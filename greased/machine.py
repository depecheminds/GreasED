"""Deviner la machine d'une image de disquette d'après le fichier lui-même (extension, taille, en-tête).

Pour « Ma collection » : le dossier dit où l'image est rangée, ce module dit pour quelle machine elle est
faite — utile pour les dossiers fourre-tout et pour repérer une image mal rangée. Lecture minimale : la
plupart des cas se décident sur l'extension ou la taille, sans ouvrir le fichier ; seuls certains .dsk
demandent les premiers octets.

Réponse honnête : (machine, certain) — certain = False quand plusieurs machines restent possibles ; None
quand rien ne permet de trancher (une image .img brute de 720 Ko peut être PC, MSX ou Atari ST).

Module sans interface graphique : testable seul."""
import os

from .langue import _

TAILLE_APPLE_140 = 143360          # 35 pistes × 16 secteurs × 256 octets
TAILLE_APPLE_13 = 116480           # 35 pistes × 13 secteurs × 256 octets (DOS 3.2)
OCTETS_ENTETE = 1100               # en-têtes (« EXTENDED CPC DSK »…), secteur de démarrage PC, volume HFS du Mac

# Extension → (machine, certain)
PAR_EXTENSION = {
    ".adf": ("Amiga", True), ".adz": ("Amiga", True), ".dms": ("Amiga", True), ".ipf": ("Amiga", False),
    ".st": ("Atari ST", True), ".msa": ("Atari ST", True), ".stx": ("Atari ST", True),
    ".atr": ("Atari 8 bits", True), ".xfd": ("Atari 8 bits", True), ".atx": ("Atari 8 bits", True),
    ".d64": ("Commodore 64", True), ".g64": ("Commodore 64", True), ".d71": ("Commodore 128", True),
    ".d81": ("Commodore 128 / 1581", True), ".d80": ("Commodore PET", True), ".d82": ("Commodore PET", True),
    ".do": ("Apple II", True), ".po": ("Apple II", True), ".nib": ("Apple II", True), ".woz": ("Apple II", True),
    ".2mg": ("Apple II", True), ".a2r": ("Apple II", True), ".shk": ("Apple II", True), ".sdk": ("Apple II", True),
    ".bxy": ("Apple II", True),
    ".dmk": ("TRS-80", False), ".jv1": ("TRS-80", True), ".jv3": ("TRS-80", True),
    ".ssd": ("BBC Micro", True), ".dsd": ("BBC Micro", True), ".adl": ("Acorn", True), ".adm": ("Acorn", True),
    ".trd": ("ZX Spectrum", True), ".scl": ("ZX Spectrum", True), ".mgt": ("ZX Spectrum", True),
    ".sap": ("Thomson", True), ".fd": ("Thomson", False),
    ".d88": ("NEC PC-88 / PC-98", False), ".d77": ("Fujitsu FM-7", True), ".hdm": ("Sharp X68000", True),
    ".xdf": ("Sharp X68000", False), ".dim": ("Sharp X68000", False),
    ".edsk": ("Amstrad CPC", False),
    ".imd": ("PC", False), ".td0": ("PC", False), ".ima": ("PC", False),
}

# Tailles d'images de secteurs brutes (.img, .ima, .dsk sans en-tête) → (machine, certain)
PAR_TAILLE = {
    163840: ("PC", False), 184320: ("PC", False), 327680: ("PC", False), 368640: ("PC", False),
    1228800: ("PC", False), 1474560: ("PC", False), 1720320: ("PC", False), 2949120: ("PC", False),
    737280: (None, False),           # PC 720 Ko, MSX, Atari ST… : impossible de trancher sur la taille
    901120: ("Amiga", False),
}


def extension(nom):
    bas = (nom or "").lower()
    if bas.endswith(".dsk.gz"):
        return ".dsk.gz"
    return os.path.splitext(bas)[1]


def besoin_entete(nom, taille):
    """Faut-il lire les premiers octets du fichier pour décider ?"""
    ext = extension(nom)
    return ext in (".dsk", ".img", ".ima", ".image") and taille not in (TAILLE_APPLE_140, TAILLE_APPLE_13)


def deviner(nom, taille=0, entete=b""):
    """(machine, certain) d'après le nom, la taille (octets) et les premiers octets ; (None, False) si
    on ne sait pas."""
    ext = extension(nom)
    if ext in PAR_EXTENSION:
        return PAR_EXTENSION[ext]
    tete = entete or b""
    if tete.startswith(b"EXTENDED CPC DSK") or tete.startswith(b"MV - CPC"):
        return "Amstrad CPC / Spectrum +3", False
    if tete.startswith(b"MFM_DISK") or tete.startswith(b"ORICDISK"):
        return "Oric", True
    if len(tete) >= 16 and tete[13:16] == b"DSK" and ext == ".dsk":
        return "TI-99/4A", True                      # secteur 0 TI (V9T9) : nom du volume puis « DSK »
    if len(tete) >= 1026 and tete[1024:1026] in (b"BD", b"\xd2\xd7"):
        return "Macintosh", True                     # volume HFS (« BD ») ou MFS au bloc 2
    if len(tete) >= 512 and tete[510:512] == b"\x55\xaa" and tete[0] in (0xEB, 0xE9):
        return "PC", True                            # secteur de démarrage DOS / FAT
    if ext in (".dsk", ".dsk.gz", ".img"):
        if taille == TAILLE_APPLE_140:
            return "Apple II", True
        if taille == TAILLE_APPLE_13:
            return "Apple II (DOS 3.2)", True
        if taille in (409600, 819200):
            return "Macintosh", False                # 400 / 800 Ko : disquettes GCR du Mac
        if ext == ".dsk" and taille == 737280:
            return "MSX", False                      # le .dsk de 720 Ko est l'image MSX la plus courante
        if taille in PAR_TAILLE:
            return PAR_TAILLE[taille]
        if ext == ".dsk" and taille and taille % 2560 == 0 and taille <= 204800:
            return "TRS-80", False                   # JV1 : pistes de 10 secteurs de 256 octets
    if ext == ".hfe" or ext == ".scp" or ext == ".raw":
        return None, False                           # archive de flux ou de pistes : toutes machines
    return None, False


def lire_entete(chemin):
    try:
        with open(chemin, "rb") as f:
            return f.read(OCTETS_ENTETE)
    except OSError:
        return b""


def libelle(machine, certain):
    """Texte de la colonne « Machine » : « Apple II », « MSX (probable) », ou vide."""
    if not machine:
        return ""
    if certain == 2:
        return machine + " " + _("(corrigée)")
    return machine if certain else machine + " " + _("(probable)")


def depuis_contenu_zip(contenu):
    """Machine d'un .zip d'après le nom de la première image qu'il contient (sans l'extraire)."""
    for nom in (contenu or "").split(", "):
        m, c = deviner(nom.strip())
        if m:
            return m, c
    return None, False


MOTS = ("amiga", "atari", "commodore", "apple", "trs", "bbc", "acorn", "spectrum", "thomson", "nec", "fujitsu",
        "sharp", "msx", "oric", "amstrad", "cpc", "pc", "c64", "dragon", "tandy", "macintosh", "mac")
SYNONYMES = {"c64": "commodore", "cpc": "amstrad", "tandy": "trs", "mac": "apple", "macintosh": "apple"}


def _mots(texte):
    import re
    vus = set()
    for m in re.findall(r"[a-z0-9]+", (texte or "").lower()):
        if m in MOTS:
            vus.add(SYNONYMES.get(m, m))
    return vus


def mal_rangee(machine, plateforme):
    """True si le dossier de plateforme nomme une AUTRE machine que celle devinée d'après le fichier
    (ex. une image Amstrad rangée dans Apple-II-Commun). Un dossier neutre (« Divers ») ne compte pas."""
    if not machine:
        return False
    dossier = _mots(plateforme)
    fichier = _mots(machine)
    return bool(dossier) and bool(fichier) and not (dossier & fichier)


# Liste proposée pour corriger la machine à la main (Ma collection, clic droit)
LISTE = ("Acorn", "Amiga", "Amstrad CPC", "Amstrad PCW", "Apple II", "Apple IIGS", "Atari 8 bits", "Atari ST",
         "BBC Micro", "Commodore 64", "Commodore 128", "Commodore PET", "Dragon / CoCo", "Fujitsu FM-7",
         "Instrument de musique", "Macintosh", "MSX", "NEC PC-88 / PC-98", "Oric", "PC", "Sharp X68000",
         "Spectrum +3", "Thomson", "TI-99/4A", "TRS-80", "ZX Spectrum")

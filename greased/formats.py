"""Connaissances sur les types de fichiers image et les profils de format.

Ces tableaux reprennent ce que Greaseweazle v1.23 déclare dans son code source
(src/greaseweazle/tools/util.py et src/greaseweazle/image/*.py). Ils servent à
guider l'utilisateur ; la décision finale reste celle de l'outil « gw ».
"""

from .geometrie import DETAILS_V123, GEOMETRIE_V123

# Catégories de fichiers image -------------------------------------------------

SECTEURS = "secteurs"
SECTEURS_PLUS = "secteurs_enrichis"
PISTES = "pistes"
FLUX = "flux"

CATEGORIES = {
    SECTEURS: (
        "Image de secteurs",
        "Contient uniquement les données utiles de la disquette, secteur par "
        "secteur, comme un fichier ordinaire. Petite et lisible par la plupart "
        "des émulateurs, mais elle perd tout ce qui n'est pas un secteur "
        "standard : protections anti-copie, pistes non conformes, défauts. "
        "Exige de choisir le bon profil de format.",
    ),
    SECTEURS_PLUS: (
        "Image de secteurs enrichie",
        "Contient les secteurs plus des informations sur leur organisation "
        "(numéros, tailles, densité de chaque piste). Utile pour des formats "
        "un peu irréguliers (Amstrad CPC, ImageDisk…).",
    ),
    PISTES: (
        "Image de pistes",
        "Décrit chaque piste comme une suite de bits magnétiques. Conserve la "
        "plupart des particularités d'une disquette et sert souvent aux "
        "émulateurs matériels comme le Gotek (format HFE).",
    ),
    FLUX: (
        "Archive flux",
        "Enregistre les transitions magnétiques brutes telles que la tête les a "
        "lues, sur plusieurs rotations. C'est la copie la plus fidèle, adaptée "
        "à l'archivage et aux disquettes protégées ou abîmées. Les fichiers "
        "sont gros, et on peut les convertir plus tard en image de secteurs.",
    ),
}

# Résumés d'une ligne (la description complète est dans CATEGORIES)
RESUMES = {
    SECTEURS: "seulement les données ; petite, pour les émulateurs ; exige le bon profil.",
    SECTEURS_PLUS: "les secteurs et leur organisation ; pour les formats un peu irréguliers.",
    PISTES: "chaque piste bit à bit ; garde la plupart des particularités (Gotek : .hfe).",
    FLUX: "le signal magnétique brut ; la copie la plus fidèle, idéale pour archiver.",
}

# extension : (catégorie, peut être créée par Greaseweazle, description)
EXTENSIONS = {
    ".scp": (FLUX, True, "SuperCard Pro — archive flux de référence"),
    ".raw": (FLUX, True, "flux KryoFlux (un fichier par piste)"),
    ".a2r": (FLUX, False, "flux Applesauce (Apple II), lecture seule"),
    ".hfe": (PISTES, True, "HxC / Gotek"),
    ".ipf": (PISTES, False, "SPS/CAPS, lecture seule, bibliothèque CAPS requise"),
    ".ctr": (PISTES, False, "CAPS CTRaw, lecture seule"),
    ".dmk": (PISTES, False, "DMK (TRS-80), lecture seule"),
    ".edsk": (SECTEURS_PLUS, True, "Extended DSK (Amstrad CPC, Spectrum +3)"),
    ".dsk": (SECTEURS_PLUS, True, "DSK : CPC/Spectrum ou image brute selon le profil"),
    ".imd": (SECTEURS_PLUS, True, "ImageDisk"),
    ".td0": (SECTEURS_PLUS, False, "Teledisk, lecture seule"),
    ".d88": (SECTEURS_PLUS, False, "D88 (machines japonaises), lecture seule"),
    ".img": (SECTEURS, True, "image brute de secteurs (PC et autres)"),
    ".ima": (SECTEURS, True, "image brute de secteurs (PC)"),
    ".st": (SECTEURS, True, "Atari ST, image brute"),
    ".msa": (SECTEURS, True, "Atari ST compressée (MSA)"),
    ".adf": (SECTEURS, True, "Amiga (profil par défaut : amiga.amigados)"),
    ".d64": (SECTEURS, True, "Commodore 1541"),
    ".d71": (SECTEURS, True, "Commodore 1571"),
    ".d81": (SECTEURS, True, "Commodore 1581"),
    ".d1m": (SECTEURS, True, "CMD FD2000 DD"),
    ".d2m": (SECTEURS, True, "CMD FD2000 HD"),
    ".d4m": (SECTEURS, True, "CMD FD4000 ED"),
    ".fd": (SECTEURS, True, "Thomson MO/TO"),
    ".ssd": (SECTEURS, True, "Acorn DFS simple face"),
    ".dsd": (SECTEURS, True, "Acorn DFS double face"),
    ".ads": (SECTEURS, True, "Acorn ADFS 160 Ko"),
    ".adm": (SECTEURS, True, "Acorn ADFS 320 Ko"),
    ".adl": (SECTEURS, True, "Acorn ADFS 640 Ko"),
    ".do": (SECTEURS, True, "Apple II DOS 3.3"),
    ".po": (SECTEURS, True, "Apple II ProDOS"),
    ".mgt": (SECTEURS, True, "SAM Coupé / +D"),
    ".hdm": (SECTEURS, True, "PC-98 2HD"),
    ".xdf": (SECTEURS, True, "PC-98 2HD (XDF)"),
    ".sf7": (SECTEURS, True, "Sega SF-7000"),
    ".nsi": (SECTEURS, True, "North Star"),
    ".dim": (SECTEURS, False, "DIM (X68000), lecture seule"),
    ".dcp": (SECTEURS, False, "DCP (PC-98), lecture seule"),
    ".fdi": (SECTEURS, False, "FDI (PC-98), lecture seule"),
    ".nfd": (SECTEURS, False, "NFD (PC-98), lecture seule"),
}

# Profils par défaut que Greaseweazle applique quand --format est omis.
PROFIL_PAR_DEFAUT = {
    ".adf": "amiga.amigados",
    ".d64": "commodore.1541",
    ".d71": "commodore.1571",
    ".d81": "commodore.1581",
    ".d1m": "commodore.cmd.fd2000.dd",
    ".d2m": "commodore.cmd.fd2000.hd",
    ".d4m": "commodore.cmd.fd4000.ed",
    ".fd": "thomson.1s320",
    ".ssd": "acorn.dfs.ss",
    ".dsd": "acorn.dfs.ds",
    ".ads": "acorn.adfs.160",
    ".adm": "acorn.adfs.320",
    ".adl": "acorn.adfs.640",
    ".do": "apple2.appledos.140",
    ".po": "apple2.prodos.140",
    ".mgt": "ibm.800",
    ".hdm": "pc98.2hd",
    ".xdf": "pc98.2hd",
    ".fdi": "pc98.2hd",
    ".sf7": "sega.sf7000",
}

AUCUN_PROFIL = ""

# Profils courants, présentés en premier : (nom gw, libellé, extension conseillée)
PROFILS_COURANTS = [
    (AUCUN_PROFIL, "Aucun profil — copie flux brute (le plus sûr si vous hésitez)", ".scp"),
    ("ibm.1440", "PC 3½\" haute densité (HD) 1,44 Mo", ".img"),
    ("ibm.720", "PC 3½\" double densité (DD) 720 Ko", ".img"),
    ("ibm.1200", "PC 5¼\" haute densité 1,2 Mo", ".img"),
    ("ibm.360", "PC 5¼\" double densité 360 Ko", ".img"),
    ("ibm.dmf", "PC 3½\" DMF 1,68 Mo (disquettes d'installation Microsoft)", ".img"),
    ("ibm.scan", "PC — détection automatique de la géométrie (lecture seulement)", ".imd"),
    ("amiga.amigados", "Amiga double densité 880 Ko", ".adf"),
    ("amiga.amigados_hd", "Amiga haute densité 1,76 Mo", ".adf"),
    ("atarist.720", "Atari ST double face 720 Ko", ".st"),
    ("atarist.360", "Atari ST simple face 360 Ko", ".st"),
    ("commodore.1581", "Commodore 1581 (3½\")", ".d81"),
    ("commodore.1541", "Commodore 1541 (5¼\")", ".d64"),
    ("mac.800", "Macintosh 800 Ko (GCR)", ".img"),
    ("msx.2dd", "MSX double face 720 Ko", ".img"),
    ("thomson.1s320", "Thomson simple face 320 Ko", ".fd"),
    ("raw.250", "Flux brut 250 kbit/s (DD)", ".scp"),
    ("raw.500", "Flux brut 500 kbit/s (HD)", ".scp"),
]

LIBELLES_PROFILS = {nom: lib for nom, lib, _ in PROFILS_COURANTS}

DRIVES = [
    ("A", "A — lecteur PC branché après la torsade du câble (cas le plus courant)"),
    ("B", "B — lecteur PC branché avant la torsade du câble"),
    ("0", "0 — bus Shugart, unité 0 (lecteurs Amiga, Mac, câble droit…)"),
    ("1", "1 — bus Shugart, unité 1"),
    ("2", "2 — bus Shugart, unité 2"),
    ("3", "3 — bus Shugart, unité 3 (firmware 1.7 ou plus récent)"),
]


def extension(nom_fichier: str) -> str:
    import os
    return os.path.splitext(nom_fichier)[1].lower()


def categorie(ext: str):
    info = EXTENSIONS.get(ext.lower())
    return info[0] if info else None


def peut_creer(ext: str) -> bool:
    info = EXTENSIONS.get(ext.lower())
    return bool(info and info[1])


def extensions_creables():
    return [e for e, (_, creable, _) in EXTENSIONS.items() if creable]


def libelle_extension(ext: str) -> str:
    info = EXTENSIONS.get(ext)
    if not info:
        return ext
    cat, _, desc = info
    return f"{ext}  —  {CATEGORIES[cat][0].lower()}, {desc}"


def profil_requis(ext: str) -> bool:
    """Vrai si une image de ce type ne peut pas être produite sans profil."""
    cat = categorie(ext)
    if cat in (FLUX, PISTES):
        return False
    return ext.lower() not in PROFIL_PAR_DEFAUT


def geometrie(nom_profil: str):
    return GEOMETRIE_V123.get(nom_profil)


def tous_les_profils_connus():
    return sorted(GEOMETRIE_V123)


CODAGES = {
    "ibm.mfm": "MFM", "ibm.fm": "FM (simple densité)", "amiga.amigados": "MFM Amiga",
    "c64.gcr": "GCR Commodore", "mac.gcr": "GCR Apple à vitesse variable par zone",
    "apple2.gcr": "GCR Apple II", "hp.mmfm": "M²FM HP", "northstar": "secteurs matériels North Star",
    "micropolis": "secteurs matériels Micropolis", "datageneral": "format Data General",
    "ibm.scan": "détection automatique",
}


def _ko(octets):
    ko = octets / 1024
    texte = f"{ko:,.0f}" if ko == int(ko) else f"{ko:,.1f}"
    return texte.replace(",", " ").replace(".", ",") + " Ko"


def organisation(profil):
    """Description factuelle tirée des définitions Greaseweazle, ou None."""
    geo, det = GEOMETRIE_V123.get(profil), DETAILS_V123.get(profil)
    if not geo or not det:
        return None
    codecs, secs, bps, debit, rpm, octets = det
    morceaux = [f"{geo[0]} cylindres × {geo[1]} face(s)"]
    if secs:
        n = str(secs[0]) if secs[0] == secs[1] else f"{secs[0]} à {secs[1]}"
        taille = f" de {bps} octets" if isinstance(bps, int) else (" de tailles variées" if bps else "")
        zone = " (selon la zone)" if secs[0] != secs[1] else ""
        morceaux.append(f"{n} secteurs{taille} par piste{zone}")
    morceaux.append(" + ".join(CODAGES.get(c, c) for c in codecs))
    if debit:
        morceaux.append(f"{debit} kbit/s")
    if rpm:
        morceaux.append(f"{rpm} tours/min")
    texte = " · ".join(morceaux)
    if octets:
        texte += f"  →  {_ko(octets)}"
    return texte


def disquette_auto(profil):
    """Type de disquette déduit des définitions (densité, faces), pour les fiches sans détail."""
    geo, det = GEOMETRIE_V123.get(profil), DETAILS_V123.get(profil)
    if not geo or not det:
        return None
    debit = det[3]
    densite = {125: "simple densité", 250: "double densité", 260: "double densité",
               261: "double densité", 500: "haute densité", 1000: "extra-haute densité"}.get(debit)
    if densite is None and "ibm.fm" in det[0]:
        densite = "simple densité (FM)"
    morceaux = [m for m in (densite, "double face" if geo[1] == 2 else "simple face",
                            f"{geo[0]} pistes") for m in [m] if m]
    if geo[0] == 77:
        morceaux.append("format typique des disquettes 8\"")
    return ", ".join(morceaux)

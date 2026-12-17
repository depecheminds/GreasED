"""Connaissances sur les types de fichiers image et les profils de format.

Ces tableaux reprennent ce que Greaseweazle v1.23 déclare dans son code source
(src/greaseweazle/tools/util.py et src/greaseweazle/image/*.py). Ils servent à
guider l'utilisateur ; la décision finale reste celle de l'outil « gw ».
"""

from . import langue
from .langue import _, _f
from .geometrie import DETAILS_V123, GEOMETRIE_V123

# Catégories de fichiers image -------------------------------------------------

SECTEURS = "secteurs"
SECTEURS_PLUS = "secteurs_enrichis"
PISTES = "pistes"
FLUX = "flux"

CATEGORIES = {
    SECTEURS: (
        _("Image de secteurs"),
        _("Contient uniquement les données utiles de la disquette, secteur par "
        "secteur, comme un fichier ordinaire. Petite et lisible par la plupart "
        "des émulateurs, mais elle perd tout ce qui n'est pas un secteur "
        "standard : protections anti-copie, pistes non conformes, défauts. "
        "Exige de choisir le bon profil de format."),
    ),
    SECTEURS_PLUS: (
        _("Image de secteurs enrichie"),
        _("Contient les secteurs plus des informations sur leur organisation "
        "(numéros, tailles, densité de chaque piste). Utile pour des formats "
        "un peu irréguliers (Amstrad CPC, ImageDisk…)."),
    ),
    PISTES: (
        _("Image de pistes"),
        _("Décrit chaque piste comme une suite de bits magnétiques. Conserve la "
        "plupart des particularités d'une disquette et sert souvent aux "
        "émulateurs matériels comme le Gotek (format HFE)."),
    ),
    FLUX: (
        _("Archive flux"),
        _("Enregistre les transitions magnétiques brutes telles que la tête les a "
        "lues, sur plusieurs rotations. C'est la copie la plus fidèle, adaptée "
        "à l'archivage et aux disquettes protégées ou abîmées. Les fichiers "
        "sont gros, et on peut les convertir plus tard en image de secteurs."),
    ),
}

# Résumés d'une ligne (la description complète est dans CATEGORIES)
RESUMES = {
    SECTEURS: _("seulement les données ; petite, pour les émulateurs ; exige le bon profil."),
    SECTEURS_PLUS: _("les secteurs et leur organisation ; pour les formats un peu irréguliers."),
    PISTES: _("chaque piste bit à bit ; garde la plupart des particularités (Gotek : .hfe)."),
    FLUX: _("le signal magnétique brut ; la copie la plus fidèle, idéale pour archiver."),
}

# extension : (catégorie, peut être créée par Greaseweazle, description)
EXTENSIONS = {
    ".scp": (FLUX, True, _("SuperCard Pro — archive flux de référence")),
    ".raw": (FLUX, True, _("flux KryoFlux (un fichier par piste)")),
    ".a2r": (FLUX, False, _("flux Applesauce (Apple II), lecture seule")),
    ".hfe": (PISTES, True, _("HxC / Gotek")),
    ".ipf": (PISTES, False, _("SPS/CAPS, lecture seule, bibliothèque CAPS requise")),
    ".ctr": (PISTES, False, _("CAPS CTRaw, lecture seule")),
    ".dmk": (PISTES, False, _("DMK (TRS-80), lecture seule")),
    ".edsk": (SECTEURS_PLUS, True, _("Extended DSK (Amstrad CPC, Spectrum +3)")),
    ".dsk": (SECTEURS_PLUS, True, _("DSK : CPC/Spectrum ou image brute selon le profil")),
    ".imd": (SECTEURS_PLUS, True, "ImageDisk"),
    ".td0": (SECTEURS_PLUS, False, _("Teledisk, lecture seule")),
    ".d88": (SECTEURS_PLUS, False, _("D88 (machines japonaises), lecture seule")),
    ".img": (SECTEURS, True, _("image brute de secteurs (PC et autres)")),
    ".ima": (SECTEURS, True, _("image brute de secteurs (PC)")),
    ".st": (SECTEURS, True, _("Atari ST, image brute")),
    ".msa": (SECTEURS, True, _("Atari ST compressée (MSA)")),
    ".adf": (SECTEURS, True, _("Amiga (profil par défaut : amiga.amigados)")),
    ".d64": (SECTEURS, True, _("Commodore 1541")),
    ".d71": (SECTEURS, True, _("Commodore 1571")),
    ".d81": (SECTEURS, True, _("Commodore 1581")),
    ".d1m": (SECTEURS, True, "CMD FD2000 DD"),
    ".d2m": (SECTEURS, True, "CMD FD2000 HD"),
    ".d4m": (SECTEURS, True, "CMD FD4000 ED"),
    ".fd": (SECTEURS, True, _("Thomson MO/TO")),
    ".ssd": (SECTEURS, True, _("Acorn DFS simple face")),
    ".dsd": (SECTEURS, True, _("Acorn DFS double face")),
    ".ads": (SECTEURS, True, _("Acorn ADFS 160 Ko")),
    ".adm": (SECTEURS, True, _("Acorn ADFS 320 Ko")),
    ".adl": (SECTEURS, True, _("Acorn ADFS 640 Ko")),
    ".do": (SECTEURS, True, _("Apple II DOS 3.3")),
    ".po": (SECTEURS, True, _("Apple II ProDOS")),
    ".mgt": (SECTEURS, True, _("SAM Coupé / +D")),
    ".hdm": (SECTEURS, True, "PC-98 2HD"),
    ".xdf": (SECTEURS, True, "PC-98 2HD (XDF)"),
    ".sf7": (SECTEURS, True, _("Sega SF-7000")),
    ".nsi": (SECTEURS, True, _("North Star")),
    ".dim": (SECTEURS, False, _("DIM (X68000), lecture seule")),
    ".dcp": (SECTEURS, False, _("DCP (PC-98), lecture seule")),
    ".fdi": (SECTEURS, False, _("FDI (PC-98), lecture seule")),
    ".nfd": (SECTEURS, False, _("NFD (PC-98), lecture seule")),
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

DRIVES = [
    ("A", _("A — lecteur PC branché après la torsade du câble (cas le plus courant)")),
    ("B", _("B — lecteur PC branché avant la torsade du câble")),
    ("0", _("0 — bus Shugart, unité 0 (lecteurs Amiga, Mac, câble droit…)")),
    ("1", _("1 — bus Shugart, unité 1")),
    ("2", _("2 — bus Shugart, unité 2")),
    ("3", _("3 — bus Shugart, unité 3 (firmware 1.7 ou plus récent)")),
]


def extension(nom_fichier: str) -> str:
    import os
    return os.path.splitext(nom_fichier)[1].lower()


def sans_extension(nom: str, ext_attendue: str = "") -> str:
    """Retire d'un nom tapé par l'utilisateur les extensions d'image connues (« jeu.scp » → « jeu »)."""
    while extension(nom) in EXTENSIONS or (ext_attendue and extension(nom) == ext_attendue):
        nom = nom[: -len(extension(nom))]
    return nom


def categorie(ext: str):
    info = EXTENSIONS.get(ext.lower())
    return info[0] if info else None


def peut_creer(ext: str) -> bool:
    info = EXTENSIONS.get(ext.lower())
    return bool(info and info[1])


def extensions_creables():
    return [e for e, (_ign, creable, _ign) in EXTENSIONS.items() if creable]


def libelle_extension(ext: str) -> str:
    info = EXTENSIONS.get(ext)
    if not info:
        return ext
    cat, _ign, desc = info
    return f"{ext}  —  {CATEGORIES[cat][0].lower()}, {desc}"


# Images dont l'en-tête indique le format : gw le détecte seul (classes IMG_AutoFormat de gw 1.23).
AUTO_FORMAT = {".dim": "pc98.2hd / pc98.2hs", ".dcp": "pc98"}


# Images qui décrivent elles-mêmes chaque piste (secteurs, tailles, densité) : gw peut les ÉCRIRE
# sans --format (il ne fait que les lire). Pour en CRÉER une, un profil reste nécessaire.
ECRITURE_SANS_PROFIL = set(AUTO_FORMAT) | {".d88", ".imd", ".td0", ".nfd", ".dmk"}


def profil_requis_ecriture(ext: str) -> bool:
    """Vrai s'il faut un profil pour écrire ce type d'image sur une disquette."""
    if ext.lower() in ECRITURE_SANS_PROFIL:
        return False
    return profil_requis(ext)


def profil_requis(ext: str) -> bool:
    """Vrai si une image de ce type ne peut pas être produite sans profil."""
    cat = categorie(ext)
    if cat in (FLUX, PISTES) or ext.lower() in AUTO_FORMAT:
        return False
    return ext.lower() not in PROFIL_PAR_DEFAUT


def geometrie(nom_profil: str):
    return GEOMETRIE_V123.get(nom_profil)


def tous_les_profils_connus():
    return sorted(GEOMETRIE_V123)


CODAGES = {
    "ibm.mfm": "MFM", "ibm.fm": _("FM (simple densité)"), "amiga.amigados": _("MFM Amiga"),
    "c64.gcr": _("GCR Commodore"), "mac.gcr": _("GCR Apple à vitesse variable par zone"),
    "apple2.gcr": _("GCR Apple II"), "hp.mmfm": "M²FM HP", "northstar": _("secteurs matériels North Star"),
    "micropolis": _("secteurs matériels Micropolis"), "datageneral": _("format Data General"),
    "ibm.scan": _("détection automatique"),
}


def _ko(octets):
    ko = octets / 1024
    texte = f"{ko:,.0f}" if ko == int(ko) else f"{ko:,.1f}"
    if langue.LANGUE == "en":
        return texte + " KB"
    return texte.replace(",", " ").replace(".", ",") + " Ko"


def organisation(profil):
    """Description factuelle tirée des définitions Greaseweazle, ou None."""
    geo, det = GEOMETRIE_V123.get(profil), DETAILS_V123.get(profil)
    if not geo or not det:
        return None
    codecs, secs, bps, debit, rpm, octets = det
    morceaux = [_f('{0} cylindres × {1} face(s)', geo[0], geo[1])]
    if secs:
        n = str(secs[0]) if secs[0] == secs[1] else f"{secs[0]} à {secs[1]}"
        taille = _f(' de {0} octets', bps) if isinstance(bps, int) else (_(" de tailles variées") if bps else "")
        zone = _(" (selon la zone)") if secs[0] != secs[1] else ""
        morceaux.append(_f('{0} secteurs{1} par piste{2}', n, taille, zone))
    morceaux.append(" + ".join(CODAGES.get(c, c) for c in codecs))
    if debit:
        morceaux.append(_f('{0} kbit/s', debit))
    if rpm:
        morceaux.append(_f('{0} tours/min', rpm))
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
    densite = {125: _("simple densité"), 250: _("double densité"), 260: _("double densité"),
               261: _("double densité"), 500: _("haute densité"), 1000: _("extra-haute densité")}.get(debit)
    if densite is None and "ibm.fm" in det[0]:
        densite = _("simple densité (FM)")
    morceaux = [m for m in (densite, _("double face") if geo[1] == 2 else _("simple face"),
                            _f('{0} pistes', geo[0])) for m in [m] if m]
    if geo[0] == 77:
        morceaux.append(_("format typique des disquettes 8\""))
    return ", ".join(morceaux)


def vitesse_profil(profil):
    """300 ou 360 : vitesse de rotation à laquelle ce format est lu et écrit, d'après les définitions
    Greaseweazle (vitesse donnée, sinon débit : double densité et GCR Apple II / Commodore = 300).
    None si on ne peut pas le dire (haute densité sans vitesse indiquée, format inconnu)."""
    det = DETAILS_V123.get(profil)
    if not det:
        return None
    codecs, _secs, _bps, debit, rpm, _octets = det
    if rpm in (300, 360):
        return rpm
    if debit in (125, 250, 260, 261) or (debit is None and any(c in ("apple2.gcr", "c64.gcr") for c in codecs)):
        return 300
    return None


def cylindres_scp(chemin):
    """Nombre de cylindres enregistrés dans une archive .scp, lu dans son en-tête (pistes de d[6] à d[7],
    table d'adresses à partir de 0x10, piste = cylindre × 2 + face) ; None si inconnu. Rien n'est décodé.
    Sert à départager « Deviner le format » (16/12/2026) ; volontairement pas utilisé pour l'écriture."""
    try:
        with open(chemin, "rb") as f:
            tete = f.read(16 + 4 * 168)
    except OSError:
        return None
    if tete[:3] != b"SCP" or len(tete) < 16:
        return None
    faces_seules = tete[9] in (1, 2)
    pleines = [t for t in range(tete[6], min(tete[7], 167) + 1)
               if 20 + 4 * t <= len(tete) and int.from_bytes(tete[16 + 4 * t:20 + 4 * t], "little")]
    if not pleines:
        return None
    return pleines[-1] + 1 if faces_seules else pleines[-1] // 2 + 1


def cylindres_image(chemin):
    """Nombre de cylindres d'une image qui porte sa propre géométrie (.dmk, .hfe, .imd, .d88), lu dans
    l'en-tête du fichier ; None si inconnu. Sert à régler seul le pas de tête quand on écrit,
    sans profil, une image 40 pistes avec un lecteur 80 pistes."""
    ext = extension(chemin)
    try:
        with open(chemin, "rb") as f:
            if ext == ".dmk":
                tete = f.read(16)
                return tete[1] if len(tete) == 16 and 0 < tete[1] <= 99 else None
            if ext == ".hfe":
                tete = f.read(12)
                if tete[:8] in (b"HXCPICFE", b"HXCHFEV3") and 0 < tete[9] <= 99:
                    return tete[9]
                return None
            if ext == ".d88":
                # En-tête D88 : support en 0x1B, table de 164 positions de pistes (piste = cylindre × 2 + face)
                tete = f.read(0x20 + 164 * 4)
                if len(tete) < 0x2B0:
                    return None
                positions = [int.from_bytes(tete[0x20 + 4 * i:0x24 + 4 * i], "little") for i in range(164)]
                pleines = [i for i, v in enumerate(positions) if v]
                if not pleines:
                    return None
                simple_face = tete[0x1B] == 0x30
                return pleines[-1] + 1 if simple_face else pleines[-1] // 2 + 1
            if ext == ".imd":
                d = f.read()
                i = d.find(b"\x1a")
                if not d.startswith(b"IMD") or i < 0:
                    return None
                i += 1
                plus_haut = -1
                while i + 5 <= len(d):
                    _mode, cyl, tete_, nsec, taille = d[i:i + 5]
                    i += 5
                    if taille > 6:
                        return None
                    i += nsec + (nsec if tete_ & 0x80 else 0) + (nsec if tete_ & 0x40 else 0)
                    for _k in range(nsec):
                        t = d[i]
                        i += 1
                        if t:
                            i += (128 << taille) if t % 2 else 1
                    plus_haut = max(plus_haut, cyl)
                return plus_haut + 1 if plus_haut >= 0 else None
    except (OSError, IndexError):
        return None
    return None


# -- Apple II 140 Ko : ordre des secteurs dans le fichier ------------------------------------------
TAILLE_APPLE_140 = 143360


def ordre_apple(donnees):
    """« do » (ordre DOS 3.3), « po » (ordre ProDOS) ou None d'après le contenu d'une image Apple II de
    140 Ko. L'extension ne suffit pas : beaucoup de .dsk (et quelques .do / .po mal nommés) existent dans
    les deux ordres ; écrit avec le mauvais profil, le disque ne démarre pas.

    Indices : le catalogue DOS 3.3 (VTOC piste 17, puis secteur 14 qui pointe vers 17/13) et l'en-tête de
    volume ProDOS (bloc 2), cherchés aux deux emplacements possibles."""
    if len(donnees) != TAILLE_APPLE_140:
        return None
    t17 = 17 * 4096
    v = donnees[t17:t17 + 256]
    if v[1] == 17 and v[0x27] == 122 and v[0x34] == 35 and v[0x35] == 16:
        # secteur logique DOS 14 : position 14 en ordre DOS, position 1 en ordre ProDOS
        for ordre, pos in (("do", 14), ("po", 1)):
            s = donnees[t17 + pos * 256: t17 + pos * 256 + 3]
            if s[1] == 17 and s[2] == 13:
                return ordre

    def entete_prodos(off):
        b = donnees[off:off + 0x28]
        return b[4] >> 4 == 0xF and b[0x23] == 0x27 and b[0x24] == 0x0D
    # bloc 2 (secteurs ProDOS 4-5 de la piste 0) : octet 1024 en ordre ProDOS, secteur DOS 11 en ordre DOS
    if entete_prodos(1024):
        return "po"
    if entete_prodos(11 * 256):
        return "do"
    return None


def profil_apple(chemin):
    """Profil gw d'une image Apple II 140 Ko d'après son contenu : (profil, certain). Sans indice, ordre
    DOS (le plus courant pour .dsk et .do) ou ProDOS pour un .po, avec certain=False."""
    try:
        with open(chemin, "rb") as f:
            d = f.read(TAILLE_APPLE_140 + 1)
    except OSError:
        return None, False
    if len(d) != TAILLE_APPLE_140:
        return None, False
    o = ordre_apple(d)
    if o:
        return ("apple2.appledos.140" if o == "do" else "apple2.prodos.140"), True
    return ("apple2.prodos.140" if extension(chemin).lower() == ".po" else "apple2.appledos.140"), False


def octets_attendus(profil):
    """Taille d'une image de secteurs brute pour ce profil (définitions Greaseweazle), ou None."""
    det = DETAILS_V123.get(profil)
    return det[5] if det and det[5] else None


def taille_incoherente(chemin, profil):
    """Image de secteurs brute (.img, .po, .do, .st…) dont la taille n'est pas celle du profil choisi : renvoie
    (taille du fichier, taille attendue), sinon None. Simple alerte : certaines images ont des variantes
    (.d64 avec octets d'erreur…). Cas réel : AppleIIgsKarate.po à écrire en mac.800, taille inconnue (13/12/2026)."""
    import os
    attendu = octets_attendus(profil)
    ext = extension(chemin).lower()
    if not attendu or categorie(ext) != SECTEURS or ext in AUTO_FORMAT or ext in ECRITURE_SANS_PROFIL or ext == ".d64":
        return None
    try:
        taille = os.path.getsize(chemin)
    except OSError:
        return None
    return None if taille == attendu else (taille, attendu)


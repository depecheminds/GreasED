"""Disquettes de test fabriquées par GreasED : images PC et Apple IIGS dont chaque secteur porte son adresse.

Chaque secteur de 512 octets répète un texte du genre « GreasED test 720K  C05 H1 S3 » : une relecture montre
tout de suite si un secteur manque ou s'il a été lu au mauvais endroit (contrôle croisé entre lecteurs,
référence pour l'alignement). Images fabriquées par GreasED : aucun logiciel tiers dedans, libres de diffusion.
L'ordre des secteurs est celui des images .img de Greaseweazle : cylindre, puis face, puis secteur.
(Idée d'Emmanuel, 13/12/2026, après les images de référence 180 et 720 Ko fabriquées à la main.)
"""
import os

from .langue import _

# profil gw → (cylindres, faces, secteurs par piste), d'après les définitions de Greaseweazle 1.23
GEOMETRIES = {
    "ibm.160": (40, 1, 8),
    "ibm.180": (40, 1, 9),
    "ibm.320": (40, 2, 8),
    "ibm.360": (40, 2, 9),
    "ibm.720": (80, 2, 9),
    "ibm.1200": (80, 2, 15),
    "ibm.1440": (80, 2, 18),
    "mac.800": (80, 2, None),      # zones Apple : 12, 11, 10, 9 puis 8 secteurs par piste
    "apple2.prodos.140": (35, 1, 16),   # 280 blocs ProDOS de 512 octets = 35 pistes de 16 secteurs de 256
    "apple2.appledos.140": (35, 1, 16),  # DOS 3.3 : 35 pistes de 16 secteurs de 256 octets
    "commodore.1541": (35, 1, None),     # zones 1541 : 21, 19, 18 puis 17 secteurs de 256 octets
}
ZONES_1541 = ((17, 21), (7, 19), (6, 18), (5, 17))
ZONES_APPLE = ((16, 12), (16, 11), (16, 10), (16, 9), (16, 8))
TAILLE_SECTEUR = 512


def libelles():
    """(profil, libellé) dans l'ordre d'affichage."""
    return [
        ("ibm.180", _("PC 180 Ko — 5¼\" simple face, 40 pistes (lecteurs de TRS-80, premiers PC)")),
        ("ibm.360", _("PC 360 Ko — 5¼\" double face, 40 pistes")),
        ("ibm.160", _("PC 160 Ko — 5¼\" simple face, 40 pistes, 8 secteurs")),
        ("ibm.320", _("PC 320 Ko — 5¼\" double face, 40 pistes, 8 secteurs")),
        ("ibm.1200", _("PC 1,2 Mo — 5¼\" haute densité, 80 pistes")),
        ("ibm.720", _("PC 720 Ko — 3½\" double densité")),
        ("ibm.1440", _("PC 1,44 Mo — 3½\" haute densité")),
        ("apple2.appledos.140", _("Apple II DOS 3.3 — 5¼\" 140 Ko (disquette de données vide, 35 pistes)")),
        ("apple2.prodos.140", _("Apple II ProDOS — 5¼\" 140 Ko (volume vide « GREASED.TEST », 35 pistes)")),
        ("commodore.1541", _("Commodore 64 — 5¼\" 170 Ko pour lecteur 1541 (disquette vide « GREASED TEST », "
                             "35 pistes)")),
        ("mac.800", _("Apple IIGS 800 Ko — 3½\" (volume ProDOS vide « GREASED.TEST », format mac.800)")),
    ]


def nom_fichier(profil):
    if profil == "mac.800":
        return "greased-test-iigs-800k.po"
    if profil == "apple2.prodos.140":
        return "greased-test-apple2-prodos.po"
    if profil == "apple2.appledos.140":
        return "greased-test-apple2-dos33.do"
    if profil == "commodore.1541":
        return "greased-test-c64-1541.d64"
    ko = (GEOMETRIES[profil][0] * GEOMETRIES[profil][1] * GEOMETRIES[profil][2] * TAILLE_SECTEUR) // 1024
    return f"greased-test-{ko}k.img"


def _apple_800():
    """Volume ProDOS vide de 800 Ko, « GREASED.TEST », non démarrable ; chaque bloc libre porte son numéro et
    sa position physique. Ordre des blocs : cylindre, face, secteur, comme les .po de 800 Ko."""
    adresses, cyl = [], 0
    for n, secs in ZONES_APPLE:
        for c in range(cyl, cyl + n):
            for h in range(2):
                for s in range(secs):
                    adresses.append((c, h, s))
        cyl += n
    return _prodos([f"GreasED test IIGS 800K  bloc {b:04d}  C{c:02d} H{h} S{s:02d} "
                    for b, (c, h, s) in enumerate(adresses)])


def _apple_140():
    """Volume ProDOS vide de 140 Ko (Apple II 5¼\"), « GREASED.TEST », non démarrable : 280 blocs, 8 par piste
    (deux secteurs de 256 octets chacun). Demande du 17/12/2026 : comparer l'écriture Apple II de deux lecteurs.
    Un Apple II sous ProDOS le liste (CAT, ou CATALOG) : c'est la preuve que la machine relit la disquette."""
    return _prodos([f"GreasED test Apple II 140K  bloc {b:03d}  piste {b // 8:02d} " for b in range(280)])


def _dos33():
    """Disquette de données DOS 3.3 vide (VTOC et catalogue en piste 17, sans DOS sur les pistes 0 à 2 : non
    démarrable). Chaque secteur porte sa piste et son secteur. Un Apple II démarré sur une autre disquette DOS 3.3
    la lit avec CATALOG,D2 (catalogue vide, aucune erreur) : la preuve que la machine relit bien la disquette."""
    img = bytearray()
    for t in range(35):
        for s in range(16):
            texte = f"GreasED test DOS 3.3  piste {t:02d} secteur {s:02d} ".encode("ascii")
            img += (texte * (256 // len(texte) + 1))[:256]
    def secteur(t, s):
        return t * 16 * 256 + s * 256
    v = bytearray(256)                               # VTOC, piste 17 secteur 0
    v[1], v[2], v[3], v[6] = 17, 15, 3, 254          # 1er secteur du catalogue, version, numéro de volume
    v[0x27], v[0x30], v[0x31] = 122, 18, 1           # paires piste/secteur par liste, dernière piste, sens
    v[0x34], v[0x35], v[0x36], v[0x37] = 35, 16, 0, 1
    for t in range(35):                              # carte des secteurs libres : pistes 0 et 17 occupées
        if t not in (0, 17):
            v[0x38 + 4 * t], v[0x39 + 4 * t] = 0xFF, 0xFF
    img[secteur(17, 0):secteur(17, 0) + 256] = v
    for s in range(15, 0, -1):                       # catalogue : secteurs 15 à 1 chaînés, entrées vides
        c = bytearray(256)
        if s > 1:
            c[1], c[2] = 17, s - 1
        img[secteur(17, s):secteur(17, s) + 256] = c
    return bytes(img)


def secteurs_1541():
    """Nombre de secteurs de chaque piste 1541, pistes 1 à 35."""
    return [s for n, s in ZONES_1541 for _p in range(n)]


def _c64():
    """Disquette 1541 vide (.d64 de 35 pistes) : BAM et répertoire vides en piste 18, nom « GREASED TEST »,
    identifiant « GT ». Chaque secteur porte sa piste et son secteur. Le C64 la liste avec LOAD"$",8 puis LIST
    (664 BLOCKS FREE) : la preuve que le 1541 relit ce que le lecteur du PC a écrit."""
    zones = secteurs_1541()
    img = bytearray()
    for t, n in enumerate(zones, start=1):
        for s in range(n):
            texte = f"GreasED test C64 1541  piste {t:02d} secteur {s:02d} ".encode("ascii")
            img += (texte * (256 // len(texte) + 1))[:256]
    def debut(t, s):
        return (sum(zones[:t - 1]) + s) * 256
    bam = bytearray(256)
    bam[0], bam[1], bam[2] = 18, 1, 0x41             # répertoire en 18/1, version « A »
    for t, n in enumerate(zones, start=1):
        libres = [s for s in range(n) if not (t == 18 and s in (0, 1))]
        bits = sum(1 << s for s in libres)
        bam[4 * t:4 * t + 4] = bytes([len(libres), bits & 0xFF, (bits >> 8) & 0xFF, (bits >> 16) & 0xFF])
    nom = b"GREASED TEST"
    bam[0x90:0xA0] = nom + b"\xA0" * (16 - len(nom))
    bam[0xA0:0xAB] = b"\xA0\xA0GT\xA02A\xA0\xA0\xA0\xA0"
    bam[0xAB:] = bytes(256 - 0xAB)
    img[debut(18, 0):debut(18, 0) + 256] = bam
    rep = bytearray(256)
    rep[1] = 0xFF                                    # dernier secteur du répertoire, aucune entrée
    img[debut(18, 1):debut(18, 1) + 256] = rep
    return bytes(img)


def _prodos(etiquettes):
    """Volume ProDOS vide : un bloc de 512 octets par étiquette, blocs 0-1 de démarrage vides, répertoire en
    blocs 2 à 5, carte des blocs libres en bloc 6."""
    import struct
    blocs = len(etiquettes)
    img = bytearray()
    for e in etiquettes:
        texte = e.encode("ascii")
        img += (texte * (TAILLE_SECTEUR // len(texte) + 1))[:TAILLE_SECTEUR]
    img[0:1024] = bytes(1024)                       # blocs de démarrage vides
    for n in range(2, 6):                           # répertoire du volume, blocs 2 à 5 chaînés
        d = bytearray(TAILLE_SECTEUR)
        struct.pack_into("<HH", d, 0, n - 1 if n > 2 else 0, n + 1 if n < 5 else 0)
        img[n * 512:(n + 1) * 512] = d
    nom, k = b"GREASED.TEST", 2 * 512
    img[k + 4] = 0xF0 | len(nom)
    img[k + 5:k + 5 + len(nom)] = nom
    img[k + 34], img[k + 35], img[k + 36] = 0xC3, 0x27, 0x0D
    struct.pack_into("<HHH", img, k + 37, 0, 6, blocs)  # fichiers, bloc de la carte, nombre de blocs
    carte = bytearray(TAILLE_SECTEUR)                # bloc 6 : bit à 1 = bloc libre ; 0 à 6 occupés
    for n in range(7, blocs):
        carte[n // 8] |= 0x80 >> (n % 8)
    img[6 * 512:7 * 512] = carte
    return bytes(img)


def contenu(profil):
    if profil == "mac.800":
        return _apple_800()
    if profil == "apple2.prodos.140":
        return _apple_140()
    if profil == "apple2.appledos.140":
        return _dos33()
    if profil == "commodore.1541":
        return _c64()
    cyl, faces, secs = GEOMETRIES[profil]
    ko = cyl * faces * secs * TAILLE_SECTEUR // 1024
    morceaux = []
    for c in range(cyl):
        for h in range(faces):
            for s in range(1, secs + 1):
                texte = f"GreasED test {ko}K  C{c:02d} H{h} S{s} ".encode("ascii")
                morceaux.append((texte * (TAILLE_SECTEUR // len(texte) + 1))[:TAILLE_SECTEUR])
    return b"".join(morceaux)


def fabriquer(profil, dossier):
    """Écrit l'image de test dans le dossier et renvoie son chemin."""
    chemin = os.path.join(dossier, nom_fichier(profil))
    with open(chemin, "wb") as f:
        f.write(contenu(profil))
    return chemin

"""Disquettes de test fabriquées par GreasED : images PC dont chaque secteur porte son adresse.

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
}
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
    ]


def nom_fichier(profil):
    ko = (GEOMETRIES[profil][0] * GEOMETRIES[profil][1] * GEOMETRIES[profil][2] * TAILLE_SECTEUR) // 1024
    return f"greased-test-{ko}k.img"


def contenu(profil):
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

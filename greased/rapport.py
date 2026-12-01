"""Rapport de lecture : un fichier texte à côté de l'image, pour l'archivage.

Il indique comment l'image a été obtenue (date, lecteur, format, commandes, résultat),
la carte des pistes et les empreintes des fichiers produits (CRC32, MD5, SHA-1), qui
permettent de vérifier plus tard qu'une copie est intacte ou de la comparer à une
base de données de préservation.
"""

from . import langue
from .langue import _, _f
import datetime
import hashlib
import os
import zlib

SYMBOLES = {"ok": ".", "fait": ".", "relue": "~", "partiel": "~", "incomplet": "?", "echec": "X"}


def empreintes(chemin, taille_bloc=1 << 20):
    """{taille, crc32, md5, sha1} d'un fichier, ou None s'il est illisible."""
    md5, sha1, crc = hashlib.md5(), hashlib.sha1(), 0
    taille = 0
    try:
        with open(chemin, "rb") as f:
            while True:
                bloc = f.read(taille_bloc)
                if not bloc:
                    break
                taille += len(bloc)
                md5.update(bloc)
                sha1.update(bloc)
                crc = zlib.crc32(bloc, crc)
    except OSError:
        return None
    return {"taille": taille, "crc32": f"{crc & 0xFFFFFFFF:08x}", "md5": md5.hexdigest(),
            "sha1": sha1.hexdigest()}


def carte_texte(etats, plage):
    """Carte des pistes en texte : une ligne par face, un caractère par cylindre."""
    if plage:
        cyl_max, faces = plage
    elif etats:
        cyl_max, faces = max(c for c, _ign in etats), sorted({h for _ign, h in etats})
    else:
        return [_("(aucune piste n'a été traitée)")]
    n = cyl_max + 1
    marge = " " * 12
    dizaines = "".join(str(c // 10 % 10) if c % 10 == 0 else " " for c in range(n))
    unites = "".join(str(c % 10) for c in range(n))
    lignes = [(marge + dizaines).rstrip(), marge + unites]
    for h in faces:
        lignes.append(_f('  Face {0} :  ', h) + "".join(SYMBOLES.get(etats.get((c, h)), "-") for c in range(n)))
    lignes.append("")
    lignes.append(_("  .  piste lue correctement      ~  lue après relecture"))
    lignes.append(_("  ?  incomplète (secteurs manquants)   X  illisible   -  non lue"))
    return lignes


def _taille_lisible(octets):
    if langue.LANGUE == "en":
        return f"{octets:,} bytes"
    return f"{octets:,}".replace(",", " ") + " octets"


def secteurs_manquants(grille):
    """Lignes « Piste 2, face 0 : secteur 3 » à partir de la grille de gw (ordre des numéros)."""
    lignes = []
    for (c, h) in sorted(grille):
        manque = [str(k + 1) for k, trouve in enumerate(grille[(c, h)]) if not trouve]
        if manque:
            lignes.append(_f('  Piste {0}, face {1} : secteur(s) {2} (sur {3})', c, h, ", ".join(manque),
                             len(grille[(c, h)])))
    return lignes


def rediger(infos, fichiers, etats, plage, commandes, sortie, grille=None):
    """Texte complet du rapport.

    infos : liste de (libellé, valeur) ; fichiers : liste de chemins ;
    commandes : liste de chaînes ; sortie : sortie brute de gw (lecture)."""
    lignes = [_("GreasED — rapport de lecture de disquette"), "=" * 42, ""]
    largeur = max(len(lib) for lib, _ign in infos) if infos else 0
    for lib, val in infos:
        lignes.append(f"{lib.ljust(largeur)} : {val}")
    lignes += ["", _("Fichiers produits"), "-" * 17]
    for chemin in fichiers:
        e = empreintes(chemin)
        lignes.append(os.path.basename(chemin))
        if e:
            lignes.append(_f('    Taille : {0}', _taille_lisible(e['taille'])))
            lignes.append(f"    CRC32  : {e['crc32']}")
            lignes.append(f"    MD5    : {e['md5']}")
            lignes.append(f"    SHA-1  : {e['sha1']}")
        else:
            lignes.append(_("    (fichier absent ou illisible : empreintes non calculées)"))
    lignes += ["", _("Carte des pistes"), "-" * 16]
    lignes += carte_texte(etats, plage)
    if grille:
        manque = secteurs_manquants(grille)
        lignes += ["", _("Secteurs manquants"), "-" * 18]
        lignes += manque or [_("  Aucun : tous les secteurs ont été trouvés.")]
        lignes.append(_("  (numéro = rang du secteur sur la piste, dans l'ordre de numérotation)"))
    lignes += ["", _("Commandes exécutées"), "-" * 19]
    lignes += [f"  {c}" for c in commandes]
    lignes += ["", _("Sortie de Greaseweazle pendant la lecture (non traduite)"), "-" * 56]
    lignes += (sortie or "(aucune)").splitlines()
    lignes += ["", _f('Rapport créé le {0:%d/%m/%Y à %H:%M:%S}.', datetime.datetime.now())]
    return "\n".join(lignes) + "\n"


def ecrire(chemin_rapport, texte):
    with open(chemin_rapport, "w", encoding="utf-8") as f:
        f.write(texte)

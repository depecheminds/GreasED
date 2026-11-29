"""Profils de format personnels : un fichier de définitions (diskdefs) écrit par l'utilisateur.

Greaseweazle accepte « --diskdefs FICHIER » : ce fichier remplace alors la liste officielle pour
la commande lancée. GreasED ne transmet donc ce fichier que lorsque le profil choisi en vient ;
en interne, ces profils portent le préfixe « perso: » pour ne jamais être confondus avec un
profil officiel du même nom.
"""
import os
import re

from .langue import _, _f

PREFIXE = "perso:"
_RE_DISK = re.compile(r"\s*disk\s+([\w,.-]+)")
_RE_IMPORT = re.compile(r'\s*import\s+([\w,.-]*)\s*"([^"]+)"')


class ErreurProfilsPerso(Exception):
    pass


def noms(chemin, _prefixe="", _vus=None):
    """Noms des profils définis dans le fichier (et ses « import »), dans l'ordre du fichier."""
    vus = set() if _vus is None else _vus
    reel = os.path.realpath(chemin)
    if reel in vus:
        return []
    vus.add(reel)
    try:
        with open(chemin, encoding="utf-8", errors="replace") as f:
            lignes = f.readlines()
    except OSError as err:
        raise ErreurProfilsPerso(_f("Impossible de lire le fichier de profils « {0} » : {1}", chemin, err))
    trouves = []
    for ligne in lignes:
        ligne = ligne.split("#", 1)[0]
        m = _RE_DISK.match(ligne)
        if m:
            trouves.append(_prefixe + m.group(1))
            continue
        m = _RE_IMPORT.match(ligne)
        if m:
            sous = os.path.join(os.path.dirname(chemin), m.group(2))
            trouves += noms(sous, _prefixe + m.group(1), vus)
    return trouves


def est_perso(profil):
    return bool(profil) and profil.startswith(PREFIXE)


def nom_gw(profil):
    """Nom à donner à --format pour un profil personnel."""
    return profil[len(PREFIXE):] if est_perso(profil) else profil

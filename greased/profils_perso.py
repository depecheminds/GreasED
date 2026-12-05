"""Profils de format personnels : un fichier de définitions (diskdefs) écrit par l'utilisateur.

Greaseweazle accepte « --diskdefs FICHIER » : ce fichier remplace alors la liste officielle pour
la commande lancée. GreasED ne transmet donc ce fichier que lorsque le profil choisi en vient ;
en interne, ces profils portent le préfixe « perso: » pour ne jamais être confondus avec un
profil officiel du même nom.
"""
import os
import re

from .langue import _f

PREFIXE = "perso:"
# Formats de la communauté livrés avec GreasED (fichier diskdefs intégré, voir donnees/formats_communaute.cfg) :
# ils passent par le même mécanisme --diskdefs que les profils personnels, avec leur propre préfixe.
PREFIXE_COMMUNAUTE = "communaute:"
FICHIER_COMMUNAUTE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "donnees", "formats_communaute.cfg")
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


def est_communaute(profil):
    return bool(profil) and profil.startswith(PREFIXE_COMMUNAUTE)


def est_perso(profil):
    """Profil défini hors de Greaseweazle (fichier personnel ou formats de la communauté) : il faut --diskdefs."""
    return bool(profil) and (profil.startswith(PREFIXE) or profil.startswith(PREFIXE_COMMUNAUTE))


def nom_gw(profil):
    """Nom à donner à --format pour un profil personnel ou de la communauté."""
    if est_communaute(profil):
        return profil[len(PREFIXE_COMMUNAUTE):]
    return profil[len(PREFIXE):] if est_perso(profil) else profil


def fichier(profil, fichier_perso):
    """Fichier diskdefs à transmettre à gw pour ce profil."""
    return FICHIER_COMMUNAUTE if est_communaute(profil) else fichier_perso


# -- Contrôle d'un profil personnel -------------------------------------------------------------
_RE_CLE = re.compile(r"\s*(\w+)\s*=\s*([\w.]+)")
_RE_PISTES = re.compile(r"\s*tracks\s+(\S+)\s+(ibm\.(?:mfm|fm))")


def parametres(chemin, nom, _prefixe="", _vus=None):
    """Réglages du premier bloc « tracks » IBM d'un profil personnel (nom sans le préfixe perso:) :
    {"codage", "secs", "bps", "rate", "rpm", "cyls", "heads"} ; None si introuvable."""
    vus = set() if _vus is None else _vus
    reel = os.path.realpath(chemin)
    if reel in vus:
        return None
    vus.add(reel)
    try:
        with open(chemin, encoding="utf-8", errors="replace") as f:
            lignes = [l.split("#", 1)[0] for l in f]
    except OSError:
        return None
    courant, profondeur, res = None, 0, None
    for ligne in lignes:
        m = _RE_DISK.match(ligne)
        if m and profondeur == 0:
            courant, profondeur = _prefixe + m.group(1), 1
            res = {} if courant == nom else None
            continue
        m = _RE_IMPORT.match(ligne)
        if m and profondeur == 0:
            sous = parametres(os.path.join(os.path.dirname(chemin), m.group(2)), nom,
                              _prefixe + m.group(1), vus)
            if sous:
                return sous
            continue
        if courant is None:
            continue
        if ligne.strip() == "end":
            profondeur -= 1
            if profondeur == 0:
                if res is not None:
                    return res
                courant = None
            continue
        m = _RE_PISTES.match(ligne)
        if m:
            profondeur += 1
            if res is not None and "codage" not in res:
                res["codage"] = m.group(2)
            continue
        m = _RE_CLE.match(ligne)
        if m and res is not None and m.group(1) not in res:
            try:
                res[m.group(1)] = float(m.group(2))
            except ValueError:
                pass
    return None


def remplissage(p):
    """Part de la piste occupée par les secteurs, intervalles minimaux compris (format IBM),
    en % ; None si le profil ne donne pas de quoi calculer. Repères : en MFM, chaque secteur
    ajoute ~62 octets (synchro, en-tête, CRC, intervalle 2) et la piste ~146 octets (début)."""
    if not p or not p.get("secs") or not p.get("bps") or not p.get("rate"):
        return None
    rpm = p.get("rpm") or 300
    fm = p.get("codage") == "ibm.fm"
    octets_piste = p["rate"] * 1000 / (16 if fm else 8) * 60 / rpm
    par_secteur = 33 if fm else 62
    debut = 73 if fm else 146
    besoin = debut + p["secs"] * (p["bps"] + par_secteur)
    return round(100 * besoin / octets_piste)

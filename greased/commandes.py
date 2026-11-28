"""Construction sûre des commandes « gw ».

Chaque fonction valide ses paramètres puis renvoie une LISTE d'arguments,
transmise telle quelle à subprocess (jamais à un shell). Aucune entrée de
l'utilisateur n'est concaténée dans une chaîne de commande.
Les options utilisées ont été relevées dans le code de Greaseweazle v1.23.
"""

import os
import re

from . import formats


class ErreurParametre(ValueError):
    """Paramètre refusé ; le message est destiné à l'utilisateur."""


DRIVES_VALIDES = {"A", "B", "0", "1", "2", "3"}
_RE_PROFIL = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.,-]*$")
_RE_DEVICE = re.compile(r"^[A-Za-z0-9_./\\:-]+$")
_RE_PLAGE = re.compile(r"^\d{1,3}(-\d{1,3})?$")
_RE_TAG = re.compile(r"^[A-Za-z0-9_.-]+$")


def _drive(valeur):
    v = str(valeur or "").strip().upper()
    if v not in DRIVES_VALIDES:
        raise ErreurParametre(
            "Lecteur invalide : choisissez A, B (câble PC) ou 0 à 3 (bus Shugart).")
    return v


def _device(valeur):
    v = (valeur or "").strip()
    if not v:
        return []
    if v.startswith("-") or not _RE_DEVICE.match(v):
        raise ErreurParametre(
            "Nom de port invalide. Exemples valides : COM3 (Windows), "
            "/dev/ttyACM0 (Linux), /dev/cu.usbmodem1 (macOS). "
            "Laissez vide pour la détection automatique.")
    return ["--device", v]


def _profil(valeur, obligatoire=False):
    v = (valeur or "").strip()
    if not v:
        if obligatoire:
            raise ErreurParametre(
                "Ce type de fichier image exige un profil de format : choisissez "
                "le type de disquette dans la liste.")
        return []
    if not _RE_PROFIL.match(v):
        raise ErreurParametre(f"Nom de profil invalide : « {v} ».")
    return ["--format", v]


def _entier(valeur, nom, mini, maxi):
    if valeur in (None, ""):
        return None
    try:
        n = int(str(valeur).strip())
    except ValueError:
        raise ErreurParametre(f"{nom} : un nombre entier est attendu.")
    if not mini <= n <= maxi:
        raise ErreurParametre(f"{nom} : la valeur doit être comprise entre {mini} et {maxi}.")
    return n


def _chemin(valeur, doit_exister, quoi="fichier"):
    v = (valeur or "").strip()
    if not v:
        raise ErreurParametre(f"Aucun {quoi} indiqué.")
    if "::" in v:
        raise ErreurParametre(
            "Le chemin ne doit pas contenir « :: » : Greaseweazle l'interprète "
            "comme le début d'options de fichier.")
    chemin = os.path.abspath(v)
    if doit_exister and not os.path.isfile(chemin):
        raise ErreurParametre(f"Le {quoi} « {chemin} » est introuvable.")
    if not doit_exister and not os.path.isdir(os.path.dirname(chemin)):
        raise ErreurParametre(f"Le dossier « {os.path.dirname(chemin)} » n'existe pas.")
    ext = formats.extension(chemin)
    if ext not in formats.EXTENSIONS:
        raise ErreurParametre(
            f"Extension « {ext or '(aucune)'} » non reconnue par Greaseweazle. "
            "Choisissez une extension dans la liste proposée.")
    return chemin


def _plage(valeur, nom, maxi):
    v = (valeur or "").strip().replace(" ", "")
    if not v:
        return None
    morceaux = v.split(",")
    for m in morceaux:
        if not _RE_PLAGE.match(m):
            raise ErreurParametre(
                f"{nom} : écrivez un nombre (ex. 0), une plage (ex. 0-79) "
                "ou une liste séparée par des virgules (ex. 0-39,41).")
        bornes = [int(x) for x in m.split("-")]
        if any(b > maxi for b in bornes) or (len(bornes) == 2 and bornes[0] > bornes[1]):
            raise ErreurParametre(f"{nom} : plage « {m} » incorrecte (maximum {maxi}).")
    return v


def specification_pistes(cylindres="", faces="", pas=None):
    """Construit une spécification TSPEC, par ex. « c=0-79:h=0-1:step=2 »."""
    parts = []
    c = _plage(cylindres, "Cylindres", 254)
    if c:
        parts.append("c=" + c)
    f = (faces or "").strip()
    if f:
        if f not in ("0", "1", "0-1"):
            raise ErreurParametre("Faces : choisissez 0, 1 ou 0-1.")
        parts.append("h=" + f)
    p = _entier(pas, "Pas de tête", 1, 9)
    if p and p != 1:
        parts.append(f"step={p}")
    return ":".join(parts) or None


def _pistes(cylindres, faces, pas):
    spec = specification_pistes(cylindres, faces, pas)
    return ["--tracks", spec] if spec else []


def _densel(valeur):
    v = (valeur or "").strip().upper()
    if not v:
        return []
    if v not in ("H", "L"):
        raise ErreurParametre("Signal de densité : choisissez H (haut) ou L (bas).")
    return ["--densel", v]


# --- Commandes ---------------------------------------------------------------

def info(prefixe, device="", bootloader=False):
    args = list(prefixe) + ["info"] + _device(device)
    if bootloader:
        args.append("--bootloader")
    return args


def lire(prefixe, fichier, drive, profil="", revs=None, retries=None,
         seek_retries=None, cylindres="", faces="", pas=None, raw=False,
         device="", densel="", reverse=False, hard_sectors=False):
    chemin = _chemin(fichier, doit_exister=False, quoi="fichier de destination")
    ext = formats.extension(chemin)
    if not formats.peut_creer(ext):
        raise ErreurParametre(
            f"Greaseweazle sait lire les fichiers {ext} mais ne peut pas en créer. "
            "Choisissez par exemple .scp ou .img.")
    args = list(prefixe) + ["read"] + _device(device) + ["--drive", _drive(drive)]
    args += _profil(profil, obligatoire=formats.profil_requis(ext))
    n = _entier(revs, "Nombre de rotations", 1, 20)
    if n is not None:
        args += ["--revs", str(n)]
    n = _entier(retries, "Nouvelles tentatives", 0, 30)
    if n is not None:
        args += ["--retries", str(n)]
    n = _entier(seek_retries, "Repositionnements de tête", 0, 30)
    if n is not None:
        args += ["--seek-retries", str(n)]
    args += _pistes(cylindres, faces, pas)
    if raw:
        if formats.categorie(ext) != formats.FLUX:
            raise ErreurParametre("L'option --raw n'a de sens qu'avec une archive flux (.scp, .raw).")
        args.append("--raw")
    args += _densel(densel)
    if reverse:
        args.append("--reverse")
    if hard_sectors:
        args.append("--hard-sectors")
    args.append(chemin)
    return args


def ecrire(prefixe, fichier, drive, profil="", cylindres="", faces="", pas=None,
           no_verify=False, retries=None, pre_erase=False, erase_empty=False,
           device="", densel="", reverse=False, hard_sectors=False):
    chemin = _chemin(fichier, doit_exister=True, quoi="fichier image")
    ext = formats.extension(chemin)
    args = list(prefixe) + ["write"] + _device(device) + ["--drive", _drive(drive)]
    args += _profil(profil, obligatoire=formats.profil_requis(ext))
    args += _pistes(cylindres, faces, pas)
    if no_verify:
        args.append("--no-verify")
    n = _entier(retries, "Nouvelles tentatives", 0, 30)
    if n is not None:
        args += ["--retries", str(n)]
    if pre_erase:
        args.append("--pre-erase")
    if erase_empty:
        args.append("--erase-empty")
    args += _densel(densel)
    if reverse:
        args.append("--reverse")
    if hard_sectors:
        args.append("--hard-sectors")
    args.append(chemin)
    return args


def secteurs_materiels(profil):
    """Vrai pour les profils de disquettes à secteurs matériels (un trou d'index par secteur)."""
    return bool(profil) and profil.startswith(("northstar.", "micropolis."))


def convertir(prefixe, entree, sortie, profil="", cylindres="", faces="", pas=None):
    src = _chemin(entree, doit_exister=True, quoi="fichier d'entrée")
    dst = _chemin(sortie, doit_exister=False, quoi="fichier de sortie")
    if os.path.normcase(src) == os.path.normcase(dst):
        raise ErreurParametre("Le fichier de sortie doit être différent du fichier d'entrée.")
    ext_dst = formats.extension(dst)
    if not formats.peut_creer(ext_dst):
        raise ErreurParametre(f"Greaseweazle ne peut pas créer de fichiers {ext_dst}.")
    obligatoire = (formats.profil_requis(ext_dst)
                   and formats.categorie(formats.extension(src)) in (formats.FLUX, formats.PISTES))
    args = list(prefixe) + ["convert"] + _profil(profil, obligatoire=obligatoire)
    args += _pistes(cylindres, faces, pas)
    args += [src, dst]
    return args


def rpm(prefixe, drive, nombre=None, device=""):
    args = list(prefixe) + ["rpm"] + _device(device) + ["--drive", _drive(drive)]
    n = _entier(nombre, "Nombre de mesures", 1, 50)
    if n is not None:
        args += ["--nr", str(n)]
    return args


def seek(prefixe, drive, cylindre, device=""):
    c = _entier(cylindre, "Cylindre", 0, 254)
    if c is None:
        raise ErreurParametre("Indiquez un cylindre.")
    return list(prefixe) + ["seek"] + _device(device) + ["--drive", _drive(drive), str(c)]


def effacer(prefixe, drive, device="", hfreq=False, cylindres="", faces=""):
    """gw erase : efface la disquette (toutes les pistes par défaut)."""
    args = list(prefixe) + ["erase"] + _device(device) + ["--drive", _drive(drive)]
    args += _pistes(cylindres, faces, None)
    if hfreq:
        args.append("--hfreq")
    return args


def nettoyer(prefixe, drive, device="", passes=None, cylindres=None):
    """gw clean : balaye la tête sur une disquette de nettoyage."""
    args = list(prefixe) + ["clean"] + _device(device) + ["--drive", _drive(drive)]
    n = _entier(cylindres, "Nombre de cylindres", 1, 100)
    if n is not None:
        args += ["--cyls", str(n)]
    n = _entier(passes, "Nombre de passages", 1, 20)
    if n is not None:
        args += ["--passes", str(n)]
    return args


def delais(prefixe, pas_us, device=""):
    """Délai entre deux pas de la tête, en microsecondes (gw delays --step). Réglage gardé par
    l'appareil jusqu'à « gw reset » ou au débranchement."""
    n = _entier(pas_us, "Délai entre deux pas (µs)", 1000, 100000)
    return list(prefixe) + ["delays"] + _device(device) + ["--step", str(n)]


def reset(prefixe, device=""):
    return list(prefixe) + ["reset"] + _device(device)


def mise_a_jour(prefixe, device="", fichier="", tag="", force=False, bootloader=False):
    args = list(prefixe) + ["update"] + _device(device)
    f = (fichier or "").strip()
    if f:
        chemin = os.path.abspath(f)
        if not os.path.isfile(chemin):
            raise ErreurParametre(f"Fichier de firmware « {chemin} » introuvable.")
        if not chemin.lower().endswith(".upd"):
            raise ErreurParametre("Le fichier de firmware doit avoir l'extension .upd.")
        args += ["--file", chemin]
    t = (tag or "").strip()
    if t:
        if f:
            raise ErreurParametre("Indiquez soit un fichier, soit une version, pas les deux.")
        if not _RE_TAG.match(t):
            raise ErreurParametre("Version invalide (exemple : v1.6).")
        args += ["--tag", t]
    if force:
        args.append("--force")
    if bootloader:
        args.append("--bootloader")
    return args


def aide(prefixe, action):
    if action not in ("read", "write", "convert", "info", "update", "rpm"):
        raise ErreurParametre("Action inconnue.")
    return list(prefixe) + [action, "--help"]

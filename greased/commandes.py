"""Construction sûre des commandes « gw ».

Chaque fonction valide ses paramètres puis renvoie une LISTE d'arguments,
transmise telle quelle à subprocess (jamais à un shell). Aucune entrée de
l'utilisateur n'est concaténée dans une chaîne de commande.
Les options utilisées ont été relevées dans le code de Greaseweazle v1.23.
"""

from .langue import _, _f
import os
import re

from . import formats, profils_perso

# Fichier de profils personnels (--diskdefs), choisi dans « Appareil Greaseweazle ». None = aucun.
FICHIER_PROFILS_PERSO = None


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
            _("Lecteur invalide : choisissez A, B (câble PC) ou 0 à 3 (bus Shugart)."))
    return v


def _device(valeur):
    v = (valeur or "").strip()
    if not v:
        return []
    if v.startswith("-") or not _RE_DEVICE.match(v):
        raise ErreurParametre(
            _("Nom de port invalide. Exemples valides : COM3 (Windows), "
            "/dev/ttyACM0 (Linux), /dev/cu.usbmodem1 (macOS). "
            "Laissez vide pour la détection automatique."))
    return ["--device", v]


def _profil(valeur, obligatoire=False):
    v = (valeur or "").strip()
    if not v:
        if obligatoire:
            raise ErreurParametre(
                _("Ce type de fichier image exige un profil de format : choisissez "
                "le type de disquette dans la liste."))
        return []
    if profils_perso.est_perso(v):
        nom = profils_perso.nom_gw(v)
        if not _RE_PROFIL.match(nom):
            raise ErreurParametre(_f('Nom de profil invalide : « {0} ».', nom))
        fichier = profils_perso.fichier(v, FICHIER_PROFILS_PERSO)
        if not fichier or not os.path.isfile(fichier):
            if profils_perso.est_communaute(v):
                raise ErreurParametre(_f("Le fichier des formats de la communauté est introuvable ({0}). "
                                         "Réinstallez GreasED.", profils_perso.FICHIER_COMMUNAUTE))
            raise ErreurParametre(_f("Le profil personnel « {0} » vient d'un fichier de profils qui n'est plus "
                                     "disponible. Choisissez-le de nouveau dans « Appareil Greaseweazle ».", nom))
        return ["--diskdefs", fichier, "--format", nom]
    if not _RE_PROFIL.match(v):
        raise ErreurParametre(_f('Nom de profil invalide : « {0} ».', v))
    return ["--format", v]


def _entier(valeur, nom, mini, maxi):
    if valeur in (None, ""):
        return None
    try:
        n = int(str(valeur).strip())
    except ValueError:
        raise ErreurParametre(_f('{0} : un nombre entier est attendu.', nom))
    if not mini <= n <= maxi:
        raise ErreurParametre(_f('{0} : la valeur doit être comprise entre {1} et {2}.', nom, mini, maxi))
    return n


def _chemin(valeur, doit_exister, quoi=None):
    quoi = quoi or _("fichier")
    v = (valeur or "").strip()
    if not v:
        raise ErreurParametre(_f('Aucun {0} indiqué.', quoi))
    if "::" in v:
        raise ErreurParametre(
            _("Le chemin ne doit pas contenir « :: » : Greaseweazle l'interprète "
            "comme le début d'options de fichier."))
    chemin = os.path.abspath(v)
    if doit_exister and not os.path.isfile(chemin):
        raise ErreurParametre(_f('Le {0} « {1} » est introuvable.', quoi, chemin))
    if not doit_exister and not os.path.isdir(os.path.dirname(chemin)):
        raise ErreurParametre(_f("Le dossier « {0} » n'existe pas.", os.path.dirname(chemin)))
    ext = formats.extension(chemin)
    if ext not in formats.EXTENSIONS:
        raise ErreurParametre(
            _f('Extension « {0} » non reconnue par Greaseweazle. Choisissez une extension dans la liste proposée.', ext or _('(aucune)')))
    return chemin


def _plage(valeur, nom, maxi):
    v = (valeur or "").strip().replace(" ", "")
    if not v:
        return None
    morceaux = v.split(",")
    for m in morceaux:
        if not _RE_PLAGE.match(m):
            raise ErreurParametre(
                _f('{0} : écrivez un nombre (ex. 0), une plage (ex. 0-79) ou une liste séparée par des virgules (ex. 0-39,41).', nom))
        bornes = [int(x) for x in m.split("-")]
        if any(b > maxi for b in bornes) or (len(bornes) == 2 and bornes[0] > bornes[1]):
            raise ErreurParametre(_f('{0} : plage « {1} » incorrecte (maximum {2}).', nom, m, maxi))
    return v


PISTES_PHYSIQUES_MAX = 81     # dernière piste physique sûre d'un lecteur 80 pistes (gw lit 0-81 par défaut)


def specification_pistes(cylindres="", faces="", pas=None, cyl_profil=None):
    """Construit une spécification TSPEC, par ex. « c=0-79:h=0-1:step=2 ».
    cyl_profil : nombre de cylindres du format choisi, s'il est connu (limite la lecture en double pas)."""
    parts = []
    c = _plage(cylindres, _("Cylindres"), 254)
    if c:
        parts.append("c=" + c)
    f = (faces or "").strip()
    if f:
        if f not in ("0", "1", "0-1", "hswap"):
            raise ErreurParametre(_("Faces : choisissez 0, 1, 0-1 ou hswap."))
        parts.append("h=0:hswap" if f == "hswap" else "h=" + f)
    p = _entier(pas, _("Pas de tête"), 1, 9)
    if p and p != 1:
        # Avec un pas > 1, chaque cylindre demandé fait avancer la tête de p pistes physiques. Sans limite,
        # gw prend 0-81 par défaut : la tête irait jusqu'à la piste physique 162 et taperait en butée
        # (constaté sur du vrai matériel le 5/12/2026). Un lecteur 80 pistes en a 80 à 83.
        dernier = PISTES_PHYSIQUES_MAX // p
        if not c:
            # Format connu (ex. Apple II, 35 pistes) : on s'arrête à ses pistes, sinon gw lit des pistes
            # vides au-delà et les signale « hors du format » (avertissements inutiles, constaté le 5/12/2026).
            fin = min(dernier, cyl_profil - 1) if cyl_profil else dernier
            parts.insert(0, f"c=0-{fin}")
        else:
            plus_haut = max(int(b) for m in c.split(",") for b in m.split("-"))
            if plus_haut > dernier:
                raise ErreurParametre(_f(
                    "Avec un pas de tête de {0}, les cylindres ne peuvent pas dépasser {1} : au-delà, la tête "
                    "sortirait de la zone de lecture du lecteur et viendrait taper en butée.", p, dernier))
        parts.append(f"step={p}")
    return ":".join(parts) or None


def _cyl_profil(profil):
    from . import geometrie
    g = geometrie.GEOMETRIE_V123.get(profil or "")
    return g[0] if g else None


def _pistes(cylindres, faces, pas, profil=None):
    spec = specification_pistes(cylindres, faces, pas, _cyl_profil(profil))
    return ["--tracks", spec] if spec else []


def _densel(valeur):
    v = (valeur or "").strip().upper()
    if not v:
        return []
    if v not in ("H", "L"):
        raise ErreurParametre(_("Signal de densité : choisissez H (haut) ou L (bas)."))
    return ["--densel", v]


# --- Commandes ---------------------------------------------------------------

def info(prefixe, device="", bootloader=False):
    args = list(prefixe) + ["info"] + _device(device)
    if bootloader:
        args.append("--bootloader")
    return args


def lire(prefixe, fichier, drive, profil="", revs=None, retries=None,
         seek_retries=None, cylindres="", faces="", pas=None, raw=False,
         device="", densel="", reverse=False, hard_sectors=False, fake_index=""):
    chemin = _chemin(fichier, doit_exister=False, quoi=_("fichier de destination"))
    ext = formats.extension(chemin)
    if not formats.peut_creer(ext):
        raise ErreurParametre(
            _f('Greaseweazle sait lire les fichiers {0} mais ne peut pas en créer. Choisissez par exemple .scp ou .img.', ext))
    args = list(prefixe) + ["read"] + _device(device) + ["--drive", _drive(drive)]
    args += _profil(profil, obligatoire=formats.profil_requis(ext))
    n = _entier(revs, _("Nombre de rotations"), 1, 20)
    if n is None and profil and formats.categorie(formats.extension(fichier)) == formats.FLUX:
        # Archive flux avec un profil : le profil impose ~1,1 tour par piste. L'archive ne garde alors que deux
        # tours environ, et l'image fabriquée ensuite depuis l'archive perd le bénéfice des relectures
        # (constaté sur du vrai matériel : 547/560 dans le .do contre 556/560 à la lecture). 3 tours suffisent.
        n = 3
    if n is not None:
        args += ["--revs", str(n)]
    n = _entier(retries, _("Nouvelles tentatives"), 0, 30)
    if n is not None:
        args += ["--retries", str(n)]
    n = _entier(seek_retries, _("Repositionnements de tête"), 0, 30)
    if n is not None:
        args += ["--seek-retries", str(n)]
    args += _pistes(cylindres, faces, pas, profil)
    if raw and formats.categorie(ext) != formats.FLUX:
        raise ErreurParametre(_("L'option --raw n'a de sens qu'avec une archive flux (.scp, .raw)."))
    # Archive flux + profil : sans --raw, gw n'enregistre PAS le signal lu mais les secteurs décodés, recodés
    # en un flux « parfait » (les secteurs illisibles y deviennent « -=[BAD SECTOR]=- »). L'archive perdrait
    # alors tout ce qui fait sa valeur (protections, secteurs douteux). Avec --raw, le profil sert seulement
    # à vérifier la lecture et à relire les pistes incomplètes (constaté sur du vrai matériel le 5/12/2026).
    if formats.categorie(ext) == formats.FLUX and (raw or profil):
        args.append("--raw")
    args += _densel(densel)
    if reverse:
        args.append("--reverse")
    if hard_sectors:
        args.append("--hard-sectors")
    args += _index_fictif(fake_index)
    args.append(chemin)
    return args


def ecrire(prefixe, fichier, drive, profil="", cylindres="", faces="", pas=None,
           no_verify=False, retries=None, pre_erase=False, erase_empty=False,
           device="", densel="", reverse=False, hard_sectors=False, fake_index=""):
    chemin = _chemin(fichier, doit_exister=True, quoi=_("fichier image"))
    ext = formats.extension(chemin)
    args = list(prefixe) + ["write"] + _device(device) + ["--drive", _drive(drive)]
    args += _profil(profil, obligatoire=formats.profil_requis_ecriture(ext))
    if profil:
        args += _pistes(cylindres, faces, pas, profil)
    else:
        # Sans profil, la géométrie vient de l'image elle-même (.dmk, .hfe, .imd)
        spec = specification_pistes(cylindres, faces, pas, formats.cylindres_image(chemin))
        args += ["--tracks", spec] if spec else []
    if no_verify:
        args.append("--no-verify")
    n = _entier(retries, _("Nouvelles tentatives"), 0, 30)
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
    args += _index_fictif(fake_index)
    args.append(chemin)
    return args


_RE_INDEX = re.compile(r"^\d{2,4}(\.\d+)?(rpm|ms)$")


def _index_fictif(valeur):
    """--fake-index : impulsions d'index simulées (face B d'une disquette « flippy »)."""
    v = (valeur or "").strip().lower()
    if not v:
        return []
    if not _RE_INDEX.match(v):
        raise ErreurParametre(_("Index simulé : indiquez une vitesse comme 300rpm ou 360rpm (ou une période comme 200ms)."))
    return ["--fake-index", v]


def secteurs_materiels(profil):
    """Vrai pour les profils de disquettes à secteurs matériels (un trou d'index par secteur)."""
    return bool(profil) and profil.startswith(("northstar.", "micropolis."))


def convertir(prefixe, entree, sortie, profil="", cylindres="", faces="", pas=None):
    src = _chemin(entree, doit_exister=True, quoi=_("fichier d'entrée"))
    dst = _chemin(sortie, doit_exister=False, quoi=_("fichier de sortie"))
    if os.path.normcase(src) == os.path.normcase(dst):
        raise ErreurParametre(_("Le fichier de sortie doit être différent du fichier d'entrée."))
    ext_dst = formats.extension(dst)
    if not formats.peut_creer(ext_dst):
        raise ErreurParametre(_f('Greaseweazle ne peut pas créer de fichiers {0}.', ext_dst))
    obligatoire = (formats.profil_requis(ext_dst)
                   and formats.categorie(formats.extension(src)) in (formats.FLUX, formats.PISTES))
    args = list(prefixe) + ["convert"] + _profil(profil, obligatoire=obligatoire)
    args += _pistes(cylindres, faces, pas)
    args += [src, dst]
    return args


def rpm(prefixe, drive, nombre=None, device=""):
    args = list(prefixe) + ["rpm"] + _device(device) + ["--drive", _drive(drive)]
    n = _entier(nombre, _("Nombre de mesures"), 1, 50)
    if n is not None:
        args += ["--nr", str(n)]
    return args


def seek(prefixe, drive, cylindre, device=""):
    c = _entier(cylindre, _("Cylindre"), 0, 254)
    if c is None:
        raise ErreurParametre(_("Indiquez un cylindre."))
    return list(prefixe) + ["seek"] + _device(device) + ["--drive", _drive(drive), str(c)]


def broche(prefixe, drive, numero, device=""):
    """gw pin get : niveau d'une broche du lecteur (28 = protection en écriture)."""
    return list(prefixe) + ["pin", "get"] + _device(device) + ["--drive", _drive(drive), str(int(numero))]


def regler_broche(prefixe, numero, niveau, device=""):
    """gw pin set : force le niveau d'une broche de l'interface (2 = choix de densité, donc de vitesse
    sur un lecteur 5¼" à double vitesse). Le niveau reste en place jusqu'à « gw reset »."""
    n = _entier(numero, _("Broche"), 1, 34)
    v = str(niveau).strip().upper()[:1]
    if n is None or v not in ("H", "L"):
        raise ErreurParametre(_("Indiquez une broche et un niveau H ou L."))
    return list(prefixe) + ["pin", "set"] + _device(device) + [str(n), v]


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
    n = _entier(cylindres, _("Nombre de cylindres"), 1, 100)
    if n is not None:
        args += ["--cyls", str(n)]
    n = _entier(passes, _("Nombre de passages"), 1, 20)
    if n is not None:
        args += ["--passes", str(n)]
    return args


def delais(prefixe, pas_us, device=""):
    """Délai entre deux pas de la tête, en microsecondes (gw delays --step). Réglage gardé par
    l'appareil jusqu'à « gw reset » ou au débranchement."""
    n = _entier(pas_us, _("Délai entre deux pas (µs)"), 1000, 100000)
    return list(prefixe) + ["delays"] + _device(device) + ["--step", str(n)]


def reset(prefixe, device=""):
    return list(prefixe) + ["reset"] + _device(device)


def mise_a_jour(prefixe, device="", fichier="", tag="", force=False, bootloader=False):
    args = list(prefixe) + ["update"] + _device(device)
    f = (fichier or "").strip()
    if f:
        chemin = os.path.abspath(f)
        if not os.path.isfile(chemin):
            raise ErreurParametre(_f('Fichier de firmware « {0} » introuvable.', chemin))
        if not chemin.lower().endswith(".upd"):
            raise ErreurParametre(_("Le fichier de firmware doit avoir l'extension .upd."))
        args += ["--file", chemin]
    t = (tag or "").strip()
    if t:
        if f:
            raise ErreurParametre(_("Indiquez soit un fichier, soit une version, pas les deux."))
        if not _RE_TAG.match(t):
            raise ErreurParametre(_("Version invalide (exemple : v1.6)."))
        args += ["--tag", t]
    if force:
        args.append("--force")
    if bootloader:
        args.append("--bootloader")
    return args


def aide(prefixe, action):
    if action not in ("read", "write", "convert", "info", "update", "rpm"):
        raise ErreurParametre(_("Action inconnue."))
    return list(prefixe) + [action, "--help"]

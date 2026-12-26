"""Lecture ciblée : quelques pistes seulement, vers une archive flux .scp (0.25).

Brique commune prévue par le plan de la 0.25 : le test de surface et « Disquette ou lecteur ? » l'utilisent
déjà ; « Relire cette piste », l'archive des demi-pistes Apple II et le « microscope » de la 0.26 s'appuieront
dessus. Greaseweazle fait la lecture (gw read --tracks) ; ce module choisit seulement quelles pistes lire et
construit la commande, sans tkinter, pour être testé seul.
"""
from . import analyse, commandes
from .langue import _, _f


def pistes_incompletes(sortie):
    """[(cylindre, face)] des pistes où il manque au moins un secteur, d'après la grille finale de gw
    (lecture ou conversion décodée). [] s'il n'y a pas de grille ou si tout est lu."""
    return sorted(cle for cle, secteurs in analyse.grille_secteurs(sortie).items() if not all(secteurs))


def plages(cylindres):
    """[3, 4, 5, 9] → « 3-5,9 » : la forme que gw attend après c=."""
    morceaux, debut, prec = [], None, None
    for c in sorted(set(int(x) for x in cylindres)):
        if debut is None:
            debut = prec = c
        elif c == prec + 1:
            prec = c
        else:
            morceaux.append(str(debut) if debut == prec else f"{debut}-{prec}")
            debut = prec = c
    if debut is not None:
        morceaux.append(str(debut) if debut == prec else f"{debut}-{prec}")
    return ",".join(morceaux)


def faces_de(pistes):
    """Faces concernées, sous la forme gw : « 0 », « 1 » ou « 0-1 »."""
    faces = sorted({h for _c, h in pistes})
    return "0-1" if faces == [0, 1] else str(faces[0]) if faces else "0-1"


def commande(prefixe, drive, chemin_scp, cylindres, faces="0-1", pas=None, revs=None, device="", densel="",
             fake_index=""):
    """gw read des cylindres demandés seulement (liste d'entiers), vers une archive .scp.

    Pas de profil : on veut le signal tel qu'il est, pour un test ou pour le redécoder ensuite. Les
    cylindres sont ceux de la tête (avec pas=2, gw les convertit lui-même)."""
    if not cylindres:
        raise commandes.ErreurParametre(_("Aucune piste à lire."))
    return commandes.lire(prefixe, chemin_scp, drive, "", revs=revs, cylindres=plages(cylindres), faces=faces,
                          pas=pas, device=device, densel=densel, fake_index=fake_index)


def commande_pistes(prefixe, drive, chemin_scp, pistes, pas=None, revs=5, device="", densel=""):
    """Même chose à partir de pistes [(cylindre, face)] : une seule lecture, qui couvre tous les cylindres
    concernés sur les faces concernées (un peu plus que nécessaire si les deux faces ne manquent pas aux
    mêmes cylindres, mais une seule passe de la tête)."""
    return commande(prefixe, drive, chemin_scp, [c for c, _h in pistes], faces_de(pistes), pas, revs, device,
                    densel)


def texte_pistes(pistes, limite=12):
    """[(3, 0), (4, 0), (9, 1)] → « 3.0, 4.0, 9.1 » (cylindre.face, comme le journal de gw)."""
    noms = [f"{c}.{h}" for c, h in sorted(pistes)]
    if len(noms) > limite:
        return _f("{0} et {1} autres", ", ".join(noms[:limite]), len(noms) - limite)
    return ", ".join(noms)

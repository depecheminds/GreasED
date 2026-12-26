"""Images Apple II / IIGS au format 2IMG (.2mg) : un en-tête de 64 octets (ou plus) devant les données.

Greaseweazle 1.23 ne lit pas les .2mg. Les données qui suivent l'en-tête sont, selon le champ « format »,
une image en ordre DOS (.do) ou ProDOS (.po), soit exactement ce que gw sait écrire. GreasED copie donc ces
données dans un fichier temporaire (.do ou .po) et travaille sur la copie : le .2mg d'origine n'est jamais
modifié. Le format « nibble » (2) n'est pas accepté : gw n'écrit pas les .nib.
Demande d'Emmanuel (21/12/2026) : écrire des disquettes 800 Ko pour UniDisk 3.5 à partir de .2mg.
Spécification : en-tête « 2IMG », créateur, longueur d'en-tête (16 bits, octet 8), version, format (32 bits,
octet 12 : 0 = DOS, 1 = ProDOS, 2 = nibbles), drapeaux, nombre de blocs ProDOS (octet 20), position des
données (octet 24), longueur des données (octet 28), le tout en petit-boutiste.
"""
import atexit
import os
import shutil
import struct
import tempfile

from .langue import _, _f

_DOSSIERS = []
_DEJA = {}
TAILLES = (143360, 819200)          # Apple II 5¼" 140 Ko, Apple 3½" 800 Ko


@atexit.register
def _nettoyer():
    for d in _DOSSIERS:
        shutil.rmtree(d, ignore_errors=True)


class Erreur2mg(ValueError):
    pass


def est_2mg(chemin):
    return chemin.lower().endswith(".2mg")


def lire_entete(donnees):
    """(format, position, longueur) des données d'un .2mg, ou lève Erreur2mg avec une explication."""
    if len(donnees) < 64 or donnees[:4] != b"2IMG":
        raise Erreur2mg(_("Ce fichier n'a pas l'en-tête « 2IMG » d'une image .2mg."))
    fmt, _drapeaux, blocs, debut, longueur = struct.unpack_from("<IIIII", donnees, 12)
    if fmt == 2:
        raise Erreur2mg(_("Cette image .2mg contient des « nibbles » (pistes brutes), que Greaseweazle ne sait "
                          "pas écrire."))
    if fmt not in (0, 1):
        raise Erreur2mg(_f("Format inconnu dans l'en-tête .2mg ({0}).", fmt))
    if fmt == 1 and not longueur:
        longueur = blocs * 512       # certaines images ProDOS ne remplissent que le nombre de blocs
    if debut < 64 or debut + longueur > len(donnees):
        raise Erreur2mg(_("En-tête .2mg incohérent : les données annoncées dépassent la fin du fichier."))
    if longueur not in TAILLES:
        raise Erreur2mg(_f("Taille des données {0} octets : ni une disquette Apple II 140 Ko, ni une disquette "
                           "3½\" 800 Ko.", longueur))
    return fmt, debut, longueur


def convertir(chemin):
    """Copie temporaire .do ou .po des données du .2mg ; renvoie son chemin. Même fichier inchangé :
    une seule conversion par séance."""
    st = os.stat(chemin)
    cle = (os.path.abspath(chemin), st.st_size, st.st_mtime)
    if cle in _DEJA and os.path.isfile(_DEJA[cle]):
        return _DEJA[cle]
    with open(chemin, "rb") as f:
        donnees = f.read()
    fmt, debut, longueur = lire_entete(donnees)
    dossier = tempfile.mkdtemp(prefix="greased-2mg-")
    _DOSSIERS.append(dossier)
    base = os.path.splitext(os.path.basename(chemin))[0] or "image"
    cible = os.path.join(dossier, base + (".do" if fmt == 0 else ".po"))
    with open(cible, "wb") as f:
        f.write(donnees[debut:debut + longueur])
    _DEJA[cle] = cible
    return cible

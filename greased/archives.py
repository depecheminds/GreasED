"""Images de disquettes rangées dans une archive .zip.

Les images se téléchargent souvent zippées, parfois plusieurs disquettes par archive. On liste
les images reconnues, puis on extrait celle choisie dans un dossier temporaire : gw travaille
ensuite sur un fichier ordinaire. Seul le .zip est pris en charge (bibliothèque standard) ; le
.7z et le .rar demanderaient des dépendances supplémentaires.
"""
import atexit
import os
import shutil
import tempfile
import zipfile

from . import formats

_DOSSIERS = []


@atexit.register
def _nettoyer():
    for d in _DOSSIERS:
        shutil.rmtree(d, ignore_errors=True)


def est_archive(chemin):
    return chemin.lower().endswith(".zip")


def images(chemin):
    """Noms (dans l'archive) des fichiers dont l'extension est un format d'image connu, dans
    l'ordre naturel (Disk1, Disk2…). Les dossiers et les fichiers cachés de macOS sont ignorés."""
    with zipfile.ZipFile(chemin) as z:
        noms = [i.filename for i in z.infolist()
                if not i.is_dir() and "__MACOSX/" not in i.filename
                and not os.path.basename(i.filename).startswith(".")
                and (formats.extension(i.filename).lower() in formats.EXTENSIONS
                     or i.filename.lower().endswith(".2mg"))]
    return sorted(noms, key=ordre_naturel)


def ordre_naturel(nom):
    """Disk1, Disk2… Disk10 (et non Disk1, Disk10, Disk2)."""
    import re
    return [int(m) if m.isdigit() else m for m in re.split(r"(\d+)", nom.lower())]


_DEJA = {}


def extraire(chemin, membre):
    """Extrait un seul fichier dans un dossier temporaire neuf et renvoie son chemin. Seul le nom
    de fichier est conservé : un nom piégé (« ../../ ») ne peut rien écrire ailleurs. La même image d'un
    même .zip (inchangé) n'est extraite qu'une fois par séance (constaté : 3 extractions pour une écriture)."""
    try:
        st = os.stat(chemin)
        cle = (os.path.abspath(chemin), membre, st.st_size, st.st_mtime)
    except OSError:
        cle = None
    if cle in _DEJA and os.path.isfile(_DEJA[cle]):
        return _DEJA[cle]
    dossier = tempfile.mkdtemp(prefix="greased-zip-")
    _DOSSIERS.append(dossier)
    cible = os.path.join(dossier, os.path.basename(membre) or "image")
    with zipfile.ZipFile(chemin) as z, z.open(membre) as src, open(cible, "wb") as dst:
        shutil.copyfileobj(src, dst)
    if cle:
        _DEJA[cle] = cible
    return cible

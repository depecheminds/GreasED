# Copie du module du dépôt public depecheminds/UpdatED (même fichier pour toutes les applis).
"""UpdatED : mises à jour signées pour les applications de depecheminds (BLOADED, …).

Un seul fichier, sans dépendance (Python 3.9+). Chaque application en garde une copie et
l'utilise ainsi :

    from updated import UpdatED
    maj = UpdatED("bloaded", "0.8.0", CLE_PUBLIQUE, dossier_appli)
    info = maj.verifier()          # None si rien de neuf, sinon {"version", "notes", …}
    if info:
        maj.installer(info)        # télécharge, vérifie, remplace les fichiers de l'appli

Sécurité (contre le « man in the middle » et un dépôt modifié par un tiers) :
  * tout passe en HTTPS, certificat vérifié ; une adresse http:// est refusée ;
  * le manifeste de chaque appli est signé en Ed25519 avec la clé secrète de l'éditeur,
    qui ne quitte jamais son ordinateur ; l'appli ne connaît que la clé publique ;
  * le manifeste signé donne le nom de l'appli, la version, la taille et l'empreinte SHA-256
    du zip : un zip modifié, une version d'une autre appli ou un retour à une version plus
    ancienne sont refusés ;
  * le zip est déballé à part, sans chemin absolu ni « .. », puis les fichiers remplacés sont
    gardés dans .ancienne-version/ pour revenir en arrière.
"""

import hashlib
import json
import os
import shutil
import ssl
import tempfile
import time
import urllib.request
import zipfile

__version__ = "1.0.0"

DEPOT = "depecheminds/UpdatED"
BRANCHE = "main"
BASE = "https://raw.githubusercontent.com/%s/%s/" % (DEPOT, BRANCHE)
TAILLE_MAX = 200 * 1024 * 1024
GARDER = ("python", ".ancienne-version", ".maj")        # jamais remplacés ni effacés


class ErreurMaj(Exception):
    """Mise à jour refusée ou impossible (message clair pour l'utilisateur)."""


# ====================================================================== Ed25519 (RFC 8032)
_p = 2 ** 255 - 19
_q = 2 ** 252 + 27742317777372353535851937790883648493


def _inv(x):
    return pow(x, _p - 2, _p)


_d = -121665 * _inv(121666) % _p
_racine_m1 = pow(2, (_p - 1) // 4, _p)


def _h(s):
    return int.from_bytes(hashlib.sha512(s).digest(), "little") % _q


def _add(P, Q):
    A, B = (P[1] - P[0]) * (Q[1] - Q[0]) % _p, (P[1] + P[0]) * (Q[1] + Q[0]) % _p
    C, D = 2 * P[3] * Q[3] * _d % _p, 2 * P[2] * Q[2] % _p
    E, F, G, H = B - A, D - C, D + C, B + A
    return (E * F, G * H, F * G, E * H)


def _mul(s, P):
    Q = (0, 1, 1, 0)
    while s > 0:
        if s & 1:
            Q = _add(Q, P)
        P = _add(P, P)
        s >>= 1
    return Q


def _egal(P, Q):
    return (P[0] * Q[2] - Q[0] * P[2]) % _p == 0 and (P[1] * Q[2] - Q[1] * P[2]) % _p == 0


def _x(y, signe):
    if y >= _p:
        return None
    x2 = (y * y - 1) * _inv(_d * y * y + 1)
    if x2 == 0:
        return None if signe else 0
    x = pow(x2, (_p + 3) // 8, _p)
    if (x * x - x2) % _p:
        x = x * _racine_m1 % _p
    if (x * x - x2) % _p:
        return None
    if (x & 1) != signe:
        x = _p - x
    return x


_gy = 4 * _inv(5) % _p
_gx = _x(_gy, 0)
_G = (_gx, _gy, 1, _gx * _gy % _p)


def _comprimer(P):
    zi = _inv(P[2])
    x, y = P[0] * zi % _p, P[1] * zi % _p
    return int.to_bytes(y | ((x & 1) << 255), 32, "little")


def _decomprimer(s):
    if len(s) != 32:
        return None
    y = int.from_bytes(s, "little")
    signe = y >> 255
    y &= (1 << 255) - 1
    x = _x(y, signe)
    return None if x is None else (x, y, 1, x * y % _p)


def _etendre(secret):
    h = hashlib.sha512(secret).digest()
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    return a, h[32:]


def cle_publique(secret):
    """Clé publique (32 octets) d'une clé secrète Ed25519 (32 octets)."""
    return _comprimer(_mul(_etendre(secret)[0], _G))


def signer(secret, message):
    a, prefixe = _etendre(secret)
    A = _comprimer(_mul(a, _G))
    r = _h(prefixe + message)
    R = _comprimer(_mul(r, _G))
    s = (r + _h(R + A + message) * a) % _q
    return R + int.to_bytes(s, 32, "little")


def verifier_signature(publique, message, signature):
    """Vrai si signature (64 octets) est bien celle de message par la clé publique."""
    if len(publique) != 32 or len(signature) != 64:
        return False
    A = _decomprimer(publique)
    R = _decomprimer(signature[:32])
    if A is None or R is None:
        return False
    s = int.from_bytes(signature[32:], "little")
    if s >= _q:
        return False
    h = _h(signature[:32] + publique + message)
    return _egal(_mul(s, _G), _add(R, _mul(h, A)))


# ====================================================================== versions
def version_tuple(v):
    try:
        return tuple(int(x) for x in str(v).strip().lstrip("v").split("."))
    except ValueError:
        raise ErreurMaj("Numéro de version illisible : %r" % v)


# ====================================================================== téléchargement
def _telecharger(url, taille_max=TAILLE_MAX, delai=20):
    if not url.startswith("https://"):
        raise ErreurMaj("Adresse refusée (pas en HTTPS) : %s" % url)
    ctx = ssl.create_default_context()           # certificat et nom du serveur vérifiés
    req = urllib.request.Request(url, headers={"User-Agent": "UpdatED/" + __version__, "Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=delai, context=ctx) as r:
            if not r.geturl().startswith("https://"):
                raise ErreurMaj("Redirection refusée (pas en HTTPS).")
            morceaux, total = [], 0
            while True:
                b = r.read(65536)
                if not b:
                    break
                total += len(b)
                if total > taille_max:
                    raise ErreurMaj("Fichier trop gros.")
                morceaux.append(b)
            return b"".join(morceaux)
    except ssl.SSLError as e:
        raise ErreurMaj("Connexion non sûre refusée : le certificat du serveur des mises à jour n'est pas valable.") from e
    except OSError as e:
        raise ErreurMaj("Pas de connexion au serveur des mises à jour. Ce PC est-il relié à Internet ?") from e


# ====================================================================== l'outil
class UpdatED:
    def __init__(self, app, version, cle_publique_hex, dossier, base=BASE):
        self.app = app
        self.version = version
        self.cle = bytes.fromhex(cle_publique_hex)
        self.dossier = os.path.abspath(dossier)
        self.base = base.rstrip("/") + "/"

    # ------------------------------------------------------------ manifeste
    def lire_manifeste(self, brut, signature_hex):
        """Contrôle la signature puis le contenu du manifeste ; rend le dict."""
        try:
            sig = bytes.fromhex(signature_hex.decode("ascii").strip())
        except (ValueError, UnicodeDecodeError):
            raise ErreurMaj("Signature illisible : mise à jour refusée.")
        if not verifier_signature(self.cle, brut, sig):
            raise ErreurMaj("Signature invalide : mise à jour refusée (fichier modifié ou falsifié).")
        m = json.loads(brut.decode("utf-8"))
        if m.get("app") != self.app:
            raise ErreurMaj("Ce manifeste est celui d'une autre application : mise à jour refusée.")
        for k in ("version", "fichier", "taille", "sha256"):
            if k not in m:
                raise ErreurMaj("Manifeste incomplet (%s)." % k)
        nom = m["fichier"]
        if "/" in nom or "\\" in nom or nom.startswith("."):
            raise ErreurMaj("Nom de fichier refusé : %s" % nom)
        return m

    def verifier(self):
        """La nouvelle version disponible (dict du manifeste), ou None si l'appli est à jour."""
        # ?t=… : contourne le cache du serveur (jusqu'à 5 min) ; la signature garantit le contenu
        t = "?t=%d" % int(time.time())
        brut = _telecharger(self.base + self.app + "/manifeste.json" + t, 256 * 1024)
        sig = _telecharger(self.base + self.app + "/manifeste.sig" + t, 1024)
        m = self.lire_manifeste(brut, sig)
        if version_tuple(m["version"]) <= version_tuple(self.version):
            return None
        return m

    # ------------------------------------------------------------ installation
    def installer(self, m, progression=None):
        """Télécharge le zip du manifeste m (déjà vérifié), contrôle son empreinte, l'installe.

        Rend la liste des fichiers remplacés ou ajoutés. L'appli doit ensuite redémarrer.
        """
        if version_tuple(m["version"]) <= version_tuple(self.version):
            raise ErreurMaj("Version %s déjà installée ou plus récente." % self.version)
        if progression:
            progression("telechargement")
        donnees = _telecharger(self.base + self.app + "/" + m["fichier"], int(m["taille"]) + 1, delai=60)
        if len(donnees) != int(m["taille"]) or hashlib.sha256(donnees).hexdigest() != m["sha256"].lower():
            raise ErreurMaj("Le fichier téléchargé ne correspond pas à la version signée : mise à jour refusée.")
        if progression:
            progression("installation")
        return self.installer_zip(donnees)

    def installer_zip(self, donnees):
        tmp = tempfile.mkdtemp(prefix=".maj-", dir=self.dossier)
        try:
            chemin_zip = os.path.join(tmp, "maj.zip")
            with open(chemin_zip, "wb") as f:
                f.write(donnees)
            with zipfile.ZipFile(chemin_zip) as z:
                noms = [i for i in z.infolist() if not i.is_dir()]
                # le zip contient un dossier de tête (bloaded/…) : on l'enlève
                tetes = {i.filename.replace("\\", "/").split("/")[0] for i in noms}
                tete = tetes.pop() + "/" if len(tetes) == 1 and all("/" in i.filename.replace("\\", "/") for i in noms) else ""
                fichiers = []
                for i in noms:
                    rel = i.filename.replace("\\", "/")[len(tete):]
                    morceaux = rel.split("/")
                    if not rel or rel.startswith("/") or ".." in morceaux or ":" in morceaux[0] or (i.external_attr >> 16) & 0o170000 == 0o120000:
                        raise ErreurMaj("Chemin refusé dans l'archive : %s" % i.filename)
                    if morceaux[0] in GARDER:
                        continue
                    fichiers.append((i, rel))
                neuf = os.path.join(tmp, "neuf")
                for i, rel in fichiers:
                    dest = os.path.join(neuf, *rel.split("/"))
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    with z.open(i) as src, open(dest, "wb") as out:
                        shutil.copyfileobj(src, out)
            # tout est prêt : on garde l'ancienne version des fichiers remplacés, puis on remplace
            ancien = os.path.join(self.dossier, ".ancienne-version")
            shutil.rmtree(ancien, ignore_errors=True)
            faits = []
            for _, rel in fichiers:
                cible = os.path.join(self.dossier, *rel.split("/"))
                if os.path.isfile(cible):
                    garde = os.path.join(ancien, *rel.split("/"))
                    os.makedirs(os.path.dirname(garde), exist_ok=True)
                    shutil.copy2(cible, garde)
            for _, rel in fichiers:
                cible = os.path.join(self.dossier, *rel.split("/"))
                os.makedirs(os.path.dirname(cible), exist_ok=True)
                os.replace(os.path.join(tmp, "neuf", *rel.split("/")), cible)
                faits.append(rel)
            with open(os.path.join(ancien, "VERSION.txt"), "w", encoding="utf-8") as f:
                f.write("%s %s, remplacée le %s\n" % (self.app, self.version, time.strftime("%d/%m/%Y %H:%M")))
            return faits
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

"""Langue de l'interface : français (référence) ou anglais.

Le texte français sert de clé : _("Lire une disquette") renvoie la traduction anglaise
quand l'anglais est choisi, sinon le texte tel quel. _f() fait de même pour les textes
contenant des valeurs ({0}, {1:.1f}…), puis les insère.

La langue est fixée au démarrage (réglage enregistré, sinon langue de Windows) : les
listes et tableaux des modules sont construits à l'import, c'est pourquoi changer de
langue redémarre GreasED.
"""

import json
import locale
import os
import sys

LANGUES = (("fr", "Français"), ("en", "English"))


def _fichier_config():
    base = os.environ.get("APPDATA") if sys.platform.startswith("win") else None
    base = base or os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "GreasED", "reglages.json")


def langue_systeme():
    """« fr » si Windows (ou le système) est en français, sinon « en »."""
    try:
        if sys.platform.startswith("win"):
            import ctypes
            code = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
            return "fr" if code == 0x0C else "en"
        nom = (locale.getlocale()[0] or os.environ.get("LANG", "")).lower()
        return "fr" if nom.startswith("fr") else "en"
    except Exception:
        return "fr"


def _langue_initiale():
    force = os.environ.get("GREASED_LANGUE")
    if force in ("fr", "en"):
        return force
    try:
        with open(_fichier_config(), encoding="utf-8") as f:
            choix = json.load(f).get("langue")
        if choix in ("fr", "en"):
            return choix
    except (OSError, ValueError):
        pass
    return langue_systeme()


LANGUE = _langue_initiale()
_EN = {}
if LANGUE == "en":
    try:
        from .traductions_en import EN as _EN
    except ImportError:
        _EN = {}


def _(texte):
    if LANGUE == "en":
        return _EN.get(texte, texte)
    return texte


def _f(modele, *valeurs):
    return _(modele).format(*valeurs)


def nombre(x, decimales=1):
    """Nombre décimal à la française (virgule) ou à l'anglaise (point)."""
    s = f"{x:.{decimales}f}"
    return s if LANGUE == "en" else s.replace(".", ",")


MOIS_EN = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def date_lisible(iso, courte=False):
    """« 2026-12-03 » → « 03/12/2026 » (ou « 03/12 ») en français, « Dec 3, 2026 » (ou « Dec 3 ») en
    anglais : jamais de 03/12 ambigu pour un lecteur américain. Une date déjà formatée passe telle quelle."""
    try:
        a, m, j = (int(x) for x in iso.split("-"))
    except (ValueError, AttributeError):
        return iso
    if LANGUE == "en":
        return f"{MOIS_EN[m - 1]} {j}" + ("" if courte else f", {a}")
    return f"{j:02d}/{m:02d}" + ("" if courte else f"/{a}")

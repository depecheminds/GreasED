"""Lance GreasED. Double-cliquez sur ce fichier (Windows) ou exécutez : python3 lancer_greased.pyw

En cas d'erreur au démarrage, le détail est affiché dans une fenêtre et enregistré
dans le fichier « greased-erreur.txt » à côté de ce lanceur.
"""
import os
import sys
import traceback

DOSSIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, DOSSIER)


def signaler(texte):
    try:
        with open(os.path.join(DOSSIER, "greased-erreur.txt"), "w", encoding="utf-8") as f:
            f.write(texte)
    except OSError:
        pass
    if sys.platform.startswith("win"):
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, texte[-1500:], "GreasED — erreur au démarrage", 0x10)
            return
        except Exception:
            pass
    try:
        print(texte, file=sys.stderr)
    except Exception:
        pass


def main():
    if sys.version_info < (3, 8):
        signaler("GreasED nécessite Python 3.8 ou plus récent.\nVersion utilisée : " + sys.version)
        return
    try:
        import tkinter  # noqa: F401
    except ImportError:
        signaler("Le module Tkinter est absent de ce Python (" + sys.executable + ").\n\n"
                 "Installez Python depuis https://www.python.org/downloads/ en laissant cochée "
                 "l'option « tcl/tk and IDLE ».")
        return
    try:
        from greased.interface import lancer
        lancer()
    except Exception:
        signaler("GreasED n'a pas pu démarrer.\n\nPython : " + sys.executable + " (" +
                 sys.version.split()[0] + ")\n\n" + traceback.format_exc())


if __name__ == "__main__":
    main()

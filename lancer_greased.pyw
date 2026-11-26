"""Lance GreasED. Double-cliquez sur ce fichier (Windows) ou exécutez : python3 lancer_greased.pyw"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from greased.interface import lancer  # noqa: E402

if __name__ == "__main__":
    lancer()

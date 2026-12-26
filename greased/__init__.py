"""GreasED — interface graphique en français pour les outils Greaseweazle."""

VERSION = "0.25.0"
VERSION_GW_REFERENCE = "1.23"

# Clé publique d'UpdatED (dépôt public depecheminds/UpdatED, cles/updated.pub) : seules les versions
# signées avec la clé secrète correspondante, qui ne quitte jamais l'ordinateur de l'éditeur, sont installées.
CLE_UPDATED = "d9cbfadf774c9c84cf8f0d21cb9f3bd3d7301f5b24166c360f87d69d2aa1176a"

# Remplie par la construction GitHub Actions pour les exécutables de test (branche ≠ main) :
# identifiant court du commit, pour distinguer deux exécutables d'essai qui portent le même VERSION.
BUILD = ""

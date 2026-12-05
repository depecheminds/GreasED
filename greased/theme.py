"""Apparence de GreasED : thème « Disquette ».

La colonne de gauche est la coque d'une disquette (plastique anthracite, volet métallique),
les pages sont son étiquette (papier crème, bande de couleur), et l'afficheur LCD du haut
rappelle la façade des lecteurs et des échantillonneurs. Toutes les couleurs de l'interface
viennent d'ici : changer d'apparence, c'est changer ce fichier.
"""

# -- Coque (colonne de gauche, bandeau) ------------------------------------------------------
COQUE = "#2a2e35"             # plastique de la disquette
COQUE_SOMBRE = "#1d2026"      # bandeau du haut et fond autour de l'étiquette
COQUE_SURVOL = "#343943"
COQUE_LIGNE = "#3a3f48"       # filets de séparation
COQUE_CADRE = "#4a505b"
COQUE_TEXTE = "#c9ced6"
COQUE_TEXTE_PALE = "#8a919c"
COQUE_TEXTE_DISCRET = "#6c727c"
METAL_CLAIR = "#dde1e6"       # volet métallique (dégradé)
METAL_SOMBRE = "#9aa1ab"

# -- Étiquette (pages) -------------------------------------------------------------------------
ETIQUETTE = "#fbf8f1"         # papier crème
ENCRE = "#22252b"
ENCRE_DOUCE = "#3d3a34"
GRIS = "#6b6458"              # texte d'aide, chaud pour aller avec le papier
BORD = "#e2dccd"
BOUTON = "#f1ece1"
BOUTON_SURVOL = "#e6dfcf"
BOUTON_APPUI = "#d9d0bd"
ENCART = "#fff1e3"            # encadrés mis en avant (« Commencez par là », favoris)
ENCART_BORD = "#f6c9a0"

# -- Couleurs d'accent : celles des étiquettes de disquettes d'époque -----------------------
ORANGE = "#ff7a1a"            # remplissages : page active, bouton principal, progression
ORANGE_SURVOL = "#f06a0c"
ORANGE_PALE = "#ffb27a"
ACCENT = "#c2540a"            # texte et petits éléments sur papier (orange foncé, lisible)
BLEU = "#1f9ac9"
JAUNE = "#f4c430"
BANDE = (ORANGE, BLEU, JAUNE)  # bande de couleur en haut de l'étiquette
SUR_ORANGE = "#1b1206"        # texte posé sur l'orange

# -- États (inchangés : vert, orange, rouge restent universels) ---------------------------
DANGER = "#dc2626"
DANGER_SURVOL = "#b91c1c"
CONSOLE = "#0b1220"           # journal façon terminal

# -- Afficheur LCD : couleur du rétroéclairage selon l'état --------------------------------
LCD = {
    "ok": ("#9fb36a", "#1d2410"),       # vert-jaune classique
    "attente": ("#d9b44a", "#2a1f05"),  # ambre
    "erreur": ("#d98a6a", "#2a0f05"),   # rouge orangé
}
LCD_CADRE = "#0b0c0d"

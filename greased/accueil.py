"""Écran d'accueil : « par où je commence ? ».

Six grandes cartes qui mènent chacune directement à une action. Un débutant sait où cliquer ;
un habitué décoche « Afficher au démarrage » et retombe sur sa page habituelle.
"""
import tkinter as tk
from tkinter import ttk

from . import icones
from . import theme as T
from .langue import _


def cartes(app):
    """(icône — clé de icones.ACCUEIL —, couleur, titre, explication, action) — l'action est appelée au clic."""
    return [
        ("sauvegarder", T.ORANGE, _("Sauvegarder une disquette"),
         _("Copier une disquette dans un fichier image, pour la garder ou l'utiliser dans un émulateur."),
         lambda: app._choisir_page(0)),
        ("ecrire", T.BLEU, _("Écrire une image"),
         _("Recréer une disquette à partir d'un fichier image (.adf, .st, .img, .hfe…)."),
         lambda: app._choisir_page(1)),
        ("dupliquer", "#b8860b", _("Dupliquer une disquette"),
         _("Copier une disquette sur une autre, pas à pas, avec vérification de la copie."),
         app.dupliquer_disquette),
        ("bilan", "#16a34a", _("Bilan de santé du lecteur"),
         _("Une minute, sans rien écrire : vert, orange ou rouge, et quoi faire en clair."),
         lambda: (app._choisir_page(3), app.racine.after(150, app.bilan_lecteur))),
        ("branchement", T.ACCENT, _("Premier branchement"),
         _("Vérifier l'appareil et le lecteur, voir le schéma de branchement."),
         lambda: app._choisir_page(5)),
        ("aide", T.GRIS, _("Aide et dépannage"),
         _("Le journal, les explications des messages d'erreur et les solutions."),
         lambda: app._choisir_page(4)),
    ]


def construire(app, page):
    """Remplit la page d'accueil (page = cadre intérieur de la page)."""
    P = app.police
    grille = tk.Frame(page, background=T.ETIQUETTE)
    grille.pack(fill="x", pady=(4, 10))
    for col in range(3):
        grille.columnconfigure(col, weight=1, uniform="carte")
    for n, (icone, couleur, titre, aide, action) in enumerate(cartes(app)):
        carte = tk.Frame(grille, background="white", highlightthickness=1, highlightbackground=T.BORD,
                         cursor="hand2", padx=16, pady=14)
        carte.grid(row=n // 3, column=n % 3, sticky="nsew", padx=6, pady=6)
        # images plutôt que symboles Unicode : sous Windows, ⤓ ⤒ ⧉ manquent en gras et s'affichaient en « ? »
        image = tk.PhotoImage(master=carte, data=icones.ACCUEIL[icone])
        app._images_accueil = getattr(app, "_images_accueil", []) + [image]
        ico = tk.Label(carte, image=image, bg="white", anchor="w")
        ico.pack(anchor="w")
        tit = tk.Label(carte, text=titre, font=(P, 12, "bold"), fg=T.ENCRE, bg="white", anchor="w",
                       justify="left", wraplength=230)
        tit.pack(anchor="w", pady=(4, 2), fill="x")
        txt = tk.Label(carte, text=aide, font=(P, 9), fg=T.GRIS, bg="white", anchor="w", justify="left",
                       wraplength=230)
        txt.pack(anchor="w", fill="x")
        morceaux = (carte, ico, tit, txt)

        def survol(_e, m=morceaux, dedans=True):
            for w in m:
                w.configure(background=T.ENCART if dedans else "white")
            m[0].configure(highlightbackground=T.ORANGE if dedans else T.BORD)
        for w in morceaux:
            w.bind("<Button-1>", lambda e, a=action: app.racine.after_idle(a))
            w.bind("<Enter>", survol)
            w.bind("<Leave>", lambda e, s=survol: s(e, dedans=False))
        # la largeur du texte suit celle de la carte
        carte.bind("<Configure>", lambda e, t=(tit, txt): [x.configure(wraplength=max(e.width - 36, 120))
                                                           for x in t], add="+")

    pied = tk.Frame(page, background=T.ETIQUETTE)
    pied.pack(fill="x", pady=(6, 0))
    app.var_accueil = tk.BooleanVar(value=app.config.get("accueil_au_demarrage", True))

    def memoriser():
        app.config["accueil_au_demarrage"] = app.var_accueil.get()
        from . import execution
        execution.enregistrer_config(app.config)
    ttk.Checkbutton(pied, text=_("Afficher cet écran au démarrage"), variable=app.var_accueil,
                    command=memoriser).pack(side="left", padx=6)
    ttk.Label(pied, text=_("Vous le retrouvez à tout moment en haut de la colonne de gauche."),
              style="Aide.TLabel").pack(side="left", padx=10)

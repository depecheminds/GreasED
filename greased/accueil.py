"""Écran d'accueil : « par où je commence ? ».

Six grandes cartes qui mènent chacune directement à une action. Un débutant sait où cliquer ;
un habitué décoche « Afficher au démarrage » et retombe sur sa page habituelle.
"""
import tkinter as tk
from tkinter import ttk

from . import icones
from . import theme as T
from .langue import _, _f
from .composants import PAGE_ECRIRE, PAGE_JOURNAL, PAGE_LECTEURS, PAGE_LIRE, PAGE_VERIFICATION


def cartes(app):
    """(icône — clé de icones.ACCUEIL —, couleur, titre, explication, action) — l'action est appelée au clic."""
    return [
        ("sauvegarder", T.ORANGE, _("Lire une disquette"),
         _("La sauvegarder dans un fichier image, pour la garder ou l'utiliser dans un émulateur."),
         lambda: app._choisir_page(PAGE_LIRE)),
        ("ecrire", T.BLEU, _("Écrire une disquette"),
         _("Recréer une disquette à partir d'un fichier image (.adf, .st, .img, .hfe, .2mg, .zip…)."),
         lambda: app._choisir_page(PAGE_ECRIRE)),
        ("dupliquer", "#b8860b", _("Dupliquer une disquette"),
         _("Copier une disquette sur une autre, pas à pas, avec vérification de la copie."),
         app.dupliquer_disquette),
        ("bilan", "#16a34a", _("Bilan de santé du lecteur"),
         _("Une minute, sans rien écrire : vert, orange ou rouge, et quoi faire en clair."),
         lambda: (app._choisir_page(PAGE_LECTEURS), app.racine.after(150, app.bilan_lecteur))),
        ("branchement", T.ACCENT, _("Vérifier l'installation"),
         _("Premier branchement : contrôler l'appareil et le lecteur, voir le schéma de branchement."),
         lambda: app._choisir_page(PAGE_VERIFICATION)),
        ("aide", T.GRIS, _("Journal et aide"),
         _("Aide et dépannage : les explications des messages d'erreur et les solutions."),
         lambda: app._choisir_page(PAGE_JOURNAL)),
    ]


def construire(app, page):
    """Remplit la page d'accueil (page = cadre intérieur de la page)."""
    P = app.police
    # choix du lecteur, bien visible : toutes les cartes travaillent avec le lecteur choisi ici
    app._cadre_lecteur_accueil = tk.Frame(page, background=T.ETIQUETTE)
    app._cadre_lecteur_accueil.pack(fill="x", padx=6, pady=(2, 4))
    maj_lecteurs(app)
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
        def replier(e, t=(tit, txt)):
            from .composants import doit_rereplier
            largeur = max(e.width - 36, 120)
            for x in t:
                if doit_rereplier(int(str(x.cget("wraplength")) or 0), largeur):
                    x.configure(wraplength=largeur)
        carte.bind("<Configure>", replier, add="+")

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


def maj_lecteurs(app):
    """Ligne « Lecteur utilisé : [A …] [B …] » en haut de l'accueil (redessinée quand les lecteurs changent)."""
    cadre = getattr(app, "_cadre_lecteur_accueil", None)
    if cadre is None or not cadre.winfo_exists():
        return
    for w in cadre.winfo_children():
        w.destroy()
    P = app.police
    presents = [c for c in app.ORDRE_LECTEURS
                if c in getattr(app, "lecteurs", {}) and app.lecteurs[c]["etat"] != "absent"]
    courant = app.config.get("drive") or "A"
    ligne = tk.Frame(cadre, background=T.ETIQUETTE)
    ligne.pack(fill="x")
    tk.Label(ligne, text=_("Lecteur utilisé :"), font=(P, 10, "bold"), fg=T.ENCRE, bg=T.ETIQUETTE).pack(side="left")
    # « Mes lecteurs » visible dès l'accueil, à côté des lecteurs (introuvable sinon, 12/12/2026)
    from .composants import image_bouton
    app._icone_mes_lecteurs = image_bouton("lecteur", ligne)      # même icône que les boutons « Mes lecteurs »
    mes = tk.Label(ligne, text="  " + _("Mes lecteurs…"), image=app._icone_mes_lecteurs, compound="left",
                   font=(P, 10), fg=T.ENCRE, bg="white", padx=12, pady=5, cursor="hand2", highlightthickness=1, highlightbackground=T.ORANGE)
    mes.pack(side="right")
    mes.bind("<Button-1>", lambda e: app._choisir_page(PAGE_LECTEURS))
    if not presents:
        tk.Label(ligne, text=_f("{0} (aucun lecteur détecté pour l'instant : « Vérifier l'installation »)",
                                courant), font=(P, 9), fg=T.GRIS, bg=T.ETIQUETTE).pack(side="left", padx=8)
        return
    for code in presents:
        actif = code == courant
        texte = _f("Lecteur {0}", code)
        desc = app._description_lecteur(app.lecteurs[code], code).split("\n")[0]
        nom = str(app.config.get("nom_lecteur", {}).get(code) or "")
        if nom:
            texte += " — " + nom
        elif desc:
            texte += " — " + desc
        b = tk.Label(ligne, text=("●  " if actif else "○  ") + texte, font=(P, 10, "bold" if actif else "normal"),
                     fg=T.SUR_ORANGE if actif else T.ENCRE, bg=T.ORANGE if actif else "white",
                     padx=12, pady=5, cursor="hand2", highlightthickness=1,
                     highlightbackground=T.ORANGE if actif else T.BORD)
        b.pack(side="left", padx=(8, 0))
        b.bind("<Button-1>", lambda e, c=code: app.racine.after_idle(app.utiliser_lecteur, c))
    if len(presents) > 1:
        tk.Label(cadre, text=_("Cliquez pour changer : les tâches ci-dessous utiliseront ce lecteur."),
                 font=(P, 9), fg=T.GRIS, bg=T.ETIQUETTE).pack(anchor="w", pady=(3, 0))

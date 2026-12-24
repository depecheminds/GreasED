"""Constantes d'affichage et petits composants réutilisables de l'interface (découpés de interface.py, 0.25)."""

from .langue import _, _f
import os
import math
import tkinter as tk
from tkinter import ttk
from . import (bilan_lecteur, profils_perso, formats, machines, schemas)
from . import theme as T


TITRE = _("GreasED — interface pour Greaseweazle")

# Palette : thème « Disquette » (voir theme.py)
FOND = T.COQUE_SOMBRE
PIED = "#f4efe3"          # pied de page (boutons d'action), un ton sous l'étiquette
CARTE = T.ETIQUETTE
ENCRE = T.ENCRE
GRIS = T.GRIS
BORD = T.BORD
ACCENT = T.ACCENT
DANGER = T.DANGER
DANGER_SURVOL = T.DANGER_SURVOL
BANDEAU = T.COQUE_SOMBRE
LATERAL = T.COQUE
LATERAL_ACTIF = T.ORANGE
CONSOLE = T.CONSOLE

# Couleurs du journal, façon terminal
COULEURS = {"info": "#cbd5e1", "ok": "#4ade80", "alerte": "#fbbf24", "erreur": "#f87171",
            "commande": "#93c5fd", "titre": "#ffffff"}

PAGES = [
    ("⤓", _("Lire une disquette")),
    ("⤒", _("Écrire une disquette")),
    ("⇄", _("Convertir une image")),
    ("⚙", "Greaseweazle"),          # nom court dans la barre (coupé sinon, 15/12) ; titre de la page : « Appareil Greaseweazle »
    ("☰", _("Journal et aide")),
    ("✔", _("Vérifier l'installation")),
    ("⌂", _("Accueil")),
    ("☷", _("Ma collection")),
    ("⏏", _("Lecteurs")),
]
PAGE_LIRE, PAGE_ECRIRE, PAGE_CONVERTIR, PAGE_APPAREIL, PAGE_JOURNAL = 0, 1, 2, 3, 4
PAGE_VERIFICATION = 5
PAGE_ACCUEIL = 6
PAGE_COLLECTION = 7
PAGE_LECTEURS = 8
# le catalogue d'outils (sans tkinter) reprend ces numéros : ils doivent rester d'accord
from . import outils as _outils  # noqa: E402
assert (_outils.LIRE, _outils.ECRIRE, _outils.CONVERTIR, _outils.APPAREIL, _outils.VERIFICATION, _outils.LECTEURS) == \
    (PAGE_LIRE, PAGE_ECRIRE, PAGE_CONVERTIR, PAGE_APPAREIL, PAGE_VERIFICATION, PAGE_LECTEURS)
# Icône dessinée de chaque page dans la barre latérale (clé de icones.NAVIGATION)
ICONES_NAVIGATION = {PAGE_ACCUEIL: "accueil", PAGE_VERIFICATION: "verifier", PAGE_LIRE: "lire",
                     PAGE_ECRIRE: "ecrire", PAGE_CONVERTIR: "convertir", PAGE_COLLECTION: "collection",
                     PAGE_LECTEURS: "lecteurs", PAGE_APPAREIL: "appareil", PAGE_JOURNAL: "journal"}
# Ordre d'affichage dans la barre latérale : une page par objet réel (0.25). Un texte est un titre de groupe,
# None un trait de séparation. Règle pour une nouvelle fonction : « elle agit sur quoi ? »
ORDRE_NAVIGATION = [PAGE_ACCUEIL, PAGE_VERIFICATION,
                    _("Disquettes et images"), PAGE_LIRE, PAGE_ECRIRE, PAGE_CONVERTIR, PAGE_COLLECTION,
                    _("Matériel"), PAGE_LECTEURS, PAGE_APPAREIL,
                    None, PAGE_JOURNAL]


# --- Petits composants réutilisables ---------------------------------------------

class CadreDefilant(ttk.Frame):
    """Cadre avec barre de défilement verticale (pour les onglets longs)."""

    def __init__(self, parent):
        super().__init__(parent)
        self.canvas = tk.Canvas(self, highlightthickness=0, borderwidth=0, background=CARTE)
        self.barre = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.interieur = ttk.Frame(self.canvas, padding=(22, 14, 22, 16))
        self._id = self.canvas.create_window((0, 0), window=self.interieur, anchor="nw")
        self.canvas.configure(yscrollcommand=self._defilement, yscrollincrement=24)
        self.canvas.pack(side="left", fill="both", expand=True)
        self._barre_visible = False
        self._pied = None
        # Le contenu suit la largeur de la fenêtre ; la zone de défilement suit sa hauteur.
        self.interieur.bind("<Configure>", lambda e: (self.canvas.configure(
            scrollregion=self.canvas.bbox("all")), self._planifier_verification()))
        self.canvas.bind("<Configure>", lambda e: (self.canvas.itemconfigure(self._id, width=e.width),
                                                   self._planifier_verification()))

    def _planifier_verification(self):
        if not getattr(self, "_verif_prevue", False):
            self._verif_prevue = True
            self.after_idle(self._verifier_barre)

    def _verifier_barre(self):
        self._verif_prevue = False
        visible = self.canvas.winfo_height()
        contenu = self.interieur.winfo_reqheight()
        if visible > 1:
            self._afficher_barre(contenu > visible + 1)
            if contenu <= visible + 1:
                self.canvas.yview_moveto(0)

    def _defilement(self, haut, bas):
        """La barre de défilement n'apparaît que si la page dépasse la hauteur visible."""
        self.barre.set(haut, bas)
        self._planifier_verification()

    def _afficher_barre(self, utile):
        if utile != self._barre_visible:
            self._barre_visible = utile
            if utile:
                self.barre.pack(side="right", fill="y", before=self.canvas)
            else:
                self.barre.pack_forget()

    def pied(self):
        """Barre d'action fixe en bas de la page, hors de la zone qui défile :
        (cadre pour les boutons, étiquette de résumé à gauche)."""
        if self._pied is None:
            self._pied = tk.Frame(self, background=PIED, highlightthickness=0)
            self._pied.pack(side="bottom", fill="x", before=self.canvas)
            tk.Frame(self._pied, background=BORD, height=1).pack(side="top", fill="x")
            interieur = tk.Frame(self._pied, background=PIED)
            interieur.pack(fill="x", padx=22, pady=10)
            self.pied_boutons = tk.Frame(interieur, background=PIED)
            self.pied_boutons.pack(side="right")
            self.pied_resume = tk.Label(interieur, text="", background=PIED, foreground=GRIS,
                                        anchor="w", justify="left")
            self.pied_resume.pack(side="left", fill="x", expand=True, padx=(0, 16))
            replier_auto(self.pied_resume)
        return self.pied_boutons, self.pied_resume

    def defiler(self, pas):
        haut, bas = self.canvas.yview()
        if haut <= 0 and bas >= 1:
            return  # tout est déjà visible
        self.canvas.yview_scroll(pas, "units")


def doit_rereplier(actuelle, nouvelle):
    """Faut-il changer la largeur de repli d'un texte ? On rétrécit tout de suite, mais on n'élargit que pour
    un vrai gain : sinon l'apparition puis la disparition de la barre de défilement (≈ 17 px) fait osciller
    la mise en page sans fin, et le texte « vibre » (constaté sous Windows le 5/12/2026)."""
    if nouvelle < actuelle:
        return actuelle - nouvelle > 2
    return nouvelle - actuelle > 24


def replier_auto(widget, marge=10, mini=200):
    """La largeur de repli d'un texte suit celle de son widget, sans oscillation (voir doit_rereplier)."""
    def ajuster(e):
        largeur = max(e.width - marge, mini)
        if doit_rereplier(int(str(widget.cget("wraplength")) or 0), largeur):
            widget.configure(wraplength=largeur)
    widget.bind("<Configure>", ajuster, add="+")


def explication(parent, texte, **kw):
    """Texte d'aide gris qui se replie à la largeur disponible."""
    # largeur de repli initiale raisonnable : sans elle, chaque texte demande d'abord toute sa longueur
    # sur une ligne, et la mise en page de toutes les pages se recalcule en cascade au démarrage (lent).
    kw.setdefault("wraplength", 640)
    lab = ttk.Label(parent, text=texte, style="Aide.TLabel", justify="left", **kw)

    def ajuster(e):
        largeur = max(e.width - 10, 200)
        if doit_rereplier(int(str(lab.cget("wraplength")) or 0), largeur):
            lab.configure(wraplength=largeur)
    lab.bind("<Configure>", ajuster)
    return lab


def aide_repliable(parent, question, texte):
    """Lien « ⓘ question » qui affiche ou masque une explication détaillée."""
    cadre = ttk.Frame(parent)
    lien = ttk.Label(cadre, text="ⓘ  " + question, style="Lien.TLabel", cursor="hand2")
    lien.pack(anchor="w")
    corps = explication(cadre, texte)
    ouvert = [False]

    def basculer(_e=None):
        ouvert[0] = not ouvert[0]
        if ouvert[0]:
            corps.pack(fill="x", padx=(22, 0), pady=(2, 2))
            lien.configure(text="▾  " + question)
        else:
            corps.pack_forget()
            lien.configure(text="ⓘ  " + question)
    lien.bind("<Button-1>", basculer)
    return cadre


def schema_repliable(parent, question, lecteur_actif=None):
    """Lien « ⓘ question » qui affiche ou masque le schéma de branchement."""
    cadre = ttk.Frame(parent)
    lien = ttk.Label(cadre, text="ⓘ  " + question, style="Lien.TLabel", cursor="hand2")
    lien.pack(anchor="w")
    corps = schemas.SchemaNappe(cadre, lecteur_actif=lecteur_actif)
    ouvert = [False]

    def basculer(_e=None):
        ouvert[0] = not ouvert[0]
        if ouvert[0]:
            corps.pack(anchor="w", padx=(22, 0), pady=(6, 4))
            lien.configure(text="▾  " + question)
        else:
            corps.pack_forget()
            lien.configure(text="ⓘ  " + question)
    lien.bind("<Button-1>", basculer)
    return cadre


# -- Boutons avec icône dessinée (15/12/2026) -------------------------------------------------------------
# Les boutons mélangeaient symboles Unicode et emojis Windows, chacun dans son style. Un texte qui commence
# par l'un de ces symboles reçoit l'icône dessinée de la même famille que la barre latérale ; le symbole est
# retiré du texte affiché (il reste dans les textes à traduire, qui ne changent pas).
GLYPHES_ICONES = {"⟳": "exercer", "↺": "reinit", "↔": "balayer", "⏱": "chrono", "🔍": "loupe", "◉": "loupe",
                  "◎": "cible", "🐢": "tortue", "✚": "bilan", "✎": "crayon", "✉": "enveloppe", "↗": "dossier",
                  "■": "arreter", "📋": "presse_papiers", "🏷": "etiquette", "🗂": "fiches", "⤒": "ecrire",
                  "⤓": "lire", "✔": "verifier", "⇄": "convertir", "⏏": "lecteur"}
_IMAGES_BOUTONS = {}


def image_bouton(nom, maitre, pastille=False):
    from . import icones
    cle = (nom, pastille, str(maitre.winfo_toplevel().tk))
    if cle not in _IMAGES_BOUTONS:
        donnees = (icones.BOUTONS_PASTILLE if pastille else icones.BOUTONS)[nom]
        _IMAGES_BOUTONS[cle] = tk.PhotoImage(master=maitre, data=donnees)
    return _IMAGES_BOUTONS[cle]


def sans_glyphe(texte):
    """(texte sans son symbole de tête, nom de l'icône) ; (texte, None) s'il n'y en a pas."""
    for g, nom in GLYPHES_ICONES.items():
        if texte.startswith(g):
            return texte[len(g):].lstrip(" \ufe0f"), nom
    if texte[:1] in "▸▾":                      # triangle d'affichage : remplacé par l'icône du bouton
        return texte[1:].lstrip(), None
    return texte, None


class Bouton(ttk.Button):
    """ttk.Button dont le symbole de tête est remplacé par une icône dessinée ; icone= pour l'imposer."""
    def __init__(self, parent, text="", icone=None, **kw):
        texte, auto = sans_glyphe(text or "")
        icone = icone or auto
        if icone:
            # sur un bouton orange ou rouge, l'icône est posée sur une pastille claire (sinon elle disparaît)
            fonce = any(m in str(kw.get("style", "")) for m in ("Primaire", "Danger"))
            kw.setdefault("image", image_bouton(icone, parent, pastille=fonce))
            kw.setdefault("compound", "left")
            texte = " " + texte
        super().__init__(parent, text=texte, **kw)


def etape(parent, numero, titre):
    """Cadre d'une étape. numero=None : section d'une page « boîte à outils » (Greaseweazle, Lecteurs), dont
    les parties ne s'enchaînent pas ; les numéros y faisaient croire à un ordre à suivre (24/12/2026)."""
    texte = f"  {titre}  " if numero is None else f"  {numero}  ·  {titre}  "
    cadre = ttk.LabelFrame(parent, text=texte, padding=(14, 8, 14, 10),
                           style="Carte.TLabelframe")
    cadre.pack(fill="x", pady=(0, 10))
    cadre.columnconfigure(1, weight=1)
    return cadre


class SelecteurProfil(ttk.Frame):
    """Choix du profil en deux temps : ordinateur d'origine, puis format de disquette,
    avec une fiche explicative. Émet <<ComboboxSelected>> quand le choix change."""

    def __init__(self, parent):
        super().__init__(parent)
        self.columnconfigure(1, weight=1)
        self.disponibles_gw = []
        self._formats = []  # [(profil, libellé)]
        ttk.Label(self, text=_("Ordinateur d'origine :")).grid(row=0, column=0, sticky="w", padx=(0, 8), pady=2)
        self.cb_famille = ttk.Combobox(self, state="readonly", height=20,
                                       values=[nom for _ign, nom, _ign in machines.FAMILLES])
        self.cb_famille.grid(row=0, column=1, sticky="we", pady=2)
        ttk.Label(self, text=_("Format de la disquette :")).grid(row=1, column=0, sticky="w", padx=(0, 8), pady=2)
        self.cb_format = ttk.Combobox(self, state="readonly", height=20)
        self.cb_format.grid(row=1, column=1, sticky="we", pady=2)
        cadre = tk.Frame(self, background=T.ENCART, highlightthickness=1, highlightbackground=T.ENCART_BORD)
        cadre.grid(row=2, column=0, columnspan=2, sticky="we", pady=(8, 0))
        cadre.columnconfigure(1, weight=1)
        self._fiche = []
        for i, titre in enumerate((_("Machines"), _("Disquette"), _("Organisation"), _("Repère"), _("Fichier conseillé"))):
            tk.Label(cadre, text=titre, bg=T.ENCART, fg=T.ACCENT, font=("TkDefaultFont", 9, "bold"),
                     anchor="nw").grid(row=i, column=0, sticky="nw", padx=(12, 10), pady=(6 if i == 0 else 1, 1))
            val = tk.Label(cadre, text="", bg=T.ENCART, fg=ENCRE, anchor="w", justify="left")
            val.grid(row=i, column=1, sticky="we", padx=(0, 12), pady=(6 if i == 0 else 1, 1 if i < 4 else 8))
            replier_auto(val)
            self._fiche.append(val)
        self.cb_famille.bind("<<ComboboxSelected>>", lambda e: self._famille_choisie())
        self.cb_format.bind("<<ComboboxSelected>>", lambda e: self._format_choisi())
        self.set(machines.FAMILLES[0][2][0][0])

    # -- données ---------------------------------------------------------------
    def disponibles(self, liste):
        """Liste des profils proposés par la version de gw installée (vide = inconnue)."""
        actuel = self.get()
        self.disponibles_gw = list(liste)
        self.cb_famille.configure(values=[nom for _ign, nom, _ign in machines.FAMILLES])
        if actuel and not self._existe(actuel):
            actuel = machines.FAMILLES[0][2][0][0]
        self.set(actuel if actuel is not None else "")

    def _existe(self, profil):
        if profils_perso.est_perso(profil):
            return profil in machines.PAR_PROFIL
        return not profil or not self.disponibles_gw or profil in self.disponibles_gw

    def _fid(self):
        i = self.cb_famille.current()
        return machines.FAMILLES[i][0] if i >= 0 else machines.INCONNU

    def _remplir_formats(self, fid):
        if fid == machines.TOUS:
            tous = self.disponibles_gw or formats.tous_les_profils_connus()
            self._formats = []
            self._entrees = []
            for p in sorted(tous):
                e = machines.entree(p)
                self._formats.append((p, f"{p}  —  {e[1]}" if e else p))
        else:
            self._entrees = [e for e in machines.famille(fid)[2] if self._existe(e[0])]
            self._formats = [(e[0], e[1]) for e in self._entrees]
        self.cb_format.configure(values=[lib for _ign, lib in self._formats])

    # -- interface -------------------------------------------------------------
    def get(self):
        i = self.cb_format.current()
        if i < 0 or i >= len(self._formats):
            return None
        return self._formats[i][0]

    def set(self, profil):
        fid = machines.famille_de(profil)
        if profil and not self._existe(profil):
            fid = machines.TOUS
        idx = [f[0] for f in machines.FAMILLES].index(fid)
        self.cb_famille.current(idx)
        self._remplir_formats(fid)
        noms = [p for p, _ign in self._formats]
        if profil in noms:
            self.cb_format.current(noms.index(profil))
        elif self._formats:
            self.cb_format.current(0)
        self._maj_fiche()

    def etat(self):
        """(famille, profil, libellé) : de quoi retrouver exactement l'entrée choisie."""
        return self._fid(), self.get(), self.cb_format.get()

    def restaurer(self, fid, profil, libelle=""):
        fams = [f[0] for f in machines.FAMILLES]
        if fid not in fams:
            return self.set(profil)
        self.cb_famille.current(fams.index(fid))
        self._remplir_formats(fid)
        k = next((i for i, (p_, l) in enumerate(self._formats) if p_ == profil and l == libelle), None)
        if k is None:
            k = next((i for i, (p_, _l) in enumerate(self._formats) if p_ == profil), None)
        if k is None:
            return self.set(profil)
        self.cb_format.current(k)
        self._maj_fiche()
        self.event_generate("<<ComboboxSelected>>")

    def _famille_choisie(self):
        self._remplir_formats(self._fid())
        if self._formats:
            self.cb_format.current(0)
        else:
            self.cb_format.set("")
        self._maj_fiche()
        self.event_generate("<<ComboboxSelected>>")

    def _format_choisi(self):
        self._maj_fiche()
        self.event_generate("<<ComboboxSelected>>")

    def _entree_courante(self, p):
        """Fiche du profil dans la famille affichée (un même profil peut servir à plusieurs machines,
        parfois dans la même famille : on prend alors l'entrée réellement sélectionnée)."""
        i = self.cb_format.current()
        entrees = getattr(self, "_entrees", [])
        if 0 <= i < len(entrees) and entrees[i][0] == p:
            return entrees[i]
        fam = machines.famille(self._fid())
        if fam:
            for e in fam[2]:
                if e[0] == p:
                    return e
        return machines.entree(p)

    def _maj_fiche(self):
        p = self.get()
        e = self._entree_courante(p) if p is not None else None
        machines_txt = (e[2] if e else "") or "—"
        disquette = (e[3] if e else "") or formats.disquette_auto(p) or "—"
        orga = formats.organisation(p) if p else None
        if p == "":
            orga = _("aucune : le signal est enregistré tel quel")
        elif p == "ibm.scan":
            orga = _("détectée automatiquement, piste par piste")
        if orga and p:
            orga += _f('   (profil gw « {0} »)', profils_perso.nom_gw(p))
        repere = (e[4] if e else "") or "—"
        if p and not self._existe(p):
            repere = _("⚠ Ce profil n'existe pas dans la version de gw installée.")
        valeurs = [machines_txt, disquette, orga or "—", repere,
                   (e[5] if e else machines.extension_conseillee(p)) if p is not None else "—"]
        for w, v in zip(self._fiche, valeurs):
            w.configure(text=v)


def ouvrir_dossier(dossier):
    import subprocess
    import sys
    try:
        if sys.platform.startswith("win"):
            os.startfile(dossier)  # noqa: S606
        elif sys.platform == "darwin":
            subprocess.Popen(["open", dossier])
        else:
            subprocess.Popen(["xdg-open", dossier])
    except OSError:
        pass


def placer(fen, parent, haut=3):
    """Toutes les fenêtres s'ouvrent au même endroit (demande du 17/12/2026 : « Fabriquer une image de test »
    s'ouvrait dans le coin supérieur gauche) : centrées en largeur sur la fenêtre d'où elles viennent, au tiers
    de sa hauteur, et jamais hors de l'écran. haut=5 : plus haut, pour laisser voir le journal (bilan en direct)."""
    fen.update_idletasks()
    p = parent.winfo_toplevel()
    w = max(fen.winfo_width(), fen.winfo_reqwidth())
    h = max(fen.winfo_height(), fen.winfo_reqheight())
    x = p.winfo_rootx() + (p.winfo_width() - w) // 2
    y = p.winfo_rooty() + max((p.winfo_height() - h) // haut, 0)
    x = max(0, min(x, fen.winfo_screenwidth() - w))
    y = max(0, min(y, fen.winfo_screenheight() - h - 50))
    fen.geometry(f"+{x}+{y}")


class FenetreBilan(tk.Toplevel):
    """Compte rendu du bilan : un feu par point, une phrase, et quoi faire si besoin."""
    COULEURS = {"ok": "#16a34a", "alerte": "#f59e0b", "erreur": "#dc2626", "non_teste": "#94a3b8",
                "info": "#2563eb"}

    def __init__(self, parent, lecteur, date, points, titre=None, entete=None, synthese=None, rapport=None):
        """titre, entete, synthese (niveau, phrase) et rapport (texte copiable) : pour réutiliser la fenêtre
        ailleurs que dans le bilan de santé (assistant de duplication)."""
        super().__init__(parent, background=CARTE)
        self.title(titre or _("Bilan de santé du lecteur"))
        self.transient(parent)
        cadre = ttk.Frame(self, padding=16)
        cadre.pack(fill="both", expand=True)
        niveau, phrase = synthese or bilan_lecteur.synthese(points)
        tete = tk.Frame(cadre, background=CARTE)
        tete.pack(fill="x", pady=(0, 10))
        tk.Label(tete, text="●", fg=self.COULEURS[niveau], bg=CARTE, font=("TkDefaultFont", 30)).pack(side="left")
        bloc = tk.Frame(tete, background=CARTE)
        bloc.pack(side="left", fill="x", expand=True, padx=(10, 0))
        tk.Label(bloc, text=entete or _f("Lecteur {0} — bilan de santé du {1}", lecteur, date), bg=CARTE, fg=GRIS,
                 anchor="w").pack(fill="x")
        tk.Label(bloc, text=phrase, bg=CARTE, font=("TkDefaultFont", 12, "bold"), anchor="w", justify="left",
                 wraplength=460).pack(fill="x")
        for p in points:
            ligne = tk.Frame(cadre, background=CARTE)
            ligne.pack(fill="x", pady=4)
            tk.Label(ligne, text="●", fg=self.COULEURS[p["niveau"]], bg=CARTE,
                     font=("TkDefaultFont", 14)).pack(side="left", anchor="n")
            texte = tk.Frame(ligne, background=CARTE)
            texte.pack(side="left", fill="x", expand=True, padx=(8, 0))
            tk.Label(texte, text=p["titre"], bg=CARTE, font=("TkDefaultFont", 10, "bold"), anchor="w").pack(fill="x")
            tk.Label(texte, text=p["resume"], bg=CARTE, anchor="w", justify="left", wraplength=460).pack(fill="x")
            if p["conseil"]:
                tk.Label(texte, text="→ " + p["conseil"], bg=CARTE, fg=T.ENCRE_DOUCE, anchor="w", justify="left",
                         wraplength=460).pack(fill="x")
        tk.Label(cadre, text=_("Vert : bon. Orange : à surveiller. Rouge : problème. Gris : non testé. "
                               "Bleu : information. Ce sont des indices, pas un diagnostic certain."),
                 bg=CARTE, fg=GRIS, anchor="w", justify="left", wraplength=500).pack(fill="x", pady=(10, 0))
        barre = ttk.Frame(cadre)
        barre.pack(fill="x", pady=(12, 0))
        rapport = rapport or bilan_lecteur.texte_rapport(points, lecteur, date)

        def copier():
            self.clipboard_clear()
            self.clipboard_append(rapport)
            b_copier.configure(text=_("Copié ✔"))
        ttk.Button(barre, text=_("Fermer"), command=self.destroy).pack(side="right", padx=(6, 0))
        b_copier = Bouton(barre, icone="copier", text=_("Copier le compte rendu"), command=copier)
        b_copier.pack(side="right")
        self.bind("<Escape>", lambda e: self.destroy())
        placer(self, parent)
        self.grab_set()


class ChoixDansListe(tk.Toplevel):
    """Choisir un élément dans une liste (ex. : une disquette parmi celles d'une archive)."""

    def __init__(self, parent, titre, texte, elements, en_plus=None):
        """en_plus : (libellé, valeur) d'un bouton supplémentaire ; s'il est choisi, resultat = valeur."""
        super().__init__(parent, background=CARTE)
        self.title(titre)
        self.transient(parent)
        self.resultat = None
        cadre = ttk.Frame(self, padding=16)
        cadre.pack(fill="both", expand=True)
        ttk.Label(cadre, text=texte, wraplength=460, justify="left").pack(anchor="w", pady=(0, 8))
        self.liste = tk.Listbox(cadre, height=min(len(elements), 12), width=60, activestyle="none",
                                selectbackground=T.ORANGE, selectforeground=T.SUR_ORANGE, relief="flat",
                                highlightthickness=1, highlightbackground=BORD)
        for e in elements:
            self.liste.insert("end", e)
        self.liste.selection_set(0)
        self.liste.pack(fill="both", expand=True)
        self.liste.bind("<Double-Button-1>", lambda e: self._valider(elements))
        barre = ttk.Frame(cadre)
        barre.pack(fill="x", pady=(12, 0))
        ttk.Button(barre, text=_("Choisir"), style="Primaire.TButton",
                   command=lambda: self._valider(elements)).pack(side="right", padx=(6, 0))
        ttk.Button(barre, text=_("Annuler"), command=self.destroy).pack(side="right")
        if en_plus:
            ttk.Button(barre, text=en_plus[0], command=lambda: (setattr(self, "resultat", en_plus[1]),
                                                                self.destroy())).pack(side="left")
        self.bind("<Escape>", lambda e: self.destroy())
        placer(self, parent)
        self.grab_set()
        self.wait_window()

    def _valider(self, elements):
        sel = self.liste.curselection()
        self.resultat = elements[sel[0]] if sel else None
        self.destroy()


class Dialogue(tk.Toplevel):
    """Boîte de dialogue en français (les boîtes standard ne le sont pas partout)."""

    def __init__(self, parent, titre, texte, boutons=(("OK", True),), danger=False,
                 case_a_cocher=None, largeur=70, hauteur=None):
        super().__init__(parent, background=CARTE)
        self.title(titre)
        self.transient(parent)
        self.resultat = None
        self.resizable(True, True)
        cadre = ttk.Frame(self, padding=14)
        cadre.pack(fill="both", expand=True)
        if danger:
            tk.Label(cadre, text="⚠  " + titre, fg="#b91c1c", font=("TkDefaultFont", 12, "bold"),
                     anchor="w").pack(fill="x", pady=(0, 8))
        # hauteur : lignes de texte, y compris celles que le retour à la ligne automatique crée
        # (largeur exprimée en caractères « 0 » : un texte courant en loge environ 10 % de plus)
        lignes = sum(max(1, math.ceil(len(l) / (largeur * 1.1))) for l in texte.split("\n"))
        # jamais plus haut que l'écran : au-delà, le texte défile (Quoi de neuf 0.25 coupé, 15/12/2026)
        max_lignes = max(8, (parent.winfo_screenheight() - 330) // 19)
        voulu = hauteur or min(max(lignes + 1, 4), 30)
        zone_cadre = tk.Frame(cadre, background=CARTE)
        zone_cadre.pack(fill="both", expand=True)
        zone = tk.Text(zone_cadre, wrap="word", width=largeur, height=min(voulu, max_lignes),
                       relief="flat", background=CARTE, font="TkDefaultFont", highlightthickness=0)
        zone.insert("1.0", texte)
        zone.configure(state="disabled")
        defil = ttk.Scrollbar(zone_cadre, orient="vertical", command=zone.yview)
        zone.configure(yscrollcommand=defil.set)
        if voulu > max_lignes:
            defil.pack(side="right", fill="y")
        zone.pack(side="left", fill="both", expand=True)

        def ajuster():
            # nombre de lignes réellement affichées une fois le texte replié (l'estimation était trop basse
            # sous Windows : la fin du texte restait cachée, 15/12/2026)
            try:
                zone.update_idletasks()
                n = zone.count("1.0", "end", "displaylines")
                n = int(n[0] if isinstance(n, tuple) else n or 0)
            except (tk.TclError, TypeError, ValueError):
                return
            # hauteur demandée = plafond, pas taille fixe : la fenêtre d'échec (hauteur=16) coupait la fin du
            # texte sans barre de défilement (« Pour trancher : relisez la piste 0 avec un autre… », 17/12/2026)
            plafond = min(hauteur, max_lignes) if hauteur else max_lignes
            zone.configure(height=max(4, min(n + 1, plafond)))
            if n + 1 > plafond:
                if not defil.winfo_ismapped():
                    defil.pack(side="right", fill="y", before=zone)
            elif defil.winfo_ismapped():
                defil.pack_forget()
        # deux mesures : tout de suite, puis une fois la fenêtre à sa largeur définitive (sous Windows, la
        # première mesure se fait sur une zone encore étroite et compte trop de lignes, 15/12/2026)
        self.after_idle(ajuster)
        self.after(150, ajuster)
        self.after(400, ajuster)
        self.var_coche = tk.BooleanVar(value=False)
        barre = ttk.Frame(cadre)
        barre.pack(fill="x", pady=(10, 0))
        self._boutons_conditionnels = []
        if case_a_cocher:
            ttk.Checkbutton(cadre, text=case_a_cocher, variable=self.var_coche,
                            command=self._maj_boutons).pack(anchor="w", pady=(8, 0), before=barre)
        for libelle, valeur in reversed(boutons):
            b = ttk.Button(barre, text=libelle, command=lambda v=valeur: self._fermer(v))
            b.pack(side="right", padx=(6, 0))
            if case_a_cocher and valeur not in (None, False):
                self._boutons_conditionnels.append(b)
        self._maj_boutons()
        self.protocol("WM_DELETE_WINDOW", lambda: self._fermer(None))
        self.bind("<Escape>", lambda e: self._fermer(None))
        placer(self, parent)
        self.grab_set()
        self.wait_window()

    def _maj_boutons(self):
        for b in self._boutons_conditionnels:
            b.state(["!disabled"] if self.var_coche.get() else ["disabled"])

    def _fermer(self, valeur):
        self.resultat = valeur
        self.destroy()


def info(parent, titre, texte):
    Dialogue(parent, titre, texte)


def question(parent, titre, texte, oui=_("Oui"), non=_("Annuler"), danger=False, case=None):
    return Dialogue(parent, titre, texte, boutons=((non, False), (oui, True)),
                    danger=danger, case_a_cocher=case).resultat is True


# --- Application ------------------------------------------------------------------


GLOSSAIRE = _("""Image de secteurs (.img, .adf, .st, .d64…)
  Le contenu « utile » de la disquette, secteur après secteur. Petite, lisible par les émulateurs,
  mais incapable de représenter une protection anti-copie ou une piste non standard.
  Il faut indiquer le bon profil de format pour la créer ou l'écrire.

Image de pistes (.hfe, .ipf)
  Chaque piste décrite comme une suite de bits magnétiques. Conserve la plupart des particularités.
  Le .hfe est le format des émulateurs de lecteur HxC et Gotek.

Archive flux (.scp, .raw KryoFlux)
  Le signal magnétique brut, sur plusieurs tours de disque. Copie la plus fidèle possible, idéale pour
  l'archivage, les disquettes protégées ou abîmées. On peut la convertir plus tard en image de secteurs.

Profil de format (--format)
  Description d'un type de disquette : nombre de cylindres, de faces, de secteurs, encodage.
  Exemples : ibm.1440 (PC 1,44 Mo), amiga.amigados (Amiga 880 Ko), atarist.720 (Atari ST).

Cylindre / piste / face
  Une disquette est découpée en anneaux concentriques (pistes). Le même anneau sur les deux faces
  forme un cylindre. Une disquette 3½" a généralement 80 cylindres et 2 faces (numérotées 0 et 1).

Secteur
  Bloc de données d'une piste (souvent 512 octets). Une disquette PC 1,44 Mo en compte 18 par piste.

Rotation (--revs)
  Nombre de tours de disque enregistrés par piste. Plus de tours = plus de chances de bien lire.

Densité (DD / HD)
  DD = double densité (720 Ko en 3½"), HD = haute densité (1,44 Mo). Une disquette 3½" HD a un trou
  supplémentaire en face du trou de protection.

Lecteur A / B / 0 / 1
  A et B : lecteurs PC sur un câble à torsade (A après la torsade). 0 à 3 : bus Shugart (câble droit,
  lecteurs Amiga, Mac ou anciens lecteurs 5¼" et 8").

Pas de tête (step=2)
  Lire une disquette 40 pistes dans un lecteur 80 pistes en sautant une piste sur deux.

Firmware
  Programme interne de l'appareil Greaseweazle. Les outils gw peuvent le mettre à jour.

Index
  Impulsion envoyée une fois par tour par le lecteur ; sans elle, Greaseweazle ne peut rien lire.
""")

# Ajouté en 0.25 (question d'Emmanuel du 16/12/2026) : ce que Greaseweazle ne peut pas lire, et pourquoi.
GLOSSAIRE_INCOMPATIBLES = _("""Lecteurs ZIP, Jaz, SuperDisk LS-120, SyQuest… : pas compatibles
  Greaseweazle se branche sur la nappe 34 broches d'un lecteur de disquettes ordinaire : il reçoit le
  signal magnétique brut et le décode lui-même. Les lecteurs ZIP, Jaz, LS-120 ou SyQuest décodent tout
  à l'intérieur et ne livrent que des données (SCSI, port parallèle, IDE ou USB) : rien à brancher sur
  Greaseweazle.
  Pour les sauvegarder : branchez le lecteur sur un PC (USB, IDE ou SCSI) et faites une image brute du
  disque entier avec un outil d'imagerie de disque. Si un lecteur ZIP claque de façon répétée, arrêtez
  aussitôt : un lecteur abîmé peut endommager le disque, et un disque abîmé le lecteur suivant.
""")

# Ajouté en 0.25 (18/12/2026) : non testé avec GreasED, Emmanuel n'a pas encore de lecteur 8". Sources : wiki
# Greaseweazle (FDADAP, terminaisons), cctalk et retrocmp (alimentations, moteurs secteur 50/60 Hz, TM848-02 en
# +24 V/+5 V), définitions de gw 1.23 (dec.rx01/rx02, xerox.860, hp.mmfm.9895, datageneral.2f).
GLOSSAIRE_8_POUCES = _("""Lecteur 8 pouces : comment le brancher (pas encore essayé avec GreasED)
  Un lecteur 8" ne se branche pas directement : son connecteur a 50 broches. Il faut une carte
  d'adaptation 50 vers 34 broches, par exemple la FDADAP. Le connecteur 50 broches n'a souvent pas
  de détrompeur : repérez la broche 1 de chaque côté avant de brancher.
  Alimentation : c'est le point le plus délicat. La plupart des lecteurs 8" ont un moteur branché
  directement sur le secteur (230 V ou 115 V), et demandent en plus du +24 V et du +5 V, parfois une
  tension négative (-5 V ou -12 V). Le secteur est dangereux : ne touchez jamais au lecteur branché,
  capot ouvert.
  Moteur secteur et 50 Hz : un lecteur américain prévu pour le 60 Hz tourne trop lentement sur le
  50 Hz européen, sauf à changer sa poulie. Mesurez la vitesse (« Mesurer la vitesse », page Lecteurs) :
  360 tr/min sont attendus pour la plupart des formats 8". Un lecteur à moteur en courant continu
  (par exemple le Tandon TM848-02, alimenté en +24 V et +5 V) évite ce problème.
  Terminaisons : celles des vieux lecteurs 8" peuvent être fortes (jusqu'à 150 ohms). Gardez-les sur
  le seul lecteur en bout de nappe.
  Formats 8" connus de Greaseweazle : dec.rx01 (77 pistes, 26 secteurs de 128 octets, simple
  densité : la même disposition que les disquettes 8" simple densité standard, celles de CP/M),
  dec.rx02, xerox.860.ss et xerox.860.dssd, hp.mmfm.9895, datageneral.2f. Pour un autre format :
  lisez en archive flux (.scp) et gardez-la.
""")

# Ajouté en 0.25 (demande du 14/12/2026, d'après un article d'Emmanuel sur le Disk II) : texte à part, pour que
# la traduction du glossaire existant ne change pas.
GLOSSAIRE_PROTECTION = _("""Protection contre la copie : pourquoi une image de secteurs ne suffit pas
  Une piste ne contient pas que les données des secteurs. Autour, il y a des marques de
  synchronisation, des en-têtes (numéro de piste et de secteur), des sommes de contrôle et des
  espaces entre les secteurs. Une image de secteurs ne garde que les données : à l'écriture, tout
  le reste est recréé « à la norme ».
  Les protections des logiciels du commerce se cachaient justement dans ce reste : un secteur
  illisible exprès, deux secteurs portant le même numéro, une piste plus longue que la normale,
  un délai précis entre deux secteurs, des données placées entre deux pistes (Apple II), des bits
  « faibles » qui ne se lisent pas pareil à chaque tour. Au démarrage, le programme vérifie que
  la particularité est là ; une copie « propre » ne l'a pas, et il refuse de démarrer.

Trois niveaux de copie
  • Image de secteurs (.img, .st, .do…) : les données seules. Suffit pour les disquettes de travail.
  • Image de pistes (.hfe, .ipf) : chaque piste telle qu'elle a été codée. Garde beaucoup de protections.
  • Archive flux (.scp) : le signal brut lu par la tête, sur plusieurs tours. La copie la plus fidèle.
  Pour un original du commerce, faites toujours une archive flux (mode archivage), même si l'image de
  secteurs paraît complète : 560 secteurs sur 560 n'empêchent pas un écran noir au démarrage.

Limites à connaître
  • Une archive flux conserve la disquette ; elle ne garantit pas qu'un lecteur PC saura en réécrire
    une copie qui démarre.
  • Avec un lecteur 80 pistes, une disquette 40 pistes (Apple II, PC 360 Ko…) est lue une piste sur
    deux : ce qui est écrit entre les pistes n'est pas encore archivé par GreasED (prévu dans une
    version suivante). Les quarts de piste de certaines protections Apple II ne sont pas accessibles
    à un lecteur PC.

Protégez vos originaux en écriture
  Certains jeux écrivent sur leur propre disquette : sauvegarde de la partie, personnages, scores.
  Wizardry (Apple II), par exemple, enregistre l'équipe sur la disquette du jeu. Avec un original,
  une écriture ratée ou une disquette fatiguée peut le rendre inutilisable.
  • Avant toute lecture, protégez l'original : 5¼" : couvrez l'encoche avec un autocollant ;
    3½" : ouvrez le taquet (on voit à travers). Greaseweazle ne peut alors rien y écrire, même par
    erreur.
  • Jouez sur une copie, jamais sur l'original, et gardez l'archive flux de l'original intacte.
  • Si le jeu a besoin d'écrire, laissez la copie de travail non protégée, pas l'original.
""")

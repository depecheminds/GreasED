"""Fenêtre principale de GreasED (Tkinter, bibliothèque standard de Python)."""

from .langue import _, _f
import datetime
import os
import re
import sys
import math
import threading
import time
import zipfile
import tkinter as tk
from tkinter import filedialog, ttk

from . import accueil, archives, bilan_lecteur, collection, duplication, flux, mises_a_jour, nouveautes, rangement
from . import inventaire
from . import theme as T
from . import (VERSION, VERSION_GW_REFERENCE, BUILD, langue, analyse, commandes, geometrie, profils_perso, serie as serie_ecr, execution, formats, icone, machines,
               rapport, schemas, identification)
from .carte import CarteDisque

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
    ("⚙", _("Appareil et outils")),
    ("☰", _("Journal et aide")),
    ("✔", _("Vérifier l'installation")),
    ("⌂", _("Accueil")),
    ("☷", _("Ma collection")),
]
# Ordre d'affichage dans la barre latérale (indices des pages ci-dessus)
ORDRE_NAVIGATION = [6, 5, 0, 1, 2, 7, 3, 4]
PAGE_VERIFICATION = 5
PAGE_ACCUEIL = 6
PAGE_COLLECTION = 7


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


def etape(parent, numero, titre):
    cadre = ttk.LabelFrame(parent, text=f"  {numero}  ·  {titre}  ", padding=(14, 8, 14, 10),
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
        b_copier = ttk.Button(barre, text=_("Copier le compte rendu"), command=copier)
        b_copier.pack(side="right")
        self.bind("<Escape>", lambda e: self.destroy())
        self.update_idletasks()
        x = parent.winfo_rootx() + max((parent.winfo_width() - self.winfo_width()) // 2, 0)
        y = parent.winfo_rooty() + max((parent.winfo_height() - self.winfo_height()) // 4, 0)
        self.geometry(f"+{x}+{y}")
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
        self.update_idletasks()
        x = parent.winfo_rootx() + max((parent.winfo_width() - self.winfo_width()) // 2, 0)
        y = parent.winfo_rooty() + max((parent.winfo_height() - self.winfo_height()) // 3, 0)
        self.geometry(f"+{x}+{y}")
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
        zone = tk.Text(cadre, wrap="word", width=largeur, height=hauteur or min(max(lignes + 1, 4), 30),
                       relief="flat", background=CARTE, font="TkDefaultFont", highlightthickness=0)
        zone.insert("1.0", texte)
        zone.configure(state="disabled")
        zone.pack(fill="both", expand=True)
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
        self.update_idletasks()
        x = parent.winfo_rootx() + max((parent.winfo_width() - self.winfo_width()) // 2, 0)
        y = parent.winfo_rooty() + max((parent.winfo_height() - self.winfo_height()) // 3, 0)
        self.geometry(f"+{x}+{y}")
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

class Application(duplication.DuplicationMixin, mises_a_jour.MiseAJourMixin, rangement.RangementMixin,
                  collection.CollectionMixin):

    def __init__(self, racine):
        self.racine = racine
        racine.title(TITRE)
        self._taille_fenetre()
        try:
            racine.tk.call("::msgcat::mclocale", "fr")
        except tk.TclError:
            pass
        self._styles()

        self.config = execution.charger_config()
        self._quoi_de_neuf = nouveautes.a_afficher(self.config, VERSION)
        self._version_vue_avant = self.config.get("version_vue")
        self._profils_perso_message = self._charger_profils_perso(self.config.get("diskdefs_perso", ""))
        self.prefixe = None
        self.version_gw = None
        self.profils_disponibles = []
        self.execution = None
        self.progression = None
        self.sortie_courante = []
        self.derniere_erreur = ""
        self._dernier_echec = False
        self._dernier_arret = False
        self.etats_pistes = {}
        self._plage_courante = None
        self.boutons_action = []

        self.var_device = tk.StringVar(value=self.config.get("device", ""))
        self.var_etat_gw = tk.StringVar(value=_("Recherche de Greaseweazle…"))
        self.var_statut = tk.StringVar(value=_("Prêt."))
        self.var_progression = tk.StringVar(value="")

        try:
            self._icone = tk.PhotoImage(data=icone.PNG_64)
            racine.iconphoto(True, self._icone)
        except tk.TclError:
            pass
        # une erreur interne ne doit pas passer inaperçue (l'exécutable Windows n'a pas de console)
        racine.report_callback_exception = self._erreur_interne
        self._surveiller_blocage()
        self._construire()
        self._activer_molette()
        self.racine.protocol("WM_DELETE_WINDOW", self._quitter)
        self.racine.after(100, self.localiser_gw)
        self.racine.after(4000, self._recherche_maj_auto)     # après la vérification de gw
        self.racine.after(1200, self._afficher_quoi_de_neuf)
        self.racine.after(100, self._lire_file)

    # -- Mise en forme ----------------------------------------------------------
    def _taille_fenetre(self):
        """Fenêtre ajustée à l'écran (zoom Windows compris), agrandie sur les petits écrans."""
        r = self.racine
        lw, lh = r.winfo_screenwidth(), r.winfo_screenheight()
        largeur, hauteur = min(1240, lw - 40), min(900, lh - 90)
        r.minsize(min(760, lw - 40), min(520, lh - 90))
        r.geometry(f"{largeur}x{hauteur}+{max((lw - largeur) // 2, 0)}+{max((lh - hauteur) // 2 - 20, 0)}")
        if lh < 900 or lw < 1280:
            try:
                r.state("zoomed")  # Windows
            except tk.TclError:
                try:
                    r.attributes("-zoomed", True)  # Linux
                except tk.TclError:
                    pass

    def _molette(self, e):
        """Molette : fait défiler la page sous le pointeur, quel que soit l'élément survolé."""
        try:
            w = self.racine.winfo_containing(e.x_root, e.y_root)
        except (KeyError, tk.TclError):
            return
        if e.num == 4:
            pas = -3
        elif e.num == 5:
            pas = 3
        else:
            pas = -3 if e.delta > 0 else 3
        # « parfois la molette ne fait pas défiler » (12/12/2026) : un texte ou une liste qui n'avait rien à faire
        # défiler bloquait la page autour ; les zones défilantes faites d'un Canvas (Mes lecteurs…) étaient
        # ignorées, et une liste déroulante y avalait la molette. On remonte jusqu'à la première zone qui peut
        # vraiment défiler dans ce sens.
        while w is not None:
            if isinstance(w, CadreDefilant):
                w.defiler(pas)
                return
            if isinstance(w, (tk.Text, ttk.Treeview, tk.Listbox)):
                if self._peut_defiler(w, pas):
                    if e.widget is not w or isinstance(e.widget, ttk.Combobox):
                        w.yview_scroll(pas, "units")   # survolée mais l'événement est arrivé ailleurs
                    return                              # sinon la zone défile d'elle-même
            elif isinstance(w, tk.Canvas) and not isinstance(getattr(w, "master", None), CadreDefilant) \
                    and w.cget("yscrollcommand") and self._peut_defiler(w, pas):
                w.yview_scroll(pas, "units")
                return
            w = getattr(w, "master", None)

    @staticmethod
    def _peut_defiler(w, pas):
        try:
            haut, bas = w.yview()
        except (tk.TclError, ValueError, AttributeError):
            return False
        return bas < 1 if pas > 0 else haut > 0

    def _activer_molette(self):
        r = self.racine
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            r.bind_all(seq, self._molette, add="+")
            # Une liste déroulante ne doit pas changer de valeur sous la molette :
            # la molette fait défiler la page à la place.
            r.bind_class("TCombobox", seq, lambda e: (self._molette(e), "break")[1])

    def _styles(self):
        import tkinter.font as tkfont
        familles = set(tkfont.families(self.racine))
        base = next((f for f in (_("Segoe UI"), "Inter", "Cantarell", _("DejaVu Sans")) if f in familles), None)
        mono = next((f for f in (_("Cascadia Mono"), "Consolas", _("DejaVu Sans Mono")) if f in familles), None)
        for nom in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont", "TkCaptionFont"):
            try:
                f = tkfont.nametofont(nom)
                if base:
                    f.configure(family=base)
                f.configure(size=10)
            except tk.TclError:
                pass
        if mono:
            tkfont.nametofont("TkFixedFont").configure(family=mono, size=10)
        self.police = base or "TkDefaultFont"
        self.police_mono = mono or "Courier"
        P = self.police
        self.racine.configure(background=FOND)

        st = ttk.Style()
        st.theme_use("clam")
        st.configure(".", background=CARTE, foreground=ENCRE, bordercolor=BORD,
                     lightcolor=BORD, darkcolor=BORD, troughcolor=T.BOUTON_SURVOL,
                     focuscolor=ACCENT, selectbackground=ACCENT, selectforeground="white")
        st.configure("TFrame", background=CARTE)
        st.configure("Fond.TFrame", background=FOND)
        st.configure("TLabel", background=CARTE, foreground=ENCRE)
        st.configure("Fond.TLabel", background=FOND, foreground=T.COQUE_TEXTE)
        st.configure("Statut.TLabel", background=FOND, foreground="#ece8df", font=(P, 10, "bold"))
        st.configure("Compteur.TLabel", background=FOND, foreground=T.COQUE_TEXTE_PALE)
        st.configure("Aide.TLabel", background=CARTE, foreground=GRIS)
        st.configure("Lien.TLabel", background=CARTE, foreground=ACCENT, font=(P, 10))
        st.configure("Page.TLabel", background=CARTE, foreground=ENCRE, font=(P, 19, "bold"))
        st.configure("Danger.TLabel", background="#fef2f2", foreground=DANGER, font=(P, 10, "bold"))

        st.configure("Carte.TLabelframe", background=CARTE, bordercolor=BORD, relief="solid", borderwidth=1)
        st.configure("Carte.TLabelframe.Label", background=CARTE, foreground=ACCENT, font=(P, 11, "bold"))
        st.configure("Favoris.TFrame", background=T.ENCART, bordercolor=BORD, relief="solid", borderwidth=1)
        st.configure("Favoris.TLabel", background=T.ENCART, foreground=ACCENT, font=(P, 11, "bold"))

        st.configure("TButton", background=T.BOUTON, foreground=ENCRE, bordercolor=BORD,
                     lightcolor=T.BOUTON, darkcolor=T.BOUTON_SURVOL, padding=(12, 6), relief="flat")
        st.map("TButton", background=[("disabled", T.BOUTON), ("pressed", T.BOUTON_APPUI),
                                      ("active", T.BOUTON_SURVOL)],
               foreground=[("disabled", "#a8a196")])
        # bouton principal : orange des étiquettes, texte sombre (bien lisible) ; danger : rouge
        for nom, coul, survol, texte in (("Primaire", T.ORANGE, T.ORANGE_SURVOL, T.SUR_ORANGE),
                                         ("Danger", DANGER, DANGER_SURVOL, "white")):
            st.configure(f"{nom}.TButton", background=coul, foreground=texte, bordercolor=coul,
                         lightcolor=coul, darkcolor=coul, padding=(22, 9), font=(P, 11, "bold"))
            st.map(f"{nom}.TButton", background=[("disabled", T.BOUTON_APPUI), ("pressed", survol), ("active", survol)],
                   bordercolor=[("active", survol)], lightcolor=[("active", survol)],
                   darkcolor=[("active", survol)], foreground=[("disabled", T.BOUTON)])
        st.configure("Sombre.TButton", background=T.COQUE, foreground=T.COQUE_TEXTE, bordercolor=T.COQUE_CADRE,
                     lightcolor=T.COQUE, darkcolor=T.COQUE, padding=(12, 6))
        st.map("Sombre.TButton", background=[("active", T.COQUE_SURVOL)])
        # boutons compacts (bandeau de mise à jour)
        st.configure("Petit.TButton", padding=(10, 3), font=(P, 9))
        st.configure("PetitPrimaire.TButton", background=T.ORANGE, foreground=T.SUR_ORANGE, bordercolor=T.ORANGE,
                     lightcolor=T.ORANGE, darkcolor=T.ORANGE, padding=(12, 3), font=(P, 9, "bold"))
        st.map("PetitPrimaire.TButton", background=[("pressed", T.ORANGE_SURVOL), ("active", T.ORANGE_SURVOL)])
        st.configure("Toolbutton", background=CARTE, foreground=ACCENT, font=(P, 10, "bold"),
                     padding=(0, 4), borderwidth=0, relief="flat")
        st.map("Toolbutton", background=[("active", CARTE), ("selected", CARTE)])

        st.configure("TEntry", fieldbackground="white", padding=6, insertcolor=ENCRE)
        st.map("TEntry", bordercolor=[("focus", ACCENT)], lightcolor=[("focus", ACCENT)])
        st.configure("TCombobox", fieldbackground="white", padding=6, arrowcolor=GRIS, background=T.BOUTON)
        st.map("TCombobox", fieldbackground=[("readonly", "white")], bordercolor=[("focus", ACCENT)],
               lightcolor=[("focus", ACCENT)], selectbackground=[("readonly", "white")],
               selectforeground=[("readonly", ENCRE)])
        self.racine.option_add("*TCombobox*Listbox.font", (P, 10))
        self.racine.option_add("*TCombobox*Listbox.selectBackground", T.ORANGE)
        self.racine.option_add("*TCombobox*Listbox.selectForeground", T.SUR_ORANGE)
        st.configure("TCheckbutton", background=CARTE, indicatorbackground="white",
                     indicatorforeground="white", padding=(0, 2))
        st.map("TCheckbutton", indicatorbackground=[("selected", T.ORANGE)], background=[("active", CARTE)])

        st.configure("Treeview", background="white", fieldbackground="white", rowheight=26, bordercolor=BORD)
        st.configure("Treeview.Heading", background=T.BOUTON, foreground=GRIS, font=(P, 10, "bold"), relief="flat")
        st.map("Treeview", background=[("selected", T.ENCART)], foreground=[("selected", ENCRE)])

        st.configure("Horizontal.TProgressbar", background=T.ORANGE, troughcolor=T.COQUE_SURVOL,
                     bordercolor=T.COQUE_SURVOL, lightcolor=T.ORANGE, darkcolor=T.ORANGE, thickness=10)
        st.configure("Vertical.TScrollbar", background=T.BOUTON_SURVOL, troughcolor=CARTE, bordercolor=CARTE,
                     arrowcolor=GRIS, lightcolor=T.BOUTON_SURVOL, darkcolor=T.BOUTON_SURVOL)
        st.configure("TPanedwindow", background=FOND)
        st.configure("Sash", sashthickness=6, gripcount=0, background=FOND)

        st.configure("Cache.TNotebook", background=CARTE, borderwidth=0, tabmargins=0)
        st.layout("Cache.TNotebook.Tab", [])
        st.configure("TNotebook", background=CARTE, bordercolor=BORD)
        st.configure("TNotebook.Tab", background=T.BOUTON_SURVOL, foreground=GRIS, padding=(14, 6), bordercolor=BORD)
        st.map("TNotebook.Tab", background=[("selected", CARTE)], foreground=[("selected", ACCENT)])

    def _etat_gw(self, texte, niveau):
        self.var_etat_gw.set(texte)
        self._niveau_gw = niveau
        self._maj_lcd()

    def _maj_lcd(self, *_args):
        """Afficheur du bandeau : l'opération en cours, sinon le lecteur choisi et l'état de l'appareil.
        Le rétroéclairage change de couleur selon l'état (vert : prêt, ambre : en attente, rouge : erreur)."""
        if not hasattr(self, "lcd"):
            return
        niveau = getattr(self, "_niveau_gw", "attente")
        if self.execution is not None:
            morceaux = [getattr(self, "_titre", "") or _("Opération en cours"), self.var_progression.get()]
            niveau = "attente" if niveau == "erreur" else "ok"
        else:
            code = self.config.get("drive")
            l = getattr(self, "lecteurs", {}).get(code) if code else None
            lecteur = (code + ": " + self._description_lecteur(l)) if l else ""
            # appareil prêt : un mot suffit ; sinon le message complet (recherche, erreur…)
            etat = (_f("gw {0} prêt", self.version_gw) if niveau == "ok" and getattr(self, "version_gw", None)
                    else self.var_etat_gw.get())
            morceaux = [lecteur, etat]
        texte = "  ·  ".join(m for m in morceaux if m).upper()
        fond, encre = T.LCD.get(niveau, T.LCD["attente"])
        self.lcd.configure(text=texte if len(texte) <= 96 else texte[:95] + "…", background=fond, foreground=encre)

    def _logo(self, parent):
        """Logo de GreasED (même dessin que l'icône de la fenêtre et de l'exécutable)."""
        self._image_logo = tk.PhotoImage(data=icone.PNG_40)
        return tk.Label(parent, image=self._image_logo, background=BANDEAU, borderwidth=0)

    @staticmethod
    def _volet(parent, largeur=220):
        """Haut de la colonne : le volet métallique de la disquette (dégradé + fenêtre de lecture)."""
        h = 58
        c = tk.Canvas(parent, width=largeur, height=h, background=LATERAL, highlightthickness=0)
        x0, x1 = 22, largeur - 22

        def melange(a, b, t):
            a, b = int(a[1:], 16), int(b[1:], 16)
            canaux = [((a >> d) & 255) * (1 - t) + ((b >> d) & 255) * t for d in (16, 8, 0)]
            return "#%02x%02x%02x" % tuple(int(v) for v in canaux)
        for y in range(h - 6):
            t = y / (h - 7)
            coul = melange(T.METAL_CLAIR, T.METAL_SOMBRE, 2 * t if t < .5 else 2 - 2 * t)
            c.create_line(x0, y, x1, y, fill=coul)
        c.create_line(x0, h - 7, x1, h - 7, fill=T.METAL_SOMBRE)
        fx = x0 + int((x1 - x0) * .62)
        c.create_rectangle(fx, 8, fx + 18, h - 15, fill=LATERAL, outline="")
        return c

    @staticmethod
    def _bande(parent):
        """Bande de couleur des étiquettes d'époque, en haut de la page."""
        c = tk.Canvas(parent, height=8, background=CARTE, highlightthickness=0)

        def dessiner(e):
            c.delete("all")
            for i, x in enumerate(range(0, e.width, 120)):
                c.create_rectangle(x, 0, x + 120, 8, fill=T.BANDE[i % 3], outline="")
        c.bind("<Configure>", dessiner)
        return c

    def _page(self, titre, sous_titre):
        cd = CadreDefilant(self.onglets)
        self.onglets.add(cd, text=titre)
        self._cd_courant = cd
        p = cd.interieur
        ttk.Label(p, text=titre, style="Page.TLabel").pack(anchor="w")
        explication(p, sous_titre).pack(fill="x", pady=(0, 12))
        return p

    def _surveiller_blocage(self):
        """Si la fenêtre ne répond plus pendant 10 s, enregistre où le programme est bloqué
        (journaux/blocage-….txt) : indispensable pour corriger un gel qu'on ne reproduit pas."""
        import faulthandler
        import time
        self._pouls = time.monotonic()

        def battre():
            self._pouls = time.monotonic()
            self.racine.after(1000, battre)
        battre()

        def surveiller():
            signale = False
            while True:
                time.sleep(2)
                fige = time.monotonic() - self._pouls > 10
                if fige and not signale:
                    signale = True
                    try:
                        chemin = os.path.join(execution.dossier_journaux(),
                                              f"blocage-{datetime.datetime.now():%Y-%m-%d_%H%M%S}.txt")
                        with open(chemin, "w", encoding="utf-8") as f:
                            f.write(f"GreasED {VERSION} : fenêtre bloquée depuis plus de 10 s.\n\n")
                            f.flush()
                            faulthandler.dump_traceback(file=f, all_threads=True)
                    except Exception:
                        pass
                elif not fige:
                    signale = False
        threading.Thread(target=surveiller, daemon=True).start()

    def _erreur_interne(self, typ, valeur, tb):
        import traceback
        detail = "".join(traceback.format_exception(typ, valeur, tb))
        if sys.stderr:                  # None dans l'exécutable Windows (pas de console)
            sys.stderr.write(detail)
        try:
            self.journaliser(_("Erreur interne de GreasED (ce n'est pas votre faute). Merci de la signaler avec "
                               "le détail ci-dessous :"), "erreur")
            self.journaliser(detail.strip(), "erreur")
        except Exception:
            pass

    def _afficher_quoi_de_neuf(self):
        if self.config.get("version_vue") != VERSION:
            self.config["version_vue"] = VERSION
            execution.enregistrer_config(self.config)
        if not self._quoi_de_neuf:
            return
        self._quoi_de_neuf = False
        choix = Dialogue(self.racine, _f("Quoi de neuf dans GreasED {0} ?", VERSION),
                         nouveautes.texte(VERSION, getattr(self, "_version_vue_avant", None)) + "\n\n" + _("Ce résumé s'ouvre seul une seule fois : vous pouvez le relire avec le "
                                                                  "bouton « Quoi de neuf ? » de Journal et aide."),
                         boutons=((_("Fermer"), False), (_("Voir l'accueil"), True))).resultat
        if choix:
            self._choisir_page(PAGE_ACCUEIL)

    def _revoir_quoi_de_neuf(self):
        """Le résumé ne s'ouvre seul qu'une fois : ce bouton permet de le relire (demande du 13/12/2026)."""
        texte = nouveautes.texte(VERSION) or _("Rien de particulier à signaler pour cette version.")
        Dialogue(self.racine, _f("Quoi de neuf dans GreasED {0} ?", VERSION), texte,
                 boutons=((_("Fermer"), False),))

    def _onglet_accueil(self):
        p = self._page(_("Bonjour ! Que voulez-vous faire ?"),
                       _("Choisissez une tâche : GreasED vous guide ensuite pas à pas. Rien n'est écrit sur une "
                         "disquette sans votre confirmation."))
        accueil.construire(self, p)

    def _choisir_page(self, index):
        self.onglets.select(index)

    def _maj_navigation(self, _evt=None):
        actif = self.onglets.index("current")
        if actif == PAGE_COLLECTION and getattr(self, "_pastille_collection", None):
            self._pastille_collection.destroy()
            self._pastille_collection = None
            self.config["collection_vue"] = True
            execution.enregistrer_config(self.config)
        if actif == 1 and hasattr(self, "e_drive") and self.execution is None:
            # en arrivant sur « Écrire » : l'état affiché correspond à la disquette insérée maintenant
            self.racine.after(200, lambda: self._verifier_protection(self.e_drive.get()))
        for i, (ligne, barre, lab) in self.navigation.items():
            sel = i == actif
            fond = LATERAL_ACTIF if sel else LATERAL
            for w in (ligne, lab):
                w.configure(background=fond)
            barre.configure(background=T.ORANGE if sel else LATERAL)
            lab.configure(foreground=T.SUR_ORANGE if sel else T.COQUE_TEXTE,
                          font=(self.police, 11, "bold" if sel else "normal"))

    def _construire(self):
        P = self.police
        haut = tk.Frame(self.racine, background=BANDEAU, padx=14, pady=8)
        haut.pack(fill="x")
        self._logo(haut).pack(side="left", padx=(0, 10))
        titres = tk.Frame(haut, background=BANDEAU)
        titres.pack(side="left")
        nom = tk.Frame(titres, background=BANDEAU)
        nom.pack(anchor="w")
        tk.Label(nom, text="Greas", font=(P, 17, "bold"), fg="white", bg=BANDEAU, padx=0).pack(side="left")
        tk.Label(nom, text="ED", font=(P, 17, "bold"), fg=T.ORANGE, bg=BANDEAU, padx=0).pack(side="left")
        tk.Label(titres, text=_("Sauvegarde et écriture de disquettes avec Greaseweazle"),
                 font=(P, 8), fg=T.COQUE_TEXTE_PALE, bg=BANDEAU).pack(anchor="w")
        ttk.Button(haut, text=_("Choisir gw…"), style="Sombre.TButton", command=self.choisir_gw).pack(side="right")
        # afficheur LCD : état de l'appareil, lecteur choisi, opération en cours
        cadre_lcd = tk.Frame(haut, background=T.LCD_CADRE, padx=3, pady=3)
        cadre_lcd.pack(side="left", fill="x", expand=True, padx=(22, 16))
        self.lcd = tk.Label(cadre_lcd, text="", font=(self.police_mono, 11, "bold"), anchor="w", padx=12, pady=6)
        self.lcd.pack(fill="x")
        self.var_progression.trace_add("write", self._maj_lcd)
        self._etat_gw(_("Recherche de Greaseweazle…"), "attente")

        corps = tk.Frame(self.racine, background=FOND)
        corps.pack(fill="both", expand=True)
        self._zone_maj(avant=corps)

        lateral = tk.Frame(corps, background=LATERAL, width=220)
        lateral.pack(side="left", fill="y")
        lateral.pack_propagate(False)
        self._volet(lateral).pack(fill="x", pady=(0, 10))
        self.navigation = {}
        # écran bas (≤ 1000 px) : menu resserré, sinon le bas de la colonne (lecteurs, « Lecteur pas trouvé ? »)
        # sortait de l'écran une fois « Mes lecteurs » ajouté au menu (12/12/2026)
        self._pady_nav = 10 if self.racine.winfo_screenheight() > 1000 else 6
        for i in ORDRE_NAVIGATION:
            icone, nom = PAGES[i]
            ligne = tk.Frame(lateral, background=LATERAL, cursor="hand2")
            ligne.pack(fill="x", pady=1)
            barre = tk.Frame(ligne, background=LATERAL, width=4)
            barre.pack(side="left", fill="y")
            lab = tk.Label(ligne, text=f"  {icone}   {nom}", anchor="w", font=(P, 11),
                           fg=T.COQUE_TEXTE, bg=LATERAL, padx=10, pady=self._pady_nav, cursor="hand2")
            lab.pack(side="left", fill="x", expand=True)
            for w in (ligne, lab):
                w.bind("<Button-1>", lambda e, n=i: self._choisir_page(n))
                w.bind("<Enter>", lambda e, n=i: self._survol(n, True))
                w.bind("<Leave>", lambda e, n=i: self._survol(n, False))
            self.navigation[i] = (ligne, barre, lab)
            if i == PAGE_COLLECTION and not self.config.get("collection_vue"):
                # pastille « Nouveau » jusqu'à la première visite de la page
                self._pastille_collection = tk.Label(ligne, text=_("NOUVEAU"), font=(P, 7, "bold"), fg=T.SUR_ORANGE,
                                                     bg=T.ORANGE, padx=5, pady=1)
                self._pastille_collection.pack(side="right", padx=(0, 10))
                self._pastille_collection.bind("<Button-1>", lambda e: self._choisir_page(PAGE_COLLECTION))
            if i == PAGE_COLLECTION:
                self._entree_mes_lecteurs(lateral)
            if i == PAGE_VERIFICATION:
                tk.Frame(lateral, background=T.COQUE_LIGNE, height=1).pack(fill="x", padx=18, pady=6)
        self._selecteur_langue(lateral)
        tk.Label(lateral, text=_f('GreasED {0}', VERSION) + (_f(' · essai {0}', BUILD) if BUILD else ""), font=(P, 8), fg=T.COQUE_TEXTE_DISCRET, bg=LATERAL,
                 anchor="w", padx=18, pady=(0)).pack(side="bottom", fill="x", pady=(0, 12))
        tk.Label(lateral, text=_("By Emmanuel D."), font=(P, 9, "italic"), fg=T.ORANGE_PALE, bg=LATERAL,
                 anchor="w", padx=18).pack(side="bottom", fill="x")
        tk.Frame(lateral, background=T.COQUE_LIGNE, height=1).pack(side="bottom", fill="x", padx=18, pady=(0, 10))
        self.panneau_lecteurs = tk.Frame(lateral, background=LATERAL)
        self.panneau_lecteurs.pack(side="bottom", fill="x", pady=(0, 8))
        self.lecteurs = dict(self.config.get("lecteurs") or {})
        self.racine.after(10, self._afficher_lecteurs)
        self._ouvrir_journal_fichier()

        droite = tk.Frame(corps, background=FOND)
        droite.pack(side="left", fill="both", expand=True)
        conteneur = tk.Frame(droite, background=FOND)
        conteneur.pack(fill="both", expand=True, padx=10, pady=(10, 8))

        # Zone d'état en bas : une ligne toujours visible, journal et carte repliables.
        bas = ttk.Frame(conteneur, padding=(2, 6, 2, 0), style="Fond.TFrame")
        bas.pack(side="bottom", fill="x")
        ligne = ttk.Frame(bas, style="Fond.TFrame")
        ligne.pack(fill="x")
        self.bouton_details = ttk.Button(ligne, text="", width=24, command=self.basculer_details)
        self.bouton_details.pack(side="left", padx=(0, 10))
        ttk.Label(ligne, textvariable=self.var_statut, style="Statut.TLabel").pack(side="left")
        self.bouton_arreter = ttk.Button(ligne, text=_("■  Arrêter"), command=self.arreter, state="disabled")
        self.bouton_arreter.pack(side="right")
        ttk.Label(ligne, textvariable=self.var_progression, style="Compteur.TLabel").pack(side="right", padx=12)
        self.barre = ttk.Progressbar(bas, mode="determinate", maximum=1000)
        self.barre.pack(fill="x", pady=(6, 0))
        self.zone_details = tk.Frame(bas, background=CONSOLE)
        zone = self.zone_details
        self.carte = CarteDisque(zone)
        self.carte.pack(side="right", fill="y", padx=(0, 6), pady=4)
        zone.bind("<Configure>", self._largeur_carte)
        tk.Frame(zone, background=T.COQUE_SURVOL, width=1).pack(side="right", fill="y", pady=8)
        self.mini_journal = tk.Text(zone, height=5, wrap="word", state="disabled", font="TkFixedFont",
                                    background=CONSOLE, foreground=COULEURS["info"], relief="flat",
                                    padx=12, pady=8, highlightthickness=0, borderwidth=0, width=40)
        self.mini_journal.pack(side="left", fill="both", expand=True)

        cadre_onglets = tk.Frame(conteneur, background=CARTE, highlightthickness=0)
        cadre_onglets.pack(side="top", fill="both", expand=True)
        self._bande(cadre_onglets).pack(fill="x")
        self.onglets = ttk.Notebook(cadre_onglets, style="Cache.TNotebook")
        self.onglets.pack(fill="both", expand=True)
        self._onglet_lire()
        self._onglet_ecrire()
        self._onglet_convertir()
        self._onglet_appareil()
        self._onglet_journal()
        self._onglet_verification()
        self._onglet_accueil()
        self._onglet_collection()
        self.onglets.bind("<<NotebookTabChanged>>", self._maj_navigation)
        if self.config.get("accueil_au_demarrage", True):
            self.onglets.select(PAGE_ACCUEIL)       # « par où je commence ? »
        elif not self.config.get("verification_reussie"):
            self.onglets.select(PAGE_VERIFICATION)  # premier lancement : commencer par la vérification
        self._maj_navigation()
        self._remplir_profils()
        petit_ecran = self.racine.winfo_screenheight() < 900
        self.details_visibles = self.config.get("details_visibles", not petit_ecran)
        self._afficher_details(self.details_visibles)
        for niveau, couleur in COULEURS.items():
            self.mini_journal.tag_configure(niveau, foreground=couleur)

    def _afficher_details(self, visible):
        self.details_visibles = visible
        if visible:
            self.zone_details.pack(fill="both", expand=True, pady=(6, 0))
            self.bouton_details.configure(text=_("▾  Masquer le journal"))
        else:
            self.zone_details.pack_forget()
            self.bouton_details.configure(text=_("▸  Journal et carte"))

    def basculer_details(self):
        self._afficher_details(not self.details_visibles)
        self.config["details_visibles"] = self.details_visibles

    def _survol(self, index, dedans):
        if index == self.onglets.index("current"):
            return
        ligne, barre, lab = self.navigation[index]
        fond = T.COQUE_SURVOL if dedans else LATERAL
        for w in (ligne, lab, barre):
            w.configure(background=fond)
        lab.configure(foreground="white" if dedans else T.COQUE_TEXTE)

    # -- Sélecteurs communs -----------------------------------------------------------
    def _selecteur_lecteur(self, cadre, ligne, variable):
        ttk.Label(cadre, text=_("Lecteur :")).grid(row=ligne, column=0, sticky="w", padx=(0, 8))
        cb = ttk.Combobox(cadre, state="readonly", values=[l for _ign, l in formats.DRIVES], width=60)
        cb.grid(row=ligne, column=1, sticky="we")
        valeur = variable.get() or self.config.get("drive", "A")
        for code, lib in formats.DRIVES:
            if code == valeur:
                cb.set(lib)
        # Un lecteur choisi dans une page vaut pour toutes (bandeau et colonne « Lecteurs détectés » compris) :
        # sinon le bandeau restait sur « A : ne répond pas » après le choix de B (constaté le 6/12/2026).
        cb.bind("<<ComboboxSelected>>", lambda e: self.utiliser_lecteur(cb.get().split(" ")[0]))
        variable.set(cb.get().split(" ")[0] if cb.get() else "A")
        if not hasattr(self, "_selecteurs_lecteur"):
            self._selecteurs_lecteur = []
        self._selecteurs_lecteur.append((variable, cb))
        return cb

    # -- Lecteurs détectés (colonne de gauche) ---------------------------------------
    ORDRE_LECTEURS = ["A", "B", "0", "1", "2", "3"]

    def _noter_lecteur(self, code, etat, rpm=None, sup=None):
        """Mémorise ce que l'on sait d'un lecteur : etat = disquette / vide / absent."""
        import datetime
        if etat == "index" or (rpm is not None and not analyse.vitesse_plausible(rpm)):
            # vitesse impossible = index parasité : ni la vitesse ni ce qui en découle (densité, taille) ne valent
            etat, sup, info_l = "index", None, {"etat": "index", "rpm": None, "rpm_brut": rpm,
                                                "date": datetime.datetime.now().strftime("%d/%m à %H:%M")}
        else:
            info_l = {"etat": etat, "rpm": rpm, "date": datetime.datetime.now().strftime("%d/%m à %H:%M")}
        if sup:
            info_l.update(densite=sup.get("densite"), taille=sup.get("taille"), faces=sup.get("faces"),
                          pistes=sup.get("pistes"), probable=sup.get("probable"))
            if rpm is None:
                info_l["rpm"] = sup.get("rpm") or self.lecteurs.get(code, {}).get("rpm")
        elif etat == "disquette" and code in self.lecteurs:
            # même disquette : garder la densité déjà mesurée si on ne fait que remesurer la vitesse
            for k in ("densite", "taille", "faces", "pistes", "probable"):
                if k in self.lecteurs[code]:
                    info_l[k] = self.lecteurs[code][k]
        if etat == "disquette" and "protegee" in self.lecteurs.get(code, {}):
            info_l["protegee"] = self.lecteurs[code]["protegee"]
        if "bilan" in self.lecteurs.get(code, {}):
            info_l["bilan"] = self.lecteurs[code]["bilan"]
        self.lecteurs[code] = info_l
        self.config["lecteurs"] = self.lecteurs
        execution.enregistrer_config(self.config)
        self._afficher_lecteurs()

    def _largeur_carte(self, e):
        """La carte prend toute la place que le journal n'utilise pas : le journal garde environ
        90 caractères (ses lignes les plus longues), la grille des pistes s'élargit d'autant."""
        if getattr(self, "_largeur_carte_id", None):
            self.racine.after_cancel(self._largeur_carte_id)
        voulue = max(CarteDisque.LARGEUR, min(e.width - 680, 1100))
        self._largeur_carte_id = self.racine.after(150, lambda: self.carte.redimensionner(voulue))

    def _dossier_de_sortie(self, chemin):
        """Le dossier où l'image sera créée existe-t-il ? Sinon, proposer de le créer (au lieu d'un simple
        « n'existe pas » qu'il fallait corriger à la main — constaté le 11/12/2026)."""
        dossier = os.path.dirname(os.path.abspath(chemin))
        if os.path.isdir(dossier):
            return True
        if not question(self.racine, _("Dossier introuvable"),
                        _f("Le dossier « {0} » n'existe pas.\n\nVoulez-vous que GreasED le crée ?", dossier)):
            return False
        try:
            os.makedirs(dossier, exist_ok=True)
        except OSError as err:
            info(self.racine, _("Dossier introuvable"), _f("Impossible de créer le dossier « {0} » : {1}", dossier, err))
            return False
        self.journaliser(_f("Dossier créé : {0}", dossier), "info")
        return True

    def _noter_vitesse_mesuree(self, code, rpm):
        """Vitesse remesurée (recherche du lecteur) : si elle a nettement changé, c'est un autre lecteur ;
        on oublie alors ce qu'on savait de l'ancien (densité, faces, protection…) avant de noter la nouvelle."""
        ancien = self.lecteurs.get(code, {}).get("rpm")
        if ancien and abs(ancien - rpm) > 0.05 * rpm:
            self.lecteurs.pop(code, None)
        self._noter_lecteur(code, "disquette", rpm=rpm)

    def _description_lecteur(self, l, code=None):
        if l["etat"] == "absent":
            return _("ne répond pas")
        if l["etat"] == "vide":
            return _("branché · pas de disquette lue")
        if l["etat"] == "defaut":
            return _("⚠ tourne, mais la tête ne revient pas en piste 0")
        if l["etat"] == "index":
            return _f("⚠ signal d'index anormal ({0} tr/min mesurés)", round(l.get("rpm_brut") or 0))
        morceaux = []
        taille = self._taille_lecteur(code, l) if code else None
        if taille and taille != l.get("taille"):
            morceaux.append(_(taille) + '"')                    # type indiqué par l'utilisateur
        elif l.get("taille"):
            morceaux.append(_(l["taille"]) + '"' + (" ?" if l.get("probable") else ""))
        if l.get("densite"):
            morceaux.append(l["densite"])
        if l.get("faces"):
            morceaux.append(_("2 faces") if l["faces"] == "double" else _("1 face"))
        if l.get("rpm"):
            morceaux.append(_f('{0} tr/min', round(l['rpm'])))
        return " · ".join(morceaux) or _("disquette présente")

    def _afficher_lecteurs(self):
        p = self.panneau_lecteurs
        for w in p.winfo_children():
            w.destroy()
        P = self.police
        entete = tk.Frame(p, background=LATERAL)
        entete.pack(fill="x", pady=(0, 4))
        tk.Label(entete, text=_("LECTEURS DÉTECTÉS"), font=(P, 8, "bold"), fg=T.COQUE_TEXTE_PALE, bg=LATERAL,
                 anchor="w", padx=18).pack(side="left")
        # « Mes lecteurs » toujours visible, même quand le bas de la colonne est coupé (introuvable, 11/12/2026)
        engrenage = tk.Label(entete, text="⚙", font=(P, 12), fg=T.ORANGE_PALE, bg=LATERAL, cursor="hand2", padx=14)
        engrenage.pack(side="right")
        engrenage.bind("<Button-1>", lambda e: self.racine.after_idle(self.mes_lecteurs))
        presents = [c for c in self.ORDRE_LECTEURS if c in self.lecteurs and self.lecteurs[c]["etat"] != "absent"]
        if not presents:
            l = tk.Label(p, text=_("Aucun pour l'instant.\n→ Lancez « Vérifier l'installation »."),
                         font=(P, 9), fg=T.COQUE_TEXTE_PALE, bg=LATERAL, anchor="w", justify="left", padx=18,
                         cursor="hand2", wraplength=185)
            l.pack(fill="x")
            l.bind("<Button-1>", lambda e: self._choisir_page(PAGE_VERIFICATION))
            self._lien_lecteur_pas_trouve(p)
            accueil.maj_lecteurs(self)
            return
        courant = self.config.get("drive") or (self.l_drive.get() if hasattr(self, "l_drive") else "A")
        for code in presents:
            l = self.lecteurs[code]
            actif = code == courant
            fond = T.COQUE_SURVOL if actif else LATERAL
            ligne = tk.Frame(p, background=fond, cursor="hand2", highlightthickness=1,
                             highlightbackground=T.COQUE_CADRE if actif else LATERAL)
            ligne.pack(fill="x", padx=12, pady=2)
            if l["etat"] == "disquette" and l.get("densite"):
                badge = schemas.BadgeDisquette(ligne, self._taille_lecteur(code, l), l["densite"], fond=fond,
                                               cote=40, protegee=l.get("protegee"))
            else:
                badge = tk.Label(ligne, text="▭", font=(P, 18), fg=T.COQUE_TEXTE_DISCRET, bg=fond, width=2)
            badge.pack(side="left", padx=(6, 8), pady=5)
            for w in (badge, ligne):
                w.bind("<Button-3>", lambda e, c=code: self._menu_taille_lecteur(e, c))
                w.bind("<Control-Button-1>", lambda e, c=code: self._menu_taille_lecteur(e, c))
            col = tk.Frame(ligne, background=fond)
            col.pack(side="left", fill="x", expand=True)
            t = tk.Label(col, text=_f('Lecteur {0}', code) + ("  ✓" if actif else ""), font=(P, 10, "bold"),
                         fg="white", bg=fond, anchor="w")
            t.pack(fill="x")
            nom = str(self.config.get("nom_lecteur", {}).get(code) or "")
            d = tk.Label(col, text=((nom + "\n") if nom else "") + self._description_lecteur(l, code), font=(P, 8), fg=T.COQUE_TEXTE_PALE, bg=fond,
                         anchor="w", justify="left", wraplength=140)
            d.pack(fill="x")
            for w in (ligne, badge, col, t, d):
                w.bind("<Button-1>", lambda e, c=code: self.racine.after_idle(self.utiliser_lecteur, c))
            self._appel_modele(col, code, nom, fond)
            if l["etat"] == "disquette":
                self._ligne_protection(col, code, l.get("protegee"), fond)
            if l.get("bilan"):
                b = l["bilan"]
                coul = FenetreBilan.COULEURS.get(b["niveau"], "#94a3b8")
                etat_b = {"ok": _("bon état"), "alerte": _("à surveiller")}.get(b["niveau"], _("problème"))
                tk.Label(col, text="● " + _f("Santé : {0} ({1})", etat_b, langue.date_lisible(b["date"], courte=True)), fg=coul, bg=fond,
                         font=(self.police, 8), anchor="w").pack(fill="x")
        tk.Label(p, text=_("Clic : utiliser ce lecteur partout."), font=(P, 8), fg=T.COQUE_TEXTE_DISCRET,
                 bg=LATERAL, anchor="w", justify="left", padx=18, wraplength=190).pack(fill="x", pady=(2, 0))
        self._lien_lecteur_pas_trouve(p, aide=False)     # la colonne déborde sinon (11/12/2026)
        accueil.maj_lecteurs(self)
        self._maj_lcd()

    def _appel_modele(self, col, code, nom, fond):
        """Dans la carte du lecteur : « ＋ Indiquer le modèle » tant qu'on ne le connaît pas (en orange, là où
        l'on regarde le lecteur) ; ensuite « ⓘ Fiche technique » si la base ou l'utilisateur en a une."""
        P = self.police
        if not nom:
            b = tk.Label(col, text="＋ " + _("Indiquer le modèle"), font=(P, 8, "bold"), fg=T.ORANGE_PALE,
                         bg=fond, cursor="hand2", anchor="w", padx=6, pady=1, highlightthickness=1,
                         highlightbackground=T.ORANGE, highlightcolor=T.ORANGE)
            b.pack(anchor="w", pady=(3, 1))
            b.bind("<Button-1>", lambda e: self.racine.after_idle(lambda: self.mes_lecteurs(focus=code)))
            b.bind("<Enter>", lambda e: b.configure(fg="white", bg=T.ORANGE))
            b.bind("<Leave>", lambda e: b.configure(fg=T.ORANGE_PALE, bg=fond))
            return
        from . import base_lecteurs
        if base_lecteurs.chercher(nom, self.config.get("modeles_perso")):
            f = tk.Label(col, text="ⓘ " + _("Fiche technique"), font=(P, 8, "underline"), fg=T.ORANGE_PALE,
                         bg=fond, cursor="hand2", anchor="w")
            f.pack(anchor="w", pady=(1, 0))
            f.bind("<Button-1>", lambda e: self.racine.after_idle(lambda: self.mes_lecteurs(focus=code, fiche=True)))

    TAILLES_FORMAT = {"5": "5¼", "35": "3½", "3": "3"}

    def _taille_lecteur(self, code, l):
        """Taille à dessiner pour ce lecteur : mesure sûre d'abord (360 tr/min = 5¼", HD à 300 = 3½"), sinon
        le type indiqué par l'utilisateur (bilan ou clic droit), sinon la supposition. Un 3½" double densité
        à 300 tr/min ne se distingue pas d'un 5¼" ou d'un 3" (Sony en A, 11/12/2026 : icône indéterminée)."""
        mesure = l.get("taille") if l.get("taille") in ("3½", "5¼", "3") else None
        if mesure and not l.get("probable"):
            return mesure
        choix = str(self.config.get("format_lecteur", {}).get(code) or "").rstrip("r")
        if choix in self.TAILLES_FORMAT:
            return self.TAILLES_FORMAT[choix]
        # sinon, le modèle indiqué dans « Mes lecteurs » (fiche constructeur ou description de l'utilisateur)
        nom = str(self.config.get("nom_lecteur", {}).get(code) or "")
        if nom:
            from . import base_lecteurs
            fiche = base_lecteurs.chercher(nom, self.config.get("modeles_perso"))
            if fiche and fiche.get("format") in self.TAILLES_FORMAT:
                return self.TAILLES_FORMAT[fiche["format"]]
        return mesure

    def _menu_taille_lecteur(self, e, code):
        """Clic droit sur un lecteur : dire à GreasED quel type de disquette il accepte (retenu)."""
        menu = tk.Menu(self.racine, tearoff=0)
        menu.add_command(label=_f("Lecteur {0} : type de disquette", code), state="disabled")
        actuel = str(self.config.get("format_lecteur", {}).get(code) or "").rstrip("r")
        for f, nom in (("35", '3½"'), ("5", '5¼"'), ("3", '3"')):
            menu.add_command(label=("✓ " if f == actuel else "    ") + nom,
                             command=lambda f=f: self._choisir_taille_lecteur(code, f))
        if actuel:
            menu.add_separator()
            menu.add_command(label=_("Laisser GreasED deviner"), command=lambda: self._choisir_taille_lecteur(code, ""))
        menu.add_separator()
        menu.add_command(label=_("Mes lecteurs…"), command=self.mes_lecteurs)
        try:
            menu.tk_popup(e.x_root, e.y_root)
        finally:
            menu.grab_release()
        return "break"

    def _entree_mes_lecteurs(self, lateral):
        """« Mes lecteurs » au rang des pages de la barre latérale : la fenêtre passait inaperçue derrière un
        engrenage et un lien (12/12/2026). Elle s'ouvre par-dessus la page en cours, sans la quitter."""
        P = self.police
        ligne = tk.Frame(lateral, background=LATERAL, cursor="hand2")
        ligne.pack(fill="x", pady=1)
        barre = tk.Frame(ligne, background=LATERAL, width=4)
        barre.pack(side="left", fill="y")
        lab = tk.Label(ligne, text="  ⏏   " + _("Mes lecteurs"), anchor="w", font=(P, 11),
                       fg=T.COQUE_TEXTE, bg=LATERAL, padx=10, pady=self._pady_nav, cursor="hand2")
        lab.pack(side="left", fill="x", expand=True)
        elements = [ligne, barre, lab]
        if not self.config.get("mes_lecteurs_vu"):
            self._pastille_lecteurs = tk.Label(ligne, text=_("NOUVEAU"), font=(P, 7, "bold"), fg=T.SUR_ORANGE,
                                               bg=T.ORANGE, padx=5, pady=1, cursor="hand2")
            self._pastille_lecteurs.pack(side="right", padx=(0, 10))
            self._pastille_lecteurs.bind("<Button-1>", lambda e: self.racine.after_idle(self.mes_lecteurs))
        for w in (ligne, lab):
            w.bind("<Button-1>", lambda e: self.racine.after_idle(self.mes_lecteurs))
            w.bind("<Enter>", lambda e: [x.configure(background=T.COQUE_SURVOL) for x in elements])
            w.bind("<Leave>", lambda e: [x.configure(background=LATERAL) for x in elements])

    def mes_lecteurs(self, focus=None, fiche=False):
        from . import mes_lecteurs
        if not self.config.get("mes_lecteurs_vu"):
            self.config["mes_lecteurs_vu"] = True
            execution.enregistrer_config(self.config)
            p = getattr(self, "_pastille_lecteurs", None)
            if p is not None and p.winfo_exists():
                p.destroy()
        mes_lecteurs.FenetreMesLecteurs(self, focus=focus, fiche=fiche)

    def _choisir_taille_lecteur(self, code, f):
        formats = self.config.setdefault("format_lecteur", {})
        if f:
            formats[code] = f
        else:
            formats.pop(code, None)
        execution.enregistrer_config(self.config)
        self._afficher_lecteurs()

    def _lien_lecteur_pas_trouve(self, parent, aide=True):
        """Le bouton « Trouver mon lecteur » est tout en bas de la page Appareil et outils : on ne le trouvait pas
        (constaté le 6/12/2026). Ce lien le lance depuis la colonne des lecteurs."""
        # Un vrai bouton (un lien gris puis orange passait inaperçu, constaté le 6/12/2026).
        bouton = tk.Label(parent, text=_("Lecteur pas trouvé ?"), font=(self.police, 9, "bold"), fg="white",
                          bg=ACCENT, activebackground=ACCENT, padx=10, pady=5, cursor="hand2")
        bouton.pack(fill="x", padx=12, pady=(8, 0))
        bouton.bind("<Button-1>", lambda e: self.racine.after_idle(self.trouver_lecteur))
        bouton.bind("<Enter>", lambda e: bouton.configure(bg="#c2410c"))
        bouton.bind("<Leave>", lambda e: bouton.configure(bg=ACCENT))
        if aide:
            tk.Label(parent, text=_("GreasED essaie toutes les adresses (A, B, 0, 1, 2)."), font=(self.police, 8),
                     fg=T.COQUE_TEXTE_DISCRET, bg=LATERAL, anchor="w", justify="left", padx=18,
                     wraplength=190).pack(fill="x", pady=(2, 0))

    def _ligne_protection(self, parent, code, protegee, fond):
        """Cadenas sous la description : fermé = protégée, ouvert = écriture possible.
        Un clic relit l'état (utile après avoir changé de disquette)."""
        ligne = tk.Frame(parent, background=fond, cursor="hand2")
        ligne.pack(fill="x", pady=(1, 0))
        couleur = {True: "#f59e0b", False: "#4ade80"}.get(protegee, "#64748b")
        if not hasattr(self, "_images_cadenas"):
            from .icones import CADENAS
            self._images_cadenas = {k: tk.PhotoImage(data=v) for k, v in CADENAS.items()}
        image = self._images_cadenas[{True: "bloquee", False: "autorisee"}.get(protegee, "inconnue")]
        icone = tk.Label(ligne, image=image, background=fond, borderwidth=0)
        icone.pack(side="left", padx=(0, 2))
        texte = {True: _("écriture bloquée"), False: _("écriture autorisée")}.get(
            protegee, _("protection : tester"))
        lib = tk.Label(ligne, text=texte, font=(self.police, 8, "bold" if protegee is not None else "normal"),
                       fg=couleur, bg=fond, anchor="w")
        lib.pack(side="left")
        for w in (ligne, icone, lib):
            w.bind("<Button-1>", lambda e, c=code: self.racine.after_idle(lambda: self._verifier_protection(c, manuel=True)))

    def _verifier_protection(self, code, suite=None, manuel=False):
        """gw pin get 28 : la broche « Write Protect » est basse quand la disquette est protégée.
        Discret (pas de fenêtre ni de journal) ; sans réponse exploitable, l'état reste inconnu."""
        if manuel and not self._gw_pret():
            return
        if self.execution is not None or self.prefixe is None:
            return suite() if suite else None
        # Lue il y a moins de 4 s pour ce lecteur : la réutiliser (arrivée sur la page Écrire puis lancement
        # de l'écriture relisaient l'onglet 3 à 4 fois de suite, constaté le 6/12/2026)
        recente = getattr(self, "_protection_recente", None)
        if not manuel and recente and recente[0] == code and time.monotonic() - recente[1] < 4:
            self._protection_lue = (code, recente[2])
            return suite() if suite else None
        try:
            args = commandes.broche(self.prefixe, code, 28, self.var_device.get())
        except commandes.ErreurParametre:
            return suite() if suite else None
        avant = (getattr(self, "_sonde", False), getattr(self, "_silencieux", False))
        statut = self.var_statut.get()
        self._sonde = self._silencieux = True

        def fin(retour, sortie):
            self._sonde, self._silencieux = avant
            self.var_statut.set(statut)       # vérification discrète : la barre d'état ne change pas
            haut = analyse.niveau_broche(sortie) if retour == 0 else None
            self._protection_lue = (code, None if haut is None else not haut)
            if haut is not None:
                self._protection_recente = (code, time.monotonic(), not haut)
            if code in self.lecteurs:
                if haut is None:
                    self.lecteurs[code].pop("protegee", None)
                else:
                    self.lecteurs[code]["protegee"] = not haut
                self.config["lecteurs"] = self.lecteurs
                execution.enregistrer_config(self.config)
                self._afficher_lecteurs()
            if manuel and haut is None:
                # pas de réponse exploitable : montrer ce que gw a répondu plutôt qu'un cadenas muet
                Dialogue(self.racine, _("Protection en écriture"),
                         _f("Greaseweazle n'a pas donné l'état de la protection pour le lecteur {0}. Un "
                            "firmware ancien ne connaît pas cette commande : la mise à jour du firmware "
                            "(page Appareil et outils) peut l'ajouter.", code)
                         + "\n\n" + _("Commande :") + " " + execution.texte_commande(args)
                         + "\n" + _("Réponse :") + " " + ((sortie or "").strip() or _("(aucune)")), hauteur=12)
            if suite:
                suite()
        self.executer(args, _f('Lecteur {0} : disquette protégée ?', code), apres=fin)

    def _selecteur_langue(self, lateral):
        """« FR | EN » en bas de la colonne : la langue choisie s'applique après redémarrage."""
        ligne = tk.Frame(lateral, background=LATERAL)
        ligne.pack(side="bottom", fill="x", padx=18, pady=(0, 6))
        for i, (code, nom) in enumerate(langue.LANGUES):
            if i:
                tk.Label(ligne, text="|", font=(self.police, 9), fg=T.COQUE_TEXTE_DISCRET, bg=LATERAL).pack(side="left", padx=4)
            actif = code == langue.LANGUE
            l = tk.Label(ligne, text=code.upper(), font=(self.police, 9, "bold" if actif else "normal"),
                         fg="white" if actif else T.COQUE_TEXTE_PALE, bg=LATERAL, cursor="" if actif else "hand2")
            l.pack(side="left")
            if not actif:
                l.bind("<Button-1>", lambda e, c=code, n=nom: self.changer_langue(c, n))

    def changer_langue(self, code, nom):
        import subprocess
        import sys
        if self.execution is not None:
            return info(self.racine, _("Opération en cours"),
                        _("Une opération est déjà en cours. Attendez qu'elle se termine ou cliquez sur « Arrêter »."))
        texte = ("GreasED va redémarrer en français." if code == "fr" else "GreasED will restart in English.")
        if not question(self.racine, nom, texte, oui="OK", non=_("Annuler")):
            return
        self.config["langue"] = code
        execution.enregistrer_config(self.config)
        commande = [sys.executable] if getattr(sys, "frozen", False) else [sys.executable] + sys.argv
        env = dict(os.environ)
        env.pop("GREASED_LANGUE", None)
        try:
            subprocess.Popen(commande, env=env, close_fds=True)
        except OSError as err:
            return info(self.racine, nom, str(err))
        self.racine.destroy()

    def _lecteur_unique_ailleurs(self, code):
        """Si, à la dernière vérification, aucun lecteur n'a répondu en « code » et un seul a répondu ailleurs,
        renvoie l'adresse de celui-ci (sinon None)."""
        if self.lecteurs.get(code, {}).get("etat") != "absent":
            return None
        presents = [c for c in self.ORDRE_LECTEURS if c in self.lecteurs and self.lecteurs[c]["etat"] != "absent"]
        return presents[0] if len(presents) == 1 else None

    def _lecteur_pc_plutot(self, code):
        """Adresse Shugart choisie qui répond sans disquette lisible, alors qu'un lecteur tourne en A ou B : c'est
        la même nappe de PC, vue par le mauvais bout (13/12/2026). Renvoie A ou B, sinon None."""
        if code in ("A", "B") or self.lecteurs.get(code, {}).get("etat") in (None, "absent", "disquette"):
            return None
        for c in ("A", "B"):
            if self.lecteurs.get(c, {}).get("etat") == "disquette":
                return c
        return None

    def _verifier_adresse(self, variable):
        """Avant une opération : le lecteur choisi n'a pas répondu, mais un autre oui (cas réel : lecteur A
        mémorisé d'une séance précédente, seul un lecteur en B sur la nappe → « piste 0 introuvable »).
        Propose d'utiliser l'autre. Renvoie False si l'utilisateur annule."""
        code = variable.get()
        autre = self._lecteur_unique_ailleurs(code)
        if not autre:
            return True
        choix = Dialogue(self.racine, _f("Lecteur {0} absent ?", code), _f(
            "À la dernière vérification, aucun lecteur n'a répondu en {0}, mais un lecteur répond en {1}.\n\n"
            "Si vous n'avez qu'un lecteur sur la nappe, choisissez {1}. Gardez {0} seulement si vous venez de "
            "brancher un lecteur à cette adresse.", code, autre),
            boutons=((_("Annuler"), None), (_f("Garder {0}", code), "garder"),
                     (_f("Utiliser {0}", autre), "autre"))).resultat
        if choix is None:
            return False
        if choix == "autre":
            self.utiliser_lecteur(autre)
        return True

    def utiliser_lecteur(self, code):
        """Choisit le même lecteur dans toutes les pages."""
        libelle = dict(formats.DRIVES).get(code)
        for variable, cb in getattr(self, "_selecteurs_lecteur", []):
            variable.set(code)
            if libelle:
                cb.set(libelle)
        deja = self.config.get("drive") == code
        self.config["drive"] = code
        if not deja:      # un clic de plus sur le lecteur déjà choisi : pas une ligne de plus au journal (12/12/2026)
            self.journaliser(_f('Lecteur {0} choisi dans toutes les pages.', code), "ok")
        if hasattr(self, "panneau_lecteurs"):
            self._afficher_lecteurs()
        if self.lecteurs.get(code, {}).get("etat") == "disquette":
            self._verifier_protection(code)

    def _choisir_dossier(self, variable):
        d = filedialog.askdirectory(parent=self.racine, title=_("Choisir un dossier"),
                                    initialdir=variable.get() or os.path.expanduser("~"))
        if d:
            variable.set(d)

    def _types_fichiers_image(self):
        exts = " ".join("*" + e for e in formats.EXTENSIONS)
        return [(_("Images de disquette"), exts + " *.zip"), (_("Archives .zip"), "*.zip"),
                (_("Tous les fichiers"), "*")]

    def _depuis_archive(self, chemin):
        """Un .zip choisi comme image : extraire l'image (en demandant laquelle s'il y en a plusieurs).
        Renvoie le chemin du fichier extrait, le chemin inchangé si ce n'est pas une archive, ou None."""
        if not archives.est_archive(chemin):
            return chemin
        try:
            noms = archives.images(chemin)
        except (OSError, zipfile.BadZipFile) as err:
            info(self.racine, _("Archive illisible"), _f("Impossible d'ouvrir l'archive :\n{0}", err))
            return None
        if not noms:
            info(self.racine, _("Aucune image dans l'archive"),
                 _("Cette archive ne contient aucun fichier d'image de disquette reconnu (.adf, .st, .img, "
                   ".scp, .hfe…)."))
            return None
        membre = noms[0] if len(noms) == 1 else ChoixDansListe(
            self.racine, _("Plusieurs disquettes dans l'archive"),
            _f("L'archive « {0} » contient {1} images. Laquelle utiliser ?", os.path.basename(chemin), len(noms)),
            noms).resultat
        if not membre:
            return None
        deja = len(archives._DEJA)
        try:
            extrait = archives.extraire(chemin, membre)
        except (OSError, zipfile.BadZipFile) as err:
            info(self.racine, _("Archive illisible"), _f("Impossible d'extraire l'image :\n{0}", err))
            return None
        if len(archives._DEJA) != deja:      # déjà extraite plus tôt : rien de nouveau à signaler
            self.journaliser(_f("Image « {0} » extraite de l'archive « {1} ».", os.path.basename(membre),
                                os.path.basename(chemin)), "info")
        return extrait

    def _cadre_avance(self, parent, texte=_("Options avancées")):
        """Section repliable : les options avancées n'encombrent pas le parcours principal."""
        conteneur = ttk.Frame(parent)
        conteneur.pack(fill="x", pady=(0, 10))
        interieur = ttk.LabelFrame(conteneur, text=f"  {texte}  ", padding=(16, 10, 16, 14),
                                   style="Carte.TLabelframe")
        interieur.columnconfigure(2, weight=1)
        var = tk.BooleanVar(value=False)

        def basculer():
            if var.get():
                interieur.pack(fill="x", pady=(6, 0))
                bouton.configure(text=_f('▾ Masquer les {0}', texte.lower()))
            else:
                interieur.pack_forget()
                bouton.configure(text=_f('▸ Afficher les {0} (facultatif)', texte.lower()))
        bouton = ttk.Checkbutton(conteneur, variable=var, command=basculer, style="Toolbutton")
        bouton.pack(anchor="w")
        basculer()
        return interieur

    def _champ(self, cadre, ligne, libelle, variable, aide, largeur=10):
        ttk.Label(cadre, text=libelle).grid(row=ligne, column=0, sticky="nw", padx=(0, 8), pady=3)
        ttk.Entry(cadre, textvariable=variable, width=largeur).grid(row=ligne, column=1, sticky="nw", pady=3)
        explication(cadre, aide).grid(row=ligne, column=2, sticky="we", padx=(10, 0), pady=3)

    def _case(self, cadre, ligne, libelle, variable, aide):
        ttk.Checkbutton(cadre, text=libelle, variable=variable).grid(
            row=ligne, column=0, columnspan=2, sticky="nw", pady=3)
        explication(cadre, aide).grid(row=ligne, column=2, sticky="we", padx=(10, 0), pady=3)

    def _champs_pistes(self, cadre, ligne0, vc, vf, vp):
        self._champ(cadre, ligne0, _("Cylindres :"), vc,
                    _("Laisser vide = ceux du profil. Exemples : 0-79 (toute une disquette 80 pistes), "
                    "0-39 (disquette 40 pistes), 0 (seulement la première, pour un test rapide)."))
        ttk.Label(cadre, text=_("Faces :")).grid(row=ligne0 + 1, column=0, sticky="nw", padx=(0, 8), pady=3)
        ttk.Combobox(cadre, textvariable=vf, values=["", "0-1", "0", "1", "hswap"], width=8,
                     state="readonly").grid(row=ligne0 + 1, column=1, sticky="nw", pady=3)
        explication(cadre, _("Vide = celles du profil. 0-1 : les deux faces ; 0 : face inférieure "
                    "seulement (disquettes simple face). hswap : la face 1 (face B) traitée comme une "
                    "disquette simple face à part, avec un profil simple face. Utile quand la machine "
                    "voit chaque face comme un disque séparé (Acorn DFS, BBC Micro : lecteurs 0/2 et 1/3) : "
                    "on obtient une image par face, à la bonne taille.")).grid(row=ligne0 + 1, column=2, sticky="we", padx=(10, 0))
        ttk.Label(cadre, text=_("Pas de tête :")).grid(row=ligne0 + 2, column=0, sticky="nw", padx=(0, 8), pady=3)
        ttk.Combobox(cadre, textvariable=vp, values=["1", "2"], width=8,
                     state="readonly").grid(row=ligne0 + 2, column=1, sticky="nw", pady=3)
        explication(cadre, _("1 normalement. Choisissez 2 pour une disquette 40 pistes dans un lecteur 80 pistes : "
                    "la tête saute alors une piste sur deux (step=2). Exemples : 5¼\" 360 Ko, Commodore 1541 "
                    "(.d64) ou Apple II dans un lecteur 1,2 Mo ; 3½\" 40 pistes (Epson PF-10) dans un lecteur "
                    "3½\" ordinaire. Sans ce réglage, la plupart des secteurs paraissent illisibles.")).grid(
            row=ligne0 + 2, column=2, sticky="we", padx=(10, 0))

    def _champ_index_fictif(self, cadre, ligne, variable, ecriture=False):
        ttk.Label(cadre, text=_("Index simulé :")).grid(row=ligne, column=0, sticky="nw", padx=(0, 8), pady=3)
        ttk.Combobox(cadre, textvariable=variable, values=["", "300rpm", "360rpm"], width=8,
                     state="readonly").grid(row=ligne, column=1, sticky="nw", pady=3)
        texte = _("Vide (recommandé) = utiliser le trou d'index de la disquette. Pour la face B d'une "
                  "disquette « flippy » retournée (Commodore 1541, Apple II…) dont la pochette n'a qu'un trou "
                  "d'index : Greaseweazle simule l'index (--fake-index). 300rpm pour un lecteur 360 Ko ou 3½\", "
                  "360rpm pour un lecteur 1,2 Mo.")
        if ecriture:
            texte += _(" Attention : certains lecteurs refusent d'écrire sans vrai signal d'index ; si l'écriture "
                       "ne laisse aucune trace, voyez l'aide « Face B : l'écriture n'a rien changé ».")
        explication(cadre, texte).grid(row=ligne, column=2, sticky="we", padx=(10, 0))

    def _champ_densel(self, cadre, ligne, variable):
        ttk.Label(cadre, text=_("Signal de densité :")).grid(row=ligne, column=0, sticky="nw", padx=(0, 8), pady=3)
        ttk.Combobox(cadre, textvariable=variable, values=["", "H", "L"], width=8,
                     state="readonly").grid(row=ligne, column=1, sticky="nw", pady=3)
        explication(cadre, _("Vide (recommandé) = ne pas toucher. Force la broche 2 (--densel) : utile "
                    "seulement pour certains lecteurs qui ne détectent pas seuls la densité. "
                    "Sur un lecteur PC, L sélectionne généralement la haute densité.")).grid(
            row=ligne, column=2, sticky="we", padx=(10, 0))

    # -- Onglet Lire -----------------------------------------------------------------
    def _onglet_lire(self):
        p = self._page(_("Lire une disquette"), _("Copie le contenu d'une disquette vers un fichier image sur "
                       "votre ordinateur. La disquette n'est pas modifiée."))

        self._cadre_favoris(p)
        self.l_drive = tk.StringVar()
        c = etape(p, 1, _("Choisir le lecteur"))
        self._selecteur_lecteur(c, 0, self.l_drive)
        aide_repliable(c, _("Comment savoir quel lecteur choisir ?"),
                       _("Avec un câble PC à torsade, le lecteur branché sur le connecteur au bout de la "
                       "nappe (après la partie croisée) est A ; celui du milieu est B. Avec un câble "
                       "droit, ou un lecteur Amiga/Mac adapté, utilisez 0 ou 1. En cas de doute, essayez "
                       "A puis vérifiez avec « Mesurer la vitesse » (page Appareil et outils).")
                       ).grid(row=1, column=0, columnspan=2, sticky="we", pady=(6, 0))
        schema_repliable(c, _("Voir le schéma de branchement")).grid(row=2, column=0, columnspan=2,
                                                                  sticky="we", pady=(2, 0))

        c = etape(p, 2, _("Choisir le type de disquette (profil de format)"))
        self.l_profil_cb = SelecteurProfil(c)
        self.l_profil_cb.grid(row=0, column=0, columnspan=2, sticky="we")
        self.l_profil_aide = explication(c, "")
        self.l_profil_aide.grid(row=1, column=0, columnspan=2, sticky="we", pady=(6, 0))
        aide_repliable(c, _("Comment choisir ?"),
                       _("Choisissez d'abord l'ordinateur sur lequel la disquette était utilisée, puis le "
                       "format : la fiche indique les machines concernées et comment reconnaître la "
                       "disquette (étiquette HD/DD, capacité, simple ou double face). Une disquette 3½\" "
                       "HD a deux trous en bas, une DD n'en a qu'un. En cas de doute, choisissez « Je ne "
                       "sais pas » : la copie flux .scp garde tout et pourra être convertie plus tard.")
                       ).grid(row=2, column=0, columnspan=2, sticky="we", pady=(6, 0))
        f = ttk.Frame(c)
        f.grid(row=3, column=0, columnspan=2, sticky="we", pady=(8, 0))
        b = ttk.Button(f, text=_("🔍  Examiner la disquette"), command=self.examiner_disquette)
        b.pack(side="left")
        self.boutons_action.append(b)
        explication(f, _("Lit seulement quelques pistes (quelques secondes), devine le format et, si possible, "
                    "affiche le contenu (nom du disque, fichiers). Rien n'est enregistré.")).pack(
            side="left", fill="x", expand=True, padx=(10, 0))
        self.l_profil_cb.bind("<<ComboboxSelected>>", lambda e: self._maj_profil_lecture(True))

        c = etape(p, 3, _("Choisir le fichier à créer"))
        self.l_dossier = tk.StringVar(value=self.config.get("dossier_lecture", os.path.expanduser("~")))
        # Le nom n'est pas repris d'une session à l'autre : il change à chaque disquette, et un nom
        # oublié faisait enregistrer une nouvelle disquette sous le titre de la précédente.
        self.l_nom = tk.StringVar(value=_("disquette"))     # nom de fichier par défaut (« disk » en anglais)
        self.l_date = tk.BooleanVar(value=self.config.get("date_lecture", False))
        self.l_serie = tk.BooleanVar(value=self.config.get("serie_lecture", False))
        self.l_rapport = tk.BooleanVar(value=self.config.get("rapport_lecture", True))
        self.l_archive = tk.BooleanVar(value=self.config.get("archive_lecture", False))
        self.l_apercu = tk.StringVar()
        self.l_ext_cb = ttk.Combobox(c, state="readonly", width=70,
                                     values=[formats.libelle_extension(e) for e in formats.extensions_creables()])
        ttk.Label(c, text=_("Dossier :")).grid(row=0, column=0, sticky="w", padx=(0, 8))
        f = ttk.Frame(c)
        f.grid(row=0, column=1, sticky="we", pady=2)
        ttk.Entry(f, textvariable=self.l_dossier).pack(side="left", fill="x", expand=True)
        ttk.Button(f, text=_("Parcourir…"), command=lambda: self._choisir_dossier(self.l_dossier)).pack(side="left", padx=(6, 0))
        ttk.Label(c, text=_("Nom du fichier :")).grid(row=1, column=0, sticky="w", padx=(0, 8))
        ttk.Entry(c, textvariable=self.l_nom).grid(row=1, column=1, sticky="we", pady=2)
        ttk.Label(c, text=_("Type d'image :")).grid(row=2, column=0, sticky="w", padx=(0, 8))
        self.l_ext_cb.grid(row=2, column=1, sticky="we", pady=2)
        self.l_ext_aide = explication(c, "")
        self.l_ext_aide.grid(row=3, column=0, columnspan=2, sticky="we", pady=(6, 0))
        aide_repliable(c, _("Image de secteurs, image de pistes ou archive flux : laquelle choisir ?"),
                       "\n\n".join(f"{t} : {d}" for t, d in (formats.CATEGORIES[k] for k in
                                   (formats.SECTEURS, formats.SECTEURS_PLUS, formats.PISTES, formats.FLUX)))
                       ).grid(row=4, column=0, columnspan=2, sticky="we", pady=(4, 0))
        options = ttk.Frame(c)
        options.grid(row=5, column=0, columnspan=2, sticky="we", pady=(8, 0))
        ttk.Checkbutton(options, text=_("Ajouter la date au nom"), variable=self.l_date,
                        command=self._maj_apercu_nom).pack(side="left")
        ttk.Checkbutton(options, text=_("Série de disquettes : numéroter et enchaîner (-001, -002…)"),
                        variable=self.l_serie, command=self._maj_apercu_nom).pack(side="left", padx=(18, 0))
        options2 = ttk.Frame(c)
        options2.grid(row=6, column=0, columnspan=2, sticky="we", pady=(4, 0))
        self.l_archive_case = ttk.Checkbutton(
            options2, text=_("Mode archivage : garder aussi l'archive flux .scp"), variable=self.l_archive,
            command=self._maj_apercu_nom)
        self.l_archive_case.pack(side="left")
        ttk.Checkbutton(options2, text=_("Créer un rapport de lecture (.txt)"), variable=self.l_rapport,
                        command=self._maj_apercu_nom).pack(side="left", padx=(18, 0))
        self.l_gotek = tk.BooleanVar(value=self.config.get("gotek_lecture", False))
        options3 = ttk.Frame(c)
        options3.grid(row=9, column=0, columnspan=2, sticky="we", pady=(4, 0))
        ttk.Checkbutton(options3, text=_("Nommer pour un Gotek (DSKA0000, DSKA0001…)"), variable=self.l_gotek,
                        command=self._maj_apercu_nom).pack(side="left")
        aide_repliable(c, _("Quand nommer les fichiers pour un Gotek ?"),
                       _("Le Gotek remplace le lecteur de disquette par une clé USB. Avec son firmware "
                         "d'origine, ou avec FlashFloppy réglé en mode « indexed », il ne reconnaît que des "
                         "fichiers nommés DSKA0000, DSKA0001…, dont le numéro correspond à celui de son "
                         "afficheur. Cochez cette case : GreasED prend le premier numéro libre du dossier "
                         "choisi (choisissez directement la clé USB, ou copiez les fichiers ensuite). Le nom "
                         "saisi plus haut est alors ignoré.\n\n"
                         "Avec FlashFloppy en mode normal, n'importe quel nom convient : inutile de cocher. "
                         "FlashFloppy lit le .hfe pour presque tous les formats ; le firmware d'origine "
                         "n'accepte souvent que des images .img.")).grid(row=10, column=0, columnspan=2, sticky="we", pady=(4, 0))
        aide_repliable(c, _("À quoi servent le mode archivage et le rapport ?"),
                       _("Mode archivage : la disquette est lue une seule fois vers une archive flux .scp "
                       "(la copie la plus fidèle), puis l'image choisie (.adf, .st, .img…) est fabriquée à "
                       "partir de cette archive. Vous obtenez les deux fichiers sans relire la disquette : "
                       "l'image pour l'émulateur, l'archive pour la conservation.\n\n"
                       "Rapport de lecture : un fichier texte à côté de l'image, qui indique la date, le "
                       "lecteur, le format, les commandes, le résultat, la carte des pistes et les "
                       "empreintes (CRC32, MD5, SHA-1) des fichiers. Les empreintes permettent de vérifier "
                       "plus tard qu'une copie est intacte, ou de comparer l'image à une base de données "
                       "de préservation.")).grid(row=7, column=0, columnspan=2, sticky="we", pady=(4, 0))
        ttk.Label(c, textvariable=self.l_apercu, style="Aide.TLabel", justify="left").grid(
            row=8, column=0, columnspan=2, sticky="w", pady=(4, 0))
        self.l_ext_cb.bind("<<ComboboxSelected>>", lambda e: self._maj_ext_lecture())
        for v in (self.l_nom, self.l_dossier):
            v.trace_add("write", lambda *a: self._maj_apercu_nom())
        ext_memo = self.config.get("ext_lecture")
        if ext_memo in formats.extensions_creables():
            self.l_ext_cb.set(formats.libelle_extension(ext_memo))

        a = self._cadre_avance(p)
        self.l_revs, self.l_retries, self.l_seek = tk.StringVar(), tk.StringVar(), tk.StringVar()
        self.l_cyl, self.l_faces, self.l_pas = tk.StringVar(), tk.StringVar(), tk.StringVar(value="1")
        self.l_raw, self.l_reverse, self.l_densel = tk.BooleanVar(), tk.BooleanVar(), tk.StringVar()
        self._champ(a, 0, _("Rotations par piste :"), self.l_revs,
                    _("Vide = valeur du profil (souvent 2 ou 3). Plus de rotations donnent une archive "
                    "flux plus fiable pour une disquette fatiguée (ex. 5), au prix d'un fichier plus gros."))
        self._champ(a, 1, _("Nouvelles tentatives :"), self.l_retries,
                    _("Vide = 3. Nombre de relectures d'une piste dont des secteurs sont illisibles."))
        self._champ(a, 2, _("Repositionnements :"), self.l_seek,
                    _("Vide = 0. Nombre de fois où la tête est ramenée à la piste 0 puis repositionnée "
                    "avant d'abandonner une piste difficile. Essayez 2 sur une disquette récalcitrante."))
        self._champs_pistes(a, 3, self.l_cyl, self.l_faces, self.l_pas)
        self._case(a, 6, _("Flux brut non décodé (--raw)"), self.l_raw,
                   _("Avec un profil et une archive .scp : conserve tout le flux lu, y compris pendant les "
                   "nouvelles tentatives, au lieu de garder seulement la meilleure lecture."))
        self._case(a, 7, _("Inverser les pistes (--reverse)"), self.l_reverse,
                   _("Pour la face B d'une disquette « flippy » retournée dans le lecteur."))
        self._champ_densel(a, 8, self.l_densel)
        self.l_hard = tk.BooleanVar()
        self._case(a, 9, _("Secteurs matériels (--hard-sectors)"), self.l_hard,
                   _("Pour les disquettes « hard-sectored » (un trou d'index par secteur : North Star, "
                   "Micropolis…). Cochée automatiquement quand vous choisissez un tel format."))
        self.l_fake = tk.StringVar()
        self._champ_index_fictif(a, 10, self.l_fake)

        boutons, self.l_resume = self._cd_courant.pied()
        b = ttk.Button(boutons, text=_("Lire la disquette  →"), style="Primaire.TButton", command=self.lancer_lecture)
        b.pack(side="right")
        self.boutons_action.append(b)
        self.l_drive.trace_add("write", lambda *a: self._maj_apercu_nom())

        self.suite = tk.Frame(p, background="#f0fdf4", highlightthickness=1, highlightbackground="#bbf7d0")
        haut = tk.Frame(self.suite, background="#f0fdf4")
        haut.pack(fill="x", padx=14, pady=(10, 4))
        self.suite_badge = schemas.BadgeDisquette(haut, None, "DD", fond="#f0fdf4", cote=58)
        self.suite_badge.pack(side="left", anchor="n", padx=(0, 12))
        colonne = tk.Frame(haut, background="#f0fdf4")
        colonne.pack(side="left", fill="x", expand=True)
        self.suite_texte = tk.Label(colonne, text="", bg="#f0fdf4", fg="#166534", anchor="w",
                                    justify="left", font=(self.police, 10, "bold"))
        self.suite_texte.pack(fill="x")
        self.suite_infos = []
        for coul in ("#14532d", "#14532d", "#9a3412"):
            l = tk.Label(colonne, text="", bg="#f0fdf4", fg=coul, anchor="w", justify="left")
            l.pack(fill="x")
            replier_auto(l)
            self.suite_infos.append(l)
        tk.Label(self.suite, text=_("Et maintenant ?"), bg="#f0fdf4", fg="#166534", anchor="w").pack(
            fill="x", padx=14)
        boutons = tk.Frame(self.suite, background="#f0fdf4")
        boutons.pack(fill="x", padx=14, pady=(6, 12))
        ttk.Button(boutons, text=_("Ranger dans ma collection…"), style="Primaire.TButton",
                   command=self.ranger_disquette).pack(side="left", padx=(0, 6))
        ttk.Button(boutons, text=_("↗  Ouvrir le dossier"),
                   command=lambda: ouvrir_dossier(os.path.dirname(self._fichier_lu))).pack(side="left")
        self.bouton_suite_conv = ttk.Button(boutons, text=_("⇄  Convertir ce fichier…"),
                                            command=self._suite_convertir)
        self.bouton_suite_conv.pack(side="left", padx=6)
        self.bouton_suite_ecr = ttk.Button(boutons, text=_("⤒  L'écrire sur une autre disquette…"),
                                           command=self._suite_ecrire)
        self.bouton_suite_ecr.pack(side="left")
        ttk.Button(boutons, text=_("✉  Signaler le résultat…"), command=self.signaler_resultat).pack(side="right")
        self.bouton_suite_conseil = ttk.Button(boutons, text="", style="Primaire.TButton",
                                               command=self._suite_conseil)
        self.bouton_suite_deviner = ttk.Button(boutons, text=_("🔍  Deviner le format…"),
                                               command=lambda: self.deviner_format(self._fichier_lu))
        self._fichier_lu = ""
        self._suite_ident = None

    def _maj_profil_lecture(self, changer_ext):
        nom = self.l_profil_cb.get()
        self._maj_apercu_nom()
        if hasattr(self, "l_hard") and nom is not None:
            self.l_hard.set(commandes.secteurs_materiels(nom))
        texte = "" if nom is not None else _("Choisissez l'ordinateur d'origine, puis le format de la disquette.")
        self.l_profil_aide.configure(text=texte)
        (self.l_profil_aide.grid if texte else self.l_profil_aide.grid_remove)()
        self._conseil_trois_pouces()
        self._reglages_proposes(nom)
        self._archivage_conseille(nom)
        if changer_ext and nom is not None:
            e = self.l_profil_cb._entree_courante(nom)
            conseil = e[5] if e else machines.extension_conseillee(nom)
            if conseil not in formats.extensions_creables():
                conseil = ".img" if nom else ".scp"
            self.l_ext_cb.set(formats.libelle_extension(conseil))
            self._maj_ext_lecture()

    def _archivage_conseille(self, nom):
        """Formats encore peu sûrs (jamais testés, profil personnel, signal brut) : on coche d'office le
        mode archivage, pour garder la copie flux .scp si l'image se révèle mauvaise. Décochée
        automatiquement si l'on revient à un format courant, sauf si l'utilisateur l'a cochée lui-même."""
        fid = self.l_profil_cb._fid()
        conseille = bool(nom) and ((fid, nom) in machines.ARCHIVAGE_CONSEILLE or profils_perso.est_perso(nom))
        auto = getattr(self, "_archive_auto", False)
        if conseille and not self.l_archive.get():
            self.l_archive.set(True)
            self._archive_auto = True
            self.journaliser(_("Format encore peu testé : le mode archivage est coché, pour garder aussi la "
                               "copie flux .scp. Si l'image ne fonctionne pas, la disquette n'aura pas à être "
                               "relue : le .scp pourra être retraité plus tard."), "info")
        elif not conseille and auto:
            self.l_archive.set(False)
            self._archive_auto = False
        self._maj_apercu_nom()

    def _reglages_proposes(self, nom):
        """Remplit Cylindres / Faces / Pas pour les entrées qui en ont besoin (ex. Epson PF-10),
        seulement si l'utilisateur ne les a pas déjà renseignés ; les retire si on change d'entrée."""
        cle = (self.l_profil_cb._fid(), nom)
        preset = machines.PRESETS.get(cle)
        ancien = getattr(self, "_preset_auto", None)
        if ancien and ancien != cle:
            c, f, p_, _ign = machines.PRESETS[ancien]
            if (self.l_cyl.get(), self.l_faces.get(), self.l_pas.get()) == (c, f, p_):
                self.l_cyl.set("")
                self.l_faces.set("")
                self.l_pas.set("1")
            self._preset_auto = None
        if preset and ancien != cle and not self.l_cyl.get().strip() and not self.l_faces.get().strip() \
                and self.l_pas.get() in ("", "1"):
            c, f, p_, message = preset
            self.l_cyl.set(c)
            self.l_faces.set(f)
            self.l_pas.set(p_)
            self._preset_auto = cle
            self.journaliser(message, "info")

    def _conseil_trois_pouces(self):
        """Amstrad CPC / PCW : lecteur 3" à 40 pistes et une seule tête. On limite la lecture pour ne
        pas pousser la tête contre sa butée et ne pas lire deux fois la même face."""
        if self.l_profil_cb._fid() != "cpc":
            if getattr(self, "_trois_pouces_auto", False) and (self.l_cyl.get(), self.l_faces.get()) == ("0-41", "0"):
                self.l_cyl.set("")
                self.l_faces.set("")
            self._trois_pouces_auto = False
            return
        if not self.l_cyl.get().strip() and not self.l_faces.get().strip():
            self.l_cyl.set("0-41")
            self.l_faces.set("0")
            self._trois_pouces_auto = True
            self.journaliser(_("Amstrad : lecture limitée aux pistes 0 à 41, face 0 (lecteur 3\" à 40 pistes, "
                             "une seule tête). Voir les options avancées pour modifier."), "info")
        texte = (_("Lecteur 3\" (Amstrad) : il n'a que 40 pistes et une seule tête. GreasED lit donc les pistes "
                 "0 à 41, face 0 (options avancées), pour ne pas forcer la tête contre sa butée. Chaque côté "
                 "d'une disquette 3\" est une disquette à part : pour la face B, retournez-la et faites une "
                 "seconde lecture (en ajoutant par exemple « -faceB » au nom). Avec un lecteur 3½\" ou 5¼\" "
                 "80 pistes double face, videz les champs Pistes et Faces des options avancées."))
        self.l_profil_aide.configure(text=texte)
        self.l_profil_aide.grid()

    def _archivage_actif(self):
        return self.l_archive.get() and formats.categorie(self._ext_lecture()) != formats.FLUX

    def _fichiers_lecture(self, chemin):
        """(image, archive .scp ou None, rapport ou None) pour un chemin d'image donné."""
        base = os.path.splitext(chemin)[0]
        scp = base + ".scp" if self._archivage_actif() else None
        rapp = base + "_rapport.txt" if self.l_rapport.get() else None
        return chemin, scp, rapp

    def _nom_lecture(self, numero=None):
        """Nom complet du fichier à créer, selon les options date/série, sans écraser
        un fichier existant (un suffixe « (2) », « (3) »… est ajouté au besoin).
        L'archive .scp et le rapport éventuels doivent eux aussi être libres."""
        base = self.l_nom.get().strip()
        ext = self._ext_lecture()
        base = formats.sans_extension(base, ext)     # « jeu.scp » tapé : pas de « jeu.scp.scp »
        if self.l_date.get():
            base += "_" + datetime.date.today().isoformat()
        dossier = self.l_dossier.get().strip()

        def libre(chemin):
            return not any(f and os.path.exists(f) for f in self._fichiers_lecture(chemin))
        if getattr(self, "l_gotek", None) is not None and self.l_gotek.get():
            n = numero if numero is not None else 0
            while numero is None and n < 9999 and not libre(os.path.join(dossier, f"DSKA{n:04d}{ext}")):
                n += 1
            return os.path.join(dossier, f"DSKA{n:04d}{ext}"), (n if self.l_serie.get() else None)
        if self.l_serie.get():
            n = numero or 1
            while numero is None and not libre(os.path.join(dossier, f"{base}-{n:03d}{ext}")):
                n += 1
            return os.path.join(dossier, f"{base}-{n:03d}{ext}"), n
        chemin = os.path.join(dossier, base + ext)
        k = 2
        while not libre(chemin):
            chemin = os.path.join(dossier, f"{base} ({k}){ext}")
            k += 1
        return chemin, None

    def _maj_apercu_nom(self):
        if not hasattr(self, "l_ext_cb") or not hasattr(self, "l_archive_case"):
            return
        flux = formats.categorie(self._ext_lecture()) == formats.FLUX
        self.l_archive_case.state(["disabled"] if flux else ["!disabled"])
        base = self.l_nom.get().strip()
        if not base or re.search(r'[\\/:*?"<>|]', base):
            self.l_apercu.set("")
            if hasattr(self, "l_resume"):
                self.l_resume.configure(text=_("Indiquez un nom de fichier valide à l'étape 3."))
            return
        chemin, _ign = self._nom_lecture()
        noms = [os.path.basename(f) for f in self._fichiers_lecture(chemin) if f]
        if hasattr(self, "l_resume"):
            fmt = self.l_profil_cb.cb_format.get() if hasattr(self, "l_profil_cb") else ""
            self.l_resume.configure(text=_f('Lecteur {0}  ·  {1}\n→  ', self.l_drive.get(), fmt) + ", ".join(noms))
        texte = _("Fichier(s) qui seront créés : ") + ", ".join(noms)
        if self.l_serie.get():
            texte += _("\n(le numéro augmente à chaque disquette)")
        if flux and self.l_archive.get():
            texte += _("\nLe mode archivage est sans objet : le fichier choisi est déjà une archive flux.")
        self.l_apercu.set(texte)

    def _ext_lecture(self):
        return self.l_ext_cb.get().split(" ")[0] if self.l_ext_cb.get() else ".scp"

    def _maj_ext_lecture(self):
        ext = self._ext_lecture()
        cat = formats.categorie(ext)
        texte = f"{formats.CATEGORIES[cat][0]} — {formats.RESUMES[cat]}" if cat else ""
        nom = self.l_profil_cb.get()
        if cat in (formats.SECTEURS, formats.SECTEURS_PLUS) and nom == formats.AUCUN_PROFIL:
            if formats.profil_requis(ext):
                texte += _("\n⚠ Ce type d'image exige un profil : choisissez le type de disquette à l'étape 2.")
            else:
                texte += _f('\nSans profil, Greaseweazle utilisera « {0} ».', formats.PROFIL_PAR_DEFAUT[ext])
        if ext == ".raw":
            texte += (_("\nNote : le format KryoFlux crée un fichier par piste. Le nom indiqué sert de "
                      "préfixe ; prévoyez un dossier dédié."))
        self.l_ext_aide.configure(text=texte)
        self._maj_apercu_nom()

    def _remplir_profils(self):
        for cb in (getattr(self, "l_profil_cb", None), getattr(self, "e_profil_cb", None),
                   getattr(self, "c_profil_cb", None)):
            if cb is not None:
                cb.disponibles(self.profils_disponibles)
        memo = self.config.get("profil_lecture")
        if memo is not None and not getattr(self, "_profil_memo_applique", False):
            self._profil_memo_applique = True
            self.l_profil_cb.set(memo)
        if self.l_ext_cb.get() == "":
            self._maj_profil_lecture(True)
        else:
            self._maj_profil_lecture(False)
        if hasattr(self, "e_profil_cb"):
            self._maj_fichier_ecriture()
        if hasattr(self, "c_profil_cb"):
            self._maj_conversion()

    def _pas_pour_format_40_pistes(self, code, profil, pas_var, cyl_var, image=None):
        """Format de 40 pistes ou moins (Apple II, PC 360 Ko, Zorba…) : dans un lecteur 80 pistes, il faut un pas
        de tête de 2. GreasED ne peut pas deviner le type du lecteur : il le demande une fois, s'en souvient pour ce
        lecteur, puis règle le pas de tête tout seul. Renvoie False si l'utilisateur annule ou veut examiner."""
        cyls = commandes._cyl_profil(profil) if profil else (formats.cylindres_image(image) if image else None)
        if not cyls or cyls > 42 or (cyl_var.get() or "").strip() or (pas_var.get() or "").strip() not in ("", "1"):
            return True
        types = self.config.setdefault("pistes_lecteur", {})
        # Réponse mémorisée par adresse, avec la vitesse du lecteur à ce moment-là (« 80@360 ») : si un autre
        # lecteur est branché à la même adresse et tourne à une autre vitesse, la question est reposée (cas réel :
        # Tandon 40 pistes à 300 tr/min mis en B à la place du Teac 80 pistes à 360, 6/12/2026).
        choix, _sep, classe_memo = str(types.get(code) or "").partition("@")
        classe = self._classe_vitesse(code)
        change = ""
        if choix in ("40", "80") and classe_memo and classe and classe_memo != classe:
            change = _f("Le lecteur {0} tourne maintenant à {1} tours/min ; quand vous aviez répondu « {2} pistes », "
                        "il tournait à {3} : il a sans doute été changé.\n\n", code, classe, choix, classe_memo)
            choix = None
        elif choix in ("40", "80") and classe_memo and not classe \
                and code not in getattr(self, "_pistes_confirmees", set()):
            # Vitesse pas encore mesurée aujourd'hui : impossible de savoir si c'est le même lecteur. On redemande
            # (une fois par séance) plutôt que d'appliquer l'ancienne réponse sans contrôle.
            change = _f("La dernière fois, vous aviez répondu « {0} pistes » pour le lecteur {1} (il tournait alors à "
                        "{2} tours/min). Sa vitesse n'a pas encore été mesurée aujourd'hui : si vous avez changé de "
                        "lecteur entre-temps, la réponse n'est peut-être plus la bonne. Confirmez, s'il vous plaît.\n\n",
                        choix, code, classe_memo)
            choix = None
        elif choix in ("40", "80") and not classe_memo and classe:
            # Réponse enregistrée par une version précédente, sans vitesse : on la complète avec la vitesse
            # mesurée aujourd'hui, pour pouvoir reposer la question si le lecteur change ensuite.
            types[code] = choix + "@" + classe
            execution.enregistrer_config(self.config)
        if choix not in ("40", "80"):
            # le modèle indiqué dans « Mes lecteurs » donne souvent la réponse (fiche constructeur)
            from . import base_lecteurs
            fiche = base_lecteurs.chercher(str(self.config.get("nom_lecteur", {}).get(code) or ""),
                                           self.config.get("modeles_perso"))
            if fiche and fiche.get("pistes") in (40, 80):
                change += _f("D'après la fiche de votre {0} : lecteur {1} pistes.\n\n", fiche["modele"],
                             fiche["pistes"])
            choix = Dialogue(self.racine, _("Lecteur 40 ou 80 pistes ?"), change + _f(
                "Ce format n'a que {0} pistes. Pour le lire ou l'écrire correctement, GreasED doit savoir quel type de lecteur "
                "est branché en {1} :\n\n"
                "• 80 pistes : lecteur 5¼\" 1,2 Mo (haute densité) ou 720 Ko, et tous les lecteurs 3½\". C'est le cas "
                "le plus courant sur un PC. GreasED fera sauter une piste sur deux à la tête (pas de tête 2).\n"
                "• 40 pistes : lecteur 5¼\" 360 Ko (double densité, souvent marqué « 360K » ou venant d'un vieux PC "
                "ou d'un Apple II).\n\n"
                "Dans le doute, « Examiner la disquette » le trouve tout seul. Votre réponse est mémorisée pour ce "
                "lecteur.", cyls, code), boutons=((_("Annuler"), None), (_("Je ne sais pas — examiner"), "examen"),
                                                  (_("40 pistes"), "40"), (_("80 pistes"), "80"))).resultat
            if choix is None:
                return False
            if choix == "examen":
                self.racine.after_idle(self.examiner_disquette)
                return False
            ancienne = str(types.get(code) or "").partition("@")
            types[code] = choix + ("@" + classe if classe else
                                   "@" + ancienne[2] if ancienne[2] and ancienne[0] == choix else "")
            execution.enregistrer_config(self.config)
            if not hasattr(self, "_pistes_confirmees"):
                self._pistes_confirmees = set()
            self._pistes_confirmees.add(code)
        if choix == "80":
            pas_var.set("2")
            self.journaliser(_f("Lecteur {0} : 80 pistes (mémorisé) — pas de tête réglé sur 2 pour ce format de "
                                "{1} pistes.", code, cyls))
            # Pour ce lancement seulement : resté écrit dans le champ, ce « 2 » s'appliquait aux disquettes
            # suivantes et la question n'était plus posée (constaté le 6/12/2026). La commande est construite
            # avant que la boucle d'événements ne reprenne la main.
            self.racine.after_idle(lambda: pas_var.get() == "2" and pas_var.set(""))
        return True

    def _classe_vitesse(self, code):
        """« 300 » ou « 360 » d'après la dernière vitesse mesurée du jour pour ce lecteur, sinon None."""
        l = self.lecteurs.get(code, {})
        rpm = l.get("rpm")
        if not rpm or l.get("etat") == "absent" or \
                not str(l.get("date", "")).startswith(datetime.date.today().strftime("%d/%m")):
            return None
        return "360" if rpm >= 330 else "300"

    def lancer_lecture(self, numero_serie=None):
        if not self._gw_pret():
            return
        if numero_serie is None and not self._verifier_adresse(self.l_drive):
            return
        nom = self.l_profil_cb.get()
        if nom is None:
            return self._proposer_examen_lecture(numero_serie)
        base = self.l_nom.get().strip()
        if not base or re.search(r'[\\/:*?"<>|]', base):
            return info(self.racine, _("Nom de fichier invalide"),
                        _("Indiquez un nom de fichier sans les caractères \\ / : * ? \" < > |."))
        ext = self._ext_lecture()
        chemin, numero = self._nom_lecture(numero_serie)
        image, scp, chemin_rapport = self._fichiers_lecture(chemin)
        if scp and nom == "" and formats.profil_requis(ext):
            return self._proposer_examen_lecture(numero_serie, _f(
                "Pour fabriquer une image {0} en plus de l'archive flux, Greaseweazle doit savoir quel "
                "format décoder.", ext))
        cible = scp or image
        if not self._dossier_de_sortie(cible):
            return
        if not self._pas_pour_format_40_pistes(self.l_drive.get(), nom, self.l_pas, self.l_cyl):
            return
        if self.l_faces.get() == "1" and nom and geometrie.GEOMETRIE_V123.get(nom, (0, 2))[1] == 1:
            return info(self.racine, _("Réglage à corriger"),
                        _f("Le profil « {0} » ne décrit qu'une face : Greaseweazle ne peut pas y ranger la "
                           "face 1. Pour lire la face B dans une image séparée, choisissez « hswap » dans "
                           "Faces (options avancées).", nom))
        try:
            args = commandes.lire(self.prefixe, cible, self.l_drive.get(), nom,
                                  self.l_revs.get(), self.l_retries.get(), self.l_seek.get(),
                                  self.l_cyl.get(), self.l_faces.get(), self.l_pas.get(),
                                  self.l_raw.get(), self.var_device.get(), self.l_densel.get(),
                                  self.l_reverse.get(), self.l_hard.get(), self.l_fake.get())
            if scp:  # contrôle des paramètres de conversion avant de lire
                commandes.specification_pistes(self.l_cyl.get(), self.l_faces.get(), self.l_pas.get())
        except commandes.ErreurParametre as err:
            return info(self.racine, _("Réglage à corriger"), str(err))
        cat = formats.categorie(ext)
        fam, fmt = self.l_profil_cb.cb_famille.get(), self.l_profil_cb.cb_format.get()
        recap = [
            _("Vous allez LIRE une disquette. Elle ne sera pas modifiée."),
            "",
            _f('Lecteur : {0}', self.l_drive.get()),
            _f('Ordinateur : {0}', fam),
            _f('Format : {0}', fmt) + (_f('  (profil gw « {0} »)', profils_perso.nom_gw(nom)) if nom else ""),
            "",
        ]
        if scp:
            recap += [
                _("Mode archivage — une seule lecture, deux fichiers :"),
                _f('  1. archive flux : {0}', scp),
                _f("  2. image {0} fabriquée à partir de l'archive : {1}", ext, image),
            ]
        else:
            recap += [_f('Fichier créé : {0}', image), _f('Type : {0} ({1})', formats.CATEGORIES[cat][0], ext)]
        if chemin_rapport:
            recap.append(_f('Rapport : {0}', chemin_rapport))
        recap += [
            "",
            _("Résultat attendu : ") + (_("l'archive puis l'image") if scp else _("un fichier image")) +
            _(" sur votre ordinateur. La carte des pistes montre l'état de chaque piste."),
            "",
            _("Commande exécutée :"),
            execution.texte_commande(args),
        ]
        if scp:
            recap.append(_("puis : gw convert (archive → image), avec le même format"))
        alertes = self._alertes_lecteur(self.l_drive.get(), nom, self.l_pas.get(), self.l_profil_cb._entree_courante(nom))
        if alertes:
            recap[6:6] = [_("⚠ À vérifier avant de lancer :")] + ["  • " + a for a in alertes] + [""]
        recap += ["", _("Conseil : ouvrez le volet (ou regardez par la fenêtre de la pochette) avant de lire. Des "
                        "taches ou un voile blanchâtre signalent de la moisissure : ne lisez pas cette disquette "
                        "telle quelle, elle encrasserait la tête et pourrait contaminer les suivantes.")]
        base_tapee = formats.sans_extension(self.l_nom.get().strip(), ext)
        if numero is None and not self.l_gotek.get() and not self.l_date.get() \
                and os.path.splitext(os.path.basename(image))[0] != base_tapee:
            recap[2:2] = [_f("⚠ Un fichier « {0} » existe déjà dans ce dossier : celui-ci s'appellera « {1} ». "
                             "Si c'est une autre disquette, annulez et changez le nom à l'étape 3.",
                             base_tapee, os.path.basename(image)), ""]
        if numero is not None:
            recap.insert(2, _f('Série de disquettes : disquette n° {0}. Après chaque lecture réussie, GreasED proposera de lire la suivante.', numero))
        if numero_serie is None and not question(self.racine, _("Récapitulatif de la lecture"),
                                                 "\n".join(recap), oui=_("Lancer la lecture")):
            return
        self.config.update({
            "dossier_lecture": self.l_dossier.get().strip(), "drive": self.l_drive.get(),
            "nom_lecture": self.l_nom.get().strip(), "ext_lecture": ext, "profil_lecture": nom,
            "date_lecture": self.l_date.get(), "serie_lecture": self.l_serie.get(),
            "rapport_lecture": self.l_rapport.get(), "archive_lecture": self.l_archive.get(),
            "gotek_lecture": self.l_gotek.get()})
        titre = _("Lecture de la disquette") + (f" n° {numero}" if numero else "")
        self.suite.pack_forget()
        contexte = {"image": image, "scp": scp, "rapport": chemin_rapport, "numero": numero,
                    "lecteur": self.l_drive.get(), "fid": self.l_profil_cb._fid(),
                    "profil": nom, "famille": fam, "format": fmt, "commandes": [execution.texte_commande(args)],
                    "debut": datetime.datetime.now()}

        def apres_lecture(code, sortie):
            contexte.update(sortie=sortie, etats=dict(self.etats_pistes), plage=self._plage_courante,
                            details=dict(self.carte.details),
                            echec=self._dernier_echec, arret=self._dernier_arret)
            if scp and not self._dernier_echec:
                try:
                    faces_conv = "0" if self.l_faces.get() == "hswap" else self.l_faces.get()  # déjà inversée dans le .scp
                    # Pas de « step » ici : avec un pas de tête de 2, l'archive .scp range déjà les pistes à leur
                    # numéro logique (piste 1 = piste physique 2). Le redonner à gw convert lui ferait lire une piste
                    # sur deux de l'archive (constaté le 5/12/2026 : 560/560 à la lecture, 16/288 dans le .do).
                    conv = commandes.convertir(self.prefixe, scp, image, nom, self.l_cyl.get(), faces_conv, None)
                except commandes.ErreurParametre as err:
                    self.journaliser(_f('Image {0} non créée : {1}', ext, err), "erreur")
                    return self._fin_lecture(contexte)
                contexte["commandes"].append(execution.texte_commande(conv))
                self.executer(conv, _f("Création de l'image {0} à partir de l'archive", ext),
                              apres=lambda c, s: (contexte.update(sortie_conv=s), self._fin_lecture(contexte)))
            else:
                self._fin_lecture(contexte)
        self._taille_carte(self.l_profil_cb, nom)
        self.executer(args, titre, apres=apres_lecture)

    def _signaler_secteurs_marques(self, image, sortie=""):
        """Image de secteurs contenant des secteurs « -=[BAD SECTOR]=- ». Si gw vient d'annoncer des secteurs
        illisibles (sortie), ce sont eux : on explique simplement la marque. Sinon gw a annoncé 100 % alors que
        l'image est marquée : cas d'une archive .scp recodée par une ancienne version de GreasED."""
        if formats.categorie(formats.extension(image)) not in (formats.SECTEURS, formats.SECTEURS_PLUS):
            return 0
        n = analyse.octets_marques_illisibles(image)
        if n and analyse.secteurs_illisibles(sortie):
            self.journaliser(_f("Les secteurs illisibles ({0} Ko) sont remplis dans l'image par la marque "
                                "« -=[BAD SECTOR]=- » : un émulateur ou un logiciel qui les lit verra des "
                                "données abîmées. Pour les récupérer, relisez la disquette avec un autre lecteur "
                                "ou après nettoyage de la tête.", langue.nombre(n / 1024, 1)), "alerte")
        elif n:
            self.journaliser(_f("⚠ Attention : {0} Ko de l'image ne contiennent que la marque "
                                "« -=[BAD SECTOR]=- » : ces secteurs n'ont pas été lus, malgré le bilan affiché. "
                                "L'archive d'origine ne contenait probablement pas le signal brut de la "
                                "disquette : relisez-la avec cette version de GreasED.", langue.nombre(n / 1024, 1)), "erreur")
        return n

    def _fin_lecture(self, ctx):
        """Dernière étape d'une lecture : rapport, « Et maintenant ? », disquette suivante."""
        if ctx.get("arret"):
            return
        if getattr(self, "_pas_pour_cette_disquette", False) and not ctx.get("numero"):
            # double pas trouvé par l'examen : valable pour cette disquette seulement (sinon la suivante,
            # souvent 80 pistes, serait lue une piste sur deux sans que personne ne pense à le remettre à 1)
            self._pas_pour_cette_disquette = False
            if self.l_pas.get() == "2":
                self.l_pas.set("1")
                self.journaliser(_("« Pas de tête » remis à 1 : le double pas trouvé par l'examen ne valait que "
                                   "pour cette disquette."), "info")
        if ctx["scp"] and ctx.get("plage"):
            # La carte doit montrer le résultat de la LECTURE, pas celui de la conversion.
            self.carte.preparer(*ctx["plage"])
            for (c, h), etat in ctx.get("etats", {}).items():
                self.carte.marquer(c, h, etat, ctx.get("details", {}).get((c, h)))
            self.carte.terminer()
            if getattr(self, "_derniere_grille", None):
                self.carte.afficher_secteurs(self._derniere_grille)
        ctx["grille"] = getattr(self, "_derniere_grille", None) or {}
        if not ctx["echec"]:
            manque = analyse.secteurs_illisibles(ctx.get("sortie", ""))
            produits = " + ".join(os.path.basename(f) for f in (ctx["scp"], ctx["image"])
                                  if f and os.path.exists(f))
            if manque:
                self.var_statut.set(_f('Lecture terminée ({0}), mais {1} secteur(s) illisible(s).', produits, manque[0]))
            elif ctx["scp"] and produits:
                self.var_statut.set(_f('Lecture terminée avec succès : {0}.', produits))
        # Vitesse : celle mesurée par « gw rpm » juste avant la lecture, plus sûre qu'une estimation.
        # Seulement une mesure du jour : le lecteur a pu être changé depuis.
        connu = self.lecteurs.get(ctx.get("lecteur"), {})
        rpm = (connu.get("rpm") if connu.get("etat") in ("disquette", "vide", "defaut")
               and str(connu.get("date", "")).startswith(datetime.date.today().strftime("%d/%m")) else None)
        sup = analyse.support(ctx.get("sortie", ""), rpm=rpm, famille=ctx.get("fid"), profil=ctx.get("profil"))
        ident = None
        if not ctx["echec"] and formats.categorie(formats.extension(ctx["image"])) in (
                formats.SECTEURS, formats.SECTEURS_PLUS):
            ident = identification.identifier(ctx["image"])
            self._signaler_secteurs_marques(ctx["image"], ctx.get("sortie_conv") or ctx.get("sortie", ""))
        if sup and ctx.get("lecteur"):
            self._noter_lecteur(ctx["lecteur"], "disquette", sup=sup)
        if sup:
            ctx["support"] = analyse.texte_support(sup) + f" ({sup['raison']})"
            self.journaliser(_("Disquette : ") + analyse.texte_support(sup) + ".", "info")
        if analyse.face_1_muette(ctx.get("sortie", "")):
            self.journaliser(_("Toute la face 1 est illisible, alors que la face 0 se lit bien. Trois "
                               "explications possibles : la disquette n'a été enregistrée que sur une face ; "
                               "le lecteur est simple face (une seule tête) ; ou sa tête du haut est sale ou "
                               "défectueuse. Pour trancher, lisez la même disquette dans un autre lecteur."),
                             "alerte")
        if ident:
            ctx["identification"] = ident.resume() + (_f('. Fichiers : {0}', ident.liste_fichiers(30))
                                                       if ident.fichiers else "")
            self.journaliser(_("Contenu : ") + ident.resume() + ".", "ok")
        if not ctx["echec"] and str(ctx.get("profil") or "").startswith("apple2"):
            # Constaté sur des originaux Activision et Hayden : 560/560 et pourtant écran noir au démarrage.
            self.journaliser(_("Apple II : les jeux du commerce étaient souvent protégés contre la copie. Même "
                               "complète, l'image .do peut ne pas démarrer : seule l'archive flux .scp garde "
                               "la protection.") + " " + (
                _("Gardez-la précieusement.") if ctx["scp"] else
                _("Pour un original du commerce, refaites une lecture en mode archivage (.scp).")), "info")
        if ctx["rapport"] and not ctx["echec"]:
            self._ecrire_rapport(ctx)
        self._ctx_suite = ctx
        self._proposer_suite(ctx["image"] if os.path.exists(ctx["image"]) or not ctx["scp"] else ctx["scp"],
                             ctx.get("sortie", ""), echec=ctx["echec"], ident=ident, sup=sup,
                             serie=bool(ctx["numero"]))
        if ctx["numero"]:
            self._apres_serie(ctx["numero"], ctx.get("sortie", ""), echec=ctx["echec"])

    def _ecrire_rapport(self, ctx):
        sortie = ctx.get("sortie", "")
        manque = analyse.secteurs_illisibles(sortie)
        if manque:
            resultat = _f('incomplet — {0} secteur(s) illisible(s)', manque[0]) + (_f(' sur {0}', manque[1]) if manque[1] else "")
        else:
            m = None
            for m in re.finditer(r"Found (\d+) sectors of (\d+)", sortie):
                pass
            resultat = _f('complet — {0} secteurs sur {1}', m.group(1), m.group(2)) if m else _("terminé (flux capturé)")
        motif = analyse.motif_regulier(sortie)
        infos = [
            (_("Date de la lecture"), _f("{0:%d/%m/%Y à %H:%M:%S}", ctx['debut'])),
            ("GreasED", VERSION + (_f(' (essai {0})', BUILD) if BUILD else "")),
            (_("Greaseweazle (outils)"), self.version_gw or "?"),
            (_("Appareil"), getattr(self, "appareil_txt", "") or _("non interrogé (bouton « Détecter l'appareil »)")),
            (_("Lecteur"), self.l_drive.get()),
            (_("Ordinateur"), ctx["famille"]),
            (_("Format"), ctx["format"] + (_f(' (profil gw « {0} »)', profils_perso.nom_gw(ctx['profil'])) if ctx["profil"] else "")),
            (_("Résultat"), resultat),
        ]
        if ctx.get("support"):
            infos.append((_("Disquette"), ctx["support"]))
        if motif:
            infos.append((_("Remarque"), motif))
        ident = ctx.get("identification")
        if ident:
            infos.append((_("Contenu identifié"), ident))
        fichiers = [f for f in (ctx["scp"], ctx["image"]) if f]
        try:
            texte = rapport.rediger(infos, fichiers, ctx.get("etats", {}), ctx.get("plage"),
                                    ctx["commandes"], sortie, ctx.get("grille"))
            rapport.ecrire(ctx["rapport"], texte)
            self.journaliser(_f('Rapport enregistré : {0}', os.path.basename(ctx['rapport'])), "ok")
        except OSError as err:
            self.journaliser(_f("Impossible d'enregistrer le rapport : {0}", err), "erreur")

    def _proposer_suite(self, chemin, sortie_lecture="", echec=False, ident=None, sup=None, serie=False):
        """Après une lecture réussie : ce qui a été lu, puis ouvrir, convertir ou écrire le fichier."""
        if echec or self._dernier_echec:
            self.suite.pack_forget()
            return
        self._fichier_lu = chemin
        self._suite_ident = ident
        existe = os.path.isfile(chemin)
        incomplet = analyse.secteurs_illisibles(sortie_lecture)
        texte = (_f('✔ Disquette lue : {0}', os.path.basename(chemin)) if existe else
                 _f('✔ Disquette lue (fichiers créés dans {0})', os.path.dirname(chemin)))
        if incomplet:
            texte = texte.replace("✔", "⚠") + _f('  —  {0} secteur(s) illisible(s)', incomplet[0])
        self.suite_texte.configure(text=texte, fg="#9a3412" if incomplet else "#166534")
        if sup:
            self.suite_badge.dessiner(sup["taille"], sup["densite"])
            self.suite_badge.pack(side="left", anchor="n", padx=(0, 12), before=self.suite_texte.master)
        else:
            self.suite_badge.pack_forget()
        lignes = [_("Disquette : ") + analyse.texte_support(sup) if sup else "",
                  (_("Contenu : ") + ident.resume() + (_f('. Fichiers : {0}', ident.liste_fichiers(8))
                                                     if ident.fichiers else "")) if ident else "",
                  ""]
        conseil = None
        choisie = machines.famille_de(self.l_profil_cb.get() or "")
        if ident and ident.famille and ident.profil and choisie != ident.famille:
            conseil = ident
            lignes[2] = (_f("Le contenu ressemble à une disquette {0}, mais le format choisi est celui d'une autre machine. Format conseillé : {1} (profil « {2} »).", ident.systeme, ident.extension, ident.profil))
        for l, t in zip(self.suite_infos, lignes):
            l.configure(text=t)
            if t:
                l.pack(fill="x")
            else:
                l.pack_forget()
        for b in (self.bouton_suite_conv, self.bouton_suite_ecr):
            b.state(["!disabled"] if existe else ["disabled"])
        if conseil:
            self.bouton_suite_conseil.configure(text=_f("Créer l'image {0} conseillée…", conseil.extension))
            self.bouton_suite_conseil.pack(side="left", padx=(6, 0))
        else:
            self.bouton_suite_conseil.pack_forget()
        if existe and formats.categorie(formats.extension(chemin)) == formats.FLUX:
            self.bouton_suite_deviner.pack(side="left", padx=(6, 0))
        else:
            self.bouton_suite_deviner.pack_forget()
        self.suite.pack(fill="x", pady=(14, 0))
        self.racine.after(150, lambda: self._defiler_vers(self.suite))
        if existe and formats.categorie(formats.extension(chemin)) == formats.FLUX \
                and self.l_profil_cb.get() == "" and not serie:
            # « Je ne sais pas » : proposer tout de suite de trouver la machine d'origine
            self.racine.after(400, lambda c=chemin: self._proposer_deviner_apres_lecture(c))

    def _proposer_deviner_apres_lecture(self, chemin):
        if Dialogue(self.racine, _("Copie universelle terminée"),
                    _f("La disquette est sauvegardée dans {0} : rien n'est perdu.\n\n"
                       "Voulez-vous que GreasED cherche maintenant de quelle machine elle vient ? Il analyse "
                       "l'archive qu'il vient de créer, sans relire la disquette. S'il trouve, il vous propose "
                       "de créer en plus une image utilisable dans un émulateur.", os.path.basename(chemin)),
                    boutons=((_("Plus tard"), False), (_("Chercher le format"), True))).resultat:
            self.deviner_format(chemin)

    def _defiler_vers(self, widget):
        """Fait défiler la page qui contient « widget » jusqu'à lui (il était souvent hors de vue)."""
        w = widget.master
        while w is not None and not isinstance(w, CadreDefilant):
            w = w.master
        if w is None:
            return
        w.update_idletasks()
        hauteur = w.interieur.winfo_height() or 1
        y = widget.winfo_rooty() - w.interieur.winfo_rooty()
        w.canvas.yview_moveto(max(y - 20, 0) / hauteur)

    def _suite_conseil(self):
        """Prépare la conversion vers le format conseillé par l'identification du contenu."""
        ident = self._suite_ident
        if not ident:
            return
        source = self._fichier_lu
        scp = os.path.splitext(source)[0] + ".scp"
        self._preparer_conversion(scp if os.path.exists(scp) else source, ident.profil, ident.extension)

    CANDIDATS_FORMAT = [("ibm.1440", ".img"), ("ibm.720", ".img"), ("ibm.1200", ".img"), ("ibm.360", ".img"),
                         ("amiga.amigados", ".adf"), ("amiga.amigados_hd", ".adf"), ("atarist.800", ".st"),
                         ("atarist.880", ".st"), ("mac.800", ".img"), ("commodore.1581", ".d81"),
                         ("commodore.1541", ".d64"), ("apple2.appledos.140", ".do")]

    def examiner_disquette(self):
        """Lecture rapide de quelques pistes en flux brut, puis recherche du format et du contenu.
        Pistes lues : 0-1 (amorce, FAT, catalogue), 17-18 (catalogue Commodore 1541) et 40
        (bloc racine Amiga). Le fichier temporaire est supprimé à la fin."""
        import tempfile
        if not self._gw_pret():
            return
        self._suite_examen = getattr(self, "_suite_examen_prochaine", None)
        self._suite_examen_prochaine = None
        dossier = tempfile.mkdtemp(prefix="greased-examen-")
        scp = os.path.join(dossier, "examen.scp")
        pas = self.l_pas.get() if self.l_pas.get() in ("1", "2") else "1"
        cylindres = "0-1,17-18" if pas == "2" else "0-1,17-18,40"
        self._examen_pas = pas
        try:
            args = commandes.lire(self.prefixe, scp, self.l_drive.get(), "", revs="2", cylindres=cylindres,
                                  pas=pas, device=self.var_device.get(), fake_index=self.l_fake.get())
        except commandes.ErreurParametre as err:
            return info(self.racine, _("Réglage à corriger"), str(err))
        self._examen = dossier

        def apres(code, sortie):
            if code != 0 or self._dernier_arret or not os.path.isfile(scp):
                import shutil
                shutil.rmtree(dossier, ignore_errors=True)
                self._examen = None
                return
            flux = [int(n) for n in re.findall(r"Raw Flux \((\d+) flux", sortie)]
            self._examen_flux = max(flux) if flux else None
            self.deviner_format(scp, examen=True)
        self.journaliser(_("Examen rapide : lecture de quelques pistes…"), "titre")
        self.executer(args, _("Examen rapide de la disquette"), apres=apres)

    def _proposer_examen_lecture(self, numero_serie=None, raison=None):
        """Format inconnu au moment de lire : plutôt que renvoyer l'utilisateur à l'étape 2,
        proposer de le trouver (Examiner la disquette) ; la lecture démarre ensuite toute seule."""
        texte = ((raison + "\n\n") if raison else _("Le format de la disquette n'est pas encore choisi.") + "\n\n") + _(
            "• Trouver le format (conseillé si vous ne le connaissez pas) : la disquette étant dans le "
            "lecteur, GreasED lit quelques pistes (rien n'est écrit), vous montre le format trouvé, puis la "
            "sauvegarde démarre.\n\n"
            "• Choisir moi-même : choisissez l'ordinateur d'origine, puis le format, à l'étape 2 de cette page.")
        choix = Dialogue(self.racine, _("Quel format ?"), texte,
                         boutons=((_("Choisir moi-même"), None), (_("Trouver le format"), True))).resultat
        if choix:
            self._suite_examen_prochaine = lambda: self.lancer_lecture(numero_serie)
            self.examiner_disquette()

    @staticmethod
    def tous_les_formats():
        """Tous les profils connus de GreasED (hors flux brut et profils perso), sauf les formats courants
        déjà essayés en premier : (profil, extension)."""
        deja = {p for p, _e in Application.CANDIDATS_FORMAT}
        res = []
        for p in sorted(machines.PAR_PROFIL):
            # zx.rocky.ss40 : définition défectueuse dans gw 1.23 (« cylinder out of range »), constaté le 5/12/2026
            if not p or p in deja or p.startswith("raw.") or p in ("ibm.scan", "zx.rocky.ss40") \
                    or machines.famille_de(p) == machines.PERSO:
                continue
            ext = machines.extension_conseillee(p)
            if formats.categorie(ext) not in (formats.SECTEURS, formats.SECTEURS_PLUS):
                ext = ".img"
            res.append((p, ext))
        return res

    def deviner_format(self, scp, examen=False, tous=False):
        """Essaie les formats courants sur les premières pistes d'une archive flux, puis
        identifie le contenu avec le meilleur. Aucun fichier de l'utilisateur n'est modifié."""
        import tempfile
        if not self._gw_pret():
            return
        if not os.path.isfile(scp) or formats.categorie(formats.extension(scp)) != formats.FLUX:
            return info(self.racine, _("Archive flux nécessaire"),
                        _("Choisissez d'abord une archive flux (.scp) comme fichier d'entrée."))
        self._devine = {"scp": scp, "dossier": tempfile.mkdtemp(prefix="greased-format-"),
                        "scores": [], "rang": 0, "examen": examen, "tous": tous,
                        "candidats": (list(self.CANDIDATS_FORMAT) + self.tous_les_formats()) if tous
                        else list(self.CANDIDATS_FORMAT)}
        self._silencieux = True
        self.journaliser(_f("Recherche du format : essai de {0} formats sur les pistes 0 et 1…",
                            len(self._devine["candidats"])) if tous else
                         _("Recherche du format : essai des formats courants sur les pistes 0 et 1…"), "titre")
        self._devine_suivant()

    def _devine_suivant(self):
        d = self._devine
        if d["rang"] >= len(d["candidats"]):
            return self._devine_complet()
        profil, ext = d["candidats"][d["rang"]]
        d["rang"] += 1
        sortie = os.path.join(d["dossier"], f"essai{d['rang']}{ext}")
        try:
            args = commandes.convertir(self.prefixe, d["scp"], sortie, profil, cylindres="0-1")
        except commandes.ErreurParametre:
            return self._devine_suivant()
        self.executer(args, _f('Recherche du format ({0}/{1}) : {2}', d['rang'], len(d["candidats"]), profil),
                      apres=lambda code, s, p=profil, e=ext: self._devine_score(p, e, s))

    def _devine_score(self, profil, ext, sortie):
        if self._dernier_arret:
            import shutil
            self._silencieux = False
            shutil.rmtree(self._devine["dossier"], ignore_errors=True)
            self._fin_examen()
            return self.journaliser(_("Recherche du format interrompue."), "alerte")
        lus = attendus = 0
        meilleur = {}
        for l in sortie.splitlines():
            sp = analyse.secteurs_piste(l)
            if sp:
                cle = sp[:2]
                if sp[3] >= meilleur.get(cle, (0, 0))[1]:
                    meilleur[cle] = (max(sp[2], meilleur.get(cle, (0, 0))[0]), sp[3])
        for a, b in meilleur.values():
            lus, attendus = lus + a, attendus + b
        if attendus:
            self._devine["scores"].append((lus / attendus, lus, profil, ext))
            self._devine.setdefault("pistes", {})[profil] = meilleur
        self._devine_suivant()

    def _devine_complet(self):
        """Décodage complet du meilleur format. Si plusieurs formats sont à égalité sur les pistes 0 et 1
        (ex. PC 360 Ko et PC 720 Ko : mêmes secteurs, nombre de pistes différent), on les décode tous
        entièrement (3 au plus) et on garde celui qui lit le mieux toute la disquette."""
        d = self._devine
        scores = sorted(d["scores"], reverse=True)
        if not scores or scores[0][0] < 0.5:
            self._devine_fin(None, None, scores)
            return
        egaux = [sc for sc in scores if sc[0] >= scores[0][0] - 0.02 and sc[1] >= scores[0][1]][:3]
        d["complets"] = []

        def suivant(i=0):
            if i >= len(egaux):
                # meilleur décodage complet (secteurs trouvés / attendus) ; en cas d'égalité, l'ordre initial
                meilleur = max(d["complets"], key=lambda c: c[0]) if d["complets"] else None
                if not meilleur:
                    return self._devine_fin(scores[0], None, scores)
                _t, sc, sortie, s = meilleur
                ordre = [sc] + [x for x in scores if x is not sc]
                return self._devine_fin(sc, sortie, ordre, s)
            sc = egaux[i]
            _taux, _ign, profil, ext = sc
            sortie = os.path.join(d["dossier"], f"complet{i}" + ext)
            try:
                args = commandes.convertir(self.prefixe, d["scp"], sortie, profil)
            except commandes.ErreurParametre:
                return suivant(i + 1)

            def fini(code, s, sc=sc, sortie=sortie):
                if self._dernier_arret:
                    return self._devine_fin(sc, None, scores)
                m = analyse.secteurs_illisibles(s)
                taux_complet = (1 - m[0] / m[1]) if m and m[1] else (1.0 if code == 0 else 0.0)
                d["complets"].append((taux_complet, sc, sortie, s))
                suivant(i + 1)
            self.executer(args, _f('Recherche du format : décodage complet avec {0}', profil), apres=fini)
        suivant()

    def _double_pas_probable(self, d, profil):
        """Signature d'une disquette 40 pistes lue dans un lecteur 80 pistes sans double pas : la piste 0
        se décode, mais la piste 1 relit la même piste 0 (mauvais numéro de piste) et rien ne passe."""
        pistes = d.get("pistes", {}).get(profil) or {}

        def taux(c):
            lus = sum(v[0] for (cc, _h), v in pistes.items() if cc == c)
            att = sum(v[1] for (cc, _h), v in pistes.items() if cc == c)
            return lus / att if att else None
        t0, t1 = taux(0), taux(1)
        return t0 is not None and t1 is not None and t0 >= 0.9 and t1 <= 0.1

    def _devine_fin(self, meilleur, image, scores, sortie_complete=""):
        import shutil
        self._silencieux = False
        d = self._devine
        ident = identification.identifier(image) if image else None
        shutil.rmtree(d["dossier"], ignore_errors=True)
        examen = d.get("examen")
        if not meilleur:
            return self._examen_sans_format(d)
        taux, _ign, profil, ext = meilleur
        if examen and getattr(self, "_examen_pas", "1") == "1" and not ident \
                and any(self._double_pas_probable(d, p) for t, _i, p, _e in scores[:3] if t > 0):
            # 40 pistes dans un lecteur 80 pistes : on recommence en double pas, sans rien demander
            suite = getattr(self, "_suite_examen", None)
            self._suite_examen = None
            self._fin_examen()
            self.journaliser(_("Examen : la piste 0 se lit mais la piste 1 relit la même piste — signe d'une "
                               "disquette 40 pistes dans un lecteur 80 pistes. Nouvel examen en « double pas » "
                               "(pas de tête 2, réglage gardé pour la lecture)."), "alerte")
            self.l_pas.set("2")
            self._pas_pour_cette_disquette = True     # remis à 1 après la lecture de cette disquette
            self._suite_examen_prochaine = suite
            self._double_pas_auto = True
            return self.racine.after(200, self.examiner_disquette)
        complet = analyse.secteurs_illisibles(sortie_complete) if sortie_complete else None
        confiance = taux
        if complet and complet[1]:
            confiance = min(taux, 1 - complet[0] / complet[1])
        if not ident and confiance < 0.8:
            deux = self._deux_formats(d, scores)
            if deux:
                return self._dialogue_deux_formats(d, deux)
            return self._format_incertain(d, scores, profil, ext, confiance)
        if examen:
            self._fin_examen()     # (après les cas ci-dessus, qui peuvent encore avoir besoin de l'archive d'examen)
        if ident and ident.profil:
            profil, ext = ident.profil, ident.extension
        e = machines.entree(profil)
        fam = machines.famille(machines.famille_de(profil))
        nom_format = f"{fam[1]} — {e[1]}" if e and fam else profil
        lignes = [_f('Format probable : {0}', nom_format),
                  _f('Profil Greaseweazle : {0}   ·   image conseillée : {1}', profil, ext),
                  _f('Sur les pistes 0 et 1, {0} % des secteurs attendus ont été décodés avec ce format.', round(taux * 100))]
        if ident:
            lignes.append("")
            lignes.append(_("Contenu : ") + ident.resume() + ".")
            if ident.fichiers:
                lignes.append(_("Fichiers : ") + ident.liste_fichiers(20))
        autres = [f"{p} : {round(t * 100)} %" for t, _ign, p, _ign in scores[1:4] if t > 0]
        deux = self._deux_formats(d, scores)
        if deux and profil in (deux[0][0], deux[1][0]):
            autre_face = 1 if profil == deux[0][0] else 0
            p_autre = deux[autre_face][0]
            lignes += ["", _f("Remarque : la face {0} contient autre chose, qui se décode avec un autre format ({1}). "
                              "La disquette a sans doute été reformatée d'un seul côté par une autre machine ; "
                              "l'archive .scp garde les deux faces.", autre_face, p_autre)]
        if autres:
            lignes += ["", _("Autres formats essayés : ") + ", ".join(autres)]
        estimation = ["", _("C'est une estimation : vérifiez qu'elle correspond à la disquette d'origine.")]
        self.journaliser(_f('Recherche du format : {0} ({1}).', nom_format, profil), "ok")
        if examen:
            lignes[2] = _f('Sur les premières pistes, {0} % des secteurs attendus ont été décodés avec ce format.', round(taux * 100))
            if getattr(self, "_double_pas_auto", False):
                self._double_pas_auto = False
                lignes += ["", _("Disquette 40 pistes dans un lecteur 80 pistes : GreasED a réglé « Pas de tête » "
                                 "sur 2 (options avancées de la page Lire), la lecture l'utilisera.")]
            incomplet = taux < 0.95
            if incomplet:
                # secteurs manquants dès les premières pistes : disquette abîmée… ou protection anti-copie
                lignes += ["", _("Attention : certains secteurs n'ont pas pu être décodés. La disquette est peut-être "
                                 "abîmée, ou protégée contre la copie (fréquent pour les jeux). Une image de secteurs "
                                 "et la duplication ne reproduisent pas une protection : pour ne rien perdre, gardez "
                                 "une archive flux .scp. « Utiliser ce format » coche donc aussi le mode archivage.")]
                self.journaliser(_("Examen : secteurs manquants dès les premières pistes (disquette abîmée ou "
                                   "protégée) ; mode archivage conseillé."), "alerte")
            lignes += estimation
            suite = getattr(self, "_suite_examen", None)      # examen lancé par « Dupliquer une disquette »
            self._suite_examen = None
            choix = Dialogue(self.racine, _("Format probable de la disquette"), "\n".join(lignes),
                             boutons=((_("Annuler") if suite else _("Fermer"), False),
                                      (_("Utiliser ce format et continuer la copie")
                                       if getattr(suite, "copie", False) else
                                       _("Utiliser ce format et lancer la sauvegarde") if suite else
                                       _("Utiliser ce format pour la lecture"), True))).resultat
            if choix and suite:
                self.racine.after(200, suite)
            if choix:
                self.l_profil_cb.set(profil)
                self._maj_profil_lecture(True)
                if ext in formats.extensions_creables():
                    self.l_ext_cb.set(formats.libelle_extension(ext))
                    self._maj_ext_lecture()
                if incomplet:
                    self.l_archive.set(True)
                    self._archive_auto = False      # choix motivé : ne pas le décocher en changeant de format
                    self._maj_apercu_nom()
            return
        lignes += estimation
        choix = Dialogue(self.racine, _("Format probable de l'archive"), "\n".join(lignes),
                         boutons=((_("Fermer"), False), (_f("Créer l'image {0}…", ext), True))).resultat
        # Même en fermant la fenêtre, le format trouvé reste proposé sur la page Convertir
        self._preparer_conversion(d["scp"], profil, ext, aller=bool(choix), nom_format=nom_format)
        if not choix:
            self.journaliser(_("Format trouvé gardé sur la page Convertir : il suffit d'y cliquer sur "
                               "« Convertir » pour créer l'image."), "info")

    @staticmethod
    def _taux_faces(d, profil):
        """{face: taux de secteurs décodés} pour un profil essayé."""
        pistes = d.get("pistes", {}).get(profil) or {}
        res = {}
        for h in (0, 1):
            lus = sum(v[0] for (_c, hh), v in pistes.items() if hh == h)
            att = sum(v[1] for (_c, hh), v in pistes.items() if hh == h)
            if att:
                res[h] = lus / att
        return res

    def _deux_formats(self, d, scores):
        """Chaque face lue parfaitement, mais avec deux formats différents (disquette reformatée d'un seul côté
        par une autre machine, ou disquette « flippy ») : {face: (profil, extension)} ou None."""
        meilleurs = {}
        for _t, _l, p, e in scores:
            for h, t in self._taux_faces(d, p).items():
                if t >= 0.9 and t > meilleurs.get(h, (0,))[0]:
                    meilleurs[h] = (t, p, e)
        if len(meilleurs) == 2 and meilleurs[0][1] != meilleurs[1][1] \
                and self._taux_faces(d, meilleurs[0][1]).get(1, 0) < 0.5 \
                and self._taux_faces(d, meilleurs[1][1]).get(0, 0) < 0.5:
            return {h: (meilleurs[h][1], meilleurs[h][2]) for h in (0, 1)}
        return None

    def _nom_format(self, profil):
        e = machines.entree(profil)
        fam = machines.famille(machines.famille_de(profil))
        return f"{fam[1]} — {e[1]}" if e and fam else profil

    def _dialogue_deux_formats(self, d, deux):
        suite = getattr(self, "_suite_examen", None)
        self._suite_examen = None
        self._double_pas_auto = False
        p0, p1 = deux[0][0], deux[1][0]
        self.journaliser(_f("Recherche du format : deux formats différents — face 0 : {0}, face 1 : {1}.", p0, p1), "alerte")
        texte = _f("Les deux faces de cette disquette n'ont pas le même format :\n\n"
                   "• face 0 : {0} ({1}) — se décode parfaitement ;\n"
                   "• face 1 : {2} ({3}) — se décode parfaitement.\n\n"
                   "C'est le cas d'une disquette reformatée d'un seul côté par une autre machine (l'autre face garde "
                   "son ancien contenu), ou d'une disquette utilisée des deux côtés. Les formats indiqués sont des "
                   "estimations : plusieurs machines utilisent des secteurs semblables.\n\n"
                   "GreasED peut lire une seule face avec son format. L'archive flux .scp (cochée) garde de toute "
                   "façon les deux faces telles quelles.", self._nom_format(p0), p0, self._nom_format(p1), p1)
        boutons = [(_("Fermer"), None), (_f("Lire la face 1 ({0})", p1), 1), (_f("Lire la face 0 ({0})", p0), 0)]
        choix = Dialogue(self.racine, _("Deux formats sur la même disquette"), texte, boutons=tuple(boutons)).resultat
        if d.get("examen"):
            self._fin_examen()
        if choix is None:
            return
        profil, ext = deux[choix]
        if d.get("examen"):
            self.l_profil_cb.set(profil)
            self._maj_profil_lecture(True)
            self.l_faces.set(str(choix))
            if ext in formats.extensions_creables():
                self.l_ext_cb.set(formats.libelle_extension(ext))
                self._maj_ext_lecture()
            self.l_archive.set(True)
            self._archive_auto = False
            self._maj_apercu_nom()
            self.journaliser(_f("Réglage « Faces » mis sur {0} (options avancées de la page Lire).", choix), "info")
            if suite and not getattr(suite, "copie", False):
                self.racine.after(200, suite)
        else:
            self._preparer_conversion(d["scp"], profil, ext)

    def _format_incertain(self, d, scores, profil, ext, confiance):
        """Un format « gagne », mais mal : le présenter comme probable serait trompeur."""
        suite = getattr(self, "_suite_examen", None)
        self._suite_examen = None
        e = machines.entree(profil)
        fam = machines.famille(machines.famille_de(profil))
        nom_format = f"{fam[1]} — {e[1]}" if e and fam else profil
        proches = [f"{p} ({round(t * 100)} %)" for t, _ign, p, _ign in scores[1:4] if t > 0]
        faces = self._taux_faces(d, profil)
        une_face = len(faces) == 2 and max(faces.values()) >= 0.9 and min(faces.values()) <= 0.1
        if une_face:
            # une face parfaite, l'autre muette : le format est sans doute le bon ; c'est la face (ou la tête) qui pose
            # problème — très souvent une tête de lecteur encrassée, ou une face effacée / abîmée
            bonne = max(faces, key=faces.get)
            mauvaise = 1 - bonne
            self.journaliser(_f("Recherche du format : face {0} lue parfaitement, face {1} illisible avec {2}.",
                                bonne, mauvaise, profil), "alerte")
            texte = _f("Une seule face se lit : avec le format {0} ({1}), la face {2} se décode parfaitement, "
                       "mais la face {3} ne donne rien. Le format est donc probablement le bon, au moins pour la face {2} ; "
                       "c'est la face {3} qui pose question.\n\n"
                       "Trois explications possibles :\n"
                       "• la tête {3} du lecteur est sale ou défaillante — le plus fréquent. Vérifiez avec une "
                       "disquette que vous savez bonne, ou lancez le bilan de santé du lecteur, et nettoyez les "
                       "têtes au besoin ;\n"
                       "• la face {3} de la disquette est effacée ou abîmée (ou la disquette n'a été utilisée que "
                       "d'un côté) ;\n"
                       "• la face {3} a un autre format (disquette reformatée d'un seul côté par une autre machine) : "
                       "« Essayer tous les formats » le vérifie.\n\n"
                       "En attendant, l'archive .scp garde tout : rien n'est perdu.",
                       nom_format, profil, bonne, mauvaise)
            boutons = [(_("Fermer"), None), (_("Bilan de santé du lecteur"), "bilan")]
            if not d.get("tous"):
                boutons.append((_("Essayer tous les formats"), "tous"))
            if d.get("examen"):
                boutons.append((_("Utiliser ce format"), "utiliser"))
            else:
                boutons.append((_f("Créer l'image {0} quand même…", ext), "convertir"))
            choix = Dialogue(self.racine, _("Une seule face lisible"), texte, boutons=tuple(boutons)).resultat
            if choix == "tous":
                self._suite_examen = suite
                return self.deviner_format(d["scp"], examen=d.get("examen"), tous=True)
            if d.get("examen"):
                self._fin_examen()
            if choix == "bilan":
                self._choisir_page(3)
                self.racine.after(150, self.bilan_lecteur)
            elif choix == "convertir":
                self._preparer_conversion(d["scp"], profil, ext)
            elif choix == "utiliser":
                self.l_profil_cb.set(profil)
                self._maj_profil_lecture(True)
                self.l_archive.set(True)
                self._archive_auto = False
                self._maj_apercu_nom()
                if suite:
                    self.racine.after(200, suite)
            return
        if getattr(self, "_double_pas_auto", False) and not d.get("tous"):
            self._double_pas_auto = False
            self.l_pas.set("1")                       # le double pas n'a rien arrangé : on revient au réglage normal
        texte = _f("Aucun format ne décode bien cette disquette. Le plus proche, {0} ({1}), ne décode qu'environ "
                   "{2} % des secteurs", nom_format, profil, round(confiance * 100))
        texte += (_f(", et d'autres formats font presque aussi bien ({0}) : ce n'est donc probablement pas le bon.",
                     ", ".join(proches)) if proches else ".")
        if not d.get("examen") and any(self._double_pas_probable(d, p) for t, _i, p, _e in scores[:3] if t > 0):
            self.l_pas.set("2")
            self._pas_pour_cette_disquette = True
            texte += "\n\n" + _("Indice : la piste 0 se décode mais la piste 1 relit la même piste. C'est le signe "
                                 "d'une disquette 40 pistes lue dans un lecteur 80 pistes. Relisez-la avec « Pas de "
                                 "tête » sur 2 (GreasED vient de le régler dans les options avancées de la page Lire), "
                                 "ou dans un lecteur 40 pistes.")
        texte += "\n\n" + _("Causes possibles : disquette abîmée ou protégée contre la copie, format que "
                             "Greaseweazle ne sait pas décoder, ou lecteur mal adapté (une disquette 5¼\" 40 pistes "
                             "se lit mieux dans un lecteur 40 pistes, ou en « double pas » dans un lecteur 80 pistes).") \
            + "\n\n" + (_("Conseil : archivez-la en .scp. L'archive garde tout le signal magnétique et pourra être "
                           "décodée plus tard, quand on saura de quelle machine elle vient.") if d.get("examen") else
                         _("Gardez précieusement l'archive .scp : elle contient tout le signal magnétique et pourra "
                           "être décodée plus tard, quand on saura de quelle machine elle vient."))
        self.journaliser(_f("Recherche du format : résultat incertain (meilleur : {0}, {1} %).", profil,
                            round(confiance * 100)), "alerte")
        tous = () if d.get("tous") else ((_("Essayer tous les formats"), "tous"),)
        if not d.get("examen"):
            choix = Dialogue(self.racine, _("Format incertain"), texte,
                             boutons=((_("Fermer"), None),) + tous +
                                     ((_f("Créer l'image {0} quand même…", ext), "convertir"),)).resultat
            if choix == "tous":
                return self.deviner_format(d["scp"], tous=True)
            if choix == "convertir":
                self._preparer_conversion(d["scp"], profil, ext)
            return
        choix = Dialogue(self.racine, _("Format incertain"), texte,
                         boutons=((_("Fermer"), None),) + tous + ((_("Utiliser quand même"), "utiliser"),
                                  (_("Archiver en .scp"), "scp"))).resultat
        if choix == "tous":
            self._suite_examen = suite
            return self.deviner_format(d["scp"], examen=True, tous=True)
        self._fin_examen()
        if choix == "utiliser":
            self.l_profil_cb.set(profil)
            self._maj_profil_lecture(True)
            self.l_archive.set(True)
            self._archive_auto = False
            self._maj_apercu_nom()
            if suite:
                self.racine.after(200, suite)
        elif choix == "scp":
            self._preparer_archive_scp()

    def _preparer_archive_scp(self):
        """« Je ne sais pas » + archive flux, sur la page Lire : il ne reste qu'à cliquer sur Lire."""
        self.l_profil_cb.set("")
        self.l_ext_cb.set(formats.libelle_extension(".scp"))
        self._maj_ext_lecture()
        self._choisir_page(0)
        self.journaliser(_("Page Lire préparée pour une archive flux .scp : vérifiez le nom, puis cliquez "
                           "sur « Lire la disquette »."), "ok")

    def _examen_sans_format(self, d):
        """Aucun format reconnu à l'examen : dire ce qu'on peut en conclure, et proposer la suite
        (essayer tous les formats connus sans relire la disquette, ou l'archiver en flux .scp)."""
        suite = getattr(self, "_suite_examen", None)
        self._suite_examen = None
        if getattr(self, "_double_pas_auto", False) and not d.get("tous"):
            self._double_pas_auto = False
            self.l_pas.set("1")
        examen = d.get("examen")
        flux = getattr(self, "_examen_flux", None) if examen else None
        vierge = flux is not None and flux < 5000
        self.journaliser(_("Recherche du format : aucun format reconnu.") if d.get("tous") else
                         _("Recherche du format : aucun format courant reconnu."), "alerte")
        if vierge:
            texte = _("Le lecteur ne capte presque aucun signal sur cette disquette : elle est très probablement "
                      "vierge (jamais formatée) ou effacée. Il n'y a sans doute rien à sauvegarder.\n\n"
                      "Si vous pensez qu'elle contient quelque chose, nettoyez la tête du lecteur et "
                      "réessayez, ou essayez-la dans un autre lecteur.")
        elif d.get("tous"):
            texte = _f("Aucun des {0} formats connus de GreasED ne décode cette disquette. Elle est peut-être "
                       "protégée contre la copie, abîmée au début, ou d'un format que Greaseweazle ne sait pas "
                       "décoder.\n\nLa meilleure sauvegarde reste une archive flux .scp : elle enregistre le "
                       "signal magnétique tel quel, quel que soit le format, et pourra être décodée plus tard "
                       "(par exemple par un spécialiste de la machine, sur un forum).",
                       len(d["candidats"]))
        else:
            texte = _f("Aucun des {0} formats les plus courants ne correspond à cette disquette.\n\n"
                       "• Essayer tous les formats : GreasED teste les {1} autres formats qu'il connaît (Apple, "
                       "Acorn, MSX, Thomson, Kaypro, Tandy CoCo, Spectrum, PC-98…) sur ce qu'il vient de lire, "
                       "sans relire la disquette. Comptez une à deux minutes.\n\n"
                       "• Archiver en .scp : la sauvegarde qui marche toujours, quel que soit le format ; elle "
                       "pourra être décodée plus tard.", len(self.CANDIDATS_FORMAT), len(self.tous_les_formats()))
            if not examen:
                texte = texte.split("\n\n• " + _("Archiver en .scp"))[0]
        boutons = [(_("Fermer"), None)] + ([(_("Archiver en .scp"), "scp")] if examen else [])
        if not vierge and not d.get("tous"):
            boutons.append((_("Essayer tous les formats"), "tous"))
        choix = Dialogue(self.racine, _("Format inconnu"), texte, boutons=tuple(boutons)).resultat
        if choix == "tous":
            self._suite_examen = suite
            return self.deviner_format(d["scp"], examen=examen, tous=True)
        self._fin_examen()
        if choix == "scp":
            self._preparer_archive_scp()

    def _fin_examen(self):
        dossier = getattr(self, "_examen", None)
        if dossier:
            import shutil
            shutil.rmtree(dossier, ignore_errors=True)
        self._examen = None

    def _preparer_conversion(self, entree, profil, ext, aller=True, nom_format=None):
        """Remplit la page Convertir avec le format trouvé. Le résultat reste affiché sur la page
        (même si l'on ferme la fenêtre « Format probable » sans convertir)."""
        self.c_entree.set(entree)
        self.c_dossier.set(os.path.dirname(entree))
        self.c_nom.set(os.path.splitext(os.path.basename(entree))[0])
        if ext in formats.extensions_creables():
            self.c_ext_cb.set(formats.libelle_extension(ext))
        if profil:
            self.c_profil_cb.set(profil)
        self._maj_conversion()
        if profil:
            self.c_trouve.configure(text=_f("✔ Format trouvé : {0}. Le formulaire est rempli : il reste à "
                                            "cliquer sur « Convertir ».", nom_format or profil))
        if aller:
            self.onglets.select(2)

    def _suite_convertir(self):
        f = self._fichier_lu
        self.c_entree.set(f)
        self.c_dossier.set(os.path.dirname(f))
        self.c_nom.set(os.path.splitext(os.path.basename(f))[0])
        p = self.l_profil_cb.get()
        if p:
            self.c_profil_cb.set(p)
        self._maj_conversion()
        self.onglets.select(2)

    def _suite_ecrire(self):
        self._annuler_serie()
        self.e_fichier.set(self._fichier_lu)
        self.onglets.select(1)

    def _apres_serie(self, numero, sortie, echec=False):
        if echec or self._dernier_echec:
            return
        if question(self.racine, _("Disquette suivante ?"),
                    _f("La disquette n° {0} a été lue.\n\nRetirez-la, insérez la disquette n° {1}, puis cliquez sur « Lire la suivante ».\n\nLes réglages restent identiques ; le récapitulatif n'est plus affiché pour les disquettes suivantes.", numero, numero + 1),
                    oui=_("Lire la suivante"), non=_("Terminer la série")):
            self.lancer_lecture(numero_serie=numero + 1)
        else:
            self.journaliser(_f('Série terminée : {0} disquette(s) lue(s).', numero), "ok")

    # -- Onglet Écrire ------------------------------------------------------------------
    def _onglet_ecrire(self):
        p = self._page(_("Écrire une disquette"), _("Copie un fichier image sur une disquette."))
        alerte = tk.Frame(p, background="#fef2f2", highlightthickness=1, highlightbackground="#fecaca")
        alerte.pack(fill="x", pady=(0, 16))
        ttk.Label(alerte, text=_("⚠  L'écriture efface et remplace définitivement le contenu actuel de la "
                  "disquette."), style="Danger.TLabel", padding=(14, 10)).pack(anchor="w")

        c = etape(p, 1, _("Choisir le fichier image à écrire"))
        self.e_fichier = tk.StringVar()
        f = ttk.Frame(c)
        f.grid(row=0, column=0, columnspan=2, sticky="we")
        ttk.Entry(f, textvariable=self.e_fichier).pack(side="left", fill="x", expand=True)
        ttk.Button(f, text=_("Parcourir…"), command=self._choisir_fichier_ecriture).pack(side="left", padx=(6, 0))
        self.e_fichier_aide = explication(c, _("Formats acceptés : toutes les images que Greaseweazle sait "
                                          "lire (.scp, .hfe, .img, .adf, .st, .d64…). Un .ipf exige en "
                                          "plus la bibliothèque CAPS."))
        self.e_fichier_aide.grid(row=1, column=0, columnspan=2, sticky="we", pady=(6, 0))
        self.e_fichier.trace_add("write", lambda *a: self._fichier_ecriture_change())
        f = ttk.Frame(c)
        f.grid(row=2, column=0, columnspan=2, sticky="we", pady=(8, 0))
        ttk.Button(f, text=_("Écrire une série d'images…"), command=self._choisir_serie).pack(side="left")
        explication(f, _("Plusieurs images, une disquette chacune : GreasED vous demande d'insérer la "
                    "suivante et attend votre clic avant chaque écriture.")).pack(
            side="left", fill="x", expand=True, padx=(10, 0))
        f = ttk.Frame(c)
        f.grid(row=3, column=0, columnspan=2, sticky="we", pady=(8, 0))
        ttk.Button(f, text=_("Fabriquer une image de test…"), command=self._image_de_test).pack(side="left")
        explication(f, _("Une disquette PC ou Apple IIGS dont chaque secteur porte son adresse (« C05 H1 S3 ») : "
                    "pour vérifier qu'un lecteur écrit bien, ou comparer deux lecteurs. Fabriquée par GreasED, sans aucun "
                    "logiciel dedans.")).pack(side="left", fill="x", expand=True, padx=(10, 0))
        self.e_serie_cadre = ttk.Frame(c)
        self.e_serie_cadre.grid(row=4, column=0, columnspan=2, sticky="we", pady=(6, 0))
        self.serie = None

        self.e_drive = tk.StringVar()
        c = etape(p, 2, _("Choisir le lecteur"))
        self._selecteur_lecteur(c, 0, self.e_drive)
        aide_repliable(c, _("Comment savoir quel lecteur choisir ?"),
                       _("Même repérage que pour la lecture : A après la torsade du câble PC, B avant ; "
                       "0 ou 1 pour un bus Shugart.")).grid(row=1, column=0, columnspan=2, sticky="we", pady=(6, 0))
        schema_repliable(c, _("Voir le schéma de branchement")).grid(row=2, column=0, columnspan=2,
                                                                  sticky="we", pady=(2, 0))

        c = etape(p, 3, _("Type de disquette (profil de format)"))
        self.e_profil_cb = SelecteurProfil(c)
        self.e_profil_cb.grid(row=0, column=0, columnspan=2, sticky="we")
        self.e_profil_aide = explication(c, "")
        self.e_profil_aide.grid(row=1, column=0, columnspan=2, sticky="we", pady=(6, 0))
        self.e_profil_cb.bind("<<ComboboxSelected>>", lambda e: self._maj_fichier_ecriture())

        a = self._cadre_avance(p)
        self.e_cyl, self.e_faces, self.e_pas = tk.StringVar(), tk.StringVar(), tk.StringVar(value="1")
        self.e_retries, self.e_noverify = tk.StringVar(), tk.BooleanVar()
        self.e_preerase, self.e_eraseempty = tk.BooleanVar(), tk.BooleanVar()
        self.e_reverse, self.e_densel = tk.BooleanVar(), tk.StringVar()
        self._champs_pistes(a, 0, self.e_cyl, self.e_faces, self.e_pas)
        self._champ(a, 3, _("Nouvelles tentatives :"), self.e_retries,
                    _("Vide = 3. Nombre de réécritures d'une piste dont la vérification échoue."))
        self._case(a, 4, _("Effacer chaque piste avant de l'écrire (--pre-erase)"), self.e_preerase,
                   _("Recommandé pour une disquette qui a déjà servi à un autre format ou si la "
                   "vérification échoue. Rallonge un peu l'opération."))
        self._case(a, 5, _("Effacer les pistes vides (--erase-empty)"), self.e_eraseempty,
                   _("Efface aussi les pistes que l'image ne contient pas, pour ne laisser aucune trace "
                   "de l'ancien contenu."))
        self._case(a, 6, _("Ne pas vérifier (--no-verify)"), self.e_noverify,
                   _("Déconseillé : sans relecture, vous ne saurez pas si l'écriture a réussi."))
        self._case(a, 7, _("Inverser les pistes (--reverse)"), self.e_reverse,
                   _("Pour écrire la face B d'une disquette « flippy »."))
        self._champ_densel(a, 8, self.e_densel)
        self.e_hard = tk.BooleanVar()
        self._case(a, 9, _("Secteurs matériels (--hard-sectors)"), self.e_hard,
                   _("Pour les disquettes « hard-sectored » (North Star, Micropolis…). Cochée "
                   "automatiquement quand vous choisissez un tel format."))
        self.e_fake = tk.StringVar()
        self._champ_index_fictif(a, 10, self.e_fake, ecriture=True)
        self.e_effacer_double = tk.BooleanVar(value=True)
        self._case(a, 11, _("Double pas : effacer toute la disquette avant d'écrire (recommandé)"),
                   self.e_effacer_double,
                   _("Avec un lecteur 80 pistes, l'écriture d'un format 40 pistes ne passe que sur une piste "
                     "sur deux : les anciennes pistes intermédiaires restent et peuvent gêner le lecteur "
                     "d'origine, dont la tête est plus large. L'effacement complet ajoute environ une minute."))

        c = etape(p, 4, _("Avant d'écrire"))
        self.e_compris = tk.BooleanVar(value=False)     # conservé pour compatibilité ; la confirmation
        # explicite se fait dans le récapitulatif final (case à cocher obligatoire), une seule fois.
        explication(c, _("Vérifiez que la disquette n'est pas protégée en écriture et qu'elle ne contient "
                    "rien d'important. Conseil : lisez-la d'abord vers un fichier .scp pour en garder "
                    "une copie. Avant d'écrire, GreasED récapitule tout et vous demande de confirmer "
                    "l'effacement.")).grid(row=0, column=0, sticky="we")
        boutons, self.e_resume = self._cd_courant.pied()
        b = ttk.Button(boutons, text=_("Écrire sur la disquette  →"), style="Danger.TButton",
                       command=self.lancer_ecriture)
        b.pack(side="right")
        self.boutons_action.append(b)
        self.e_drive.trace_add("write", lambda *a: self._maj_fichier_ecriture())
        self.e_compris.trace_add("write", lambda *a: self._maj_fichier_ecriture())

    def _choisir_fichier_ecriture(self):
        f = filedialog.askopenfilename(parent=self.racine, title=_("Choisir l'image à écrire"),
                                       initialdir=self.config.get("dossier_ecriture") or
                                       self.config.get("dossier_lecture", os.path.expanduser("~")),
                                       filetypes=self._types_fichiers_image())
        if f:
            self.config["dossier_ecriture"] = os.path.dirname(f)
            f = self._depuis_archive(f)
            if not f:
                return
            self._annuler_serie()
            self.e_fichier.set(f)

    def _deviner_profil(self, chemin):
        """Profil probable d'une image, d'après son extension et sa taille (ou None)."""
        ext = formats.extension(chemin)
        taille = self._taille(chemin)
        if formats.categorie(ext) in (formats.FLUX, formats.PISTES) or ext.lower() in formats.ECRITURE_SANS_PROFIL:
            return ""
        if ext.lower() in (".do", ".po", ".dsk") and taille == formats.TAILLE_APPLE_140:
            # Apple II : l'ordre des secteurs se lit dans le contenu (un .dsk peut être dans les deux ordres,
            # et un mauvais profil donne une disquette qui ne démarre pas)
            profil, certain = formats.profil_apple(chemin)
            self._ordre_apple_incertain = not certain
            if profil:
                return profil
        if ext.lower() == ".dsk":
            try:
                with open(chemin, "rb") as f:
                    sig = f.read(16)
            except OSError:
                sig = b""
            if sig[:8] == b"MV - CPC" or sig[:16] == b"EXTENDED CPC DSK":
                return ""          # Amstrad CPC (DSK / EDSK) : le fichier décrit lui-même ses pistes
        if ext.lower() == ".po" and taille == formats.octets_attendus("mac.800"):
            return "mac.800"       # .po de 800 Ko : disquette 3½" Apple (IIGS, ProDOS), pas un 5¼" 140 Ko
        if ext in formats.PROFIL_PAR_DEFAUT:
            return formats.PROFIL_PAR_DEFAUT[ext]
        if ext in (".st", ".msa"):
            return {368640: "atarist.360", 409600: "atarist.400", 450560: "atarist.440",
                    819200: "atarist.800", 901120: "atarist.880"}.get(taille, "atarist.720")
        if ext in (".img", ".ima"):
            return {1474560: "ibm.1440", 737280: "ibm.720", 1228800: "ibm.1200", 368640: "ibm.360",
                    1720320: "ibm.dmf", 2949120: "ibm.2880", 327680: "ibm.320", 184320: "ibm.180",
                    163840: "ibm.160"}.get(taille)
        return None

    def _fichier_ecriture_change(self):
        self._profil_devine = None
        self._ordre_apple_incertain = None
        serie_en_cours = getattr(self, "serie", None) is not None and self.serie.rang > 0
        if os.path.isfile(self.e_fichier.get()) and not serie_en_cours:  # en série, le profil reste celui choisi
            p = self._deviner_profil(self.e_fichier.get())
            if p is not None:
                self.e_profil_cb.set(p)
                self._profil_devine = p
        self._maj_fichier_ecriture()

    def _maj_fichier_ecriture(self):
        if hasattr(self, "e_resume"):
            f = self.e_fichier.get().strip()
            fmt = self.e_profil_cb.cb_format.get() if f else ""
            texte = (_f('{0}  →  lecteur {1}  ·  {2}', os.path.basename(f), self.e_drive.get(), fmt) if f
                     else _("Choisissez l'image à écrire (étape 1)."))
            if f and getattr(self, "serie", None) is not None:
                texte = _f('Série de {0} images (n° {1} : {2})  →  lecteur {3}  ·  {4}', len(self.serie),
                           min(self.serie.numero(), len(self.serie)), os.path.basename(f), self.e_drive.get(), fmt)
            self.e_resume.configure(text=texte, foreground=GRIS)
        ext = formats.extension(self.e_fichier.get())
        nom = self.e_profil_cb.get()
        if hasattr(self, "e_hard") and nom is not None:
            self.e_hard.set(commandes.secteurs_materiels(nom))
        if not ext:
            self.e_profil_aide.configure(text=_("Choisissez d'abord le fichier image."))
            return
        cat = formats.categorie(ext)
        if cat is None:
            self.e_profil_aide.configure(text=_f('⚠ Extension {0} non reconnue par Greaseweazle.', ext))
            return
        lignes = [f"{formats.CATEGORIES[cat][0]} ({ext}) — {formats.RESUMES[cat]}"]
        if cat in (formats.FLUX, formats.PISTES):
            lignes.append(_("Profil : facultatif. Laissez « Aucun profil » pour écrire le flux tel quel "
                          "(recommandé). Un profil re-décode et réencode les pistes."))
        elif ext.lower() in formats.AUTO_FORMAT:
            lignes.append(_f("Profil : facultatif. Ce fichier indique lui-même son format ({0}) : Greaseweazle "
                             "le détecte seul. Vous pouvez laisser le profil vide.", formats.AUTO_FORMAT[ext.lower()]))
        elif ext.lower() in formats.ECRITURE_SANS_PROFIL:
            lignes.append(_("Profil : facultatif. Ce fichier décrit lui-même chaque piste (nombre et taille des "
                            "secteurs) : Greaseweazle n'a pas besoin de profil pour l'écrire. Choisir le profil de la "
                            "machine reste possible : il limite l'écriture aux pistes de ce format."))
        elif ext in formats.PROFIL_PAR_DEFAUT:
            lignes.append(_f('Profil : facultatif. Sans choix, Greaseweazle utilise « {0} ».', formats.PROFIL_PAR_DEFAUT[ext]))
        else:
            lignes.append(_("Format : OBLIGATOIRE pour ce type d'image, car le fichier ne dit pas comment "
                          "les secteurs sont organisés sur la disquette. Choisissez l'ordinateur cible "
                          "puis le format ci-dessus."))
        if nom is not None and nom == getattr(self, "_profil_devine", None):
            lignes.append(_("✔ Format présélectionné d'après le fichier : vérifiez qu'il correspond "
                          "bien à la disquette et à la machine cible."))
        lignes += self._ligne_taille_image(self.e_fichier.get().strip(), nom)
        self.e_profil_aide.configure(text="\n".join(lignes))

    def _ligne_taille_image(self, chemin, nom):
        """Taille du fichier, comparée à celle qu'attend le format choisi (13/12/2026 : la taille de
        AppleIIgsKarate.po, sorti d'un .zip, n'apparaissait nulle part avant l'écriture)."""
        taille = self._taille(chemin) if chemin else None
        if not taille:
            return []
        ecart = formats.taille_incoherente(chemin, nom) if nom else None
        if ecart:
            return [_f("⚠ Taille du fichier : {0}, alors que ce format attend {1} : ce fichier ne correspond sans "
                       "doute pas à ce format.", formats._ko(ecart[0]), formats._ko(ecart[1]))]
        attendu = formats.octets_attendus(nom) if nom else None
        if attendu and taille == attendu:
            return [_f("✔ Taille du fichier : {0}, celle qu'attend ce format.", formats._ko(taille))]
        return [_f("Taille du fichier : {0}.", formats._ko(taille))]

    @staticmethod
    def _taille(chemin):
        try:
            return os.path.getsize(chemin)
        except OSError:
            return None

    def lancer_ecriture(self, protection_lue=False):
        if not self._gw_pret():
            return
        if not protection_lue and not self._verifier_adresse(self.e_drive):
            return
        if not protection_lue:
            # relire l'onglet de protection d'abord : prévenir avant les confirmations plutôt qu'après
            self._protection_lue = None
            return self._verifier_protection(self.e_drive.get(),
                                             suite=lambda: self.lancer_ecriture(protection_lue=True))
        if self._protection_lue == (self.e_drive.get(), True) and self.serie is None:
            if Dialogue(self.racine, _("Disquette protégée en écriture"),
                        _f("La disquette du lecteur {0} est protégée en écriture : rien ne peut y être écrit.\n\n"
                           "Si c'est un original, gardez-la protégée et prenez une autre disquette. Sinon, "
                           "retirez-la et déplacez l'onglet : 3½\" : taquet fermé (on ne voit plus à travers) ; "
                           "5¼\" : encoche découverte (retirez l'autocollant).\n\n"
                           "Ensuite, cliquez sur « Vérifier à nouveau » : l'écriture continue si la disquette "
                           "n'est plus protégée.", self.e_drive.get()),
                        boutons=((_("Annuler"), False), (_("Vérifier à nouveau"), True))).resultat:
                self.racine.after(100, self.lancer_ecriture)
            return
        nom = self.e_profil_cb.get()
        if nom is None:
            return info(self.racine, _("Profil manquant"), _("Choisissez l'ordinateur d'origine, puis le format de la disquette."))
        if self.serie is not None:
            if self.serie.terminee():
                return info(self.racine, _("Série terminée"), _("Cette série est terminée. Choisissez une "
                            "nouvelle série ou une image."))
            self.e_fichier.set(self.serie.courant())
        if not self._pas_pour_format_40_pistes(self.e_drive.get(), nom, self.e_pas, self.e_cyl,
                                               image=self.e_fichier.get().strip()):
            return
        try:
            args = self._commande_ecriture(nom)
        except commandes.ErreurParametre as err:
            return info(self.racine, _("Réglage à corriger"), str(err))
        chemin = args[-1]
        # Double pas avec un lecteur 80 pistes : effacer d'abord les 80 pistes (les pistes intermédiaires
        # gardent sinon l'ancien contenu). Pas pour une série : chaque disquette demanderait son effacement.
        effacer_avant = (self.e_pas.get().strip() not in ("", "1") and self.e_effacer_double.get()
                         and self.serie is None)
        alertes = self._alertes_lecteur(self.e_drive.get(), nom, self.e_pas.get(), self.e_profil_cb._entree_courante(nom),
                                        ecriture=True)
        ecart = formats.taille_incoherente(chemin, nom) if nom and self.serie is None else None
        if ecart:
            alertes.append(_f("Taille de l'image : {0}, alors que le format « {1} » attend {2}. Ce fichier ne "
                              "correspond sans doute pas à ce format : la disquette écrite serait incomplète ou "
                              "illisible. Vérifiez l'ordinateur d'origine et le format.",
                              formats._ko(ecart[0]), nom, formats._ko(ecart[1])))
        if getattr(self, "_ordre_apple_incertain", None) and nom == self._profil_devine:
            alertes.append(_("Apple II : ni catalogue DOS 3.3 ni volume ProDOS reconnu dans l'image (souvent un jeu "
                             "protégé ou une disquette de démarrage particulière). GreasED a choisi l'ordre le plus "
                             "courant ; si la disquette ne démarre pas, réécrivez-la avec l'autre format Apple II "
                             "(DOS 3.3 ↔ ProDOS)."))
        recap = "\n".join([
            _("Vous allez ÉCRIRE sur une disquette."),
            "",
        ] + ([_("⚠ À vérifier avant de lancer :")] + ["  • " + a for a in alertes] + [""] if alertes else []) + [
            _f('CONSÉQUENCE : tout le contenu actuel de la disquette du lecteur {0} sera définitivement effacé et remplacé. Cette opération ne peut pas être annulée.', self.e_drive.get()),
            "",
            _f('Image écrite : {0}', chemin) if self.serie is None else
            _f("Série de {0} images, à partir de la n° {1} : {2}. Le même lecteur, le même profil et les mêmes options servent pour toutes.", len(self.serie), self.serie.numero(), os.path.basename(chemin)),
            "" if self.serie is None else
            _("Avant de commencer : protégez vos originaux en écriture (3½\" : taquet ouvert ; 5¼\" : encoche couverte) et rangez-les à l'écart. Greaseweazle refuse d'écrire sur une disquette protégée : c'est votre meilleure sécurité."),
            _f('Lecteur : {0}', self.e_drive.get()),
            _f('Profil : {0}', nom or _('aucun (celui de l’image ou par défaut)')),
            _f('Vérification après écriture : {0}', _('NON') if self.e_noverify.get() else _('oui')),
        ] + ([_("Avant l'écriture : effacement complet de la disquette (80 pistes, les deux faces), car "
                "l'écriture se fait en double pas.")] if effacer_avant else []) + [
            "",
            _("Résultat attendu : la disquette contiendra une copie de l'image. Chaque piste est relue "
            "pour vérification ; le journal signale les pistes en échec."),
            "",
            _("Commande exécutée :"),
            execution.texte_commande(args),
        ])
        if not question(self.racine, _("Confirmer l'écriture sur la disquette"), recap,
                        oui=_("Effacer et écrire"), danger=True,
                        case=_("Oui, je veux effacer cette disquette et y écrire l'image.")):
            return
        self.e_compris.set(False)
        self._taille_carte(self.e_profil_cb, nom)
        if self.serie is not None:
            return self._ecrire_serie(nom)
        if effacer_avant:
            effacement = commandes.effacer(self.prefixe, self.e_drive.get(), self.var_device.get(), True, "0-79", "0-1")
            return self.executer(effacement, _("Effacement de la disquette avant écriture"),
                                 apres=lambda code, _s: self.executer(
                                     args, _("Écriture de la disquette"),
                                     apres=lambda c, so, n=nom: self._noter_ecriture(n, c, so))
                                 if code == 0 else None)
        self.executer(args, _("Écriture de la disquette"), apres=lambda c, so, n=nom: self._noter_ecriture(n, c, so))

    def _noter_ecriture(self, profil, code, sortie):
        """Écriture vérifiée réussie ou ratée : notée dans l'inventaire pour ce lecteur et ce format (étiquettes)."""
        if self.e_noverify.get() or not profil or self._dernier_arret:
            return
        if re.search(r"All tracks verified", sortie):
            ok = True
        elif re.search(r"Failed to verify Track", sortie):
            ok = False
        else:
            return
        if inventaire.noter_ecriture(self.config, self.e_drive.get(), profil, ok):
            execution.enregistrer_config(self.config)

    def _commande_ecriture(self, nom):
        return commandes.ecrire(self.prefixe, self.e_fichier.get(), self.e_drive.get(), nom,
                                self.e_cyl.get(), self.e_faces.get(), self.e_pas.get(),
                                self.e_noverify.get(), self.e_retries.get(), self.e_preerase.get(),
                                self.e_eraseempty.get(), self.var_device.get(), self.e_densel.get(),
                                self.e_reverse.get(), self.e_hard.get(), self.e_fake.get())

    # -- Écriture en série ---------------------------------------------------------------------
    def _image_de_test(self):
        """Fabrique une image PC à secteurs étiquetés (module images_test) et la choisit pour l'écriture."""
        from . import images_test
        fen = tk.Toplevel(self.racine, background=CARTE)
        fen.title(_("Fabriquer une image de test"))
        fen.transient(self.racine)
        cadre = ttk.Frame(fen, padding=14)
        cadre.pack(fill="both", expand=True)
        explication(cadre, _("Choisissez le format de la disquette à tester. GreasED crée le fichier dans votre "
                    "dossier de lecture, puis le choisit ici : il ne reste qu'à écrire, avec la confirmation "
                    "habituelle. Prenez une disquette que vous pouvez effacer."), wraplength=560).pack(fill="x")
        choix = tk.StringVar(value="ibm.720")
        for profil, libelle in images_test.libelles():
            ttk.Radiobutton(cadre, text=libelle, value=profil, variable=choix).pack(anchor="w", pady=1)
        resultat = {}

        def creer():
            dossier = self.l_dossier.get().strip() or os.path.expanduser("~")
            try:
                resultat["chemin"] = images_test.fabriquer(choix.get(), dossier)
            except OSError as err:
                info(fen, _("Image non créée"), _f("Impossible d'écrire dans {0} : {1}", dossier, err))
                return
            fen.destroy()

        barre = ttk.Frame(cadre)
        barre.pack(fill="x", pady=(12, 0))
        ttk.Button(barre, text=_("Créer l'image"), style="Primaire.TButton", command=creer).pack(side="right")
        ttk.Button(barre, text=_("Annuler"), command=fen.destroy).pack(side="right", padx=(0, 6))
        fen.grab_set()
        self.racine.wait_window(fen)
        if resultat.get("chemin"):
            self.e_fichier.set(resultat["chemin"])
            self.journaliser(_f("Image de test créée : {0}", resultat["chemin"]), "ok")

    def _choisir_serie(self):
        fichiers = filedialog.askopenfilenames(parent=self.racine, title=_("Choisir les images de la série"),
                                               initialdir=self.config.get("dossier_ecriture") or
                                               self.config.get("dossier_lecture", os.path.expanduser("~")),
                                               filetypes=self._types_fichiers_image())
        if not fichiers:
            return
        self.serie = serie_ecr.SerieEcriture(sorted(fichiers, key=lambda f: os.path.basename(f).lower()))
        self.config["dossier_ecriture"] = os.path.dirname(fichiers[0])
        self.e_fichier.set(self.serie.courant())
        self._maj_cadre_serie()
        self.journaliser(_f("Série de {0} images préparée : le profil choisi à l'étape 3 servira pour toutes.",
                            len(self.serie)), "info")

    def _annuler_serie(self):
        self.serie = None
        self._maj_cadre_serie()

    def _maj_cadre_serie(self):
        for w in self.e_serie_cadre.winfo_children():
            w.destroy()
        if self.serie is None:
            return self._maj_fichier_ecriture()
        lignes = self.serie.lignes()
        if len(lignes) > 12:
            debut = max(0, min(self.serie.rang - 3, len(lignes) - 12))
            lignes = (["…"] if debut else []) + lignes[debut:debut + 12] + (
                ["…"] if debut + 12 < len(lignes) else [])
        ttk.Label(self.e_serie_cadre, text="\n".join(lignes), style="Aide.TLabel", justify="left").pack(anchor="w")
        self._maj_fichier_ecriture()
        ttk.Button(self.e_serie_cadre, text=_("Annuler la série"), command=self._annuler_serie).pack(anchor="w", pady=(4, 0))

    def _ecrire_serie(self, nom):
        self.e_fichier.set(self.serie.courant())
        try:
            args = self._commande_ecriture(nom)
        except commandes.ErreurParametre as err:
            return info(self.racine, _("Réglage à corriger"), str(err))
        self._maj_cadre_serie()
        self._serie_active = True
        self.executer(args, _f("Écriture de la disquette n° {0} sur {1}", self.serie.numero(), len(self.serie)),
                      apres=lambda code, sortie: self._apres_ecriture_serie(nom, sortie))

    def _apres_ecriture_serie(self, nom, sortie):
        self._serie_active = False
        self._noter_ecriture(nom, 0, sortie)
        s = self.serie
        if self._dernier_arret:
            self._maj_cadre_serie()
            return self._fin_serie(_("Série arrêtée."))
        if re.search(r"Write Protected", sortie):
            s.noter(serie_ecr.PROTEGEE)
            texte = _f("La disquette insérée pour la n° {0} est protégée en écriture : c'est peut-être un original. Rien n'a été écrit.\n\nRetirez-la et insérez une disquette vierge non protégée.", s.numero())
        elif self._dernier_echec:
            s.noter(serie_ecr.ECHEC)
            fiches = analyse.diagnostiquer(sortie)
            texte = _f("L'écriture de la n° {0} ({1}) a échoué.", s.numero(), os.path.basename(s.courant()))
            if fiches:
                texte += "\n\n" + _("Causes possibles :") + "\n" + "\n".join("  • " + f["titre"] for f in fiches)
            texte += "\n\n" + _("Vous pouvez réessayer avec une autre disquette, passer à l'image suivante (celle-ci sera notée « à refaire »), ou arrêter.")
        else:
            s.noter(serie_ecr.OK)
            if not s.avancer():
                self._maj_cadre_serie()
                return self._fin_serie(_("Série terminée."))
            self._maj_cadre_serie()
            fait = (_f("Disquette n° {0} écrite, sans vérification possible (image de flux).", s.numero() - 1)
                    if re.search(r"Reason: Verify unavailable", sortie)
                    else _f("Disquette n° {0} écrite et vérifiée.", s.numero() - 1))
            return self._demander_suivante(nom, fait)
        self._maj_cadre_serie()
        choix = Dialogue(self.racine, _("Série : problème"), texte, hauteur=12,
                         boutons=((_("Arrêter la série"), None), (_("Passer à la suivante"), "passer"),
                                  (_("Réessayer"), "reessayer"))).resultat
        if choix == "reessayer":
            return self._demander_suivante(nom, None)
        if choix == "passer":
            if not s.avancer():
                self._maj_cadre_serie()
                return self._fin_serie(_("Série terminée."))
            self._maj_cadre_serie()
            return self._demander_suivante(nom, None)
        self._fin_serie(_("Série arrêtée."))

    def _demander_suivante(self, nom, entete):
        s = self.serie
        texte = ((entete + "\n\n") if entete else "") + _f(
            "Insérez une disquette vierge (ou à effacer) pour la n° {0} sur {1} :\n{2}\n\nSon contenu actuel sera effacé dès que vous cliquerez.",
            s.numero(), len(s), os.path.basename(s.courant()))
        choix = Dialogue(self.racine, _("Série : disquette suivante"), texte, hauteur=10,
                         boutons=((_("Arrêter la série"), None),
                                  (_f("Écrire la disquette n° {0}", s.numero()), "ecrire"))).resultat
        if choix == "ecrire":
            self._ecrire_serie(nom)
        else:
            self._fin_serie(_("Série arrêtée."))

    def _fin_serie(self, titre):
        bilan = self.serie.bilan()
        self.journaliser(titre + " " + bilan.replace("\n", " "), "titre")
        Dialogue(self.racine, titre, bilan, hauteur=12)

    # -- Onglet Convertir ------------------------------------------------------------------
    def _onglet_convertir(self):
        p = self._page(_("Convertir une image"), _("Transforme un fichier image en un autre format, sans "
                       "lecteur ni disquette. Exemple typique : une archive flux .scp vers une image de "
                       "secteurs .img ou .adf pour un émulateur, ou vers .hfe pour un Gotek."))

        c = etape(p, 1, _("Fichier d'entrée"))
        self.c_entree = tk.StringVar()
        f = ttk.Frame(c)
        f.grid(row=0, column=0, columnspan=2, sticky="we")
        ttk.Entry(f, textvariable=self.c_entree).pack(side="left", fill="x", expand=True)
        ttk.Button(f, text=_("Parcourir…"), command=self._choisir_entree_conversion).pack(side="left", padx=(6, 0))
        self.c_entree.trace_add("write", lambda *a: self._maj_conversion())

        c = etape(p, 2, _("Fichier de sortie"))
        self.c_dossier, self.c_nom = tk.StringVar(), tk.StringVar()
        self.c_ext_cb = ttk.Combobox(c, state="readonly", width=70,
                                     values=[formats.libelle_extension(e) for e in formats.extensions_creables()])
        self.c_ext_cb.set(formats.libelle_extension(
            self.config.get("ext_conversion") if self.config.get("ext_conversion") in
            formats.extensions_creables() else ".img"))
        ttk.Label(c, text=_("Dossier :")).grid(row=0, column=0, sticky="w", padx=(0, 8))
        f = ttk.Frame(c)
        f.grid(row=0, column=1, sticky="we", pady=2)
        ttk.Entry(f, textvariable=self.c_dossier).pack(side="left", fill="x", expand=True)
        ttk.Button(f, text=_("Parcourir…"), command=lambda: self._choisir_dossier(self.c_dossier)).pack(side="left", padx=(6, 0))
        ttk.Label(c, text=_("Nom du fichier :")).grid(row=1, column=0, sticky="w", padx=(0, 8))
        ttk.Entry(c, textvariable=self.c_nom).grid(row=1, column=1, sticky="we", pady=2)
        ttk.Label(c, text=_("Type d'image :")).grid(row=2, column=0, sticky="w", padx=(0, 8))
        self.c_ext_cb.grid(row=2, column=1, sticky="we", pady=2)
        self.c_ext_cb.bind("<<ComboboxSelected>>", lambda e: self._maj_conversion())

        c = etape(p, 3, _("Profil de format"))
        self.c_profil_cb = SelecteurProfil(c)
        self.c_profil_cb.grid(row=0, column=0, columnspan=2, sticky="we")
        self.c_profil_cb.bind("<<ComboboxSelected>>", lambda e: self._maj_conversion())
        self.c_aide = explication(c, "")
        self.c_aide.grid(row=1, column=0, columnspan=2, sticky="we", pady=(6, 0))
        self.c_bouton_deviner = ttk.Button(c, text=_("🔍  Deviner le format de l'archive"),
                                           command=lambda: self.deviner_format(self.c_entree.get().strip()))
        self.c_bouton_deviner.grid(row=2, column=0, sticky="w", pady=(8, 0))
        explication(c, _("Pour une archive .scp dont on ignore l'origine : GreasED essaie les formats courants "
                    "sur les premières pistes et identifie le contenu. Rien n'est modifié.")).grid(
            row=3, column=0, columnspan=2, sticky="we", pady=(2, 0))
        self.c_trouve = ttk.Label(c, text="", style="Aide.TLabel", foreground=T.ACCENT, justify="left")
        self.c_trouve.grid(row=4, column=0, columnspan=2, sticky="we", pady=(6, 0))
        replier_auto(self.c_trouve)

        a = self._cadre_avance(p)
        self.c_cyl, self.c_faces, self.c_pas = tk.StringVar(), tk.StringVar(), tk.StringVar(value="1")
        self._champs_pistes(a, 0, self.c_cyl, self.c_faces, self.c_pas)

        boutons, self.c_resume = self._cd_courant.pied()
        b = ttk.Button(boutons, text=_("Convertir  →"), style="Primaire.TButton", command=self.lancer_conversion)
        b.pack(side="right")
        self.boutons_action.append(b)
        for v in (self.c_nom, self.c_dossier):
            v.trace_add("write", lambda *a: self._maj_conversion())

    def _choisir_entree_conversion(self):
        f = filedialog.askopenfilename(parent=self.racine, title=_("Choisir l'image à convertir"),
                                       initialdir=self.config.get("dossier_lecture", os.path.expanduser("~")),
                                       filetypes=self._types_fichiers_image())
        if f:
            dossier = os.path.dirname(f)
            f = self._depuis_archive(f)
            if not f:
                return
            self.c_entree.set(f)
            self.c_trouve.configure(text="")     # nouveau fichier : l'ancien format trouvé ne vaut plus
            self.c_dossier.set(dossier)          # le résultat va à côté de l'archive, pas dans le dossier temporaire
            self.c_nom.set(os.path.splitext(os.path.basename(f))[0])

    def _ext_conversion(self):
        return self.c_ext_cb.get().split(" ")[0] if self.c_ext_cb.get() else ".img"

    def _maj_conversion(self):
        src = formats.extension(self.c_entree.get())
        dst = self._ext_conversion()
        cs, cd = formats.categorie(src), formats.categorie(dst)
        lignes = []
        if src and cs is None:
            lignes.append(_f("⚠ Extension d'entrée {0} non reconnue par Greaseweazle.", src))
        if cs and cd:
            lignes.append(_f('Conversion : {0} ({1}) → {2} ({3}).', formats.CATEGORIES[cs][0].lower(), src, formats.CATEGORIES[cd][0].lower(), dst))
            if cs in (formats.FLUX, formats.PISTES) and cd in (formats.SECTEURS, formats.SECTEURS_PLUS):
                lignes.append(_("Pour extraire des secteurs d'un flux, Greaseweazle doit savoir quel format "
                              "décoder : choisissez le profil correspondant à la disquette d'origine.")
                              + ("" if not formats.profil_requis(dst) else _(" (obligatoire ici)")))
            elif cs in (formats.SECTEURS, formats.SECTEURS_PLUS) and cd in (formats.FLUX, formats.PISTES):
                lignes.append(_("D'une image de secteurs vers un flux : Greaseweazle reconstruit des pistes "
                              "standard. Le profil est nécessaire si l'image d'entrée ne l'indique pas "
                              "(ex. .img : précisez ibm.1440, ibm.720…)."))
            if cs in (formats.SECTEURS, formats.SECTEURS_PLUS) and cd == formats.FLUX:
                lignes.append(_("Rappel : convertir des secteurs en flux ne récupère aucune information "
                              "perdue (protections, défauts)."))
        self.c_aide.configure(text="\n".join(lignes) or _("Choisissez le fichier d'entrée."))
        if hasattr(self, "c_resume"):
            e = os.path.basename(self.c_entree.get().strip())
            n = self.c_nom.get().strip()
            self.c_resume.configure(text=f"{e}  →  {n}{dst}" if e and n else
                                    _("Choisissez le fichier d'entrée (étape 1)."))

    def lancer_conversion(self):
        if not self._gw_pret():
            return
        nom = self.c_profil_cb.get()
        if nom is None:
            return info(self.racine, _("Profil manquant"), _("Choisissez l'ordinateur d'origine, puis le format de la disquette."))
        base = self.c_nom.get().strip()
        if not base or re.search(r'[\\/:*?"<>|]', base):
            return info(self.racine, _("Nom de fichier invalide"),
                        _("Indiquez un nom de fichier de sortie sans les caractères \\ / : * ? \" < > |."))
        ext = self._ext_conversion()
        if base.lower().endswith(ext):
            base = base[: -len(ext)]
        sortie = os.path.join(self.c_dossier.get().strip() or ".", base + ext)
        try:
            args = commandes.convertir(self.prefixe, self.c_entree.get(), sortie, nom,
                                       self.c_cyl.get(), self.c_faces.get(), self.c_pas.get())
        except commandes.ErreurParametre as err:
            return info(self.racine, _("Réglage à corriger"), str(err))
        recap = [
            _("Vous allez CONVERTIR une image. Le fichier d'entrée n'est pas modifié."),
            "",
            _f('Entrée : {0}', args[-2]),
            _f('Sortie : {0}', args[-1]),
            _f('Profil : {0}', nom or _('aucun')),
            "",
            _("Commande exécutée :"),
            execution.texte_commande(args),
        ]
        if os.path.exists(args[-1]):
            recap.insert(0, _f('⚠ Le fichier {0} existe déjà et sera remplacé.\n', os.path.basename(args[-1])))
        if question(self.racine, _("Récapitulatif de la conversion"), "\n".join(recap), oui=_("Convertir")):
            self.config["ext_conversion"] = ext

            def apres(code, sortie, image=args[-1]):
                if self._dernier_echec:
                    return
                self._signaler_secteurs_marques(image, sortie)
                ident = identification.identifier(image)
                if ident:
                    self.journaliser(_("Contenu : ") + ident.resume() + (_f('. Fichiers : {0}', ident.liste_fichiers(10))
                                                                      if ident.fichiers else ""), "ok")
            self._taille_carte(self.c_profil_cb, nom)
            self.executer(args, _("Conversion de l'image"), apres=apres)

    # -- Onglet Appareil et outils ------------------------------------------------------------
    def _onglet_appareil(self):
        p = self._page(_("Appareil et outils"), _("Vérifier l'installation, interroger l'appareil, tester un "
                       "lecteur et mettre à jour le firmware."))

        c = etape(p, 1, _("Outil Greaseweazle (gw)"))
        self.lbl_gw = explication(c, "")
        self.lbl_gw.grid(row=0, column=0, columnspan=2, sticky="we")
        f = ttk.Frame(c)
        f.grid(row=1, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Button(f, text=_("Choisir gw…"), command=self.choisir_gw).pack(side="left")
        ttk.Button(f, text=_("Recherche automatique"), command=self.recherche_auto).pack(side="left", padx=6)
        ttk.Button(f, text=_("Actualiser"), command=self.localiser_gw).pack(side="left")
        f = ttk.Frame(c)
        f.grid(row=2, column=0, columnspan=2, sticky="w", pady=(10, 0))
        ttk.Button(f, text=_("Rechercher les mises à jour"), command=self.rechercher_maj).pack(side="left")
        self.var_maj_auto = tk.BooleanVar(value=self.config.get("maj_auto", True))

        def memoriser_maj():
            self.config["maj_auto"] = self.var_maj_auto.get()
            execution.enregistrer_config(self.config)
        ttk.Checkbutton(f, text=_("Rechercher au démarrage (une fois par jour)"), variable=self.var_maj_auto,
                        command=memoriser_maj).pack(side="left", padx=(12, 0))
        aide_repliable(c, _("Comment fonctionnent les mises à jour ?"),
                       _("GreasED demande à GitHub quelle est la dernière version de GreasED et des outils "
                         "Greaseweazle (gw), puis compare avec celles que vous avez. S'il y a du nouveau, un "
                         "bandeau apparaît en haut de la fenêtre ; « Télécharger… » ouvre la page dans votre "
                         "navigateur. Rien n'est téléchargé ni installé tout seul : vous décompressez le nouveau "
                         "zip dans un nouveau dossier, vos réglages sont conservés.\n\n"
                         "Seule votre adresse IP est connue de GitHub lors de cette demande, comme pour toute "
                         "page web ; aucune information sur vous ou vos disquettes n'est envoyée. Décochez la "
                         "case pour ne jamais faire de recherche automatique.")).grid(
            row=3, column=0, columnspan=2, sticky="we", pady=(6, 0))

        c = etape(p, 2, _("Appareil Greaseweazle"))
        ttk.Label(c, text=_("Port (facultatif) :")).grid(row=0, column=0, sticky="w", padx=(0, 8))
        ttk.Entry(c, textvariable=self.var_device, width=24).grid(row=0, column=1, sticky="w")
        aide_repliable(c, _("Faut-il indiquer un port ?"),
                       _("Non, en général : laissez vide et Greaseweazle trouve l'appareil seul. Renseignez-le "
                       "seulement si plusieurs appareils sont branchés (ex. COM3 sous Windows, visible dans "
                       "le Gestionnaire de périphériques ; /dev/ttyACM0 sous Linux). Ce port est utilisé "
                       "par toutes les pages.")).grid(row=1, column=0, columnspan=2, sticky="we", pady=(6, 0))
        f = ttk.Frame(c)
        f.grid(row=2, column=0, columnspan=2, sticky="w", pady=(8, 0))
        b = ttk.Button(f, text=_("Détecter l'appareil"), style="Primaire.TButton", command=self.detecter)
        b.pack(side="left")
        self.boutons_action.append(b)
        self.tableau_info = ttk.Treeview(c, columns=("valeur",), height=7)
        self.tableau_info.heading("#0", text=_("Information"))
        self.tableau_info.heading("valeur", text=_("Valeur"))
        self.tableau_info.column("#0", width=180, stretch=False)
        self.tableau_info.grid(row=3, column=0, columnspan=2, sticky="we", pady=(8, 0))

        c = etape(p, 3, _("Lecteurs de disquettes"))
        f0 = ttk.Frame(c)
        f0.grid(row=0, column=0, columnspan=2, sticky="we")
        explication(f0, _("Le test complet d'un lecteur (rotation, tête, lecture d'une piste) se fait dans "
                    "« Vérifier l'installation », avec une disquette. Ici : « Mesurer la vitesse » fait seulement "
                    "tourner le disque, sans déplacer la tête.")).pack(side="left", fill="x", expand=True)
        ttk.Button(f0, text=_("✔  Vérifier l'installation…"), style="Primaire.TButton",
                   command=lambda: self._choisir_page(PAGE_VERIFICATION)).pack(side="right", padx=(10, 0))
        aide_repliable(c, _("Pourquoi les lecteurs ne sont-ils pas détectés automatiquement ?"),
                       _("Greaseweazle ne peut pas lister les lecteurs : il connaît seulement les positions "
                       "possibles sur le câble (A, B, ou 0 à 3). Un lecteur 3½\" tourne normalement à 300 "
                       "tours/min, un lecteur 5¼\" HD à 360 tours/min ; une valeur très différente "
                       "signale un lecteur à réviser (courroie, moteur).")).grid(
            row=3, column=0, columnspan=2, sticky="we", pady=(8, 0))
        schema_repliable(c, _("Voir le schéma de branchement")).grid(row=4, column=0, columnspan=2,
                                                                  sticky="we", pady=(2, 0))
        self.t_drive = tk.StringVar()
        self._selecteur_lecteur(c, 1, self.t_drive)
        f = ttk.Frame(c)
        f.grid(row=2, column=0, columnspan=2, sticky="w", pady=(8, 0))
        for texte, cmd in ((_("Mesurer la vitesse (disquette insérée)"), self.mesurer_rpm),
                           (_("Ramener la tête au cylindre 0"), self.tete_zero)):
            b = ttk.Button(f, text=texte, command=cmd)
            b.pack(side="left", padx=(0, 6))
            self.boutons_action.append(b)
        ttk.Button(f, text=_("⚙  Mes lecteurs…"), command=self.mes_lecteurs).pack(side="left", padx=(12, 0))

        self._outils_depannage(p)

        c = etape(p, 5, _("Effacer une disquette"))
        explication(c, _("Efface magnétiquement toutes les pistes de la disquette insérée dans le lecteur "
                    "choisi à l'étape 3. Utile avant de réutiliser une disquette pour un autre système.")).grid(
            row=0, column=0, columnspan=2, sticky="we")
        self.ef_hfreq = tk.BooleanVar()
        ttk.Checkbutton(c, text=_("Effacement haute fréquence (--hfreq)"), variable=self.ef_hfreq).grid(
            row=1, column=0, columnspan=2, sticky="w", pady=(6, 0))
        aide_repliable(c, _("Quand utiliser l'effacement haute fréquence ?"),
                       _("Par défaut, Greaseweazle efface en coupant le signal d'écriture. L'option --hfreq "
                       "écrit à la place un signal à très haute fréquence, que certains lecteurs effacent "
                       "mieux. Laissez-la décochée sauf si une disquette effacée garde des traces de son "
                       "ancien contenu.")).grid(row=2, column=0, columnspan=2, sticky="we", pady=(4, 0))
        b = ttk.Button(c, text=_("Effacer la disquette…"), style="Danger.TButton", command=self.effacer_disquette)
        b.grid(row=3, column=0, sticky="w", pady=(8, 0))
        self.boutons_action.append(b)

        c = etape(p, 6, _("Nettoyer les têtes du lecteur"))
        explication(c, _("Fait aller et venir la tête sur une disquette de nettoyage, dans le lecteur choisi à "
                    "l'étape 3. À faire si les lectures échouent sur plusieurs disquettes.")).grid(
            row=0, column=0, columnspan=2, sticky="we")
        self.nt_passes = tk.StringVar(value="3")
        f = ttk.Frame(c)
        f.grid(row=1, column=0, columnspan=2, sticky="w", pady=(6, 0))
        ttk.Label(f, text=_("Nombre de passages :")).pack(side="left")
        ttk.Combobox(f, textvariable=self.nt_passes, values=["1", "2", "3", "5", "8"], width=5,
                     state="readonly").pack(side="left", padx=(8, 0))
        aide_repliable(c, _("Comment nettoyer correctement ?"),
                       _("Utilisez une disquette de nettoyage (disque en tissu) légèrement humidifiée avec le "
                       "produit prévu ou de l'alcool isopropylique, jamais une disquette de données : elle "
                       "serait rayée. 3 passages suffisent en général ; laissez sécher quelques minutes "
                       "avant de lire une disquette.")).grid(row=2, column=0, columnspan=2, sticky="we", pady=(4, 0))
        b = ttk.Button(c, text=_("Nettoyer les têtes…"), command=self.nettoyer_tetes)
        b.grid(row=3, column=0, sticky="w", pady=(8, 0))
        self.boutons_action.append(b)

        c = etape(p, 7, _("Réinitialiser l'appareil"))
        explication(c, _("Remet l'appareil dans son état de démarrage (moteurs arrêtés, lecteurs "
                    "désélectionnés). Utile après une opération interrompue ou si un lecteur reste "
                    "allumé.")).grid(row=0, column=0, columnspan=2, sticky="we")
        b = ttk.Button(c, text=_("Réinitialiser"), command=self.reinitialiser)
        b.grid(row=1, column=0, sticky="w", pady=(8, 0))
        self.boutons_action.append(b)

        c = etape(p, 8, _("Mettre à jour le firmware"))
        explication(c, _("Installe dans l'appareil le firmware fourni avec les outils (ou téléchargé depuis "
                    "GitHub). Risques : si le câble est débranché ou l'ordinateur s'éteint pendant "
                    "l'opération, l'appareil peut rester en mode mise à jour ; il faudra alors relancer "
                    "la mise à jour (sur certains modèles, en plaçant le cavalier de mise à jour). Ne mettez "
                    "à jour que si « Détecter l'appareil » signale un firmware ancien ou si Greaseweazle le "
                    "demande.")).grid(row=0, column=0, columnspan=2, sticky="we")
        self.m_fichier, self.m_tag = tk.StringVar(), tk.StringVar()
        self.m_force, self.m_boot = tk.BooleanVar(), tk.BooleanVar()
        ttk.Label(c, text=_("Fichier .upd :")).grid(row=1, column=0, sticky="w", padx=(0, 8), pady=(8, 2))
        f = ttk.Frame(c)
        f.grid(row=1, column=1, sticky="we", pady=(8, 2))
        ttk.Entry(f, textvariable=self.m_fichier).pack(side="left", fill="x", expand=True)
        ttk.Button(f, text=_("Parcourir…"), command=self._choisir_upd).pack(side="left", padx=(6, 0))
        explication(c, _("Facultatif : laissez vide pour utiliser la dernière version publiée (connexion "
                    "Internet nécessaire).")).grid(row=2, column=1, sticky="we")
        ttk.Label(c, text=_("Version précise :")).grid(row=3, column=0, sticky="w", padx=(0, 8), pady=2)
        ttk.Entry(c, textvariable=self.m_tag, width=12).grid(row=3, column=1, sticky="w", pady=2)
        explication(c, _("Facultatif, réservé aux cas particuliers (ex. v1.6 pour revenir à une version "
                    "précédente).")).grid(row=4, column=1, sticky="we")
        ttk.Checkbutton(c, text=_("Forcer même si la version est identique (--force)"),
                        variable=self.m_force).grid(row=5, column=0, columnspan=2, sticky="w", pady=2)
        ttk.Checkbutton(c, text=_("Mettre à jour le chargeur d'amorçage (--bootloader) — experts seulement, "
                        "risque plus élevé"), variable=self.m_boot).grid(row=6, column=0, columnspan=2, sticky="w")
        b = ttk.Button(c, text=_("Mettre à jour le firmware…"), style="Danger.TButton", command=self.mettre_a_jour)
        b.grid(row=7, column=0, sticky="w", pady=(8, 0))
        self.boutons_action.append(b)

        self._etape_profils_perso(p, 9)

    # -- Mes réglages (favoris de lecture) -----------------------------------------------
    CHAMPS_FAVORI = ("l_drive", "l_dossier", "l_date", "l_serie", "l_rapport", "l_archive", "l_gotek",
                     "l_revs", "l_retries", "l_cyl", "l_faces", "l_pas", "l_densel", "l_fake")

    def _cadre_favoris(self, p):
        c = ttk.Frame(p, style="Favoris.TFrame", padding=(14, 8))
        c.pack(fill="x", pady=(0, 10))
        ttk.Label(c, text=_("★  Mes réglages :"), style="Favoris.TLabel").pack(side="left")
        self.cb_favoris = ttk.Combobox(c, state="readonly", width=30)
        self.cb_favoris.pack(side="left", padx=(8, 6))
        ttk.Button(c, text=_("Appliquer"), command=self.appliquer_favori).pack(side="left")
        ttk.Button(c, text=_("Enregistrer…"), command=self.enregistrer_favori).pack(side="left", padx=6)
        ttk.Button(c, text=_("Supprimer"), command=self.supprimer_favori).pack(side="left")
        self.cb_favoris.bind("<<ComboboxSelected>>", lambda e: self.appliquer_favori())
        self._maj_liste_favoris()

    def _favoris(self):
        return self.config.setdefault("favoris_lecture", {})

    def _maj_liste_favoris(self):
        noms = sorted(self._favoris(), key=str.lower)
        self.cb_favoris.configure(values=noms)
        if not noms:
            self.cb_favoris.set(_("(aucun pour l'instant)"))

    def enregistrer_favori(self):
        from tkinter import simpledialog
        fid, profil, libelle = self.l_profil_cb.etat()
        proposition = self.cb_favoris.get() if self.cb_favoris.get() in self._favoris() else \
            (self.l_profil_cb.cb_famille.get().split(",")[0] + " — " + libelle)[:60]
        nom = simpledialog.askstring(
            _("Enregistrer mes réglages"),
            _("Nom de ces réglages (par exemple « Akai S950 vers Gotek » ou « Amiga, archive complète ») :\n\n"
              "Seront enregistrés : le lecteur, l'ordinateur et le format, le dossier, le type d'image, les "
              "cases cochées et les options avancées."),
            initialvalue=proposition, parent=self.racine)
        if not nom or not nom.strip():
            return
        nom = nom.strip()
        if nom in self._favoris() and not question(self.racine, _("Remplacer ?"),
                                                    _f("Des réglages s'appellent déjà « {0} ». Les remplacer ?", nom)):
            return
        valeurs = {k: getattr(self, k).get() for k in self.CHAMPS_FAVORI if hasattr(self, k)}
        valeurs.update({"famille": fid, "profil": profil or "", "libelle": libelle, "ext": self._ext_lecture()})
        self._favoris()[nom] = valeurs
        execution.enregistrer_config(self.config)
        self._maj_liste_favoris()
        self.cb_favoris.set(nom)
        self.journaliser(_f("Réglages « {0} » enregistrés.", nom), "ok")

    def appliquer_favori(self):
        nom = self.cb_favoris.get()
        v = self._favoris().get(nom)
        if not v:
            return
        self.l_profil_cb.restaurer(v.get("famille"), v.get("profil", ""), v.get("libelle", ""))
        self._maj_profil_lecture(True)
        for k in self.CHAMPS_FAVORI:
            if k in v and hasattr(self, k):
                getattr(self, k).set(v[k])
        self._archive_auto = False
        self._preset_auto = None
        if v.get("ext") in formats.extensions_creables():
            self.l_ext_cb.set(formats.libelle_extension(v["ext"]))
            self._maj_ext_lecture()
        self._maj_apercu_nom()
        self.journaliser(_f("Réglages « {0} » appliqués : vérifiez le récapitulatif avant de lire.", nom), "info")

    def supprimer_favori(self):
        nom = self.cb_favoris.get()
        if nom not in self._favoris():
            return
        if question(self.racine, _("Supprimer ?"), _f("Supprimer les réglages « {0} » ? Aucun fichier n'est touché.", nom)):
            del self._favoris()[nom]
            execution.enregistrer_config(self.config)
            self._maj_liste_favoris()
            self.cb_favoris.set("")

    # -- Profils personnels (fichier diskdefs) -------------------------------------------
    def _charger_profils_perso(self, chemin):
        """Déclare les profils du fichier ; renvoie un texte d'état (pas de journal : appelé au démarrage)."""
        commandes.FICHIER_PROFILS_PERSO = None
        machines.definir_profils_perso([])
        if not chemin:
            return _("Aucun fichier de profils personnels.")
        try:
            noms = profils_perso.noms(chemin)
        except profils_perso.ErreurProfilsPerso as err:
            return str(err)
        if not noms:
            return _f("Le fichier « {0} » ne contient aucune définition « disk … ».", chemin)
        commandes.FICHIER_PROFILS_PERSO = chemin
        machines.definir_profils_perso(noms, chemin)
        return _f("Fichier : {0}\n{1} profil(s) : {2}", chemin, len(noms), ", ".join(noms[:12]) + (" …" if len(noms) > 12 else ""))

    def _etape_profils_perso(self, p, numero):
        c = etape(p, numero, _("Profils personnels (usage avancé)"))
        explication(c, _("Pour un format que Greaseweazle ne connaît pas (DEC RX50, machine rare…), vous pouvez "
                    "écrire vos propres définitions dans un fichier texte, avec la même syntaxe que les fichiers "
                    "diskdefs*.cfg de Greaseweazle. Ses profils apparaissent alors dans une famille « Profils "
                    "personnels » des pages Lire, Écrire et Convertir. GreasED ne transmet ce fichier à gw "
                    "(option --diskdefs) que lorsque vous choisissez l'un de ses profils.")).grid(
            row=0, column=0, columnspan=2, sticky="we")
        aide_repliable(c, _("À quoi ressemble une définition ?"),
                       _("Exemple pour une disquette 80 pistes, 2 faces, 10 secteurs de 512 octets en MFM "
                         "double densité, numérotés à partir de 1 :\n\n"
                         "disk mon.format\n    cyls = 80\n    heads = 2\n    tracks * ibm.mfm\n"
                         "        secs = 10\n        bps = 512\n        id = 1\n        rate = 250\n"
                         "    end\nend\n\n"
                         "Les fichiers diskdefs*.cfg fournis avec Greaseweazle (dossier data) donnent de "
                         "nombreux modèles. Après une modification du fichier, cliquez sur « Recharger ».")).grid(
            row=1, column=0, columnspan=2, sticky="we", pady=(6, 0))
        self.lbl_perso = explication(c, self._profils_perso_message)
        self.lbl_perso.grid(row=2, column=0, columnspan=2, sticky="we", pady=(8, 0))
        f = ttk.Frame(c)
        f.grid(row=3, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Button(f, text=_("Choisir un fichier…"), command=self._choisir_profils_perso).pack(side="left")
        ttk.Button(f, text=_("Recharger"), command=lambda: self._appliquer_profils_perso(
            self.config.get("diskdefs_perso", ""))).pack(side="left", padx=6)
        ttk.Button(f, text=_("Ne plus utiliser"), command=lambda: self._appliquer_profils_perso("")).pack(side="left")

    def _choisir_profils_perso(self):
        f = filedialog.askopenfilename(parent=self.racine, title=_("Fichier de définitions de formats"),
                                       filetypes=[(_("Définitions Greaseweazle"), "*.cfg"),
                                                  (_("Tous les fichiers"), "*")])
        if f:
            self._appliquer_profils_perso(f)

    def _appliquer_profils_perso(self, chemin):
        texte = self._charger_profils_perso(chemin)
        if chemin:
            self.config["diskdefs_perso"] = chemin
        else:
            self.config.pop("diskdefs_perso", None)
        execution.enregistrer_config(self.config)
        self.lbl_perso.configure(text=texte)
        self.journaliser(_("Profils personnels : ") + texte.replace("\n", " — "),
                         "ok" if commandes.FICHIER_PROFILS_PERSO else "info")
        self._remplir_profils()

    # -- Outils de dépannage du lecteur ---------------------------------------------------
    VITESSES_TETE = [("", _("D'origine (rétablie par « Réinitialiser »)")), ("6000", _("6 ms par pas")),
                     ("12000", _("12 ms par pas")), ("20000", _("20 ms par pas (lecteurs fatigués)")),
                     ("30000", _("30 ms par pas (très lent)"))]

    def _outils_depannage(self, p):
        c = etape(p, 4, _("Outils de dépannage du lecteur"))
        explication(c, _("Tests sans écriture, pour comprendre pourquoi un lecteur ne fonctionne pas. Ils "
                    "utilisent le lecteur choisi à l'étape 3. Ouvrez « Journal et carte » en bas pour suivre "
                    "les essais.")).grid(row=0, column=0, columnspan=3, sticky="we", pady=(0, 6))
        # Le plus simple d'abord : un encadré « Commencez par là » pour le bilan de santé
        carte_b = tk.Frame(c, background=T.ENCART, highlightbackground=T.ENCART_BORD, highlightthickness=1)
        carte_b.grid(row=1, column=0, columnspan=3, sticky="we", pady=(2, 10))
        carte_b.columnconfigure(1, weight=1)
        tk.Label(carte_b, text=_("Commencez par là"), bg=T.ENCART, fg=ACCENT,
                 font=("TkDefaultFont", 9, "bold"), anchor="w").grid(row=0, column=0, columnspan=2, sticky="w",
                                                                     padx=12, pady=(8, 2))
        b = ttk.Button(carte_b, text=_("✚  Bilan de santé du lecteur"), style="Primaire.TButton",
                       command=self.bilan_lecteur, width=30)
        b.grid(row=1, column=0, sticky="nw", padx=12, pady=(2, 10))
        self.boutons_action.append(b)
        tk.Label(carte_b, text=_("Avec une disquette, sans rien écrire, environ une minute. Vérifie tout à la suite : "
                                 "le lecteur répond, la vitesse et sa régularité, le déplacement de la tête, les deux "
                                 "têtes de lecture et la protection. Résultat en vert, orange ou rouge, avec quoi "
                                 "faire en clair."), bg=T.ENCART, fg=T.ENCRE_DOUCE, justify="left", anchor="w",
                 wraplength=520).grid(row=1, column=1, sticky="we", padx=(0, 12), pady=(2, 10))
        ttk.Label(c, text=_("Outils détaillés, pour aller plus loin :"), style="Aide.TLabel").grid(
            row=2, column=0, columnspan=3, sticky="w", pady=(0, 2))
        outils = [
            (_("⟳  Exercer la tête"), lambda: self.exercer_tete(self.t_drive.get()),
             _("Sans disquette. Dix demandes lentes de retour en piste 0. À utiliser quand la vérification "
             "signale « tête de lecture » en échec : aide à dégripper, et permet de voir ou d'entendre si "
             "le moteur de la tête reçoit les ordres.")),
            (_("↔  Balayer toute la course"), self.balayer_tete,
             _("Sans disquette. La tête va trois fois de la piste 0 à la dernière piste et revient. Écoutez : "
             "le bruit doit être régulier sur tout le trajet. Un à-coup ou un arrêt signale un point dur "
             "sur le rail ou la vis.")),
            (_("⏱  Mesure longue de la vitesse"), self.mesure_longue,
             _("Avec une disquette. Vingt mesures de la vitesse de rotation pour juger de sa régularité. "
             "Utile quand les lectures échouent au hasard : un moteur fatigué ou une disquette qui frotte "
             "font varier la vitesse.")),
            (_("◉  Trouver mon lecteur"), self.trouver_lecteur,
             _("Sans écriture, disquette conseillée. Essaie chaque adresse (A, B, puis 0 à 3) : la tête "
             "répond-elle, le disque tourne-t-il ? Utile quand aucun lecteur n'est trouvé, ou pas celui "
             "attendu : câble avec ou sans croisement, cavalier DS0/DS1, alimentation.")),
            (_("⇄  Disquette ou lecteur ?"), self.disquette_ou_lecteur,
             _("Deux lectures du signal brut dans le même lecteur : la disquette qui pose problème, puis une "
             "disquette témoin qui se lit bien. La comparaison indique si c'est la disquette ou le lecteur "
             "qu'il faut soupçonner.")),
            (_("◎  Test de surface rapide"), self.test_surface,
             _("Avec une disquette remplie, idéalement double face. Lit le signal brut au bord, au milieu et "
             "au centre, sur les deux faces, sans rien décoder. Montre si chaque tête lit bien : une face "
             "muette signale une tête encrassée ou défectueuse.")),
        ]
        for n, (texte, cmd, aide) in enumerate(outils, 3):
            b = ttk.Button(c, text=texte, command=cmd, width=30)
            b.grid(row=n, column=0, sticky="nw", pady=4, padx=(0, 12))
            self.boutons_action.append(b)
            e = explication(c, aide)
            e.grid(row=n, column=1, columnspan=2, sticky="we", pady=4)
        n = len(outils) + 3
        self.d_cylmax = tk.StringVar(value="79")
        f = ttk.Frame(c)
        f.grid(row=n, column=0, columnspan=3, sticky="w", pady=(6, 0))
        ttk.Label(f, text=_("Lecteur à :")).pack(side="left")
        cb = ttk.Combobox(f, state="readonly", width=40, values=[
            _("80 pistes (3½\", 5¼\" haute densité)"), _("40 pistes (5¼\" double densité, 3\" Amstrad)")])
        cb.current(0)
        cb.pack(side="left", padx=(8, 0))
        cb.bind("<<ComboboxSelected>>", lambda e: self.d_cylmax.set("79" if cb.current() == 0 else "39"))
        self.d_cylmax_cb = cb
        explication(c, _("Utilisé par « Balayer » et « Test de surface ». Dans le doute, choisissez 40 pistes : "
                    "un lecteur 40 pistes poussé jusqu'à la piste 79 force contre sa butée.")).grid(
            row=n + 1, column=0, columnspan=3, sticky="we")
        n += 2
        f = ttk.Frame(c)
        f.grid(row=n, column=0, columnspan=3, sticky="w", pady=(10, 0))
        ttk.Label(f, text=_("Vitesse de déplacement de la tête :")).pack(side="left")
        self.d_vitesse = ttk.Combobox(f, state="readonly", width=40, values=[l for _ign, l in self.VITESSES_TETE])
        self.d_vitesse.current(0)
        self.d_vitesse.pack(side="left", padx=(8, 6))
        b = ttk.Button(f, text=_("Appliquer"), command=self.appliquer_vitesse_tete)
        b.pack(side="left")
        self.boutons_action.append(b)
        explication(c, _("Un lecteur ancien peut manquer des pas si la tête est déplacée trop vite : la "
                    "piste 0 n'est alors pas retrouvée, ou les lectures tombent à côté. Le réglage est gardé "
                    "par l'appareil jusqu'à sa réinitialisation ou son débranchement (gw delays --step).")
                    ).grid(row=n + 1, column=0, columnspan=3, sticky="we")
        # la fiche constructeur du lecteur choisi, quand « Mes lecteurs » le connaît
        self.l_pas_fiche = ttk.Label(c, text="", style="Aide.TLabel", wraplength=900, justify="left")
        self.l_pas_fiche.grid(row=n + 2, column=0, columnspan=3, sticky="we", pady=(4, 0))
        self.t_drive.trace_add("write", lambda *a: self._maj_pas_fiche())
        self._maj_pas_fiche()
        c.columnconfigure(1, weight=1)

    def _maj_pas_fiche(self):
        if not getattr(self, "l_pas_fiche", None):
            return
        from . import base_lecteurs
        code = self.t_drive.get()
        nom = str(self.config.get("nom_lecteur", {}).get(code) or "")
        fiche = base_lecteurs.chercher(nom, self.config.get("modeles_perso")) if nom else None
        if fiche and fiche.get("pas_ms"):
            self.l_pas_fiche.configure(text=_f(
                "Fiche constructeur de votre {0} (lecteur {1}) : {2} ms par pas au minimum. Plus lent ne gêne "
                "jamais ; plus rapide fait perdre des pas.", fiche["modele"], code, fiche["pas_ms"]))
        else:
            self.l_pas_fiche.configure(text="")

    def appliquer_vitesse_tete(self):
        if not self._gw_pret():
            return
        valeur = self.VITESSES_TETE[max(self.d_vitesse.current(), 0)][0]
        if not valeur:
            return self.reinitialiser()
        self.executer(commandes.delais(self.prefixe, int(valeur), self.var_device.get()),
                      _f('Vitesse de la tête : {0} ms par pas', int(valeur) // 1000))

    def balayer_tete(self):
        if not self._gw_pret():
            return
        self._caler_pistes_outils(self.t_drive.get())
        lecteur, fin = self.t_drive.get(), int(self.d_cylmax.get())
        etapes = [0] + [fin, 0] * 3
        self._balayage = {"etapes": etapes, "n": 0, "lecteur": lecteur}
        self._afficher_details(True)
        self.carte.mode_test(fin, (0,), _("Balayage de la tête"))
        self.journaliser(_f('Balayage de la tête du lecteur {0} : 0 → {1} → 0, trois fois.', lecteur, fin), "titre")
        self._balayage_suivant()

    def _balayage_suivant(self, code=0, sortie=""):
        b = self._balayage
        echec = bool(b["n"]) and (self._dernier_arret or code != 0 or analyse.echec_detecte(sortie))
        if b["n"] and b["etapes"][b["n"] - 1] == 0:
            self.carte.resultat_tete(not echec)
        if echec:
            self.carte.fin_test()
            if not self._dernier_arret:
                Dialogue(self.racine, _("Balayage interrompu"),
                         _("La tête n'a pas pu aller jusqu'au bout du trajet. Si l'erreur parle de piste 0, "
                         "utilisez d'abord « Exercer la tête » ; sinon, voyez le détail dans le journal."))
            return
        if b["n"] >= len(b["etapes"]):
            self.carte.fin_test()
            self.journaliser(_("✔ Balayage terminé : la tête a parcouru toute sa course."), "ok")
            return info(self.racine, _("Balayage terminé"),
                        _("La tête a parcouru toute sa course sans erreur. Si le bruit était régulier, la "
                        "mécanique de la tête est en bon état."))
        cyl = b["etapes"][b["n"]]
        b["n"] += 1
        self._aller_tete(cyl)
        self.executer(commandes.seek(self.prefixe, b["lecteur"], cyl, self.var_device.get()),
                      _f('Balayage : piste {0} ({1}/{2})', cyl, b['n'], len(b['etapes'])),
                      apres=lambda c, s_: self.racine.after(900, lambda: self._balayage_suivant(c, s_)))

    def mesure_longue(self):
        if not self._gw_pret():
            return

        self._afficher_details(True)
        self.carte.mode_test(int(self.d_cylmax.get()), (0,), _("Mesure de la vitesse"))

        def apres(code, sortie):
            self.carte.fin_test()
            niveau, texte = analyse.verdict_stabilite(sortie)
            if niveau:
                self.journaliser(texte, niveau)
                Dialogue(self.racine, _("Régularité de la rotation"), texte)
        self.executer(commandes.rpm(self.prefixe, self.t_drive.get(), 20, self.var_device.get()),
                      _("Mesure longue de la vitesse (20 tours)"), apres=apres)

    def _lire_surface(self, titre, suite, points=3):
        """Signal brut au bord, au milieu et au centre, sur les deux faces ; suite(sortie) si non arrêté."""
        import tempfile
        import shutil
        self._caler_pistes_outils(self.t_drive.get())
        fin = int(self.d_cylmax.get())
        dossier = tempfile.mkdtemp(prefix="greased-surface-")
        try:
            args = commandes.lire(self.prefixe, os.path.join(dossier, "surface.scp"), self.t_drive.get(), "",
                                  revs="1", cylindres=",".join(str(round(fin * k / (points - 1)))
                                                               for k in range(points)),
                                  faces="0" if self._simple_face(self.t_drive.get()) else "0-1",
                                  device=self.var_device.get())
        except commandes.ErreurParametre as err:
            shutil.rmtree(dossier, ignore_errors=True)
            return info(self.racine, _("Réglage à corriger"), str(err))

        def apres(code, sortie):
            # régularité du signal par face : distingue un enregistrement du bruit d'une tête qui ne lit rien
            regs, histos = flux.analyser(os.path.join(dossier, "surface.scp")) if code == 0 else ({}, {})
            self._dernier_signal = (regs, histos)          # pour le dessin du signal (bilan visuel)
            shutil.rmtree(dossier, ignore_errors=True)
            if regs:
                sortie = (sortie or "") + "\n" + analyse.ligne_regularites(regs) + "\n"
            if not self._dernier_arret:
                suite(sortie)
        self.executer(args, titre, apres=apres)

    def test_surface(self):
        if not self._gw_pret():
            return

        def suite(sortie):
            niveau, texte = analyse.verdict_surface(sortie, self._simple_face(self.t_drive.get()))
            self.journaliser(_("Test de surface : ") + texte.replace("\n", " "), niveau)
            Dialogue(self.racine, _("Test de surface — résultat"),
                     texte + "\n\n" + _("Ce test vérifie le matériel (les têtes de lecture), pas le contenu "
                                          "de la disquette."), hauteur=16)
        self._lire_surface(_("Test de surface rapide"), suite)

    # -- Disquette ou lecteur ? ------------------------------------------------------------
    def disquette_ou_lecteur(self):
        if not self._gw_pret():
            return
        lecteur = self.t_drive.get()
        if not question(self.racine, _("Disquette ou lecteur ?"),
                        _f("Le test se fait en deux temps, dans le lecteur {0}, sans rien écrire :\n\n"
                           "  1. la disquette qui pose problème ;\n"
                           "  2. une disquette témoin qui se lit bien (de préférence du même type, double "
                           "face et remplie).\n\n"
                           "Insérez maintenant la disquette qui pose problème.", lecteur),
                        oui=_("Commencer")):
            return

        def temoin(sortie_suspecte):
            if not question(self.racine, _("Disquette ou lecteur ?"),
                            _("Première lecture terminée.\n\nRetirez la disquette et insérez la disquette "
                              "témoin, celle qui se lit bien."), oui=_("Continuer")):
                return
            self._lire_surface(_("Disquette ou lecteur ? (2/2 : disquette témoin)"),
                               lambda sortie: bilan(sortie_suspecte, sortie))

        def bilan(sortie_suspecte, sortie_temoin):
            niveau, texte, coupable = analyse.comparer_surfaces(sortie_suspecte, sortie_temoin)
            titre = {"disquette": _("Verdict : plutôt la disquette"), "lecteur": _("Verdict : plutôt le lecteur")
                     }.get(coupable, _("Verdict : matériel en bon état"))
            self.journaliser(titre + " — " + texte.replace("\n", " "), niveau)
            Dialogue(self.racine, titre, texte + _("\n\nC'est une piste, pas un diagnostic certain : le test "
                     "compare la quantité de transitions magnétiques lues, sans décoder les secteurs."), hauteur=14)
        self._lire_surface(_("Disquette ou lecteur ? (1/2 : disquette à tester)"), temoin)

    def _caler_pistes_outils(self, code):
        """« Lecteur à 40 / 80 pistes » des outils suit la réponse déjà donnée pour ce lecteur (question
        « 40 ou 80 pistes ? ») : un bilan de santé était allé jusqu'à la piste 79 sur un lecteur 40 pistes
        (Tandon, 6/12/2026), contre sa butée."""
        choix = str(self.config.get("pistes_lecteur", {}).get(code) or "").partition("@")[0]
        fin = {"40": "39", "80": "79"}.get(choix)
        if fin and fin != self.d_cylmax.get():
            self.d_cylmax.set(fin)
            if getattr(self, "d_cylmax_cb", None) is not None:
                self.d_cylmax_cb.current(0 if fin == "79" else 1)
            self.journaliser(_f("Lecteur {0} : {1} pistes (votre réponse mémorisée) — réglage « Lecteur à » "
                                "des outils ajusté.", code, int(fin) + 1), "info")

    # -- Bilan complet du lecteur ------------------------------------------------------------
    def bilan_lecteur(self):
        """Toutes les vérifications sans écriture, à la suite, puis un compte rendu en couleurs."""
        if not self._gw_pret():
            return
        from . import bilan_visuel
        # Fenêtre de départ : le lecteur à tester se choisit ici, en gros (remarque du 11/12/2026), avec le
        # type de disquette de ce lecteur (non mesurable : un 5¼" DD tourne comme un 3½").
        presents = [c for c in self.ORDRE_LECTEURS if self.lecteurs.get(c, {}).get("etat") not in (None, "absent")]
        courant = self.t_drive.get()
        codes = presents or ["A", "B"]
        if courant and courant not in codes:
            codes.append(courant)
        lignes = []
        for c in codes:
            l = self.lecteurs.get(c)
            if l:
                lignes.append((c, self._description_lecteur(l, c), l.get("densite"), self._taille_lecteur(c, l)))
            else:
                lignes.append((c, _("pas encore détecté"), None, None))

        def devine(code):
            taille = self._taille_lecteur(code, self.lecteurs.get(code, {}))
            if taille:
                return {"5¼": "5", "3½": "35", "3": "3"}[taille]
            memo = str(self.config.get("pistes_lecteur", {}).get(code) or "")
            return bilan_visuel.format_probable(self.lecteurs.get(code), memo)
        depart = bilan_visuel.FenetreDepartBilan(self.racine, lignes, courant,
                                                 dict(self.config.get("format_lecteur", {})), devine)
        self.racine.wait_window(depart)
        if not depart.resultat:
            return
        lecteur, fmt, niveau = depart.resultat
        formats = self.config.setdefault("format_lecteur", {})
        if formats.get(lecteur, "").rstrip("r") != fmt:
            formats[lecteur] = fmt
            execution.enregistrer_config(self.config)
        choix = formats[lecteur]
        self.t_drive.set(lecteur)
        if not self._verifier_adresse(self.t_drive):
            return
        lecteur = self.t_drive.get()
        choix = str(formats.get(lecteur) or choix)
        self._caler_pistes_outils(lecteur)
        fin = int(self.d_cylmax.get())
        self._bilan = {"lecteur": lecteur, "fin": fin, "points": [], "complet": niveau == "complet"}
        memo = str(self.config.get("pistes_lecteur", {}).get(lecteur) or "")

        def memoriser(fmt, retournable):
            self.config.setdefault("format_lecteur", {})[lecteur] = fmt + ("r" if retournable else "")
            execution.enregistrer_config(self.config)
        self._bilan_vue = bilan_visuel.FenetreBilanDirect(
            self.racine, lecteur, bilan_visuel.format_probable(self.lecteurs.get(lecteur), memo, choix.rstrip("r")),
            memoriser=memoriser, retournable=choix.endswith("r"), deja_choisi=bool(choix))
        self._bilan_vue.debut("reponse")
        self._silencieux = self._recherche_active = True
        self._afficher_details(True)
        self.carte.definir_taille({"5": "5¼", "35": "3½", "3": "3"}.get(choix.rstrip("r"), "3½"))
        self.carte.mode_test(fin, (0,), _("Bilan de santé"))
        self.journaliser(_f("Bilan de santé complet du lecteur {0}.", lecteur) if niveau == "complet"
                         else _f("Bilan de santé du lecteur {0}.", lecteur), "titre")
        self._bilan_vue.dessin.synchro = self.carte.etat_tete
        self.carte.test["piste"] = 10.0
        self._aller_tete(0)
        self.executer(commandes.seek(self.prefixe, lecteur, 0, self.var_device.get()),
                      _("Bilan 1/5 : le lecteur répond-il ?"), apres=self._bilan_reponse)

    def _vue_bilan(self):
        """Fenêtre du bilan en direct, si elle est encore ouverte."""
        v = getattr(self, "_bilan_vue", None)
        try:
            return v if v is not None and v.winfo_exists() else None
        except tk.TclError:
            return None

    def _bilan_ajouter(self, p):
        self._bilan["points"].append(p)
        if self._vue_bilan():
            self._bilan_vue.resultat(p)
        self.journaliser(f"{p['titre']} : {p['resume']}",
                         {"ok": "ok", "alerte": "alerte", "erreur": "erreur"}.get(p["niveau"], "info"))

    def _bilan_reponse(self, code, sortie):
        if self._dernier_arret:
            return self._bilan_fin(arrete=True)
        ok = code == 0 and not analyse.echec_detecte(sortie)
        self.carte.resultat_tete(ok)
        self._bilan_ajouter(bilan_lecteur.point_reponse(ok, sortie))
        if not ok:
            for cle, titre in (("vitesse", _("Vitesse de rotation")), ("course", _("Déplacement de la tête")),
                               ("tetes", _("Têtes de lecture")), ("protection", _("Protection de la disquette"))):
                self._bilan["points"].append(bilan_lecteur.non_teste(cle, titre, _("Non testé : le lecteur ne répond pas.")))
                if self._vue_bilan():
                    self._bilan_vue.resultat(self._bilan["points"][-1])
            return self._bilan_fin()
        b = self._bilan
        if self._vue_bilan():
            self._bilan_vue.debut("vitesse")
        self.executer(commandes.rpm(self.prefixe, b["lecteur"], 20 if b.get("complet") else 10,
                                    self.var_device.get()),
                      _("Bilan 2/5 : vitesse de rotation"), apres=self._bilan_vitesse)

    def _bilan_vitesse(self, code, sortie):
        if self._dernier_arret:
            return self._bilan_fin(arrete=True)
        p = bilan_lecteur.point_vitesse(sortie, self._fiche_lecteur(self._bilan["lecteur"]))
        self._bilan_ajouter(p)
        self._bilan["tourne"] = p["niveau"] != "erreur"
        b = self._bilan
        if self._vue_bilan():
            self._bilan_vue.vitesse(analyse.vitesse_mediane(sortie) if b["tourne"] else None)
            self._bilan_vue.debut("course")
            self._bilan_vue.tete(1)
        self._aller_tete(b["fin"])
        self.executer(commandes.seek(self.prefixe, b["lecteur"], b["fin"], self.var_device.get()),
                      _("Bilan 3/5 : déplacement de la tête (aller)"), apres=self._bilan_aller)

    def _bilan_aller(self, code, sortie):
        if self._dernier_arret:
            return self._bilan_fin(arrete=True)
        b = self._bilan
        b["aller"] = code == 0 and not analyse.echec_detecte(sortie)
        self._aller_tete(0)
        if self._vue_bilan():
            self._bilan_vue.tete(0)
        self.executer(commandes.seek(self.prefixe, b["lecteur"], 0, self.var_device.get()),
                      _("Bilan 3/5 : déplacement de la tête (retour)"), apres=self._bilan_retour)

    def _bilan_retour(self, code, sortie):
        if self._dernier_arret:
            return self._bilan_fin(arrete=True)
        b = self._bilan
        ok = b["aller"] and code == 0 and not analyse.echec_detecte(sortie)
        if ok and b.get("complet") and b.get("passes", 1) < 3:
            # bilan complet : trois allers-retours, un point dur ou une vis encrassée se révèle à la répétition
            b["passes"] = b.get("passes", 1) + 1
            self.carte.resultat_tete(True)
            if self._vue_bilan():
                self._bilan_vue.tete(1)
            self._aller_tete(b["fin"])
            return self.executer(commandes.seek(self.prefixe, b["lecteur"], b["fin"], self.var_device.get()),
                                 _f("Bilan 3/5 : déplacement de la tête (aller-retour {0} sur 3)", b["passes"]),
                                 apres=self._bilan_aller)
        self.carte.resultat_tete(ok)
        self._bilan_ajouter(bilan_lecteur.point_course(ok))
        if not b.get("tourne"):
            self._bilan["points"].append(bilan_lecteur.non_teste(
                "tetes", _("Têtes de lecture"), _("Non testé : aucun trou d'index détecté (disquette insérée, levier fermé ?).")))
            if self._vue_bilan():
                self._bilan_vue.resultat(self._bilan["points"][-1])
            return self._bilan_protection()
        if self._vue_bilan():
            self._bilan_vue.debut("tetes")
        self._dernier_signal = ({}, {})
        self._lire_surface(_("Bilan 4/5 : têtes de lecture"), self._bilan_tetes, points=5 if b.get("complet") else 3)

    def _bilan_tetes(self, sortie):
        b = self._bilan
        simple = self._simple_face(b["lecteur"])
        fiche = self._fiche_lecteur(b["lecteur"])
        double_connu = bool(fiche and fiche.get("faces") == 2) and not simple
        p = bilan_lecteur.point_tetes(sortie, simple)
        regs, histos = getattr(self, "_dernier_signal", ({}, {}))
        haut_muet = regs.get(1, 1) < analyse.SEUIL_BRUIT and regs.get(0, 0) >= analyse.SEUIL_BRUIT
        if double_connu and haut_muet and p["niveau"] != "ok":
            # Le modèle a deux têtes (fiche technique) : « lecteur simple face » n'est pas une explication possible.
            p["conseil"] = _f("Votre {0} a deux têtes (fiche technique) : ce n'est donc pas un lecteur simple "
                              "face. Soit la disquette n'est écrite que d'un côté (Apple II, Commodore…) : refaites "
                              "le test avec une disquette PC double face bien remplie ; soit la tête du haut est "
                              "sale ou abîmée : nettoyez-la (coton-tige et alcool isopropylique).", fiche["modele"])
        self._bilan_ajouter(p)
        if self._vue_bilan():
            if simple:
                regs, histos = {h: v for h, v in regs.items() if h == 0}, {h: v for h, v in histos.items() if h == 0}
            self._bilan_vue.montrer_signal(histos, regs)
            # tête du haut = bruit, tête du bas lisible : lecteur simple face ? (Tandon TM100-1, 11/12/2026)
            # Pas de bouton quand la fiche du modèle dit « deux têtes ».
            if not simple and not double_connu and haut_muet:
                self._bilan_vue.proposer_simple_face(lambda: self._bilan_simple_face(sortie, histos, regs))
        self._bilan_protection()

    def _fiche_lecteur(self, code):
        """Fiche technique du modèle indiqué pour ce lecteur dans « Mes lecteurs » (base ou fiche perso)."""
        nom = str(self.config.get("nom_lecteur", {}).get(code) or "")
        if not nom:
            return None
        from . import base_lecteurs
        return base_lecteurs.chercher(nom, self.config.get("modeles_perso"))

    def _simple_face(self, code):
        """Lecteur déclaré simple face (une seule tête) par l'utilisateur, pendant un bilan."""
        v = self.config.get("faces_lecteur", {}).get(code)
        if v is None:
            # pas de réponse explicite : le modèle indiqué dans « Mes lecteurs » le dit (fiche technique)
            fiche = self._fiche_lecteur(code)
            return bool(fiche and fiche.get("faces") == 1)
        if v == 1:
            return True                     # noté sans vitesse
        oui, _sep, classe_memo = str(v or "").partition("@")
        if oui != "1":
            return False
        # Un autre lecteur a pu prendre cette adresse (Teac 360 tr/min à la place du Tandon simple face,
        # 11/12/2026) : la réponse ne vaut que pour la vitesse à laquelle elle a été donnée.
        classe = self._classe_vitesse(code)
        return not (classe and classe_memo and classe != classe_memo)

    def _bilan_simple_face(self, sortie, histos, regs):
        """L'utilisateur indique que le lecteur n'a qu'une tête : retenu, et l'étape 4 est rejugée."""
        b = self._bilan
        classe = self._classe_vitesse(b["lecteur"])
        self.config.setdefault("faces_lecteur", {})[b["lecteur"]] = "1" + ("@" + classe if classe else "")
        execution.enregistrer_config(self.config)
        p = bilan_lecteur.point_tetes(sortie, True)
        b["points"] = [p if q.get("cle") == "tetes" else q for q in b["points"]]
        self.journaliser(_f("Lecteur {0} : simple face (retenu). Têtes de lecture : {1}", b["lecteur"], p["resume"]),
                         "info")
        if self._vue_bilan():
            self._bilan_vue.resultat(p)
            self._bilan_vue.montrer_signal({h: v for h, v in histos.items() if h == 0},
                                           {h: v for h, v in regs.items() if h == 0})
        if b.get("fini"):
            self._bilan_fin()

    def _bilan_protection(self):
        b = self._bilan
        if self._vue_bilan():
            self._bilan_vue.debut("protection")
        self.executer(commandes.broche(self.prefixe, b["lecteur"], 28, self.var_device.get()),
                      _("Bilan 5/5 : protection de la disquette"),
                      apres=self._bilan_protection_lue)

    def _bilan_protection_lue(self, code, sortie):
        self._bilan_ajouter(bilan_lecteur.point_protection(sortie))
        haut = analyse.niveau_broche(sortie)
        l = self.lecteurs.get(self._bilan["lecteur"])
        if l is not None and haut is not None:
            l["protegee"] = not haut          # le cadenas de la colonne de gauche suit le bilan
        if self._vue_bilan() and haut is not None:
            self._bilan_vue.protection(not haut)
        self._bilan_fin()

    def _bilan_fin(self, arrete=False):
        import datetime
        self.carte.fin_test()
        self._silencieux = self._recherche_active = False
        if arrete:
            self.journaliser(_("Bilan de santé interrompu."), "alerte")
            if self._vue_bilan():
                self._bilan_vue.interrompu()
            return
        b = self._bilan
        b["fini"] = True
        if not any(p.get("cle") == "modele" for p in b["points"]):
            # ce que GreasED savait du lecteur pendant ce bilan : sans cette ligne, un compte rendu « tête du haut »
            # d'un simple face ne disait pas si « simple face » avait été pris en compte (Tandon, 12/12/2026)
            fiche = self._fiche_lecteur(b["lecteur"])
            nom = str(self.config.get("nom_lecteur", {}).get(b["lecteur"]) or "")
            v_faces = str(self.config.get("faces_lecteur", {}).get(b["lecteur"]) or "")
            if self._simple_face(b["lecteur"]):
                faces = _("simple face")
            elif v_faces.startswith("2") or (fiche and fiche.get("faces") == 2):
                faces = _("double face")
            else:
                faces = _("double face (ou non indiqué)")
            # le nom donné par l'utilisateur (« Sony MPF920 (2008) »), et la fiche utilisée s'il diffère :
            # n'afficher que la fiche faisait disparaître « (2008) » (12/12/2026)
            texte = ((_f("{0}, {1}.", nom or fiche["modele"], faces) if nom in ("", fiche["modele"]) else
                      _f("{0} (fiche {1}), {2}.", nom, fiche["modele"], faces)) if fiche else
                     _f("{0} (pas de fiche dans la base), {1}.", nom, faces) if nom else
                     _f("aucun modèle indiqué dans « Mes lecteurs », {0}.", faces))
            b["points"].append(bilan_lecteur.point("modele", _("Lecteur indiqué"), bilan_lecteur.INFO, texte))
        date = langue.date_lisible(datetime.date.today().isoformat())
        niveau, phrase = bilan_lecteur.synthese(b["points"])
        self.var_statut.set(_("Bilan de santé : ") + phrase)
        self.journaliser(_("Bilan de santé : ") + phrase, {"ok": "ok", "alerte": "alerte"}.get(niveau, "erreur"))
        l = self.lecteurs.get(b["lecteur"])
        if l is not None:
            l["bilan"] = {"niveau": niveau, "date": datetime.date.today().isoformat()}
            self.config["lecteurs"] = self.lecteurs
            inventaire.depuis_adresse(self.config, b["lecteur"], l)
            execution.enregistrer_config(self.config)
            self._afficher_lecteurs()
        if self._vue_bilan():
            # le dessin reste à l'écran ; le compte rendu détaillé (copiable) s'ouvre d'un clic
            self._bilan_vue.rapport = lambda: FenetreBilan(self.racine, b["lecteur"], date, b["points"])
            self._bilan_vue.fin(niveau, phrase)
        else:
            FenetreBilan(self.racine, b["lecteur"], date, b["points"])

    # -- Trouver mon lecteur ---------------------------------------------------------------
    ADRESSES = ["A", "B", "0", "1", "2", "3"]

    def trouver_lecteur(self):
        """Pour chaque adresse : retour en piste 0 (la tête répond ?) puis vitesse (le disque tourne ?)."""
        if not self._gw_pret():
            return
        self._recherche = {"reste": list(self.ADRESSES), "resultats": {}}
        self._adresses_essayees = True
        # les adresses vides échouent normalement : ni fenêtre d'échec ni fiche de dépannage
        self._silencieux = self._recherche_active = True
        self._afficher_details(True)
        self.journaliser(_("Recherche du lecteur : essai de chaque adresse."), "titre")
        self._recherche_suivante()

    def _recherche_suivante(self):
        r = self._recherche
        if (self._dernier_arret and r["resultats"]) or not r["reste"]:
            self.carte.fin_test()
            self._silencieux = self._recherche_active = self._adresses_essayees = False
            return None if self._dernier_arret else self._bilan_recherche()
        code = r["reste"].pop(0)
        r["code"] = code
        self.carte.mode_test(int(self.d_cylmax.get()), (0,), _f("Recherche du lecteur : adresse {0}", code))
        self.carte.test["piste"] = 10.0     # la tête part de plus loin : le retour en 0 se voit
        self._aller_tete(0)
        self.executer(commandes.seek(self.prefixe, code, 0, self.var_device.get()),
                      _f("Recherche du lecteur : adresse {0}, la tête répond-elle ?", code),
                      apres=lambda c, s: self._recherche_seek(code, c, s))

    def _recherche_seek(self, code, retour, sortie):
        r = self._recherche
        if self._dernier_arret:
            return self._recherche_suivante()
        if re.search(r"Invalid unit number", sortie):
            # l'appareil ne gère pas cette adresse (ex. : 3 sur certaines cartes) : rien à tester
            r["resultats"][code] = "indisponible"
            self.carte.resultat_tete(None)
            return self.racine.after(200, self._recherche_suivante)
        if retour != 0 or analyse.echec_detecte(sortie):
            self.carte.resultat_tete(False)
            r["resultats"][code] = None
            return self.racine.after(500, self._recherche_suivante)
        self.carte.resultat_tete(True)
        self.executer(commandes.rpm(self.prefixe, code, 3, self.var_device.get()),
                      _f("Recherche du lecteur : adresse {0}, le disque tourne-t-il ?", code),
                      apres=lambda c, s: self._recherche_rpm(code, s))

    def _recherche_rpm(self, code, sortie):
        rpm = None if self._dernier_arret else analyse.vitesse_mediane(sortie)
        self._recherche["resultats"][code] = rpm or 0
        self.racine.after(500, self._recherche_suivante)

    def _bilan_recherche(self):
        """Résultat pour un débutant : d'abord la réponse (où est le lecteur, que faire), le détail
        des essais ensuite."""
        res = self._recherche["resultats"]
        indispo = [c for c in self.ADRESSES if res.get(c) == "indisponible"]
        repondent = [c for c in self.ADRESSES if res.get(c) is not None and c not in indispo]
        tournent = [c for c in repondent if res.get(c)]
        immobiles = [c for c in repondent if not res.get(c)]
        absents = [c for c in self.ADRESSES if res.get(c) is None]
        liste = ", ".join

        def meme_vitesse(a, b):
            return abs(res[a] - res[b]) <= 0.02 * res[b]
        # Lecteurs « réels » : les lettres qui font tourner un disque ; un numéro qui tourne à la même
        # vitesse qu'une lettre est le même lecteur vu par un autre fil (ex. : 1 = B sur une nappe de PC).
        lettres = [c for c in tournent if c in ("A", "B")]
        lecteurs = list(lettres) or [c for c in tournent]
        alias = {}
        for c in tournent:
            if c in lecteurs:
                continue
            pareil = [l for l in lecteurs if meme_vitesse(c, l)]
            if pareil:
                alias[c] = pareil[0]
            else:
                lecteurs.append(c)
        # Un seul lecteur dont toutes les sélections sont fermées (cavaliers DS0 à DS3, ou « shunt » des
        # lecteurs anciens) répond à toutes les adresses : A, B et les numéros 0, 1, 2. Deux lecteurs de PC
        # normaux ne font jamais répondre les trois numéros (cas réel : Tandon du TRS-80 Model 4P, 6/12/2026).
        numeros = [c for c in repondent if c in ("0", "1", "2")]
        # A, sur le Tandon, ne répond pas toujours (constaté : B, 0, 1, 2 seulement lors d'un 2e essai) : on se
        # fonde donc sur les trois numéros, qui ne répondent jamais ensemble avec des lecteurs de PC normaux.
        partout = (bool(lettres) and len(numeros) == 3
                   and all(meme_vitesse(c, lettres[0]) for c in lettres + numeros if res.get(c)))

        def decrire(c):
            v = langue.nombre(res[c], 0)
            if 350 <= res[c] <= 370:
                return _f("{0} : disque à {1} tours/min, sans doute un lecteur 5¼\" haute densité (1,2 Mo)", c, v)
            return _f("{0} : disque à {1} tours/min", c, v)
        if partout:
            courant = self.config.get("drive")
            garde = courant if courant in lettres else lettres[0]
            verdict = _f("Un seul lecteur semble répondre à toutes les adresses ({0}).", liste(repondent))
            conseil = _f("Le disque y tourne à {0} tours par minute. Ses réglages de sélection (cavaliers DS0 à DS3, "
                         "ou « shunt » sur les lecteurs anciens) sont sans doute tous fermés : c'est normal pour un "
                         "lecteur récupéré dans un ordinateur qui le voulait ainsi.\n\n"
                         "  • Seul sur la nappe, il fonctionne : utilisez {1}.\n"
                         "  • Pour le brancher avec un autre lecteur, il ne faut laisser fermée qu'une seule "
                         "sélection (en général DS1 sur une nappe de PC torsadée), sinon les deux lecteurs "
                         "répondraient en même temps.", langue.nombre(res[garde], 0), garde)
            lecteurs, alias, immobiles = [garde], {}, []
            for c in list(self.lecteurs):
                if c != garde:
                    del self.lecteurs[c]      # même lecteur vu à une autre adresse : ne pas l'afficher deux fois
            self.config["lecteurs"] = self.lecteurs
            execution.enregistrer_config(self.config)
            self._afficher_lecteurs()
        elif not repondent:
            verdict = _("Aucun lecteur trouvé.")
            conseil = _("Vérifiez dans cet ordre :\n"
                        "  1. le lecteur est-il alimenté ? (son voyant s'allume-t-il un instant ?)\n"
                        "  2. la nappe est-elle dans le bon sens ? Le fil rouge va du côté de la broche 1, "
                        "sur la carte comme sur le lecteur ;\n"
                        "  3. la nappe elle-même : essayez-en une autre si vous pouvez.")
        elif len(lecteurs) == 1:
            c = lecteurs[0]
            verdict = _f("Votre lecteur est en {0}.", c)
            conseil = _f("Le disque y tourne normalement ({0} tours par minute).", langue.nombre(res[c], 0))
            if c not in ("A", "B"):
                conseil += " " + _("Ce lecteur est réglé « à l'ancienne » (on dit adressage Shugart), comme "
                                  "sur Amiga, Atari ou PC-98 : cela fonctionne très bien, il suffit d'utiliser "
                                  "ce numéro.")
        elif lecteurs:
            verdict = _f("{0} lecteurs trouvés : {1}.", len(lecteurs), liste(lecteurs))
            conseil = "\n".join("  • " + decrire(c) for c in lecteurs)
        else:
            verdict = _f("Un lecteur répond en {0}, mais aucun trou d'index n'est détecté.", liste(immobiles))
            conseil = _("Le plus souvent, il n'y a simplement pas de disquette, ou le levier du lecteur 5¼\" est "
                        "ouvert : insérez une disquette, fermez le levier et relancez le test. Si la disquette "
                        "était bien en place, regardez si le disque tourne : sinon, sur un 5¼\", vérifiez "
                        "l'alimentation 12 V et la courroie.")
        autres = list(alias) + ([c for c in immobiles] if tournent else [])
        if autres:
            conseil += "\n\n" + _f("Les adresses {0} répondent aussi : ce sont les mêmes lecteurs, joints par "
                                    "d'autres chemins du câble. Rien à faire, utilisez les lettres ci-dessus.",
                                    liste(autres))
        detail = [_("Détail des essais :")]
        for c in tournent:
            detail.append(_f("  {0} : le lecteur répond et le disque tourne", c))
        for c in immobiles:
            detail.append(_f("  {0} : le lecteur répond, aucun trou d'index détecté (pas de disquette ?)", c))
        if absents:
            detail.append(_f("  {0} : pas de lecteur à cette adresse (normal)", liste(absents)))
        if indispo:
            detail.append(_f("  {0} : adresse non gérée par votre appareil (normal)", liste(indispo)))
        # La vitesse mesurée ici remplace celle d'avant : sinon le bandeau, la colonne de gauche et la mémoire
        # « 40 ou 80 pistes » gardaient l'ancien lecteur (cas réel, 6/12/2026 : Tandon à 298 tr/min branché en B
        # à la place du Teac, encore affiché à 360 tr/min, et lu avec un pas de tête de 2).
        for c in lecteurs:
            if res.get(c):
                self._noter_vitesse_mesuree(c, res[c])
        if alias:
            # « 1 » qui tourne comme « B » : le même TEAC vu par un autre fil de la nappe. Ne pas l'afficher comme
            # un second lecteur dans la colonne de gauche (constaté le 12/12/2026).
            for c in alias:
                self.lecteurs.pop(c, None)
            self.config["lecteurs"] = self.lecteurs
            execution.enregistrer_config(self.config)
            self._afficher_lecteurs()
        meilleur = lecteurs[0] if lecteurs else (repondent[0] if repondent else None)
        texte = verdict + "\n\n" + conseil + "\n\n" + "\n".join(detail)
        self.var_statut.set(verdict)
        self.journaliser(_("Trouver mon lecteur : ") + verdict, "ok" if tournent else "alerte" if repondent else "erreur")
        for ligne in detail[1:]:
            self.journaliser(ligne.strip(), "info")
        titre = _("Trouver mon lecteur — résultat")
        if meilleur:
            choix_possibles = lecteurs[:3] if lecteurs else [meilleur]
            question_txt = (_f("Utiliser {0} dans toutes les pages de GreasED ?", meilleur) if len(choix_possibles) == 1
                            else _("Quel lecteur utiliser dans toutes les pages de GreasED ? (vous pourrez changer "
                                   "à tout moment en cliquant sur un lecteur, colonne de gauche)"))
            boutons = ((_("Non merci"), False),) + tuple((_f("Utiliser {0}", c), c) for c in choix_possibles)
            choix = Dialogue(self.racine, titre, texte + "\n\n" + question_txt, boutons=boutons, hauteur=20).resultat
            if choix:
                self.utiliser_lecteur(choix)
        else:
            Dialogue(self.racine, titre, texte, hauteur=16)

    def effacer_disquette(self):
        if not self._gw_pret():
            return
        try:
            args = commandes.effacer(self.prefixe, self.t_drive.get(), self.var_device.get(), self.ef_hfreq.get())
        except commandes.ErreurParametre as err:
            return info(self.racine, _("Réglage à corriger"), str(err))
        recap = "\n".join([
            _("Vous allez EFFACER une disquette."),
            "",
            _f('CONSÉQUENCE : tout le contenu de la disquette du lecteur {0} sera définitivement perdu. Cette opération ne peut pas être annulée.', self.t_drive.get()),
            "",
            _f('Méthode : {0}', _('haute fréquence (--hfreq)') if self.ef_hfreq.get() else _('standard')),
            "",
            _("Commande exécutée :"),
            execution.texte_commande(args),
        ])
        if question(self.racine, _("Confirmer l'effacement"), recap, oui=_("Effacer"), danger=True,
                    case=_("Oui, je veux effacer définitivement cette disquette.")):
            self.executer(args, _("Effacement de la disquette"))

    def nettoyer_tetes(self):
        if not self._gw_pret():
            return
        try:
            args = commandes.nettoyer(self.prefixe, self.t_drive.get(), self.var_device.get(),
                                      self.nt_passes.get())
        except commandes.ErreurParametre as err:
            return info(self.racine, _("Réglage à corriger"), str(err))
        recap = "\n".join([
            _f('Nettoyage des têtes du lecteur {0} : {1} passage(s).', self.t_drive.get(), self.nt_passes.get()),
            "",
            _("Vérifiez qu'une disquette de NETTOYAGE est insérée, et non une disquette de données."),
            "",
            _("Commande exécutée :"),
            execution.texte_commande(args),
        ])
        if question(self.racine, _("Nettoyer les têtes ?"), recap, oui=_("Nettoyer"),
                    case=_("Une disquette de nettoyage est bien insérée.")):
            self.executer(args, _("Nettoyage des têtes"))

    def _choisir_upd(self):
        f = filedialog.askopenfilename(parent=self.racine, title=_("Choisir le fichier de firmware"),
                                       filetypes=[(_("Firmware Greaseweazle"), "*.upd"), (_("Tous les fichiers"), "*")])
        if f:
            self.m_fichier.set(f)

    def detecter(self):
        if not self._gw_pret():
            return
        try:
            args = commandes.info(self.prefixe, self.var_device.get())
        except commandes.ErreurParametre as err:
            return info(self.racine, _("Réglage à corriger"), str(err))
        self.executer(args, _("Détection de l'appareil"), apres=self._afficher_info)

    def _afficher_info(self, code, sortie, sans_dialogue=False):
        self.tableau_info.delete(*self.tableau_info.get_children())
        lignes, absent = analyse.analyser_info(sortie)
        for lib, val in lignes:
            self.tableau_info.insert("", "end", text=lib, values=(val,))
        d = dict(lignes)
        self.appareil_txt = (_f('{0}, firmware {1}', d[_('Modèle')], d.get('Firmware', '?'))
                             if not absent and _("Modèle") in d else "")
        if not absent and _("Modèle") in d:
            self.journaliser(_f('Appareil détecté : {0}, firmware {1}, port {2}.', d[_('Modèle')], d.get('Firmware', '?'), d.get('Port', '?')), "ok")
        if absent:
            self.tableau_info.insert("", "end", text=_("Appareil"), values=(_("non trouvé"),))
            if not sans_dialogue:
                fiche = analyse.diagnostiquer(_("Cannot find the Greaseweazle device"))[0]
                info(self.racine, _("Appareil non trouvé"), analyse.texte_fiche(fiche))
        self.config["device"] = self.var_device.get().strip()

    def mesurer_rpm(self):
        if not self._gw_pret():
            return
        try:
            args = commandes.rpm(self.prefixe, self.t_drive.get(), 3, self.var_device.get())
        except commandes.ErreurParametre as err:
            return info(self.racine, _("Réglage à corriger"), str(err))
        self.executer(args, _("Mesure de la vitesse de rotation"))

    def tete_zero(self):
        if not self._gw_pret():
            return
        try:
            args = commandes.seek(self.prefixe, self.t_drive.get(), 0, self.var_device.get())
        except commandes.ErreurParametre as err:
            return info(self.racine, _("Réglage à corriger"), str(err))
        self.executer(args, _("Retour de la tête au cylindre 0"))

    def reinitialiser(self):
        if not self._gw_pret():
            return
        try:
            args = commandes.reset(self.prefixe, self.var_device.get())
        except commandes.ErreurParametre as err:
            return info(self.racine, _("Réglage à corriger"), str(err))
        self.executer(args, _("Réinitialisation de l'appareil"))

    def mettre_a_jour(self, apres=None):
        if not self._gw_pret():
            return
        try:
            args = commandes.mise_a_jour(self.prefixe, self.var_device.get(), self.m_fichier.get(),
                                         self.m_tag.get(), self.m_force.get(), self.m_boot.get())
        except commandes.ErreurParametre as err:
            return info(self.racine, _("Réglage à corriger"), str(err))
        source = (self.m_fichier.get().strip() or
                  (_f('version {0} téléchargée depuis GitHub', self.m_tag.get().strip()) if self.m_tag.get().strip()
                   else _("dernière version, téléchargée depuis GitHub")))
        recap = "\n".join([
            _("Vous allez METTRE À JOUR le firmware de l'appareil Greaseweazle."),
            "",
            _f('Source du firmware : {0}', source),
            _f("Chargeur d'amorçage : {0}", _('OUI — opération à risque élevé') if self.m_boot.get() else _('non')),
            "",
            _("CONSÉQUENCES ET RISQUES :"),
            _("• Le programme interne de l'appareil sera remplacé."),
            _("• Ne débranchez pas l'appareil et ne fermez pas GreasED pendant l'opération "
            "(généralement moins d'une minute)."),
            _("• En cas d'échec, l'appareil peut rester en mode mise à jour : relancez simplement la mise à jour."),
            "",
            _("Commande exécutée :"),
            execution.texte_commande(args),
        ])
        if question(self.racine, _("Confirmer la mise à jour du firmware"), recap, oui=_("Mettre à jour"),
                    danger=True, case=_("Oui, je veux mettre à jour le firmware maintenant.")):
            self.executer(args, _("Mise à jour du firmware"), apres=apres)

    # -- Onglet Vérifier l'installation ------------------------------------------------
    ETAPES_VERIF = [
        ("gw", _("Outils Greaseweazle (gw)"), _("Le programme gw est trouvé et répond.")),
        ("appareil", _("Appareil Greaseweazle branché"), _("L'appareil répond par USB.")),
        ("firmware", _("Firmware de l'appareil"), _("Une mise à jour est-elle signalée ?")),
        ("rotation", _("Lecteur : rotation du disque"), _("Le moteur tourne et la vitesse est correcte.")),
        ("tete", _("Lecteur : déplacement de la tête"), _("La tête revient sur la piste 0.")),
        ("lecture", _("Lecture d'une piste"), _("Une piste est lue (rien n'est écrit sur la disquette).")),
    ]
    ICONES_VERIF = {"attente": ("○", "#94a3b8"), "cours": ("◔", ACCENT), "ok": ("✔", "#16a34a"),
                    "alerte": ("!", "#d97706"), "erreur": ("✖", "#dc2626"), "saute": ("–", "#94a3b8")}

    def _onglet_verification(self):
        p = self._page(_("Vérifier l'installation"),
                       _("Contrôle, étape par étape, que tout est prêt : outils, appareil, lecteur et "
                       "disquette. Rien n'est écrit sur la disquette."))
        c = etape(p, 1, _("Préparer le test"))
        self.v_drive = tk.StringVar()
        self._selecteur_lecteur(c, 0, self.v_drive)
        self.v_disque = tk.BooleanVar(value=True)
        ttk.Checkbutton(c, text=_("Une disquette est insérée dans ce lecteur (n'importe laquelle)"),
                        variable=self.v_disque).grid(row=1, column=0, columnspan=2, sticky="w", pady=(8, 0))
        aide_repliable(c, _("Pourquoi une disquette ?"),
                       _("Sans disquette, le lecteur ne tourne pas : seuls les outils et l'appareil peuvent "
                       "être vérifiés. Avec une disquette, GreasED mesure aussi la vitesse de rotation, "
                       "teste le déplacement de la tête et lit une seule piste dans un fichier temporaire, "
                       "aussitôt supprimé. La disquette n'est jamais modifiée : vous pouvez utiliser "
                       "n'importe laquelle, même sans valeur.")).grid(row=2, column=0, columnspan=2,
                                                                      sticky="we", pady=(4, 0))
        schema_repliable(c, _("Comment brancher le lecteur ? (schéma)")).grid(
            row=3, column=0, columnspan=2, sticky="we", pady=(4, 0))
        c = etape(p, 2, _("Contrôles"))
        self.verif_lignes = {}
        for n, (cle, titre, aide) in enumerate(self.ETAPES_VERIF):
            icone = tk.Label(c, text="○", font=(self.police, 14, "bold"), fg="#94a3b8", bg=CARTE, width=2)
            icone.grid(row=n * 2, column=0, rowspan=2, sticky="n", padx=(0, 8), pady=(6, 0))
            ttk.Label(c, text=titre, font=(self.police, 10, "bold")).grid(row=n * 2, column=1, sticky="w",
                                                                            pady=(6, 0))
            detail = explication(c, aide)
            detail.grid(row=n * 2 + 1, column=1, sticky="we")
            self.verif_lignes[cle] = (icone, detail, aide)
        c.columnconfigure(1, weight=1)
        self.verif_page = p
        self.verif_solutions = None
        boutons, self.verif_bilan = self._cd_courant.pied()
        self.verif_bilan.configure(text=_("Branchez l'appareil, insérez une disquette, puis lancez la vérification."),
                                   font=(self.police, 10, "bold"))
        b = ttk.Button(boutons, text=_("Lancer la vérification  →"), style="Primaire.TButton",
                       command=self.lancer_verification)
        b.pack(side="right")
        self.boutons_action.append(b)

    SOLUTIONS = {
        "appareil": (_("L'appareil Greaseweazle ne répond pas"), [
            _("Utilisez un câble USB qui transporte les données : certains câbles ne servent qu'à la charge."),
            _("Branchez l'appareil directement sur l'ordinateur, sans concentrateur USB, et essayez un autre port."),
            _("Windows : ouvrez le Gestionnaire de périphériques ; l'appareil doit apparaître dans « Ports (COM et LPT) »."),
            _("Fermez tout autre logiciel qui pourrait utiliser le port (autre fenêtre de GreasED, terminal série…)."),
            _("Linux : installez la règle udev indiquée dans le wiki Greaseweazle."),
        ], False),
        "rotation": (_("Le disque ne tourne pas, ou aucun signal d'index"), [
            _("La disquette est-elle bien enfoncée ? En 5¼\", le levier est-il fermé ?"),
            _("Le lecteur est-il alimenté ? Un lecteur 3½\" a besoin du 5 V, un 5¼\" du 5 V et du 12 V "
            "(connecteur Molex ou petit connecteur Berg)."),
            _("Le lecteur est-il sur le bon connecteur ? Avec une nappe à torsade : A en bout de nappe, après la "
            "torsade ; B au connecteur du milieu (voir le schéma)."),
            _("La nappe est-elle dans le bon sens ? Le fil rouge (broche 1) doit être du même côté que la broche 1 "
            "sur le Greaseweazle et sur le lecteur."),
            _("Lecteur ancien avec cavaliers DS0-DS3 : sur une nappe PC à torsade, il doit être réglé sur DS1."),
            _("Lecteur Amiga, Mac, ou nappe sans torsade : choisissez « 0 » ou « 1 » au lieu de A / B."),
        ], True),
        "tete": (_("La tête ne revient pas sur la piste 0"), [
            _("D'abord, le plus simple : débranchez le câble USB du Greaseweazle et l'alimentation du lecteur, "
            "attendez cinq secondes, rebranchez (alimentation puis USB) et relancez la vérification. Après des "
            "manipulations ou un changement de lecteur, cela suffit souvent."),
            _("Vérifiez le connecteur, le sens de la nappe (fil rouge = broche 1) et l'alimentation du lecteur. "
            "Un seul lecteur sur la nappe pendant les tests."),
            _("Écoutez (ou regardez, sans disquette) pendant la vérification : la tête doit bouger avec de "
            "petits « tic-tic ». Si elle ne bouge pas, la mécanique est sans doute grippée : lecteur "
            "débranché, faites-la glisser doucement à la main, nettoyez le rail et la vis à l'alcool "
            "isopropylique puis remettez une trace de graisse légère (pas de WD-40)."),
            _("Si la tête bouge mais que l'erreur persiste, c'est le capteur de piste 0 qui ne répond pas : "
            "dépoussiérez la petite fourche optique située côté piste 0 (soufflette, coton-tige sec)."),
            _("Vérifiez l'alimentation : un bloc trop faible peut faire tourner le disque mais pas déplacer la "
            "tête. Utilisez une alimentation d'au moins 1 A."),
            _("Si rien n'y fait, essayez les boutons ci-dessous : exercer la tête (dix essais lents), puis "
            "ralentir son déplacement."),
        ], True),
        "lecture": (_("La piste n'a pas pu être lue"), [
            _("Essayez une autre disquette, en bon état."),
            _("Nettoyez les têtes du lecteur (page Appareil et outils → Nettoyer les têtes)."),
            _("Vérifiez que le lecteur correspond au type de disquette (3½\" ou 5¼\")."),
        ], False),
    }

    def _afficher_support_verif(self, sup):
        c = ttk.LabelFrame(self.verif_page, text=_("  ·  Disquette insérée  "), padding=(14, 8, 14, 10),
                           style="Carte.TLabelframe")
        c.pack(fill="x", pady=(0, 10))
        self.verif_support_carte = c
        schemas.BadgeDisquette(c, sup["taille"], sup["densite"], fond=CARTE, cote=64).pack(side="left", padx=(0, 14))
        col = ttk.Frame(c)
        col.pack(side="left", fill="x", expand=True)
        ttk.Label(col, text=(lambda t: t[:1].upper() + t[1:])(analyse.texte_support(sup)), font=(self.police, 11, "bold")).pack(anchor="w")
        d = explication(col, _f('Mesuré sur la piste 0 : {0} transitions magnétiques par milliseconde (environ 200 pour une double densité, 400 pour une haute densité). Taille : {1}.', round(sup['flux_ms']), sup['raison']))
        d.pack(fill="x", anchor="w")

    def _afficher_solutions(self):
        if getattr(self, "verif_support_carte", None) is not None:
            self.verif_support_carte.destroy()
            self.verif_support_carte = None
        if self.verif_solutions is not None:
            self.verif_solutions.destroy()
            self.verif_solutions = None
        problemes = [k for k in ("appareil", "rotation", "tete", "lecture")
                     if self._verif_etats.get(k) == "erreur"]
        autre = getattr(self, "_verif_autre_lecteur", None)
        firmware = getattr(self, "_verif_firmware_dispo", None)
        sup = getattr(self, "_verif_support", None)
        if sup:
            self._afficher_support_verif(sup)
        if not problemes and not autre and not firmware:
            return
        titre = _("Mise à jour disponible") if firmware and not problemes and not autre else _("Solutions à vérifier")
        c = ttk.LabelFrame(self.verif_page, text=f"  3  ·  {titre}  ", padding=(14, 8, 14, 10),
                           style="Carte.TLabelframe")
        c.pack(fill="x", pady=(0, 10))
        self.verif_solutions = c
        if autre:
            boite = tk.Frame(c, background=T.ENCART, highlightthickness=1, highlightbackground=T.ENCART_BORD)
            boite.pack(fill="x", pady=(0, 10))
            tk.Label(boite, text=_f('✔ Votre lecteur répond en « {0} », pas en « {1} ».', autre, self._verif_lecteur_demande),
                     bg=T.ENCART, fg=T.ACCENT, font=(self.police, 10, "bold"), anchor="w").pack(
                fill="x", padx=12, pady=(10, 2))
            explication_txt = (_("Il est branché sur l'autre connecteur de la nappe. Deux solutions : déplacez-le "
                               "sur le connecteur ") + (_("en bout de nappe, après la torsade") if autre == "B" else
                                                       _("du milieu")) + _f(', ou choisissez simplement le lecteur « {0} » dans GreasED.', autre))
            tk.Label(boite, text=explication_txt, bg=T.ENCART, fg=ENCRE, anchor="w", justify="left",
                     wraplength=700).pack(fill="x", padx=12)
            ttk.Button(boite, text=_f('Utiliser le lecteur {0} dans toutes les pages', autre),
                       style="Primaire.TButton",
                       command=lambda: (self.utiliser_lecteur(autre), self.lancer_verification())).pack(
                anchor="w", padx=12, pady=(8, 12))
        if firmware:
            boite = tk.Frame(c, background="#fffbeb", highlightthickness=1, highlightbackground="#fde68a")
            boite.pack(fill="x", pady=(0, 10))
            tk.Label(boite, text=_f('Nouveau firmware disponible : version {0}', firmware), bg="#fffbeb", fg="#92400e",
                     font=(self.police, 10, "bold"), anchor="w").pack(fill="x", padx=12, pady=(10, 2))
            tk.Label(boite, text=_("Facultatif : l'appareil fonctionne avec son firmware actuel. La mise à jour "
                     "apporte des corrections et améliorations. Elle prend moins d'une minute ; ne débranchez "
                     "pas l'appareil pendant l'opération. Une connexion Internet est nécessaire (téléchargement "
                     "depuis GitHub)."), bg="#fffbeb", fg=ENCRE, anchor="w", justify="left",
                     wraplength=700).pack(fill="x", padx=12)
            ttk.Button(boite, text=_f('Mettre à jour le firmware vers la version {0}…', firmware),
                       style="Danger.TButton", command=self._verif_mise_a_jour).pack(
                anchor="w", padx=12, pady=(8, 12))
        schema = False
        for cle in problemes:
            titre, conseils, avec_schema = self.SOLUTIONS[cle]
            ttk.Label(c, text=titre, font=(self.police, 10, "bold"), foreground="#b91c1c").pack(
                anchor="w", pady=(4, 2))
            for n, conseil in enumerate(conseils, 1):
                l = ttk.Label(c, text=f"  {n}.  {conseil}", justify="left", foreground=ENCRE)
                l.pack(fill="x", anchor="w")
                replier_auto(l)
            schema = schema or avec_schema
            if cle == "tete":
                b = ttk.Frame(c)
                b.pack(anchor="w", pady=(6, 2))
                ttk.Button(b, text=_("↺  Réinitialiser l'appareil et revérifier"),
                           command=self._verif_reset).pack(side="left")
                ttk.Button(b, text=_("🐢  Ralentir la tête (20 ms par pas) et revérifier"),
                           command=self._verif_ralentir).pack(side="left", padx=(6, 0))
                b2 = ttk.Frame(c)
                b2.pack(anchor="w", pady=(0, 2))
                ttk.Button(b2, text=_("⟳  Exercer la tête (10 essais lents)"),
                           command=self.exercer_tete).pack(side="left")
                explication(c, _("Le ralentissement est gardé par l'appareil jusqu'à sa réinitialisation ou "
                            "son débranchement (commande gw delays --step 20000).")).pack(fill="x", anchor="w")
        if schema or autre:
            ttk.Label(c, text=_("Schéma de branchement"), font=(self.police, 10, "bold")).pack(anchor="w", pady=(10, 4))
            schemas.SchemaNappe(c, lecteur_actif=autre or self._verif_lecteur_demande).pack(anchor="w")
        ttk.Button(c, text=_("Relancer la vérification"), command=self.lancer_verification).pack(anchor="w", pady=(10, 0))
        self.racine.after(200, self._defiler_vers_solutions)
        self.racine.after(600, self._defiler_vers_solutions)

    def exercer_tete(self, lecteur=None):
        """Dix demandes lentes de retour en piste 0, pour dégripper la tête et observer le lecteur."""
        if not self._gw_pret():
            return
        lecteur = lecteur or getattr(self, "_verif_lecteur", None) or self.v_drive.get()
        if not question(self.racine, _("Exercer la tête"),
                        _f("GreasED va demander dix fois au lecteur {0} de ramener sa tête en piste 0, lentement (30 ms par pas). Chaque demande envoie jusqu'à plusieurs dizaines d'impulsions au moteur de la tête.\n\nSans danger pour le lecteur et sans disquette. Si le capot est ouvert, regardez le chariot de la tête et écoutez : un « tic-tic » ou un léger mouvement montre que le moteur reçoit bien les ordres.\n\nLancer les dix essais ?", lecteur)):
            return
        self._exo = {"lecteur": lecteur, "n": 0, "total": 10, "pas_avant": getattr(self, "_pas_us", 3000)}
        self._silencieux = self._sonde = True
        self._afficher_details(True)
        self.carte.mode_test(79, (0,), _("Exercice de la tête"))
        self.journaliser(_f('Exercice de la tête du lecteur {0} : 10 essais lents.', lecteur), "titre")
        self.executer(commandes.delais(self.prefixe, 30000, self.var_device.get()),
                      _("Ralentissement du déplacement de la tête"), apres=lambda c, s: self._exo_suivant())

    def _exo_suivant(self):
        e = self._exo
        if self._dernier_arret or e["n"] >= e["total"]:
            return self._exo_fin(False)
        e["n"] += 1
        if self.carte.test is not None:
            # Position de départ inconnue : on la dessine à mi-course, puis la demande de retour en 0.
            self.carte.test["piste"] = 40.0
            self._aller_tete(0)
        self.executer(commandes.seek(self.prefixe, e["lecteur"], 0, self.var_device.get()),
                      _f('Exercice de la tête : essai {0}/{1}', e['n'], e['total']), apres=self._exo_resultat)

    def _exo_resultat(self, code, sortie):
        ok = code == 0 and not analyse.echec_detecte(sortie)
        self.carte.resultat_tete(ok)
        if ok:
            return self._exo_fin(True)
        self.racine.after(400, self._exo_suivant)

    def _exo_fin(self, reussi):
        self._silencieux = self._sonde = False
        self.carte.fin_test()
        e = self._exo
        if reussi:
            self.journaliser(_f("✔ La tête a retrouvé la piste 0 à l'essai {0}.", e['n']), "ok")
            texte = (_f("La tête du lecteur {0} a retrouvé la piste 0 à l'essai {1}. Relancez la vérification : si elle passe, faites encore quelques lectures pour confirmer que le défaut ne revient pas.", e['lecteur'], e['n']))
        else:
            self.journaliser(_f('✖ Aucun retour en piste 0 après {0} essai(s).', e['n']), "erreur")
            texte = (_("Aucun des essais n'a ramené la tête en piste 0.\n\n"
                     "• Vous avez vu ou entendu la tête bouger : le moteur fonctionne. Le capteur de piste 0 "
                     "ne détecte pas la tête (à dépoussiérer, ou mal positionné), ou la tête bute avant "
                     "d'arriver jusqu'à lui.\n\n"
                     "• Rien n'a bougé, aucun bruit : les impulsions n'atteignent pas le moteur. Vérifiez la "
                     "petite nappe ou le connecteur qui relie le moteur de la tête à la carte du lecteur. "
                     "S'il est bien en place, l'électronique du lecteur est probablement en cause.\n\n"
                     "Le ralentissement reste actif jusqu'à « Réinitialiser » ou au débranchement de "
                     "l'appareil."))
        if reussi and e["pas_avant"] != 30000:
            # la tête répond : on rend à l'appareil sa vitesse de pas d'avant, sinon toutes les
            # opérations suivantes resteraient dix fois plus lentes jusqu'au débranchement
            return self.executer(commandes.delais(self.prefixe, e["pas_avant"], self.var_device.get()),
                                 _("Retour à la vitesse normale de la tête"),
                                 apres=lambda c, s_: Dialogue(self.racine, _("Exercice de la tête — résultat"),
                                                              texte, hauteur=14))
        Dialogue(self.racine, _("Exercice de la tête — résultat"), texte, hauteur=14)

    def _verif_reset(self):
        if not self._gw_pret():
            return
        self.executer(commandes.reset(self.prefixe, self.var_device.get()), _("Réinitialisation de l'appareil"),
                      apres=lambda c, s: self.racine.after(300, self.lancer_verification))

    def _verif_ralentir(self):
        if not self._gw_pret():
            return
        self.executer(commandes.delais(self.prefixe, 20000, self.var_device.get()),
                      _("Ralentissement du déplacement de la tête"),
                      apres=lambda c, s: self.racine.after(300, self.lancer_verification))

    def _defiler_vers_solutions(self):
        self.racine.update_idletasks()
        canvas = self.verif_page.master
        canvas.configure(scrollregion=canvas.bbox("all"))
        hauteur = max(self.verif_page.winfo_reqheight(), 1)
        if self.verif_solutions is None:
            return canvas.yview_moveto(1.0)
        canvas.yview_moveto(max(self.verif_solutions.winfo_y() - 20, 0) / hauteur)

    def _verif_mise_a_jour(self):
        """Mise à jour depuis la page de vérification, puis nouvelle vérification."""
        def apres(code, sortie):
            if not self._dernier_echec:
                self.journaliser(_("Firmware mis à jour : nouvelle vérification."), "ok")
                self.racine.after(1500, self.lancer_verification)
        self.mettre_a_jour(apres=apres)

    def _verif(self, cle, etat, texte=None):
        icone, detail, aide = self.verif_lignes[cle]
        sym, coul = self.ICONES_VERIF[etat]
        icone.configure(text=sym, fg=coul)
        detail.configure(text=texte if texte is not None else aide,
                         foreground={"erreur": "#b91c1c", "alerte": "#9a3412"}.get(etat, GRIS))
        self._verif_etats[cle] = etat

    def lancer_verification(self):
        if self.execution is not None:
            return info(self.racine, _("Opération en cours"), _("Attendez la fin de l'opération en cours."))
        self._verif_etats = {}
        self._verif_autre_lecteur = None
        self._verif_bascule = None
        self._verif_firmware_dispo = None
        self._verif_lent = None
        self._verif_support = None
        self._verif_rpm = None
        self._verif_index_double = False
        self._verif_lecteur_demande = self.v_drive.get()
        self._sondes_reessayees = set()
        self._verif_lecteur = self.v_drive.get()
        # vitesses d'avant, pour remarquer qu'un autre lecteur a pris la place (Tandon à la place du Toshiba).
        # Pas à la nouvelle vérification automatique : la première venait de mesurer le nouveau lecteur, et la
        # question « Est-ce toujours le … ? » ne venait jamais (Toshiba en 0 resté « Texas Peripherals », 13/12/2026).
        if not getattr(self, "_reverification", False) or not getattr(self, "_verif_rpm_avant", None):
            self._verif_rpm_avant = {c: l.get("rpm") for c, l in self.lecteurs.items() if l.get("rpm")}
        if self.verif_solutions is not None:
            self.verif_solutions.destroy()
            self.verif_solutions = None
        for cle, _ign, _ign in self.ETAPES_VERIF:
            self._verif(cle, "attente")
        self.verif_bilan.configure(text=_("Vérification en cours…"), fg=ACCENT)
        self._silencieux = True
        if self.prefixe is None:
            self._verif("gw", "erreur", _("Greaseweazle (gw) est introuvable. ") +
                        _("Utilisez « Choisir gw… » en haut à droite ; voir aussi la page Appareil et outils."))
            return self._fin_verif()
        self._verif("gw", "ok", _f('Greaseweazle {0} trouvé et opérationnel.', self.version_gw or '?'))
        self._verif("appareil", "cours", _("Interrogation de l'appareil…"))
        try:
            args = commandes.info(self.prefixe, self.var_device.get())
        except commandes.ErreurParametre as err:
            self._verif("appareil", "erreur", str(err))
            return self._fin_verif()
        self.executer(args, _("Vérification : appareil"), apres=self._verif_apres_info)

    def _verif_apres_info(self, code, sortie):
        lignes, absent = analyse.analyser_info(sortie)
        d = dict(lignes)
        self._afficher_info(code, sortie, sans_dialogue=True)
        if absent or _("Modèle") not in d:
            self._verif("appareil", "erreur", _("Appareil non trouvé. Voir « 3 · Solutions à vérifier »."))
            for cle in ("firmware", "rotation", "tete", "lecture"):
                self._verif(cle, "saute", _("Non testé : l'appareil ne répond pas."))
            return self._fin_verif()
        self._verif("appareil", "ok", _f('{0} — port {1}, firmware {2}.', d[_('Modèle')], d.get('Port', '?'), d.get('Firmware', '?')))
        m = re.search(r"New firmware version ([\d.]+) is available", sortie)
        self._verif_firmware_dispo = m.group(1) if m else None
        if m:
            self._verif("firmware", "alerte", _f('La version {0} est disponible (installée : {1}). Bouton de mise à jour en section 3, plus bas.', m.group(1), d.get('Firmware', '?')))
        else:
            self._verif("firmware", "ok", _f('Firmware {0} : aucune mise à jour signalée (la vérification en ligne peut être bloquée par un pare-feu).', d.get('Firmware', '?')))
        if not self.v_disque.get():
            for cle in ("rotation", "tete", "lecture"):
                self._verif(cle, "saute", _("Non testé : aucune disquette indiquée comme insérée."))
            return self._fin_verif()
        self._verif("rotation", "cours", _("Mesure de la vitesse (3 tours)…"))
        try:
            args = commandes.rpm(self.prefixe, self._verif_lecteur, 3, self.var_device.get())
        except commandes.ErreurParametre as err:
            self._verif("rotation", "erreur", str(err))
            return self._fin_verif()
        self.executer(args, _("Vérification : rotation"), apres=self._verif_apres_rpm)

    # « 0 » muet : le plus souvent, un lecteur PC a pris sa place (12/12/2026, Toshiba en 0 remplacé par un TEAC) ;
    # sur une nappe droite il répond en B comme en 1 : B d'abord, pour garder ses réglages de « Mes lecteurs ».
    AUTRE_LECTEUR = {"A": "B", "B": "A", "0": "B", "1": "0"}

    def _verif_apres_rpm(self, code, sortie):
        rpm = analyse.vitesse_mediane(sortie)
        autre = self.AUTRE_LECTEUR.get(self._verif_lecteur)
        if rpm is None and autre and self._verif_lecteur == self._verif_lecteur_demande:
            self._verif("rotation", "cours", _f("Pas de réponse en « {0} » : essai du lecteur « {1} », au cas où il serait branché sur l'autre connecteur…", self._verif_lecteur, autre))
            try:
                args = commandes.rpm(self.prefixe, autre, 3, self.var_device.get())
            except commandes.ErreurParametre:
                args = None
            if args:
                self._verif_essai = autre
                return self.executer(args, _f('Vérification : essai du lecteur {0}', autre),
                                     apres=self._verif_apres_rpm_autre)
        self._verif_apres_rpm_final(rpm, sortie)

    def _verif_apres_rpm_autre(self, code, sortie):
        rpm = analyse.vitesse_mediane(sortie)
        if rpm is not None:
            self._verif_rpm = rpm
            # l'adresse demandée n'a rien donné, disquette pourtant insérée : la noter vide, pour que GreasED
            # passe tout seul au lecteur trouvé (sinon il restait réglé sur « 0 », 12/12/2026)
            self._noter_lecteur(self._verif_lecteur_demande, "absent")
            self._verif_autre_lecteur = self._verif_essai
            self._verif_lecteur = self._verif_essai
            niveau, texte = analyse.verdict_vitesse(rpm)
            self._verif("rotation", "alerte",
                        _f('Le lecteur ne répond pas en « {0} » mais répond en « {1} » : {2} Voir « 3 · Solutions à vérifier ».', self._verif_lecteur_demande, self._verif_essai, texte))
            self._rotation_ok = True
            return self._verif_suite_tete()
        self._verif_apres_rpm_final(None, sortie)

    def _verif_apres_rpm_final(self, rpm, sortie):
        if rpm is None:
            fiches = analyse.diagnostiquer(sortie)
            cause = fiches[0]["titre"] if fiches else _("aucune mesure obtenue")
            essai = self.AUTRE_LECTEUR.get(self._verif_lecteur_demande)
            self._verif("rotation", "erreur", _f('Échec : {0}.', cause) +
                        (_f(' Le lecteur « {0} » a aussi été essayé, sans réponse.', essai) if essai else "") +
                        _(" Voir « 3 · Solutions à vérifier »."))
            self._rotation_ok = False
        elif not analyse.vitesse_plausible(rpm):
            self._verif("rotation", "erreur", analyse.texte_index_parasite(rpm))
            self._rotation_ok = False
            self._verif_rpm = rpm           # noté comme « index anormal » par _noter_lecteur
        elif analyse.index_double_probable(sortie):
            self._verif("rotation", "erreur", analyse.texte_index_double(rpm))
            self._verif_index_double = True
            self._rotation_ok = False
            self._verif_rpm = rpm           # noté comme « index anormal » par _noter_lecteur
        else:
            niveau, texte = analyse.verdict_vitesse(rpm)
            self._verif("rotation", niveau, texte)
            self._rotation_ok = True
            self._verif_rpm = rpm
        self._verif_suite_tete()

    def _verif_suite_tete(self):
        self._verif("tete", "cours", _("Retour de la tête sur la piste 0…"))
        try:
            args = commandes.seek(self.prefixe, self._verif_lecteur, 0, self.var_device.get())
        except commandes.ErreurParametre as err:
            self._verif("tete", "erreur", str(err))
            return self._fin_verif()
        self.executer(args, _("Vérification : tête de lecture"), apres=self._verif_apres_seek)

    def _verif_apres_seek(self, code, sortie):
        lent = getattr(self, "_verif_lent", None)
        if code == 0 and not analyse.echec_detecte(sortie) and lent:
            self._verif("tete", "alerte", _f("La tête revient en piste 0 seulement en la ralentissant ({0} ms par pas). Ce réglage reste actif jusqu'au débranchement du Greaseweazle ; si l'échec revient, débranchez et rebranchez d'abord la carte.", lent // 1000))
            self.journaliser(_f("La tête fonctionne à {0} ms par pas (réglage conservé jusqu'au débranchement).", lent // 1000), "alerte")
            self._verif_lent = None
            return self._verif_apres_seek_suite()
        if (code != 0 or analyse.echec_detecte(sortie)) and re.search(r"Track ?0", sortie):
            suivants = [v for v in (12000, 20000) if not lent or v > lent]
            if suivants:
                v = suivants[0]
                self._verif_lent = v
                self._verif("tete", "cours", _f('Pas de retour en piste 0 : nouvel essai en ralentissant la tête ({0} ms par pas)…', v // 1000))
                return self.executer(commandes.delais(self.prefixe, v, self.var_device.get()),
                                     _f('Vérification : ralentissement de la tête ({0} ms)', v // 1000),
                                     apres=lambda c, s: self.executer(
                                         commandes.seek(self.prefixe, self._verif_lecteur, 0, self.var_device.get()),
                                         _("Vérification : tête de lecture (plus lente)"), apres=self._verif_apres_seek))
        if lent:
            self._verif_lent = None
            self.executer(commandes.reset(self.prefixe, self.var_device.get()),
                          _("Vérification : retour aux réglages d'origine"),
                          apres=lambda c, s, so=sortie: self._verif_apres_seek_echec(so, ralenti=True))
            return
        if code != 0 or analyse.echec_detecte(sortie):
            return self._verif_apres_seek_echec(sortie)
        self._verif("tete", "ok", _("La tête se déplace et le capteur de piste 0 répond."))
        self._verif_apres_seek_suite()

    def _verif_apres_seek_echec(self, sortie, ralenti=False):
        fiches = analyse.diagnostiquer(sortie)
        self._verif("tete", "erreur", _("Échec : ") + (fiches[0]["titre"] if fiches else _("la tête ne répond pas")) +
                    (_(", même en ralentissant la tête") if ralenti else "") +
                    _(". Voir « 3 · Solutions à vérifier » : commencez par débrancher et rebrancher le Greaseweazle."))
        self._verif_apres_seek_suite()

    def _verif_apres_seek_suite(self):
        if self._verif_etats.get("tete") == "erreur":
            self._verif("lecture", "saute", _("Non testé : sans retour en piste 0, aucune lecture n'est possible."))
            return self._fin_verif()
        if not getattr(self, "_rotation_ok", False):
            self._verif("lecture", "saute", _("Non testé : aucun trou d'index détecté (disquette insérée, levier fermé ?)."))
            return self._fin_verif()
        import tempfile
        self._verif_temp = tempfile.mkdtemp(prefix="greased-test-")
        fichier = os.path.join(self._verif_temp, "test.scp")
        self._verif("lecture", "cours", _("Lecture de la piste 0, face 0…"))
        try:
            args = commandes.lire(self.prefixe, fichier, self._verif_lecteur, "", revs="1",
                                  cylindres="0", faces="0", device=self.var_device.get())
        except commandes.ErreurParametre as err:
            self._verif("lecture", "erreur", str(err))
            return self._fin_verif()
        self.executer(args, _("Vérification : lecture d'une piste"), apres=self._verif_apres_lecture)

    def _verif_apres_lecture(self, code, sortie):
        import shutil
        piste = None
        for ligne in sortie.splitlines():
            piste = analyse.etat_piste(ligne) or piste
        flux = analyse.flux_minimum(sortie)
        if flux is not None and flux < 1000 and code == 0:
            # La commande réussit mais la tête ne rapporte rien : « tout est prêt » était faux (Shugart SA400L,
            # « 0 flux in 0.00ms », 12/12/2026).
            self._verif("lecture", "erreur", _f(
                "La tête ne lit aucun signal ({0} transition(s) sur la piste 0). Causes possibles : tête qui ne "
                "se charge pas (sur les lecteurs anciens, cavalier ou position « HL », électroaimant de "
                "chargement), disquette vierge ou à l'envers, câble de la tête débranché.", flux))
            shutil.rmtree(getattr(self, "_verif_temp", ""), ignore_errors=True)
            return self._fin_verif()
        if piste and code == 0 and not analyse.echec_detecte(sortie):
            self._verif_support = analyse.support(sortie, rpm=getattr(self, "_verif_rpm", None))
            texte = _("Le signal magnétique de la piste 0 a été lu correctement.")
            if self._verif_support:
                texte += _(" Disquette insérée : ") + analyse.texte_support(self._verif_support) + "."
            self._verif("lecture", "ok", texte)
        else:
            fiches = analyse.diagnostiquer(sortie)
            self._verif("lecture", "erreur", _("Échec de la lecture") +
                        (f" : {fiches[0]['titre']}" if fiches else "") + _(". Voir Journal et aide."))
        shutil.rmtree(getattr(self, "_verif_temp", ""), ignore_errors=True)
        self._fin_verif()

    def _fin_verif(self):
        """Note le lecteur testé, puis cherche les autres lecteurs du même câble."""
        e = self._verif_etats
        if e.get("appareil") != "ok":
            return self._fin_verif_affichage()
        lecteur = self._verif_lecteur
        if getattr(self, "_verif_index_double", False) or \
                (self._verif_rpm is not None and not analyse.vitesse_plausible(self._verif_rpm)):
            self._noter_lecteur(lecteur, "index", rpm=self._verif_rpm)
        elif e.get("tete") == "erreur" and getattr(self, "_rotation_ok", False):
            self._noter_lecteur(lecteur, "defaut", rpm=self._verif_rpm)
        elif e.get("rotation") in ("ok", "alerte") and getattr(self, "_rotation_ok", False):
            self._noter_lecteur(lecteur, "disquette", rpm=self._verif_rpm, sup=self._verif_support)
        elif e.get("tete") == "ok":
            self._noter_lecteur(lecteur, "vide")
        elif e.get("tete") == "erreur":
            self._noter_lecteur(lecteur, "absent")
        a_tester = [lecteur] if e.get("tete") not in ("ok", "erreur") else []
        bus = ["A", "B"] if lecteur in ("A", "B") else ["0", "1", "2"]
        autre_bus = ["0", "1", "2"] if lecteur in ("A", "B") else ["A", "B"]
        self._sondes_repli = []
        if self.lecteurs.get(lecteur, {}).get("etat") == "absent":
            # Rien à l'adresse choisie : le lecteur a peut-être été changé. Cas réel (12/12/2026) : Toshiba en
            # « 0 » remplacé par un TEAC réglé PC ; seuls 1 et 2 étaient essayés, jamais A ni B.
            if lecteur in ("A", "B"):
                a_tester += [c for c in bus if c != lecteur]
                self._sondes_repli = autre_bus          # adressage « à l'ancienne », si rien en A ni en B
            else:
                # un lecteur PC sur une nappe droite répond aussi en « 1 » : A et B d'abord, pour garder ses
                # réglages (Mes lecteurs) ; 1 et 2 seulement si rien n'y répond
                a_tester += autre_bus
                self._sondes_repli = [c for c in bus if c != lecteur]
        else:
            a_tester += [c for c in bus if c != lecteur]
            # Adresse Shugart qui répond sans faire tourner la disquette (« 2 » : le lecteur A d'une nappe PC,
            # vu sans son ordre moteur, 13/12/2026) : essayer aussi A et B, sinon GreasED y restait coincé.
            pc_aussi = lecteur not in ("A", "B") and self.lecteurs.get(lecteur, {}).get("etat") != "disquette"
            if pc_aussi:
                a_tester += autre_bus
            for c in list(self.lecteurs):
                if c not in bus and c != self._verif_lecteur_demande and not pc_aussi:
                    del self.lecteurs[c]       # autre type de câble : anciennes mesures sans objet
        self._sondes = a_tester
        self._adresses_essayees = bool(a_tester)
        if a_tester:
            self.journaliser(_("Recherche d'autres lecteurs sur le même câble…"), "info")
        if self.lecteurs.get(lecteur, {}).get("etat") == "disquette":
            return self._verifier_protection(lecteur, self._sonde_suivante)
        self._sonde_suivante()

    def _sonde_suivante(self):
        if not self._sondes and getattr(self, "_sondes_repli", None) and not self._dernier_arret:
            trouves = [c for c in self.lecteurs if c != self._verif_lecteur
                       and self.lecteurs[c].get("etat") not in (None, "absent")]
            repli, self._sondes_repli = self._sondes_repli, []
            if not trouves:
                self._sondes = repli
        if not self._sondes:
            self._sonde = False
            return self._fin_verif_affichage()
        self._sonde = True
        code = self._sondes.pop(0)
        self.verif_bilan.configure(text=_f('Recherche des lecteurs : lecteur {0}…', code), fg=ACCENT)
        try:
            args = commandes.seek(self.prefixe, code, 0, self.var_device.get())
        except commandes.ErreurParametre:
            return self._sonde_suivante()
        self.executer(args, _f('Détection du lecteur {0}', code), apres=lambda c, s, d=code: self._sonde_seek(d, c, s))

    def _sonde_reessai(self, code):
        try:
            args = commandes.seek(self.prefixe, code, 0, self.var_device.get())
        except commandes.ErreurParametre:
            return self._sonde_suivante()
        self.executer(args, _f('Détection du lecteur {0}', code), apres=lambda c, s, d=code: self._sonde_seek(d, c, s))

    def _sonde_seek(self, code, retour, sortie):
        if self._dernier_arret:
            self._sondes = []
            return self._sonde_suivante()
        if retour != 0 or analyse.echec_detecte(sortie):
            # Après un échange de lecteur, le Greaseweazle garde l'ancienne position de tête et le retour en
            # piste 0 peut échouer jusqu'à « gw reset » (TEAC non vu en B, puis vu au second essai, 13/12/2026) :
            # une réinitialisation et un second essai avant de conclure « aucun lecteur ».
            if code not in getattr(self, "_sondes_reessayees", set()):
                self._sondes_reessayees = getattr(self, "_sondes_reessayees", set()) | {code}
                return self.executer(commandes.reset(self.prefixe, self.var_device.get()),
                                     _f("Détection du lecteur {0} : réinitialisation", code),
                                     apres=lambda c, s, d=code: self._sonde_reessai(d))
            self._noter_lecteur(code, "absent")
            self.journaliser(_f("Lecteur {0} : aucun lecteur branché à cette adresse (normal s'il n'y a qu'un lecteur).", code), "info")
            return self._sonde_suivante()
        args = commandes.rpm(self.prefixe, code, 2, self.var_device.get())
        self.executer(args, _f('Détection du lecteur {0} : disquette ?', code),
                      apres=lambda c, s, d=code: self._sonde_rpm(d, s))

    def _sonde_rpm(self, code, sortie):
        rpm = analyse.vitesse_mediane(sortie)
        if rpm is not None and not self._dernier_arret and (not analyse.vitesse_plausible(rpm)
                                                           or analyse.index_double_probable(sortie)):
            self._noter_lecteur(code, "index", rpm=rpm)
            texte = (analyse.texte_index_parasite(rpm) if not analyse.vitesse_plausible(rpm)
                     else analyse.texte_index_double(rpm))
            self.journaliser(_f("Lecteur {0} : ", code) + texte, "alerte")
            return self._sonde_suivante()
        if rpm is None or self._dernier_arret:
            self._noter_lecteur(code, "vide")
            self.journaliser(_f('Lecteur {0} : branché, sans disquette lisible.', code), "ok")
            return self._sonde_suivante()
        import tempfile
        dossier = tempfile.mkdtemp(prefix="greased-test-")
        args = commandes.lire(self.prefixe, os.path.join(dossier, "test.scp"), code, "", revs="1",
                              cylindres="0", faces="0", device=self.var_device.get())
        self.executer(args, _f('Détection du lecteur {0} : type de disquette', code),
                      apres=lambda c, s, d=code: self._sonde_lecture(d, rpm, dossier, c, s))

    def _sonde_lecture(self, code, rpm, dossier, retour, sortie):
        import shutil
        shutil.rmtree(dossier, ignore_errors=True)
        sup = analyse.support(sortie, rpm=rpm) if retour == 0 and not analyse.echec_detecte(sortie) else None
        self._noter_lecteur(code, "disquette", rpm=rpm, sup=sup)
        self.journaliser(_f('Lecteur {0} : branché — ', code) + self._description_lecteur(self.lecteurs[code]) + ".", "ok")
        self._verifier_protection(code, self._sonde_suivante)

    def _relancer_verification_quand_libre(self, essais=50):
        """La dernière commande de recherche n'est pas toujours tout à fait finie quand la vérification conclut :
        la relancer tout de suite affichait « Attendez la fin de l'opération en cours » (12/12/2026, sur le vrai
        appareil ; la simulation, instantanée, ne le montrait pas). On attend que l'appareil soit libre."""
        if self.execution is not None and essais > 0:
            return self.racine.after(200, lambda: self._relancer_verification_quand_libre(essais - 1))
        if self.execution is None:
            self.lancer_verification()
        else:
            self._reverification = False

    CLES_LECTEUR = ("nom_lecteur", "format_lecteur", "pistes_lecteur", "faces_lecteur")

    def _reglages_lecteur(self, code):
        return {k: self.config.get(k, {}).get(code) for k in self.CLES_LECTEUR
                if self.config.get(k, {}).get(code) not in (None, "")}

    def _proposer_deplacement_reglages(self, ancien, nouveau):
        """Le Toshiba, cavalier passé de D1 à D2 (12/12/2026), est passé de « 0 » à « B » : GreasED lui a
        appliqué ce que vous aviez noté pour B (TEAC FD-55GFR, tolérance ±1,5 %…). Un lecteur trouvé à une
        nouvelle adresse peut être le même déplacé, ou un autre lecteur : seul l'utilisateur le sait."""
        avant = self._reglages_lecteur(ancien)
        if not avant or avant == self._reglages_lecteur(nouveau):
            return
        nom_avant = str(avant.get("nom_lecteur") or _f("lecteur {0}", ancien))
        # « Est-ce le même lecteur ? » appelait « oui » (c'était bien le même lecteur physique) alors que le
        # modèle noté était faux : le Toshiba s'est retrouvé étiqueté TEAC (12/12/2026). On demande donc si le
        # lecteur est bien le MODÈLE noté, et le bouton le nomme.
        mesure = self.lecteurs.get(nouveau)
        vu = (" (" + self._description_lecteur(mesure) + ")") if mesure and mesure.get("etat") not in (None, "absent") else ""
        texte = _f("Plus rien ne répond en {0}, et un lecteur répond en {1}{2}.", ancien, nouveau, vu)
        modele = str(avant.get("nom_lecteur") or "")
        if modele:
            texte += "\n\n" + _f("Pour {0}, vous aviez noté : {1}.\n\nLe lecteur qui répond en {2} est-il ce {1} ?\n"
                                 "• Oui : GreasED déplace ce que vous avez noté (modèle, disquettes, pistes, faces) "
                                 "de {0} vers {2}.\n• Non (autre lecteur, ou modèle mal noté) : rien n'est déplacé ; "
                                 "indiquez le bon modèle dans « Mes lecteurs ».", ancien, modele, nouveau)
            court = modele if len(modele) <= 28 else modele[:27] + "…"
            titre, oui, non = (_f("Est-ce le {0} ?", court), _f("Oui, c'est le {0}", court), _("Non"))
        else:
            texte += "\n\n" + _f("Est-ce le même lecteur, dont vous avez changé le cavalier ou la place sur la "
                                 "nappe ? Si oui, GreasED déplace ce que vous avez noté pour lui (disquettes, "
                                 "pistes, faces) de {0} vers {1}.", ancien, nouveau)
            titre, oui, non = (_("Le même lecteur, à une autre adresse ?"), _f("Oui, déplacer vers {0}", nouveau),
                               _("Non, c'est un autre lecteur"))
        nom_apres = str(self.config.get("nom_lecteur", {}).get(nouveau) or "")
        if nom_apres:
            texte += _f("\n\nCe qui était noté pour {0} ({1}) sera remplacé.", nouveau, nom_apres)
        if not question(self.racine, titre, texte, oui=oui, non=non):
            if not nom_apres:
                self.journaliser(_f("Indiquez le modèle du lecteur {0} dans « Mes lecteurs » (colonne de gauche, "
                                    "« ＋ Indiquer le modèle »).", nouveau), "info")
            return
        for k in self.CLES_LECTEUR:
            table = self.config.setdefault(k, {})
            if ancien in table:
                table[nouveau] = table.pop(ancien)
            else:
                table.pop(nouveau, None)
        execution.enregistrer_config(self.config)
        # le dernier bilan suit aussi le lecteur (il restait sur l'ancienne adresse, Toshiba de 0 à B, 13/12/2026)
        bilan = self.lecteurs.get(ancien, {}).pop("bilan", None)
        if bilan is not None and nouveau in self.lecteurs:
            self.lecteurs[nouveau]["bilan"] = bilan
            self.config["lecteurs"] = self.lecteurs
            execution.enregistrer_config(self.config)
        # la vitesse de référence suit le lecteur déplacé : si ce n'était pas le bon modèle, « Est-ce toujours… ? »
        # le remarquera à la fin de la vérification
        avant_rpm = getattr(self, "_verif_rpm_avant", None)
        if avant_rpm is not None:
            if ancien in avant_rpm:
                avant_rpm[nouveau] = avant_rpm[ancien]
            else:
                avant_rpm.pop(nouveau, None)
        self.journaliser(_f("Réglages de « {0} » déplacés de {1} vers {2}.", nom_avant, ancien, nouveau), "ok")
        self._afficher_lecteurs()

    def _fusionner_adresses_multiples(self):
        """Tandon du TRS-80 Model 4P, seul sur la nappe (12/12/2026) : la vérification affichait trois lecteurs,
        0, 1 et 2, à 298 tr/min. Comme pour « Lecteur pas trouvé ? » : les trois numéros ne répondent jamais
        ensemble avec des lecteurs normaux ; à la même vitesse, c'est un seul lecteur dont toutes les sélections
        sont fermées. On n'en garde qu'un, celui qui est choisi."""
        numeros = {c: self.lecteurs[c].get("rpm") for c in ("0", "1", "2")
                   if self.lecteurs.get(c, {}).get("etat") not in (None, "absent")}
        if len(numeros) < 3 or not all(numeros.values()):
            return
        ref = numeros.get(self.config.get("drive")) or numeros["0"]
        if not all(abs(v - ref) <= 0.02 * ref for v in numeros.values()):
            return
        garde = self.config.get("drive") if self.config.get("drive") in numeros else "0"
        for c in numeros:
            if c != garde:
                self.lecteurs.pop(c, None)
        self.config["lecteurs"] = self.lecteurs
        execution.enregistrer_config(self.config)
        self.journaliser(_f("Les adresses 0, 1 et 2 répondent toutes, à la même vitesse ({0} tours/min) : c'est un "
                            "seul lecteur dont toutes les sélections sont fermées (cavaliers DS0 à DS3, courant "
                            "sur les lecteurs récupérés dans un TRS-80 ou une machine ancienne). GreasED le garde "
                            "en {1}. Seul sur la nappe, il fonctionne ainsi ; pour le brancher avec un autre "
                            "lecteur, ne laissez fermée qu'une seule sélection.", langue.nombre(ref, 0), garde),
                         "alerte")
        self._afficher_lecteurs()

    def _verifier_meme_lecteur(self):
        """Le Tandon a pris l'adresse 0 du Toshiba : même adresse, donc aucune question, et la colonne de gauche
        gardait « Toshiba FDD 5623A0K » et sa santé (12/12/2026). Un lecteur sain tourne à vitesse très
        constante d'une fois sur l'autre (Toshiba : 293,3 tr/min à chaque mesure) ; plus de 1 % d'écart sur un
        lecteur dont on a noté le modèle, c'est sans doute un autre lecteur : on demande."""
        code = self.config.get("drive")
        avant = (getattr(self, "_verif_rpm_avant", None) or {}).get(code)
        l = self.lecteurs.get(code, {})
        nom = str(self.config.get("nom_lecteur", {}).get(code) or "")
        if not (l.get("rpm") and nom) or getattr(self, "_reverification", False):
            return
        suite = _f("\n\nPour {0}, vous aviez noté : {1}.\n\n"
                   "• Oui : rien ne change.\n• Non : GreasED oublie ce qui était noté pour {0} (modèle, "
                   "disquettes, pistes, faces, dernier bilan) ; indiquez ensuite le bon modèle dans « Mes lecteurs ».",
                   code, nom)
        if avant:
            if abs(l["rpm"] - avant) <= 0.01 * avant:
                return
            texte = _f("Le lecteur {0} tourne maintenant à {1} tours/min ; la dernière fois, il tournait à {2}. Un "
                       "lecteur en bon état garde presque exactement la même vitesse : c'est peut-être un autre "
                       "lecteur, branché à la même adresse.", code, langue.nombre(l["rpm"], 1),
                       langue.nombre(avant, 1)) + suite
        else:
            # pas de mesure précédente à cette adresse (lecteur absent entre-temps) : on compare à la fiche du
            # modèle noté. TEAC à 360 tr/min en B, resté « Toshiba FDD 5623A0K » (300 tr/min), 13/12/2026.
            from . import base_lecteurs
            fiche = base_lecteurs.chercher(nom, self.config.get("modeles_perso"))
            prevues = [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:[.,]\d+)?", str((fiche or {}).get("rpm") or ""))
                       if 100 <= float(x.replace(",", ".")) <= 1000] if fiche else []
            if not prevues or any(abs(l["rpm"] - v) <= 0.05 * v for v in prevues):
                return
            texte = _f("Le lecteur {0} tourne à {1} tours/min, alors que la fiche du {2} prévoit {3} tours/min : "
                       "c'est sans doute un autre lecteur, branché à la même adresse.", code,
                       langue.nombre(l["rpm"], 1), nom, " ou ".join(langue.nombre(v, 0) for v in prevues)) + suite
        court = nom if len(nom) <= 28 else nom[:27] + "…"
        if question(self.racine, _f("Est-ce toujours le {0} ?", court), texte,
                    oui=_f("Oui, c'est le {0}", court), non=_("Non, c'est un autre lecteur")):
            return
        for k in self.CLES_LECTEUR:
            self.config.setdefault(k, {}).pop(code, None)
        l.pop("bilan", None)
        self.config["lecteurs"] = self.lecteurs
        execution.enregistrer_config(self.config)
        self.journaliser(_f("Lecteur {0} : « {1} » oublié. Indiquez le modèle de ce lecteur dans « Mes lecteurs » "
                            "(colonne de gauche, « ＋ Indiquer le modèle »).", code, nom), "info")
        self._afficher_lecteurs()

    def _fin_verif_affichage(self):
        self._silencieux = False
        self._sonde = False
        self._adresses_essayees = False
        choisi = self.config.get("drive") or self.l_drive.get()
        autre = self._lecteur_unique_ailleurs(choisi)
        pc = self._lecteur_pc_plutot(choisi) if not autre else None
        if pc:
            self.journaliser(_f("Le lecteur {0} répond mais ne fait pas tourner la disquette, alors qu'un lecteur "
                                "tourne normalement en {1} : avec une nappe de PC, les lecteurs s'utilisent en A "
                                "et B. GreasED utilise désormais {1}.", choisi, pc), "alerte")
            self.utiliser_lecteur(pc)
            if "erreur" in self._verif_etats.values() and not getattr(self, "_reverification", False):
                self._reverification = True
                self.journaliser(_f("Nouvelle vérification, cette fois sur le lecteur {0}…", pc), "info")
                self.var_statut.set(_f("Nouvelle vérification sur le lecteur {0}…", pc))
                return self.racine.after(300, self._relancer_verification_quand_libre)
        if autre:
            self.journaliser(_f("Aucun lecteur en {0}, un seul lecteur trouvé, en {1} : GreasED l'utilise "
                                "désormais dans toutes les pages.", choisi, autre), "alerte")
            if not getattr(self, "_reverification", False):
                self._proposer_deplacement_reglages(choisi, autre)
            self.utiliser_lecteur(autre)
            if getattr(self, "_verif_autre_lecteur", None) == autre:
                self._verif_autre_lecteur = None      # c'est réglé : ni carte « Utiliser… », ni bandeau orange
                self._verif_bascule = autre
                # la ligne « rotation » restait orange avec « Voir 3 · Solutions à vérifier » sous un bandeau vert
                # (TEAC trouvé en B alors que GreasED était réglé sur 0, 12/12/2026)
                if self._verif_rpm is not None and self._verif_etats.get("rotation") == "alerte":
                    _niv, texte = analyse.verdict_vitesse(self._verif_rpm)
                    self._verif("rotation", "ok", _f("Lecteur {0} : {1}", autre, texte))
            elif "erreur" in self._verif_etats.values() and not getattr(self, "_reverification", False):
                # Les étapes en rouge concernaient l'ancienne adresse (« No Index », « Track 0 » en B), pas ce
                # lecteur-ci : bandeau rouge et solutions de dépannage alors que tout allait bien (Toshiba en 0,
                # 12/12/2026). On refait la vérification sur le lecteur trouvé, une seule fois.
                self._reverification = True
                self.journaliser(_f("Nouvelle vérification, cette fois sur le lecteur {0}…", autre), "info")
                self.var_statut.set(_f("Nouvelle vérification sur le lecteur {0}…", autre))
                return self.racine.after(300, self._relancer_verification_quand_libre)
        self._reverification = False
        self._fusionner_adresses_multiples()
        self._verifier_meme_lecteur()
        # A et B à la même vitesse : peut-être un seul lecteur qui répond aux deux adresses (Tandon, 6/12/2026)
        a, b = self.lecteurs.get("A", {}), self.lecteurs.get("B", {})
        if a.get("etat") not in (None, "absent") and b.get("etat") not in (None, "absent") \
                and a.get("rpm") and b.get("rpm") and abs(a["rpm"] - b["rpm"]) <= 0.005 * b["rpm"]:
            self.journaliser(_f("A et B tournent exactement à la même vitesse ({0} tours/min) : c'est peut-être "
                                "un seul lecteur qui répond aux deux adresses. Le bouton « Lecteur pas trouvé ? » "
                                "(colonne de gauche) permet de le savoir.", langue.nombre(b["rpm"], 0)), "alerte")
        n = sum(1 for l in self.lecteurs.values() if l["etat"] != "absent")
        self.var_statut.set(_f('Vérification terminée — {0} lecteur(s) détecté(s).', n) if n else _("Vérification terminée."))
        self._afficher_solutions()
        cliquable = self.verif_solutions is not None
        self.verif_bilan.configure(cursor="hand2" if cliquable else "")
        self.verif_bilan.bind("<Button-1>", (lambda e: self._defiler_vers_solutions()) if cliquable
                              else (lambda e: None))
        etats = self._verif_etats.values()
        if "erreur" in etats and n == 0 and self.prefixe is not None:
            # Rien en A ni en B : souvent un lecteur réglé sur une autre adresse (cavalier D1/DS0), qui tourne
            # sans répondre (Toshiba FDD 5623A0K, 12/12/2026 : trouvé en 0 par « Lecteur pas trouvé ? »).
            self.verif_bilan.configure(text=_("✖  Aucun lecteur ne répond en A ni en B. Cliquez ici : GreasED essaie "
                                              "les autres adresses (0 à 3)."), fg="#b91c1c", cursor="hand2")
            self.verif_bilan.bind("<Button-1>", lambda e: self.racine.after_idle(self.trouver_lecteur))
            self.journaliser(_("Vérification : aucun lecteur ne répond en A ni en B. S'il tourne ou si son voyant "
                               "s'allume quand même, il est sans doute réglé sur une autre adresse : le bouton "
                               "« Lecteur pas trouvé ? » essaie aussi 0, 1, 2 et 3."), "erreur")
            self._etat_gw(_f('Greaseweazle {0} — aucun lecteur en A ni en B', self.version_gw or ''), "attente")
        elif "erreur" in etats:
            self.verif_bilan.configure(text=_("✖  Un problème empêche le bon fonctionnement. Cliquez ici pour voir "
                                       "les solutions."), fg="#b91c1c")
            self.journaliser(_("Vérification : problème détecté."), "erreur")
            if self.prefixe is not None:
                self._etat_gw(_f('Greaseweazle {0} — problème détecté', self.version_gw or ''), "attente")
        elif getattr(self, "_verif_bascule", None):
            self.verif_bilan.configure(text=_f("✔  Tout fonctionne : GreasED utilise le lecteur {0}, le seul "
                                               "branché.", self._verif_bascule), fg="#15803d")
        elif getattr(self, "_verif_autre_lecteur", None):
            self.verif_bilan.configure(text=_f('!  Tout fonctionne, mais votre lecteur répond en « {0} ». Cliquez ici pour voir les solutions.', self._verif_autre_lecteur),
                                       fg="#b45309")
        elif getattr(self, "_verif_firmware_dispo", None) and list(etats).count("alerte") == 1:
            self.verif_bilan.configure(text=_f('✔  Tout fonctionne. Un nouveau firmware ({0}) est disponible : cliquez ici pour le mettre à jour.', self._verif_firmware_dispo), fg="#15803d")
        elif "alerte" in etats:
            self.verif_bilan.configure(text=_("!  Tout fonctionne, avec un point à surveiller (en orange)."),
                                       fg="#b45309")
            self.journaliser(_("Vérification : terminée avec un avertissement."), "alerte")
        elif "saute" in etats:
            self.verif_bilan.configure(text=_("✔  Outils et appareil prêts. Insérez une disquette pour tester "
                                       "aussi le lecteur."), fg="#15803d")
            self.journaliser(_("Vérification : outils et appareil prêts."), "ok")
        else:
            self.verif_bilan.configure(text=_("✔  Tout est prêt : vous pouvez lire et écrire des disquettes."),
                                       fg="#15803d")
            self.journaliser(_("Vérification : tout est prêt."), "ok")
            self.config["verification_reussie"] = True
            execution.enregistrer_config(self.config)
        if "erreur" not in etats and self.prefixe is not None:
            code = self.config.get("drive")
            if code and inventaire.depuis_adresse(self.config, code, self.lecteurs.get(code)):
                execution.enregistrer_config(self.config)
            # L'afficheur gardait « aucun lecteur en A ni en B » d'une vérification précédente alors que le
            # lecteur venait d'être trouvé en B (12/12/2026) : seule la fin sans erreur l'effaçait.
            self._etat_gw(_f('Greaseweazle {0} prêt — appareil vérifié', self.version_gw or ''), "ok")

    # -- Onglet Journal et aide --------------------------------------------------------------
    def _onglet_journal(self):
        cadre = ttk.Frame(self.onglets, padding=(22, 14, 22, 16))
        self.onglets.add(cadre, text=_("Journal et aide"))
        ttk.Label(cadre, text=_("Journal et aide"), style="Page.TLabel").pack(anchor="w")
        explication(cadre, _("Déroulement des opérations, détails techniques à copier en cas de problème, "
                    "pistes de dépannage et explication des termes.")).pack(fill="x", pady=(2, 14))
        sous = ttk.Notebook(cadre)
        sous.pack(fill="both", expand=True)

        j = ttk.Frame(sous, padding=6)
        sous.add(j, text=_("Journal"))
        barre = ttk.Frame(j)
        barre.pack(fill="x", pady=(0, 6))
        ttk.Button(barre, text=_("Copier le journal"), command=self.copier_journal).pack(side="left")
        ttk.Button(barre, text=_("Copier les détails de la dernière erreur"),
                   command=self.copier_erreur).pack(side="left", padx=6)
        ttk.Button(barre, text=_("Enregistrer…"), command=self.enregistrer_journal).pack(side="left")
        ttk.Button(barre, text=_("✉  Signaler un résultat…"), style="Primaire.TButton",
                   command=self.signaler_resultat).pack(side="left", padx=6)
        ttk.Button(barre, text=_("Quoi de neuf ?"), command=self._revoir_quoi_de_neuf).pack(side="left")
        ttk.Button(barre, text=_("Vider"), command=self.effacer_journal).pack(side="right")
        ttk.Button(barre, text=_("Dossier des journaux"), command=self._ouvrir_dossier_journaux).pack(
            side="right", padx=(0, 6))
        panneau = ttk.PanedWindow(j, orient="vertical")
        panneau.pack(fill="both", expand=True)
        f1 = ttk.LabelFrame(panneau, text=_("  Déroulement (en français)  "), padding=6, style="Carte.TLabelframe")
        f2 = ttk.LabelFrame(panneau, text=_("  Détails techniques : commandes exécutées et sortie brute "
                            "de Greaseweazle (non traduite)  "), padding=6, style="Carte.TLabelframe")
        panneau.add(f1, weight=3)
        panneau.add(f2, weight=2)
        self.journal = self._zone_texte(f1)
        self.brut = self._zone_texte(f2)

        d = ttk.Frame(sous, padding=6)
        sous.add(d, text=_("Dépannage"))
        explication(d, _("Après un échec, les pistes correspondant aux messages rencontrés apparaissent en "
                    "premier. Ce sont des causes possibles, pas un diagnostic certain.")).pack(fill="x", pady=(0, 6))
        self.depannage = self._zone_texte(d)
        self._afficher_depannage([])

        g = ttk.Frame(sous, padding=6)
        sous.add(g, text=_("Comprendre les termes"))
        zone = self._zone_texte(g)
        zone.configure(state="normal")
        zone.insert("end", GLOSSAIRE)
        zone.configure(state="disabled")

    def _zone_texte(self, parent):
        f = ttk.Frame(parent)
        f.pack(fill="both", expand=True)
        t = tk.Text(f, wrap="word", state="disabled", font="TkFixedFont", height=8, background=CONSOLE,
                    foreground=COULEURS["info"], relief="flat", padx=12, pady=8, borderwidth=0,
                    highlightthickness=0, insertbackground="white")
        s = ttk.Scrollbar(f, command=t.yview)
        t.configure(yscrollcommand=s.set)
        t.pack(side="left", fill="both", expand=True)
        s.pack(side="right", fill="y")
        for niveau, couleur in COULEURS.items():
            t.tag_configure(niveau, foreground=couleur)
        t.tag_configure("titre", font=(self.police, 11, "bold"))
        return t

    def _ecrire(self, zone, texte, niveau="info", defiler=True):
        zone.configure(state="normal")
        zone.insert("end", texte + "\n", niveau)
        if defiler:
            zone.see("end")
        zone.configure(state="disabled")

    def journaliser(self, texte, niveau="info"):
        if getattr(self, "_muet", False):
            return
        if niveau == "erreur" and (getattr(self, "_adresses_essayees", False)):
            niveau = "info"   # recherche de lecteurs : une adresse vide qui échoue est normale
        self._ecrire(self.journal, texte, niveau)
        self._ecrire(self.mini_journal, texte, niveau)
        self._fichier_journal(texte)

    def _ouvrir_journal_fichier(self):
        """Une séance = un en-tête dans le fichier du jour (journaux/journal-AAAA-MM-JJ.txt)."""
        self._chemin_journal = None
        d = execution.dossier_journaux()
        if not d:
            return
        self._chemin_journal = os.path.join(d, f"journal-{datetime.date.today().isoformat()}.txt")
        self._fichier_journal("\n" + "=" * 70 + _f('\nSéance du {0:%d/%m/%Y à %H:%M:%S} — GreasED {1}\n', datetime.datetime.now(), VERSION + (f" ({BUILD})" if BUILD else "")) + "=" * 70)

    def _fichier_journal(self, texte):
        chemin = getattr(self, "_chemin_journal", None)
        if not chemin:
            return
        try:
            with open(chemin, "a", encoding="utf-8") as f:
                f.write(texte + "\n")
        except OSError:
            self._chemin_journal = None

    def _afficher_depannage(self, fiches):
        if getattr(self, "_sonde", False) or getattr(self, "_recherche_active", False):
            return
        z = self.depannage
        z.configure(state="normal")
        z.delete("1.0", "end")
        if fiches:
            z.insert("end", _("Pistes pour la dernière erreur\n\n"), "titre")
            for f in fiches:
                z.insert("end", analyse.texte_fiche(f) + "\n\n")
            z.insert("end", _("Autres problèmes courants\n\n"), "titre")
        for f in analyse.DEPANNAGE:
            if f not in fiches:
                z.insert("end", analyse.texte_fiche(f) + "\n\n")
        z.configure(state="disabled")

    def _texte(self, zone):
        return zone.get("1.0", "end").strip()

    def _copier(self, texte):
        self.racine.clipboard_clear()
        self.racine.clipboard_append(texte)
        self.var_statut.set(_("Copié dans le presse-papiers."))

    def copier_journal(self):
        self._copier(self._texte(self.journal) + _("\n\n--- Détails techniques ---\n") + self._texte(self.brut))

    def _taille_carte(self, selecteur, profil):
        self.carte.definir_taille(machines.taille_disquette(selecteur._fid(), selecteur._entree_courante(profil)))

    def _alertes_lecteur(self, code, profil, pas, entree=None, ecriture=False):
        """Points à vérifier d'après ce que GreasED sait du lecteur (mesuré lors de la vérification ou
        d'une lecture). Ce sont des indices, jamais un blocage : la mesure date peut-être un peu."""
        l = self.lecteurs.get(code) or {}
        alertes = self._alertes_profil_perso(profil, l.get("taille"))
        if l.get("etat") not in ("disquette", "vide"):
            return alertes
        rpm = l.get("rpm") or 0
        cyls = geometrie.GEOMETRIE_V123.get(profil, (0,))[0] if profil else 0
        if cyls and cyls <= 42 and pas != "2" and 350 <= rpm <= 370:
            alertes.append(_f("Le lecteur {0} tourne à environ 360 tours/min : c'est sans doute un lecteur "
                              "5¼\" 1,2 Mo (80 pistes). Ce format n'a que {1} pistes : réglez « Pas de tête » sur 2 "
                              "dans les options avancées, sinon la plupart des secteurs seront illisibles.", code, cyls))
        if cyls and cyls <= 42 and ecriture and 350 <= rpm <= 370:
            alertes.append(_("Écrire un format 40 pistes avec un lecteur 1,2 Mo : sa tête trace une piste plus "
                             "étroite que celle d'un lecteur 360 Ko. Pour qu'un vrai lecteur 360 Ko relise bien "
                             "la disquette, prenez une disquette neuve ou effacée en profondeur (effaceur ou "
                             "aimant puissant) : sur une disquette déjà écrite par un lecteur 360 Ko, les bords "
                             "de l'ancienne piste restent et gênent la lecture."))
        taille = l.get("taille")
        badge = (entree[3] if entree and len(entree) > 3 else "") or ""
        if taille in ("3½", "5¼") and not l.get("probable"):
            autre = "5¼" if taille == "3½" else "3½"
            if autre in badge and taille not in badge:
                alertes.append(_f("Ce format concerne des disquettes {0}\", mais le lecteur {1} a été mesuré comme "
                                  "un lecteur {2}\" ({3}). Vérifiez que vous avez choisi le bon lecteur.",
                                  _(autre), code, _(taille), l.get("date", "")))
        return alertes

    def _alertes_profil_perso(self, profil, taille):
        """Un profil écrit à la main peut demander plus que ce qu'une piste contient, ou un format
        double densité qui échoue sur une disquette HD : on le dit avant d'écrire."""
        if not profils_perso.est_perso(profil) or profils_perso.est_communaute(profil) \
                or not commandes.FICHIER_PROFILS_PERSO:
            return []
        p = profils_perso.parametres(commandes.FICHIER_PROFILS_PERSO, profils_perso.nom_gw(profil))
        alertes = []
        part = profils_perso.remplissage(p)
        if part is not None and part > 100:
            alertes.append(_f("Le profil personnel « {0} » demande {1} % de la longueur d'une piste : les "
                              "secteurs ne peuvent pas tous tenir. Vérifiez secs, bps et rate (250 pour la "
                              "double densité, 500 pour la haute densité).", profils_perso.nom_gw(profil), part))
        elif part is not None and part >= 97:
            alertes.append(_f("Le profil personnel « {0} » remplit {1} % de la piste : il reste très peu de "
                              "place entre les secteurs, et la vérification peut échouer sur un lecteur qui "
                              "tourne un peu vite.", profils_perso.nom_gw(profil), part))
        if p and p.get("rate") and p["rate"] <= 300 and taille in ("3½", None):
            alertes.append(_("Ce profil est en double densité. Dans un lecteur 3½\" 1,44 Mo, utilisez une "
                             "disquette DD (720 Ko) ou masquez le trou HD avec un adhésif : écrit sur une "
                             "disquette HD, ce format échoue souvent à la vérification."))
        return alertes

    # -- Signaler un résultat (Issue GitHub préremplie, relue par l'utilisateur) ---------------
    URL_ISSUES = "https://github.com/depecheminds/GreasED/issues/new"

    def _anonymiser(self, texte):
        """Retire le nom d'utilisateur Windows des chemins (C:\\Users\\nom → ~)."""
        import re as _re
        maison = os.path.expanduser("~")
        if maison and maison != "~":
            texte = texte.replace(maison, "~").replace(maison.replace("\\", "/"), "~")
        texte = _re.sub(r"(?i)([A-Z]:[\\/]+(?:Users|Utilisateurs|Documents and Settings)[\\/]+)[^\\/\s]+", r"\1…", texte)
        return texte

    def _texte_signalement(self):
        import platform
        op = getattr(self, "_derniere_operation", None)
        lignes = [
            _("**Machine ou instrument d'origine :** (à compléter)"),
            _("**Résultat sur la vraie machine (si testé) :** (à compléter)"),
            _("**Commentaire :** (à compléter)"),
            "",
            "---",
            f"- GreasED {VERSION} · Greaseweazle {self.version_gw or '?'} · Windows {platform.release()} · {langue.LANGUE}",
        ]
        if op:
            lignes += [
                _f("- Opération : {0} — {1}", op["titre"], _("réussie") if op["ok"] else _f("échec (code {0})", op["code"])),
                _f("- Profil : {0}", op.get("profil") or _("aucun")),
            ]
            l = self.lecteurs.get(op.get("lecteur") or "", {})
            if l:
                lignes.append(_f("- Lecteur {0} : {1}", op.get("lecteur"), self._description_lecteur(l)))
            sortie = op["sortie"].strip().splitlines()
            if len(sortie) > 60:
                sortie = sortie[:20] + ["[…]"] + sortie[-40:]
            lignes += ["", _("Commande :"), "```", op["commande"], "```", _("Sortie de Greaseweazle :"), "```"] \
                + sortie + ["```"]
        else:
            lignes.append(_("- Aucune opération pendant cette session."))
        return self._anonymiser("\n".join(lignes))

    def signaler_resultat(self):
        import urllib.parse
        import webbrowser
        op = getattr(self, "_derniere_operation", None)
        texte = self._texte_signalement()
        titre = (_f("[Retour] {0} — {1}", op.get("profil") or op["titre"], _("OK") if op["ok"] else _("échec"))
                 if op else _("[Retour] "))
        choix = Dialogue(self.racine, _("Signaler un résultat"),
                         _("Votre retour aide à améliorer GreasED, surtout pour les formats encore peu testés "
                           "(instruments de musique, machines rares).\n\n"
                           "GreasED a préparé un message avec la dernière opération : version, profil, lecteur et "
                           "sortie de Greaseweazle. Votre nom d'utilisateur est retiré des chemins. Rien n'est "
                           "envoyé automatiquement :\n"
                           "• « Ouvrir sur GitHub » ouvre une page préremplie que vous relisez, complétez et "
                           "validez vous-même (un compte GitHub gratuit est nécessaire) ;\n"
                           "• « Copier le texte » le place dans le presse-papiers pour un e-mail ou un message.\n\n"
                           "Pensez à compléter la machine d'origine et le résultat sur la vraie machine."),
                         boutons=((_("Annuler"), None), (_("Copier le texte"), "copier"),
                                  (_("Ouvrir sur GitHub"), "github"))).resultat
        if choix == "copier":
            self._copier(texte)
        elif choix == "github":
            corps = texte
            while len(urllib.parse.quote(corps)) > 6000 and "\n" in corps:
                corps = corps[:int(len(corps) * 0.8)]
            if corps != texte:
                corps += "\n[…]\n```\n" + _("(sortie raccourcie : collez le reste avec « Copier le texte » si besoin)")
            url = self.URL_ISSUES + "?" + urllib.parse.urlencode({"title": titre, "body": corps})
            webbrowser.open(url)
            self.journaliser(_("Page de signalement ouverte dans le navigateur : relisez-la avant de valider."), "info")

    def copier_erreur(self):
        if not self.derniere_erreur:
            return info(self.racine, _("Aucune erreur"), _("Aucune erreur n'a été enregistrée pendant cette session."))
        self._copier(self.derniere_erreur)

    def enregistrer_journal(self):
        f = filedialog.asksaveasfilename(parent=self.racine, title=_("Enregistrer le journal"),
                                         defaultextension=".txt", initialfile="journal-greased.txt",
                                         filetypes=[(_("Fichier texte"), "*.txt")])
        if f:
            try:
                with open(f, "w", encoding="utf-8") as h:
                    h.write(self._texte(self.journal) + _("\n\n--- Détails techniques ---\n") + self._texte(self.brut))
            except OSError as err:
                info(self.racine, _("Enregistrement impossible"), str(err))

    def _ouvrir_dossier_journaux(self):
        d = execution.dossier_journaux()
        if d:
            ouvrir_dossier(d)
        else:
            info(self.racine, _("Journaux indisponibles"), _("Aucun dossier accessible en écriture pour les journaux."))

    def effacer_journal(self):
        for z in (self.journal, self.brut, self.mini_journal):
            z.configure(state="normal")
            z.delete("1.0", "end")
            z.configure(state="disabled")

    # -- Localisation de gw ---------------------------------------------------------------
    def localiser_gw(self):
        self.prefixe, desc = execution.trouver_gw(self.config.get("gw", ""))
        if self.prefixe is None:
            self._etat_gw(_("Greaseweazle introuvable — cliquez sur « Choisir gw… »"), "erreur")
            self.lbl_gw.configure(text=desc)
            self.journaliser(_("Greaseweazle (gw) est introuvable. Voir l'onglet Appareil et outils."), "erreur")
            return
        self._etat_gw(_("Vérification de Greaseweazle…"), "attente")
        self.lbl_gw.configure(text=_f('Utilisé : {0}\nVérification de la version…', desc))
        prefixe = list(self.prefixe)

        def verifier():
            version, sortie, code = execution.lire_version(prefixe)
            profils = execution.lister_profils(prefixe) if version else []
            self.racine.after(0, lambda: self._gw_verifie(desc, version, profils, sortie, code))
        threading.Thread(target=verifier, daemon=True).start()

    def _gw_verifie(self, desc, version, profils, sortie, code=None):
        if not version:
            self._etat_gw(_("gw ne répond pas correctement"), "erreur")
            cause = execution.expliquer_code(code)
            details = _f('Code de retour : {0}', code) + (f" — {cause}" if cause else "") if code is not None else ""
            self.lbl_gw.configure(text=_f("{0}\n⚠ Impossible d'obtenir la version de Greaseweazle.\n{1}\nDétails dans « Journal et aide ».\n\n", desc, details) + execution.AIDE_INSTALLATION)
            self.journaliser(_("Vérification de gw impossible.") + (f" {details}." if details else ""), "erreur")
            self._ecrire(self.brut, f"$ {execution.texte_commande(self.prefixe + ['info'])}", "commande")
            self._ecrire(self.brut, sortie or _("(aucune sortie)"), "info")
            self.derniere_erreur = _f('Vérification de gw\n{0}\n{1}\n\nSortie :\n{2}', desc, details, sortie)
            self.prefixe = None
            return
        self.version_gw = version
        self.profils_disponibles = profils
        self._etat_gw(_f('Greaseweazle {0} prêt', version), "ok")
        remarque = ""
        if version.split("+")[0] != VERSION_GW_REFERENCE:
            remarque = (_f('\nRemarque : GreasED a été préparé avec la version {0}. Les options utilisées existent depuis longtemps, mais signalez tout écart.', VERSION_GW_REFERENCE))
        self.lbl_gw.configure(text=_f('Utilisé : {0}\nVersion des outils : {1} — {2} profils disponibles.{3}', desc, version, len(profils) or _('liste des'), remarque))
        self.journaliser(_f('Greaseweazle {0} détecté ({1} profils de format).', version, len(profils)), "ok")
        self._remplir_profils()

    def choisir_gw(self):
        types = [("Greaseweazle", "gw.exe"), (_("Programmes"), "*.exe")] if execution.EST_WINDOWS else [(_("Tous les fichiers"), "*")]
        f = filedialog.askopenfilename(parent=self.racine, title=_("Sélectionner l'outil gw de Greaseweazle"),
                                       filetypes=types)
        if f:
            self.config["gw"] = f
            execution.enregistrer_config(self.config)
            self.localiser_gw()

    def recherche_auto(self):
        self.config.pop("gw", None)
        execution.enregistrer_config(self.config)
        self.localiser_gw()

    def _gw_pret(self):
        if self.execution is not None:
            info(self.racine, _("Opération en cours"),
                 _("Une opération est déjà en cours. Attendez qu'elle se termine ou cliquez sur « Arrêter »."))
            return False
        if self.prefixe is None:
            info(self.racine, _("Greaseweazle introuvable"), execution.AIDE_INSTALLATION)
            return False
        return True

    # -- Exécution ---------------------------------------------------------------------
    def executer(self, args, titre, apres=None):
        execution.enregistrer_config(self.config)
        import time
        self._debut_op = time.monotonic()
        self.sortie_courante = []
        self.etats_pistes = {}
        self.suivi = analyse.SuiviPistes()
        self.surveillance = analyse.SurveillanceSignal()
        self._plage_courante = None
        self.progression = analyse.Progression()
        self._titre = titre
        self._apres = apres
        self._muet = bool(getattr(self, "_sonde", False))
        self.journaliser("")
        self.journaliser(f"▶ {titre}", "titre")
        self._ecrire(self.brut, f"\n$ {execution.texte_commande(args)}", "commande")
        self._fichier_journal("    $ " + execution.texte_commande(args))
        self.var_statut.set(_f('{0} en cours…', titre))
        self.var_progression.set("")
        self.barre.configure(mode="indeterminate")
        self.barre.start(15)
        self.bouton_arreter.state(["!disabled"])
        for b in self.boutons_action:
            b.state(["disabled"])
        if not self.details_visibles and not getattr(self, "_silencieux", False):
            self._afficher_details(True)
        self._noter_seek(args)
        self.execution = execution.Execution(args)
        self.execution.demarrer()
        self._maj_lcd()

    # -- Synchroniser la tête dessinée avec le vrai lecteur ---------------------------------------
    # gw met un moment à démarrer (surtout la version Windows empaquetée) : si le dessin part au clic,
    # il devance le bruit du lecteur. On mesure ce délai sur chaque « seek » et on le réutilise.
    def _noter_seek(self, args):
        import time
        self._seek_en_cours = None
        a = list(args)
        if "delays" in a and "--step" in a:
            try:
                self._pas_us = int(a[a.index("--step") + 1])
            except (ValueError, IndexError):
                pass
        if "seek" in a and a[-1].lstrip("-").isdigit():
            cyl = int(a[-1])
            avant = getattr(self, "_tete_gw", None)
            # position de départ inconnue : on compte 0 piste (la latence est alors un peu surestimée :
            # le dessin part un peu tard, ce qui gêne moins qu'un dessin en avance sur le bruit)
            self._seek_en_cours = (time.monotonic(), cyl, 0 if avant is None else abs(cyl - avant))

    def _mesurer_seek(self, reussi):
        import time
        info_s = getattr(self, "_seek_en_cours", None)
        self._seek_en_cours = None
        if not info_s:
            return
        debut, cyl, distance = info_s
        if not reussi:
            self._tete_gw = None
            return
        self._tete_gw = cyl
        pas_ms = getattr(self, "_pas_us", 3000) / 1000
        latence = (time.monotonic() - debut) * 1000 - distance * pas_ms - 15   # 15 ms : stabilisation
        ancienne = getattr(self, "_latence_gw_ms", None)
        latence = max(0.0, latence)
        self._latence_gw_ms = latence if ancienne is None else (ancienne + latence) / 2

    def _aller_tete(self, cyl):
        self.carte.aller_a(cyl, delai_ms=getattr(self, "_latence_gw_ms", 0) or 0,
                           ms_par_piste=getattr(self, "_pas_us", 3000) / 1000)

    def arreter(self):
        if self.execution and question(self.racine, _("Arrêter l'opération ?"),
                                       _("L'opération en cours va être interrompue. Si une écriture était en "
                                       "cours, la disquette sera incomplète. Pensez ensuite à "
                                       "« Réinitialiser » l'appareil (onglet Appareil et outils)."),
                                       oui=_("Arrêter"), non=_("Continuer")):
            self.execution.arreter()
            self.journaliser(_("Arrêt demandé par l'utilisateur."), "alerte")

    def _lire_file(self):
        ex = self.execution
        if ex is not None:
            try:
                while True:
                    genre, valeur = ex.file.get_nowait()
                    if genre == "ligne":
                        self._traiter_ligne(valeur)
                    elif genre == "erreur_lancement":
                        self.journaliser(_f('Impossible de lancer gw : {0}', valeur), "erreur")
                        self.sortie_courante.append(valeur)
                    elif genre == "fin":
                        self._terminer(valeur)
                        break
            except Exception:  # file vide
                pass
        self.racine.after(80, self._lire_file)

    def _traiter_ligne(self, ligne):
        self.sortie_courante.append(ligne)
        self._ecrire(self.brut, ligne, "info")
        self._fichier_journal("    | " + ligne)
        self.progression.lire_ligne(ligne)
        sv = getattr(self, "surveillance", None)
        deja_pas = bool(sv and sv.alerte_pas)
        alerte = sv.ligne(ligne) if sv else None
        if alerte:
            self.journaliser("⚠ " + alerte, "alerte")
            if sv.alerte_pas and not deja_pas:
                self.racine.after_idle(lambda t=alerte: self._proposer_arret_pas_de_tete(t))
        if self.carte.test is not None:
            m = re.match(r"\s*Rate: ([\d.]+) rpm", ligne)
            if m:
                self.carte.mesure_vitesse(float(m.group(1)))
        plage = analyse.plage_pistes(ligne)
        if plage:
            self.carte.preparer(*plage)
            self._plage_courante = plage
        piste = self.suivi.lire_ligne(ligne)
        if piste:
            tr_piste = analyse.traduire(ligne)
            detail = tr_piste[0] if tr_piste else None
            lus = self.suivi.secteurs.get(piste[:2])
            if detail and lus and piste[2] in ("incomplet", "echec"):
                detail += _f(' ({0} secteur(s) lu(s) sur {1})', lus[0], lus[1])
            self.carte.marquer(*piste, detail=detail)
            self.etats_pistes[piste[:2]] = piste[2]
        if ligne.strip() == "All tracks verified":
            self.carte.tout_verifie()
            self.etats_pistes = {k: ("ok" if v == "fait" else v) for k, v in self.etats_pistes.items()}
            self.suivi.etats = dict(self.etats_pistes)
        tr = analyse.traduire(ligne)
        if tr:
            self.journaliser(tr[0], tr[1])
        fr = self.progression.fraction
        if fr is not None:
            if str(self.barre.cget("mode")) != "determinate":
                self.barre.stop()
                self.barre.configure(mode="determinate")
            self.barre["value"] = fr * 1000
        self.var_progression.set(self._texte_compteur())

    def _proposer_arret_pas_de_tete(self, texte):
        """Mauvais pas de tête repéré en cours de lecture : le dire tout de suite, dans une fenêtre (le journal
        seul ne suffisait pas, 12/12/2026), et proposer d'arrêter au lieu de minutes de relectures vaines."""
        if not self.execution:
            return          # lecture déjà finie entre-temps
        texte = texte.replace(" " + _("Vous pouvez arrêter la lecture (■ Arrêter) : la suite ne se lira pas mieux."),
                              "")      # les boutons le disent déjà
        choix = Dialogue(self.racine, _("Mauvais pas de tête"), texte + "\n\n" +
                         _("La suite ne se lira pas mieux : autant arrêter."),
                         boutons=((_("Continuer la lecture"), False), (_("Arrêter la lecture"), True)),
                         hauteur=9).resultat
        if choix and self.execution:        # déjà confirmé ici : pas de seconde question
            self.execution.arreter()
            self.journaliser(_("Arrêt demandé par l'utilisateur."), "alerte")

    def _texte_compteur(self):
        """« 120/160 pistes · 2 difficiles · 1 échec · 1 min 12 s (reste ≈ 30 s) »."""
        import time
        total = self.progression.total
        etats = list(self.etats_pistes.values())
        faites = len(etats) if etats else len(self.progression.vues)
        if not faites:
            return self.progression.texte()
        morceaux = [_f('{0}/{1} pistes', min(faites, total), total) if total else _f('{0} pistes', faites)]
        for etat, sing, plur in (("relue", _("relue"), _("relues")), ("incomplet", _("incomplète"), _("incomplètes")),
                                 ("echec", _("illisible"), _("illisibles"))):
            n = etats.count(etat)
            if n:
                morceaux.append(f"{n} {plur if n > 1 else sing}")
        ecoule = time.monotonic() - getattr(self, "_debut_op", time.monotonic())

        def duree(sec):
            sec = int(round(sec))
            return _f('{0} min {1:02d} s', sec // 60, sec % 60) if sec >= 60 else f"{sec} s"
        temps = duree(ecoule)
        if total and 0 < faites < total and ecoule > 3:
            temps += _f(' (reste ≈ {0})', duree(ecoule / faites * (total - faites)))
        morceaux.append(temps)
        return "  ·  ".join(morceaux)

    def _terminer(self, code):
        ex, self.execution = self.execution, None
        self._maj_lcd()
        self.carte.terminer()
        self.barre.stop()
        self.barre.configure(mode="determinate")
        self.bouton_arreter.state(["disabled"])
        for b in self.boutons_action:
            b.state(["!disabled"])
        sortie = "\n".join(self.sortie_courante)
        echec = code != 0 or analyse.echec_detecte(sortie) or bool(ex and ex.arret_demande)
        if ex and not getattr(self, "_silencieux", False) and self._action(ex.args) in ("read", "write", "convert"):
            a = ex.args
            self._derniere_operation = {
                "titre": self._titre, "ok": not echec, "code": code, "sortie": sortie,
                "commande": execution.texte_commande(a),
                "profil": a[a.index("--format") + 1] if "--format" in a else "",
                "lecteur": self._action_lecteur(a)}
        if ex and self._action(ex.args) == "write":
            self._noter_protection_ecriture(self._action_lecteur(ex.args), sortie, echec)
        self._dernier_echec = echec
        self._dernier_arret = bool(ex and ex.arret_demande)
        if self._dernier_arret and self._action(ex.args) in ("read", "write", "erase", "clean", "rpm", "seek"):
            self.racine.after(600, self._remise_au_repos)
        if ex and ex.arret_demande:
            self.var_statut.set(_f('{0} : interrompu.', self._titre))
            self.journaliser(_("■ Opération interrompue."), "alerte")
        elif echec:
            self.barre["value"] = 0
            if getattr(self, "_adresses_essayees", False):
                self.var_statut.set(_f('{0} : pas de lecteur à cette adresse.', self._titre))
            else:
                self.var_statut.set(_f('{0} : ÉCHEC (code {1}). Voir Journal et aide.', self._titre, code) if code
                                    else _f('{0} : ÉCHEC. Voir Journal et aide.', self._titre))
            # gw 1.23 peut répondre « Command Failed » en sortant avec le code 0 : « code de retour 0 » à côté
            # d'un échec déroutait (12/12/2026) ; le message d'erreur lui-même suffit.
            self.journaliser(_f('✖ Échec (code de retour {0}).', code) if code else _("✖ Échec."), "erreur")
            cause = execution.expliquer_code(code)
            if cause:
                self.journaliser(_f('Cause probable : {0}.', cause), "erreur")
                sortie += _f('\nCause probable : {0}.', cause)
            self.derniere_erreur = (_f('Opération : {0}\nCommande : {1}\nCode de retour : {2}\n\nSortie de Greaseweazle :\n{3}', self._titre, execution.texte_commande(ex.args) if ex else '', code, sortie))
            fiches = analyse.diagnostiquer(sortie + "\n" + (execution.texte_commande(ex.args) if ex else ""))
            self._afficher_depannage(fiches)
            texte = _("L'opération a échoué.")
            if fiches:
                texte += "\n\n" + "\n\n".join(analyse.texte_fiche(f) for f in fiches)
            else:
                texte += (_("\n\nAucune cause connue n'a été reconnue. Consultez les détails techniques "
                          "dans l'onglet « Journal et aide »."))
            if not getattr(self, "_silencieux", False) and not getattr(self, "_serie_active", False):
                branchement = any(re.search(r"No Index|Track 0", " ".join(f["motifs"])) for f in fiches)
                boutons = (((_("Voir le schéma de branchement"), "schema"),) if branchement else ()) + (("OK", True),)
                choix = Dialogue(self.racine, _f('{0} — échec', self._titre), texte, hauteur=16, boutons=boutons).resultat
                if choix == "schema":
                    schemas.fenetre_schema(self.racine, lecteur_actif=self._action_lecteur(ex.args) if ex else None)
        elif ex and self._action(ex.args) == "write" and re.search(r"Reason: Verify unavailable", sortie):
            # écriture d'une image de flux ou de pistes : terminée, mais rien ne garantit que la disquette a changé
            self.barre["value"] = 1000
            self.var_statut.set(_f('{0} : terminé, mais non vérifié.', self._titre))
            self.journaliser(_("⚠ Écriture terminée sans vérification possible (image de flux ou de pistes)."), "alerte")
            fiches = analyse.diagnostiquer(sortie)
            self._afficher_depannage(fiches)
            if not getattr(self, "_silencieux", False) and not getattr(self, "_serie_active", False):
                Dialogue(self.racine, _f('{0} — non vérifié', self._titre),
                         _("L'écriture s'est terminée sans erreur, mais elle n'a pas pu être vérifiée : avec "
                           "une image de flux ou de pistes, Greaseweazle ne relit pas ce qu'il écrit.") + "\n\n"
                         + "\n\n".join(analyse.texte_fiche(f) for f in fiches), hauteur=16)
        elif analyse.secteurs_illisibles(sortie):
            manquants, total = analyse.secteurs_illisibles(sortie)
            detail = _f('{0} secteur(s) illisible(s)', manquants) + (_f(' sur {0}', total) if total else "")
            self.barre["value"] = 1000
            self.var_statut.set(_f('{0} : terminé, mais {1}.', self._titre, detail))
            self.journaliser(_f('⚠ Terminé avec {0}. Les pistes concernées sont en orange ou rouge sur la vue disquette.', detail), "alerte")
            fiches = analyse.diagnostiquer(sortie)
            self._afficher_depannage(fiches)
            motif = analyse.motif_regulier(sortie)
            decale = analyse.pas_de_tete_decale(sortie)
            if decale:
                # le diagnostic précis remplace les causes génériques (disquette abîmée, têtes sales…)
                motif = "⚠ " + _("Mauvais pas de tête") + "\n" + analyse.texte_pas_de_tete_decale(decale[0])
                self.journaliser(analyse.texte_pas_de_tete_decale(decale[0]), "alerte")
            elif motif:
                self.journaliser(_("Secteurs manquants regroupés : protection anti-copie ou zone abîmée (voir le rapport)."), "alerte")
            # pendant une duplication, l'assistant pose lui-même la question (relire ou copier quand même)
            if not getattr(self, "_silencieux", False) and not getattr(self, "_dup", None):
                Dialogue(self.racine, _f('{0} — lecture incomplète', self._titre),
                         _f("Le fichier a été créé, mais {0} : leur contenu manque dans l'image.\n\nLes pistes en orange ou en rouge sur la vue disquette, en bas à droite, sont celles qui posent problème ; survolez-les pour le détail.\n\n", detail)
                         + (motif + "\n\n" if motif else
                            "\n\n".join(analyse.texte_fiche(f) for f in fiches)), hauteur=16)
        else:
            self.barre["value"] = 1000
            self.var_statut.set(_f('{0} : terminé avec succès.', self._titre))
            self.journaliser(_("✔ Terminé avec succès."), "ok")
            if ex and self._action(ex.args) == "read" and analyse.face_faible(sortie):
                self.journaliser("⚠ " + analyse.face_faible(sortie), "alerte")
            fiches = analyse.diagnostiquer(sortie)
            if fiches:
                self.journaliser(_("Des avertissements ont été rencontrés : voir l'onglet Dépannage."), "alerte")
                self._afficher_depannage(fiches)
        self._muet = False
        self._mesurer_seek(not echec and not (ex and ex.arret_demande))
        self._derniere_grille = analyse.grille_secteurs(sortie)
        if self._derniere_grille:
            self.carte.afficher_secteurs(self._derniere_grille)
        if self._apres:
            self._apres(code, sortie)

    def _noter_protection_ecriture(self, code, sortie, echec):
        l = self.lecteurs.get(code)
        if l is None or l.get("etat") != "disquette":
            return
        if re.search(r"Write Protected", sortie):
            l["protegee"] = True
        elif not echec:
            l["protegee"] = False
        else:
            return
        self.config["lecteurs"] = self.lecteurs
        execution.enregistrer_config(self.config)
        self._afficher_lecteurs()

    def _action_lecteur(self, args):
        return args[args.index("--drive") + 1] if "--drive" in args else None

    def _action(self, args):
        n = len(self.prefixe or [])
        return args[n] if len(args) > n else ""

    def _remise_au_repos(self):
        """Après un arrêt, « gw reset » éteint le moteur et désélectionne le lecteur
        (sous Windows, l'arrêt coupe gw sans qu'il puisse le faire lui-même)."""
        if self.execution is not None or self.prefixe is None:
            return
        try:
            args = commandes.reset(self.prefixe, self.var_device.get())
        except commandes.ErreurParametre:
            return
        self.journaliser(_("Remise au repos automatique de l'appareil après l'arrêt."), "info")
        self.executer(args, _("Remise au repos de l'appareil"))

    def _quitter(self):
        if self.execution is not None:
            if not question(self.racine, _("Quitter GreasED ?"),
                            _("Une opération est en cours. Quitter maintenant l'interrompra."),
                            oui=_("Quitter"), non=_("Rester")):
                return
            self.execution.arreter()
        execution.enregistrer_config(self.config)
        self.racine.destroy()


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


def ramasse_miettes_principal(racine, periode_ms=2000):
    """Le ramasse-miettes de Python se déclenche dans n'importe quel fil. S'il détruit un objet Tkinter (variable,
    image, fenêtre) dans un fil secondaire, celui-ci attend la boucle Tk… pendant que la boucle attend ce fil :
    GreasED se figeait au lancement d'une écriture (fichier blocage-2026-12-13_183556 : « Garbage-collecting »,
    tkinter __del__ dans le fil qui démarrait). On le coupe et on le fait tourner ici, dans le fil de la fenêtre."""
    import gc
    gc.disable()

    def tic():
        gc.collect()
        racine.after(periode_ms, tic)
    racine.after(periode_ms, tic)


def lancer():
    racine = tk.Tk()
    ramasse_miettes_principal(racine)
    Application(racine)
    racine.mainloop()

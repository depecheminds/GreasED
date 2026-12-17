"""Fenêtre du bilan de santé en direct : la disquette dessinée selon son type, le test en cours entouré,
et à chaque étape ce qu'on vérifie, pourquoi, et le résultat. Les commandes gw restent celles du bilan
(interface.bilan_lecteur) ; cette fenêtre ne fait que les montrer."""
import tkinter as tk
from tkinter import ttk

from .langue import _, _f
from .pochette import FORMATS, NOMS, Pochette, SignalFaces
from .composants import Bouton

FOND = "#ffffff"
COULEURS = {"ok": "#3b6d11", "alerte": "#854f0b", "erreur": "#a32d2d", "non_teste": "#5f5e5a", "info": "#185fa5"}
FONDS = {"ok": "#eaf3de", "alerte": "#faeeda", "erreur": "#fcebeb", "non_teste": "#f1efe8", "info": "#e6f1fb"}
SYMBOLES = {"attente": "○", "cours": "◔", "ok": "●", "alerte": "●", "erreur": "●", "non_teste": "○", "info": "●"}

ETAPES = ("reponse", "vitesse", "course", "tetes", "protection")


def titres():
    return {"reponse": _("Le lecteur répond"), "vitesse": _("Moteur et index"),
            "course": _("Tête : du bord au centre"), "tetes": _("Têtes de lecture"),
            "protection": _("Protection contre l'écriture")}


def explications(f):
    """(ce qu'on fait, pourquoi ce test) pour chaque étape, selon le format de disquette."""
    index = {
        "5": _("Le moyeu entraîne le disque. Un petit trou du disque passe une fois par tour derrière le petit trou "
               "de la pochette, à côté du moyeu : chaque passage donne un « top » d'index, d'où GreasED déduit la "
               "vitesse."),
        "35": _("Il n'y a pas de trou d'index sur une 3½ : c'est le moteur du lecteur qui donne le « top », une "
                "fois par tour, quand le repère du moyeu passe devant son capteur. GreasED en déduit la vitesse."),
        "3": _("Un petit trou du disque passe une fois par tour sous la fenêtre d'index, juste sous le moyeu : "
               "chaque passage donne un « top », d'où GreasED déduit la vitesse."),
    }[f]
    protection = {
        "5": _("Encoche sur le bord, près de l'étiquette. Encoche libre : écriture autorisée. Encoche couverte "
               "par un adhésif : protégée. Un capteur du lecteur la surveille. Disquette retournable : une encoche "
               "par face, seule celle du côté du capteur compte."),
        "35": _("Glissière en bas à gauche (vue de dos). Trou fermé : écriture autorisée. Trou ouvert : "
                "protégée."),
        "3": _("Un loquet par face, sous un petit « clou » du lecteur. Trou bouché : écriture autorisée. Trou "
               "ouvert : face protégée. Pour l'autre face, il faut retourner la disquette."),
    }[f]
    return {
        "reponse": (_("GreasED envoie la tête au bord du disque (piste 0) : le lecteur doit obéir et son capteur "
                      "de piste 0 doit le confirmer."),
                    _("Si rien ne bouge : branchement, alimentation, adresse du lecteur ou capteur de piste 0.")),
        "vitesse": (index,
                    _("Une vitesse fausse ou irrégulière (courroie fatiguée, moteur) rend les lectures fragiles ; "
                      "aucun top : pas de disquette, levier ouvert ou capteur d'index en panne. Sur un 5¼\" haute "
                      "densité, GreasED vérifie aussi qu'il passe à 300 tours/min pour les disquettes double "
                      "densité.")),
        "course": (_("La tête va jusqu'à la dernière piste, vers le centre, puis revient au bord."),
                   _("Un à-coup ou un retour raté : rails secs ou encrassés, moteur pas à pas fatigué.")),
        "tetes": (_("Chaque tête lit le bord, le milieu et le centre. GreasED dessine la régularité du signal : des pics "
                    "nets pour un enregistrement, une bosse plate pour du bruit."),
                  _("Une tête sale, usée ou absente (lecteur simple face) ne lit que du bruit — même si elle "
                    "compte autant de transitions qu'une bonne tête.")),
        "protection": (protection,
                       _("Si le lecteur se trompe, il refuse d'écrire sur une disquette libre… ou, pire, écrit sur "
                         "une disquette protégée.")),
    }


def format_probable(lecteur_info, pistes_memo=None, choix=None):
    """« 5 », « 35 » ou « 3 » : le choix déjà fait par l'utilisateur pour ce lecteur d'abord, sinon une
    supposition d'après ce que GreasED sait du lecteur (taille de la dernière disquette, vitesse, réponse
    40 / 80 pistes). Un lecteur 5¼" double densité 80 pistes à 300 tr/min ne se distingue pas d'un 3½" :
    la supposition peut être fausse (lecteur B, 11/12/2026), d'où le choix mémorisé."""
    if choix in FORMATS:
        return choix
    taille = (lecteur_info or {}).get("taille") or ""
    if taille.startswith("3½"):
        return "35"
    if taille == "3":
        return "3"
    if taille.startswith("5"):
        return "5"
    rpm = (lecteur_info or {}).get("rpm") or 0
    if rpm >= 330 or str(pistes_memo or "").startswith("40"):
        return "5"
    return "35"


class FenetreDepartBilan(tk.Toplevel):
    """Avant le bilan : QUEL lecteur tester (cartes cliquables, en gros) et quel type de disquette il prend
    (trois disquettes dessinées). Le type suit le lecteur choisi. Remplace la question où le lecteur
    n'apparaissait qu'au milieu d'une phrase (remarque du 11/12/2026).
    lecteurs : [(code, description, densité ou None, taille connue ou None)] ; formats : {code: format
    mémorisé} ; devine : fonction code -> format supposé. Résultat : self.resultat = (code, format) ou None."""

    PAPIER, CADRE, CHOISI, CHOISI_FOND = "#fbf8f3", "#e4ddd2", "#ff7a1a", "#fff1e6"
    TAILLES = {"5": "5¼", "35": "3½", "3": "3"}

    def __init__(self, parent, lecteurs, courant, formats, devine):
        from .schemas import BadgeDisquette
        self.Badge = BadgeDisquette
        super().__init__(parent, background=FOND)
        self.title(_("Bilan de santé du lecteur"))
        self.transient(parent)
        self.resizable(False, False)
        self.resultat = None
        self.formats, self.devine = formats, devine
        cadre = tk.Frame(self, background=FOND)
        cadre.pack(fill="both", padx=22, pady=18)
        tk.Label(cadre, text=_("Quel lecteur voulez-vous tester ?"), background=FOND, anchor="w",
                 font=("TkDefaultFont", 14, "bold")).pack(fill="x")
        codes = [l[0] for l in lecteurs]
        self.choisi = courant if courant in codes else codes[0]
        rang = tk.Frame(cadre, background=FOND)
        rang.pack(fill="x", pady=(10, 16))
        self.cartes = {}
        for code, desc, densite, taille in lecteurs:
            carte = tk.Frame(rang, background=self.PAPIER, highlightthickness=2, cursor="hand2",
                             highlightbackground=self.CADRE)
            carte.pack(side="left", padx=(0, 12))
            badge = BadgeDisquette(carte, taille, densite or "?", fond=self.PAPIER, cote=52)
            badge.pack(side="left", padx=(12, 10), pady=12)
            col = tk.Frame(carte, background=self.PAPIER)
            col.pack(side="left", padx=(0, 16))
            t = tk.Label(col, text=_f("Lecteur {0}", code), background=self.PAPIER, anchor="w",
                         font=("TkDefaultFont", 13, "bold"))
            t.pack(fill="x")
            d = tk.Label(col, text=desc, background=self.PAPIER, foreground="#6b6458", anchor="w")
            d.pack(fill="x")
            self.cartes[code] = (carte, [carte, badge, col, t, d])
            for w in self.cartes[code][1]:
                w.bind("<Button-1>", lambda e, c=code: self._choisir_lecteur(c))
        tk.Label(cadre, text=_("Type de disquette de ce lecteur"), background=FOND, anchor="w",
                 font=("TkDefaultFont", 11, "bold")).pack(fill="x")
        rang2 = tk.Frame(cadre, background=FOND)
        rang2.pack(fill="x", pady=(8, 4))
        self.types = {}
        for f in FORMATS:
            carte = tk.Frame(rang2, background=self.PAPIER, highlightthickness=2, cursor="hand2",
                             highlightbackground=self.CADRE)
            carte.pack(side="left", padx=(0, 10))
            badge = BadgeDisquette(carte, self.TAILLES[f], "DD", fond=self.PAPIER, cote=44)
            badge.pack(padx=18, pady=(10, 2))
            lib = tk.Label(carte, text=NOMS[f], background=self.PAPIER, font=("TkDefaultFont", 10, "bold"))
            lib.pack(pady=(0, 8))
            self.types[f] = (carte, [carte, badge, lib])
            for w in self.types[f][1]:
                w.bind("<Button-1>", lambda e, f=f: self._choisir_type(f, par_clic=True))
        self.l_aide_format = tk.Label(cadre, background=FOND, anchor="w", justify="left", foreground="#8a6d3b",
                                      wraplength=560, font=("TkDefaultFont", 8))
        self.l_aide_format.pack(fill="x", pady=(4, 0))
        tk.Label(cadre, text=_("Quel bilan ?"), background=FOND, anchor="w",
                 font=("TkDefaultFont", 11, "bold")).pack(fill="x", pady=(14, 0))
        rang3 = tk.Frame(cadre, background=FOND)
        rang3.pack(fill="x", pady=(8, 0))
        self.niveaux = {}
        for cle, titre, detail in (
                ("rapide", _("Rapide — environ 1 minute"),
                 _("Les cinq étapes, une fois chacune. Pour vérifier qu'un lecteur est prêt.")),
                ("complet", _("Complet — environ 2 minutes"),
                 _("20 tours de mesure de vitesse, trois allers-retours de la tête, cinq pistes lues par face. "
                   "Pour un lecteur qui vient d'arriver ou qui fait des erreurs au hasard."))):
            carte = tk.Frame(rang3, background=self.PAPIER, highlightthickness=2, cursor="hand2",
                             highlightbackground=self.CADRE)
            carte.pack(side="left", padx=(0, 10), fill="y")
            t = tk.Label(carte, text=titre, background=self.PAPIER, anchor="w", font=("TkDefaultFont", 10, "bold"))
            t.pack(fill="x", padx=12, pady=(8, 2))
            d = tk.Label(carte, text=detail, background=self.PAPIER, anchor="w", justify="left", wraplength=250,
                         foreground="#6b6458", font=("TkDefaultFont", 8))
            d.pack(fill="x", padx=12, pady=(0, 8))
            self.niveaux[cle] = (carte, [carte, t, d])
            for w in self.niveaux[cle][1]:
                w.bind("<Button-1>", lambda e, c=cle: self._choisir_niveau(c))
        tk.Label(cadre, background=FOND, anchor="w", justify="left", wraplength=560, foreground="#3d3a35", text=_(
            "Rien n'est écrit sur la disquette. Insérez une disquette qui contient des données, de préférence "
            "double face (n'importe laquelle).")).pack(fill="x", pady=(14, 0))
        bas = tk.Frame(cadre, background=FOND)
        bas.pack(fill="x", pady=(16, 0))
        self.b_go = Bouton(bas, icone="bilan", text="", style="Primaire.TButton", command=self._ok)
        self.b_go.pack(side="right")
        ttk.Button(bas, text=_("Annuler"), command=self.destroy).pack(side="right", padx=(0, 8))
        self.bind("<Escape>", lambda e: self.destroy())
        self.bind("<Return>", lambda e: self._ok())
        self._choisir_lecteur(self.choisi)
        self._choisir_niveau("rapide")
        self.update_idletasks()
        fen = parent.winfo_toplevel()
        x = fen.winfo_rootx() + max((fen.winfo_width() - self.winfo_reqwidth()) // 2, 0)
        y = fen.winfo_rooty() + max((fen.winfo_height() - self.winfo_reqheight()) // 4, 0)
        self.geometry(f"+{x}+{y}")
        self.grab_set()

    def _surligner(self, cartes, choisi):
        for cle, (carte, widgets) in cartes.items():
            fond = self.CHOISI_FOND if cle == choisi else self.PAPIER
            carte.configure(highlightbackground=self.CHOISI if cle == choisi else self.CADRE)
            for w in widgets:
                try:
                    w.configure(background=fond)
                except tk.TclError:
                    pass

    def _choisir_lecteur(self, code):
        self.choisi = code
        self._surligner(self.cartes, code)
        self.b_go.configure(text=" " + _f("Tester le lecteur {0}  →", code))
        memo = (self.formats.get(code) or "").rstrip("r")
        if memo in FORMATS:
            self._choisir_type(memo)
            self.l_aide_format.configure(text=_("Votre choix, retenu pour ce lecteur."))
        else:
            self._choisir_type(self.devine(code))
            self.l_aide_format.configure(text=_(
                "Supposé d'après les mesures : vérifiez. Un lecteur 5¼\" double densité tourne à la même vitesse "
                "qu'un 3½\". Regardez la fente du lecteur : 5¼\" environ 14 cm (levier ou porte), 3½\" environ "
                "9 cm (bouton), 3\" environ 8 cm (Amstrad CPC / PCW, Spectrum +3)."))

    def _choisir_type(self, f, par_clic=False):
        self.format = f
        self._surligner(self.types, f)
        if par_clic:
            self.l_aide_format.configure(text=_("Votre choix, retenu pour ce lecteur."))

    def _choisir_niveau(self, cle):
        self.niveau = cle
        self._surligner(self.niveaux, cle)

    def _ok(self):
        self.resultat = (self.choisi, self.format, self.niveau)
        self.destroy()


class FenetreBilanDirect(tk.Toplevel):
    def __init__(self, parent, lecteur, format_initial="5", rapport=None, memoriser=None, retournable=False,
                 deja_choisi=False):
        super().__init__(parent, background=FOND)
        self.title(_f("Bilan de santé du lecteur {0} — en direct", lecteur))
        self.transient(parent)
        self.resizable(False, False)
        self.rapport = rapport            # rappel pour ouvrir le compte rendu détaillé à la fin
        self.etats = {e: "attente" for e in ETAPES}
        self.resumes = {}
        self.courante = None
        self.signal = None

        haut = tk.Frame(self, background=FOND)
        haut.pack(fill="x", padx=14, pady=(12, 4))
        tk.Label(haut, text=_("Type de disquette :"), background=FOND).pack(side="left")
        self.v_format = tk.StringVar(value=format_initial if format_initial in FORMATS else "5")
        for f in FORMATS:
            ttk.Radiobutton(haut, text=NOMS[f], value=f, variable=self.v_format,
                            command=self._changer_format).pack(side="left", padx=(8, 0))
        self.memoriser = memoriser        # rappel (format, retournable) : retenir le choix pour ce lecteur
        self.v_retournable = tk.BooleanVar(value=bool(retournable))
        self.c_retournable = ttk.Checkbutton(haut, text=_("retournable (2 encoches, 2 trous d'index)"),
                                             variable=self.v_retournable, command=self._changer_format)
        self.c_retournable.pack(side="left", padx=(14, 0))
        self.l_choix = tk.Label(self, background=FOND, anchor="w", foreground="#8a6d3b",
                                font=("TkDefaultFont", 8),
                                text=_("Votre choix pour ce lecteur (mémorisé).") if deja_choisi else
                                _("Type deviné d'après le lecteur : un lecteur 5¼\" double densité ne se distingue pas "
                                  "d'un 3½\". Corrigez-le si besoin, GreasED s'en souviendra pour ce lecteur."))
        self.l_choix.pack(fill="x", padx=14)

        corps = tk.Frame(self, background=FOND)
        corps.pack(fill="both", padx=14, pady=4)
        self.dessin = Pochette(corps, fond=FOND)
        self.dessin.grid(row=0, column=0, rowspan=2, sticky="n")
        self._changer_format()

        droite = tk.Frame(corps, background=FOND)
        droite.grid(row=0, column=1, sticky="nw", padx=(16, 0))
        self.lignes = {}
        for n, e in enumerate(ETAPES, 1):
            l = tk.Frame(droite, background=FOND)
            l.pack(fill="x", pady=2)
            sym = tk.Label(l, text="○", background=FOND, foreground="#888780", font=("TkDefaultFont", 12))
            sym.pack(side="left")
            tit = tk.Label(l, text=f"{n}. {titres()[e]}", background=FOND, anchor="w", width=30)
            tit.pack(side="left", padx=(6, 0))
            res = tk.Label(l, text="", background=FOND, anchor="w", foreground="#5f5e5a", wraplength=260,
                           justify="left")
            res.pack(side="left")
            self.lignes[e] = (sym, tit, res)
            for w in (l, sym, tit, res):         # une étape terminée se rouvre d'un clic
                w.bind("<Button-1>", lambda ev, e=e: self._revoir(e))

        self.carte = tk.Frame(droite, background="#f8f7f3", highlightbackground="#e2dccd", highlightthickness=1)
        self.carte.pack(fill="x", pady=(12, 0))
        self.l_titre = tk.Label(self.carte, text="", background="#f8f7f3", font=("TkDefaultFont", 11, "bold"),
                                anchor="w")
        self.l_titre.pack(fill="x", padx=10, pady=(8, 0))
        self.l_quoi = tk.Label(self.carte, text="", background="#f8f7f3", anchor="w", justify="left",
                               wraplength=440)
        self.l_quoi.pack(fill="x", padx=10, pady=(4, 0))
        self.l_pourquoi = tk.Label(self.carte, text="", background="#f8f7f3", anchor="w", justify="left",
                                   wraplength=440, foreground="#6b6458")
        self.l_pourquoi.pack(fill="x", padx=10, pady=(6, 0))
        self.l_verdict = tk.Label(self.carte, text="", anchor="w", justify="left", wraplength=440, padx=8, pady=3)
        self.l_verdict.pack(anchor="w", padx=10, pady=(8, 10))
        # « Et si ça échoue ? » : les actions concrètes, seulement pour une étape orange ou rouge
        self.l_conseil = tk.Label(self.carte, text="", background="#fffaf2", anchor="w", justify="left",
                                  wraplength=440, foreground="#3d3a35", padx=8, pady=6)
        self.conseils = {}

        self.zone_signal = tk.Frame(droite, background=FOND)
        self.zone_signal.pack(fill="x", pady=(10, 0))

        bas = tk.Frame(self, background=FOND)
        bas.pack(fill="x", padx=14, pady=(4, 12))
        self.l_synthese = tk.Label(bas, text=_("Bilan en cours… rien n'est écrit sur la disquette."),
                                   background=FOND, anchor="w", font=("TkDefaultFont", 10, "bold"))
        self.l_synthese.pack(side="left", fill="x", expand=True)
        self.b_rapport = Bouton(bas, icone="journal", text=_("Compte rendu détaillé"), command=self._ouvrir_rapport,
                                    state="disabled")
        self.b_rapport.pack(side="right")
        ttk.Button(bas, text=_("Fermer"), command=self.destroy).pack(side="right", padx=(0, 8))
        self.b_simple = Bouton(bas, icone="lecteur", text=_("Mon lecteur est simple face"))
        self.bas = bas
        self._pret = True
        self._placer(parent)

    def _placer(self, parent):
        """Centrée sur GreasED, dans le haut : le journal et la carte du bas restent visibles
        (elle s'ouvrait au coin supérieur gauche de l'écran — constaté le 11/12/2026)."""
        fen = parent.winfo_toplevel()
        self.update_idletasks()
        x = fen.winfo_rootx() + max((fen.winfo_width() - self.winfo_reqwidth()) // 2, 0)
        y = fen.winfo_rooty() + max((fen.winfo_height() - self.winfo_reqheight()) // 5, 0)
        self.geometry(f"+{x}+{y}")

    # -- déroulé -------------------------------------------------------------------------------
    def _changer_format(self):
        d = self.dessin
        d.retournable = self.v_retournable.get() and self.v_format.get() == "5"
        if self.v_format.get() == "5":
            self.c_retournable.state(["!disabled"])
        else:
            self.c_retournable.state(["disabled"])
        d.dessiner(self.v_format.get())
        if self.courante:
            self._montrer(self.courante)
        if self.memoriser is not None and getattr(self, "_pret", False):
            self.memoriser(self.v_format.get(), d.retournable)
            self.l_choix.configure(text=_("Votre choix pour ce lecteur (mémorisé)."))

    def _montrer(self, etape):
        quoi, pourquoi = explications(self.v_format.get())[etape]
        self.l_titre.configure(text=titres()[etape])
        self.l_quoi.configure(text=quoi)
        self.l_pourquoi.configure(text=_("Pourquoi ce test ? ") + pourquoi)
        d = self.dessin
        d.surligner({"reponse": "tete", "vitesse": "index", "course": "tete", "tetes": "tete",
                     "protection": "protection"}[etape])
        d.montrer_tete(etape in ("reponse", "course", "tetes"))

    def debut(self, etape):
        """Une étape commence : symbole « en cours », explication, repère entouré."""
        self.courante = etape
        self.etats[etape] = "cours"
        self._maj_ligne(etape)
        self._montrer(etape)
        self.l_verdict.configure(text=_("En cours…"), background="#f1efe8", foreground="#5f5e5a")
        d = self.dessin
        if etape == "reponse":
            d.ouvrir_volet(False)
            self.after(600, lambda: d.ouvrir_volet(True))
            d.aller(0)
        elif etape == "tetes":
            d.aller(0)
            self.after(500, lambda: d.aller(0.5))
            self.after(1100, lambda: d.aller(1))

    def resultat(self, point):
        """Point du bilan (bilan_lecteur.point_…) : couleur de la ligne et pastille de verdict."""
        etape = point.get("cle")
        if etape not in self.etats:
            return
        self.etats[etape] = point["niveau"]
        self.resumes[etape] = point["resume"]
        self.conseils[etape] = point.get("conseil") or ""
        self._maj_ligne(etape)
        if etape in (self.courante, getattr(self, "_vue", None)):
            self._afficher_verdict(etape)

    def _afficher_verdict(self, etape):
        n = self.etats.get(etape)
        if n in (None, "attente"):
            self.l_verdict.configure(text=_("Pas encore testé."), background="#f1efe8", foreground="#5f5e5a")
        elif n == "cours":
            self.l_verdict.configure(text=_("En cours…"), background="#f1efe8", foreground="#5f5e5a")
        else:
            self.l_verdict.configure(text=self.resumes.get(etape, ""), background=FONDS.get(n, "#f1efe8"),
                                     foreground=COULEURS.get(n, "#5f5e5a"))
        conseil = self.conseils.get(etape) if n in ("alerte", "erreur") else ""
        if conseil:
            self.l_conseil.configure(text=_("Que faire ? ") + conseil)
            self.l_conseil.pack(fill="x", padx=10, pady=(0, 10))
        else:
            self.l_conseil.pack_forget()

    def _revoir(self, etape):
        """Clic sur une étape : son explication, son résultat et, si besoin, quoi faire."""
        if self.courante is not None and self.etats.get(self.courante) == "cours":
            return                                  # pendant le test en cours, on ne le cache pas
        self._vue = etape
        self._montrer(etape)
        self._afficher_verdict(etape)
        for e, (sym, tit, res) in self.lignes.items():
            tit.configure(font=("TkDefaultFont", 10, "underline" if e == etape else "normal"))

    def vitesse(self, rpm):
        self.dessin.tourner(rpm)

    def tete(self, fraction):
        self.dessin.aller(fraction)

    def protection(self, protegee):
        self.dessin.placer_protection(protegee)

    def montrer_signal(self, histos, regs):
        for w in self.zone_signal.winfo_children():
            w.destroy()
        if not histos:
            return
        tk.Label(self.zone_signal, text=_("Régularité du signal lu (durée entre deux transitions magnétiques)"),
                 background=FOND, anchor="w", foreground="#6b6458").pack(fill="x")
        self.signal = SignalFaces(self.zone_signal, fond=FOND, largeur=440, hauteur=75 * max(1, len(histos)))
        self.signal.pack(anchor="w")
        self.signal.afficher(histos, regs)

    def fin(self, niveau, phrase):
        self.dessin.tourner(None)
        self.dessin.surligner(None)
        self.courante = None
        # Et si ça échoue ? La première étape en défaut s'ouvre d'elle-même, avec quoi faire.
        defaut = next((e for e in ETAPES if self.etats.get(e) == "erreur"), None) or \
            next((e for e in ETAPES if self.etats.get(e) == "alerte"), None)
        if defaut:
            self._revoir(defaut)
            phrase += " " + _("Cliquez sur une étape pour revoir son détail.")
        phrase = phrase.replace(_(" ci-dessous"), "")        # ici, les points sont au-dessus
        self.l_synthese.configure(text=phrase, foreground=COULEURS.get(niveau, "#2c2c2a"))
        self.b_rapport.configure(state="normal" if self.rapport else "disabled")

    def proposer_simple_face(self, rappel):
        """Une tête ne lit que du bruit : si le lecteur n'a qu'une tête, un clic le dit à GreasED (retenu
        pour ce lecteur) et le bilan est corrigé aussitôt."""
        def clic():
            self.b_simple.pack_forget()
            rappel()
        self.b_simple.configure(command=clic)
        self.b_simple.pack(side="right", padx=(0, 8))

    def interrompu(self):
        self.dessin.tourner(None)
        self.l_synthese.configure(text=_("Bilan interrompu."), foreground=COULEURS["alerte"])

    def _maj_ligne(self, etape):
        sym, tit, res = self.lignes[etape]
        e = self.etats[etape]
        sym.configure(text=SYMBOLES.get(e, "○"),
                      foreground={"attente": "#b4b2a9", "cours": "#2c2c2a"}.get(e, COULEURS.get(e, "#888780")))
        tit.configure(font=("TkDefaultFont", 10, "bold" if e == "cours" else "normal"))
        res.configure(text=self.resumes.get(etape, ""), foreground=COULEURS.get(e, "#5f5e5a"))

    def _ouvrir_rapport(self):
        if self.rapport:
            self.rapport()

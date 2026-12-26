"""Fenêtre principale de GreasED (Tkinter, bibliothèque standard de Python)."""

from .langue import _, _f
import datetime
import os
import re
import sys
import threading
import time
import zipfile
import tkinter as tk
from tkinter import filedialog, ttk
from . import (accueil, archives, collection, deux_img, duplication, mises_a_jour, nouveautes, rangement,
               VERSION, VERSION_GW_REFERENCE, BUILD, langue, analyse, commandes, execution, formats,
               icone, schemas)
from . import theme as T
from .carte import CarteDisque

from .composants import (ACCENT, Bouton, sans_glyphe, BANDEAU, BORD, CARTE, CONSOLE, COULEURS, CadreDefilant, ChoixDansListe, DANGER,
                         DANGER_SURVOL, Dialogue, ENCRE, FOND, FenetreBilan, GRIS, LATERAL, LATERAL_ACTIF,
                         ICONES_NAVIGATION, ORDRE_NAVIGATION, PAGES, PAGE_ACCUEIL, PAGE_COLLECTION, PAGE_ECRIRE, PAGE_LECTEURS, PAGE_VERIFICATION, TITRE,
                         explication, info, question)
from .pages import lire as pages_lire, ecrire as pages_ecrire, convertir as pages_convertir, appareil as pages_appareil, bilan as pages_bilan, verification as pages_verification, journal as pages_journal


class Application(pages_lire.LectureMixin, pages_ecrire.EcritureMixin, pages_convertir.ConversionMixin, pages_appareil.AppareilMixin, pages_bilan.BilanMixin, pages_verification.VerificationMixin, pages_journal.JournalMixin,
                  duplication.DuplicationMixin, mises_a_jour.MiseAJourMixin, rangement.RangementMixin,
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
        from . import inventaire
        inventaire.uniformiser_noms(self.config)        # marques en majuscules, doublons réunis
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
        self.racine.after(900, self._bilan_maj_installee)     # compte rendu d'une mise à jour installée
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
        b = getattr(self, "_choisir_gw_haut", None)
        if b is not None and hasattr(self, "_cadre_lcd"):
            if niveau == "erreur" and not b.winfo_manager():
                b.pack(side="right", before=self._cadre_lcd)
            elif niveau == "ok":
                b.pack_forget()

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
            lecteur = (code + ": " + self._description_lecteur(l, code)) if l else ""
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
        # seulement cette version (les précédentes rallongeaient la fenêtre au-delà de l'écran, 15/12/2026)
        texte = nouveautes.texte(VERSION, VERSION) or _("Rien de particulier à signaler pour cette version.")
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
        if actif == PAGE_LECTEURS and getattr(self, "_pastille_lecteurs", None):
            self._pastille_lecteurs.destroy()
            self._pastille_lecteurs = None
            self.config["page_lecteurs_vue"] = True
            execution.enregistrer_config(self.config)
        if actif == PAGE_COLLECTION and getattr(self, "_pastille_collection", None):
            self._pastille_collection.destroy()
            self._pastille_collection = None
            self.config["collection_vue"] = True
            execution.enregistrer_config(self.config)
        if actif == PAGE_ECRIRE and hasattr(self, "e_drive") and self.execution is None:
            # en arrivant sur « Écrire » : l'état affiché correspond à la disquette insérée maintenant
            self.racine.after(200, lambda: self._verifier_protection(self.e_drive.get()))
        for i, (ligne, barre, lab) in self.navigation.items():
            sel = i == actif
            fond = LATERAL_ACTIF if sel else LATERAL
            for w in (ligne, lab):
                w.configure(background=fond)
            barre.configure(background=T.ORANGE if sel else LATERAL)
            lab.configure(foreground=T.SUR_ORANGE if sel else T.COQUE_TEXTE,
                          font=(self.police, 11, "bold" if sel and self._gras_nav else "normal"),
                          image=self._icones_nav[i]["actif" if sel else "normal"])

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
        # Raccourci « Choisir gw… » du bandeau : seulement quand gw manque ou ne répond pas. Quand tout va bien,
        # il encombrait chaque écran, en double du bouton de la page Greaseweazle (24/12/2026).
        self._choisir_gw_haut = Bouton(haut, icone="dossier", text=_("Choisir gw…"), style="Sombre.TButton",
                                       command=self.choisir_gw)
        self._choisir_gw_haut.pack(side="right")
        # afficheur LCD : état de l'appareil, lecteur choisi, opération en cours
        cadre_lcd = tk.Frame(haut, background=T.LCD_CADRE, padx=3, pady=3)
        cadre_lcd.pack(side="left", fill="x", expand=True, padx=(22, 16))
        self.lcd = tk.Label(cadre_lcd, text="", font=(self.police_mono, 11, "bold"), anchor="w", padx=12, pady=6)
        self.lcd.pack(fill="x")
        self._cadre_lcd = cadre_lcd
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
        self._icones_nav = {}
        self._gras_nav = True
        for i in ORDRE_NAVIGATION:
            if i is None:
                tk.Frame(lateral, background=T.COQUE_LIGNE, height=1).pack(fill="x", padx=18, pady=6)
                continue
            if isinstance(i, str):              # titre de groupe (0.25)
                tk.Label(lateral, text=i.upper(), font=(P, 7, "bold"), fg=T.COQUE_TEXTE_DISCRET, bg=LATERAL,
                         anchor="w", padx=18).pack(fill="x", pady=(8 if self._pady_nav > 6 else 5, 1))
                continue
            _icone, nom = PAGES[i]
            from . import icones
            self._icones_nav[i] = {etat: tk.PhotoImage(master=lateral, data=donnees)
                                   for etat, donnees in icones.NAVIGATION[ICONES_NAVIGATION[i]].items()}
            ligne = tk.Frame(lateral, background=LATERAL, cursor="hand2")
            ligne.pack(fill="x", pady=1)
            barre = tk.Frame(ligne, background=LATERAL, width=4)
            barre.pack(side="left", fill="y")
            lab = tk.Label(ligne, text="  " + nom, image=self._icones_nav[i]["normal"], compound="left",
                           anchor="w", font=(P, 11),
                           fg=T.COQUE_TEXTE, bg=LATERAL, padx=0, pady=self._pady_nav, cursor="hand2")
            lab.pack(side="left", fill="x", expand=True, padx=(16, 0))
            for w in (ligne, lab):
                w.bind("<Button-1>", lambda e, n=i: self._choisir_page(n))
                w.bind("<Enter>", lambda e, n=i: self._survol(n, True))
                w.bind("<Leave>", lambda e, n=i: self._survol(n, False))
            self.navigation[i] = (ligne, barre, lab)
            # plus de pastille sur Ma collection : nouveauté de la 0.23, et le libellé la rognait (« OUVEA »)
            if i == PAGE_LECTEURS and not self.config.get("page_lecteurs_vue"):
                self._pastille_lecteurs = tk.Label(ligne, text=_("NOUVEAU"), font=(P, 7, "bold"), fg=T.SUR_ORANGE,
                                                   bg=T.ORANGE, padx=3, pady=1)
                self._pastille_lecteurs.pack(side="right", padx=(0, 6), before=lab)
                self._pastille_lecteurs.bind("<Button-1>", lambda e: self._choisir_page(PAGE_LECTEURS))
        # Le libellé de la page choisie passe en gras : « Écrire une disquette » ou « Convertir une image »
        # dépassaient alors des 220 px de la colonne (constaté le 24/12/2026). Libellés collés à droite (la
        # marge de 16 px reste à gauche, alignée sur les titres de groupe) ; si le plus long libellé en gras
        # ne tient toujours pas (autre police), la page choisie reste en maigre, sur son fond orange.
        dispo = 220 - 4 - 16 - 2
        plus_long = 0
        for _ligne, _barre, lab in self.navigation.values():
            lab.configure(font=(P, 11, "bold"))
            plus_long = max(plus_long, lab.winfo_reqwidth())
            lab.configure(font=(P, 11))
        self._gras_nav = plus_long <= dispo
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
        # icône Journal, comme l'entrée « Journal et aide » de la barre (15/12/2026)
        self.bouton_details = Bouton(ligne, icone="journal", text="", width=24, command=self.basculer_details)
        self.bouton_details.pack(side="left", padx=(0, 10))
        ttk.Label(ligne, textvariable=self.var_statut, style="Statut.TLabel").pack(side="left")
        self.bouton_arreter = Bouton(ligne, text=_("■  Arrêter"), command=self.arreter, state="disabled")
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
        self._onglet_lecteurs()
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
            self.bouton_details.configure(text=" " + sans_glyphe(_("▾  Masquer le journal"))[0])
        else:
            self.zone_details.pack_forget()
            self.bouton_details.configure(text=" " + sans_glyphe(_("▸  Journal et carte"))[0])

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
        lab.configure(foreground="white" if dedans else T.COQUE_TEXTE,
                      image=self._icones_nav[index]["survol" if dedans else "normal"])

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

    def double_vitesse(self, code):
        """Résultat mémorisé de « Double vitesse ? » pour ce lecteur, s'il porte toujours le même nom :
        {"300": "L", "360": "H", "rpm": [299.2, 359.0], "date": "17/12/2026", "nom": …}, sinon None."""
        dv = self.config.get("double_vitesse", {}).get(code) if code else None
        if code in getattr(self, "_modele_douteux", {}):
            return None          # le lecteur branché n'est peut-être plus celui qui a été mesuré
        if not dv or dv.get("nom", "") != str(self.config.get("nom_lecteur", {}).get(code) or ""):
            return None
        return dv

    def vitesse_fixe_360(self, code):
        """Lecteur vérifié en 360 tr/min fixe (il ignore la broche 2), s'il porte toujours le même nom."""
        f = self.config.get("vitesse_fixe", {}).get(code) if code else None
        return bool(f) and f.get("nom", "") == str(self.config.get("nom_lecteur", {}).get(code) or "")

    def _densel_effectif(self, code, profil, choisi):
        """Broche 2 choisie par l'utilisateur ; sinon, sur un lecteur à double vitesse, le niveau qui le fait
        tourner à la vitesse du format (2e TEAC FD-55GFR, 17/12/2026 : 360 au repos, 300 broche 2 basse)."""
        if str(choisi or "").strip():
            return choisi
        dv, v = self.double_vitesse(code), formats.vitesse_profil(profil)
        return dv.get(str(v), "") if dv and v else choisi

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
        if l.get("rpm") and code and self.double_vitesse(code) and \
                any(abs(l["rpm"] - v) <= 0.05 * v for v in (300, 360)):
            # la vitesse affichée dépendait du dernier réglage de la broche 2 : « 359 » avec une DD déroutait
            morceaux.append(_("300/360 tr/min"))
        elif l.get("rpm"):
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
        # ⏏ comme l'entrée « Lecteurs » de la barre (⚙ désigne désormais l'appareil Greaseweazle, 15/12/2026)
        from . import icones
        self._icone_entete = tk.PhotoImage(master=entete, data=icones.NAVIGATION["lecteurs"]["normal"])
        engrenage = tk.Label(entete, image=self._icone_entete, bg=LATERAL, cursor="hand2", padx=14)
        engrenage.pack(side="right")
        engrenage.bind("<Button-1>", lambda e: self._choisir_page(PAGE_LECTEURS))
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
            autre = self._doublon_affiche(code)
            if autre:
                # « répond aussi en A » faisait croire à une panne (21/12/2026) : c'est un réglage du lecteur
                m = tk.Label(col, text=_f("répond aussi en {0} (réglage du lecteur, normal)", autre), font=(P, 8),
                             fg=T.COQUE_TEXTE_PALE,
                             bg=fond, anchor="w", cursor="hand2")
                m.pack(fill="x")
                m.bind("<Button-1>", lambda e, c=code: self.racine.after_idle(self._corriger_doublon, c))
            if code in getattr(self, "_modele_douteux", {}):
                tk.Label(col, text=_("⚠ autre lecteur ? Vérifiez « Mes lecteurs »"), font=(P, 8), fg="#f59e0b",
                         bg=fond, anchor="w", wraplength=140, justify="left").pack(fill="x")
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
        # Quand des lecteurs sont trouvés, le bouton « Lecteur pas trouvé ? » était mangé en bas de la colonne
        # (15/12/2026). Il n'apparaît ici que s'il n'y a aucun lecteur ; sinon il est sur la page Lecteurs,
        # étape 2 « Lecteurs branchés », à côté de « Mesurer la vitesse ».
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

    def mes_lecteurs(self, focus=None, fiche=False, inventaire=False, etiquettes=False):
        from . import mes_lecteurs
        if not self.config.get("mes_lecteurs_vu"):
            self.config["mes_lecteurs_vu"] = True
            execution.enregistrer_config(self.config)
            p = getattr(self, "_pastille_lecteurs", None)
            if p is not None and p.winfo_exists():
                p.destroy()
        fen = mes_lecteurs.FenetreMesLecteurs(self, focus=focus, fiche=fiche)
        if inventaire:
            mes_lecteurs.FenetreInventaire(fen)
        if etiquettes:
            fen._etiquettes()

    def _choisir_taille_lecteur(self, code, f):
        formats = self.config.setdefault("format_lecteur", {})
        if f:
            formats[code] = f
        else:
            formats.pop(code, None)
        execution.enregistrer_config(self.config)
        self._afficher_lecteurs()

    def _lien_lecteur_pas_trouve(self, parent, aide=True):
        """Lance « Trouver mon lecteur » depuis la colonne des lecteurs, quand aucun lecteur n'y figure (introuvable
        ailleurs le 6/12/2026 ; mangé en bas de colonne quand il y avait des lecteurs, 15/12/2026)."""
        # Un vrai bouton (un lien gris puis orange passait inaperçu, constaté le 6/12/2026).
        from .composants import image_bouton
        bouton = tk.Label(parent, text="  " + _("Lecteur pas trouvé ?"), image=image_bouton("loupe", parent, pastille=True),
                          compound="left", font=(self.police, 9, "bold"), fg="white",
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
                            "(page Appareil Greaseweazle) peut l'ajouter.", code)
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
        return [(_("Images de disquette"), exts + " *.zip *.2mg"), (_("Archives .zip"), "*.zip"),
                (_("Tous les fichiers"), "*")]

    def _depuis_archive(self, chemin):
        """Un .zip choisi comme image : extraire l'image (en demandant laquelle s'il y en a plusieurs).
        Renvoie le chemin du fichier extrait, le chemin inchangé si ce n'est pas une archive, ou None.
        Une image .2mg (seule ou sortie du .zip) est convertie en copie .po ou .do (deux_img)."""
        if not archives.est_archive(chemin):
            return self._depuis_2mg(chemin)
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
        return self._depuis_2mg(extrait)

    def _depuis_2mg(self, chemin):
        """Image .2mg : copie temporaire .po (ordre ProDOS) ou .do (ordre DOS), que gw sait écrire ; l'original
        n'est pas touché. Autres fichiers : chemin inchangé. None si le .2mg ne peut pas servir."""
        if not deux_img.est_2mg(chemin):
            return chemin
        try:
            copie = deux_img.convertir(chemin)
        except (OSError, deux_img.Erreur2mg) as err:
            info(self.racine, _("Image .2mg inutilisable"), str(err))
            return None
        self.journaliser(_f("Image « {0} » : en-tête .2mg retiré, copie « {1} » utilisée (l'original n'est pas "
                            "modifié).", os.path.basename(chemin), os.path.basename(copie)), "info")
        return copie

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

    # -- Localisation de gw ---------------------------------------------------------------
    def localiser_gw(self):
        self.prefixe, desc = execution.trouver_gw(self.config.get("gw", ""))
        if self.prefixe is None:
            self._etat_gw(_("Greaseweazle introuvable — cliquez sur « Choisir gw… »"), "erreur")
            self.lbl_gw.configure(text=desc)
            self.journaliser(_("Greaseweazle (gw) est introuvable. Voir la page Appareil Greaseweazle."), "erreur")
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
    def executer(self, args, titre, apres=None, reessai_index=False):
        """reessai_index : sur « No Index » avant toute piste traitée, une remise à zéro et un second essai, sans
        fenêtre d'erreur (le disque n'avait pas fini de prendre sa vitesse : TEAC FD-55GFR, 21/12/2026, juste
        après un effacement complet ou une écriture, une fois sur trois)."""
        self._reessai_index = (args, titre, apres) if reessai_index else None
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
                                       "« Réinitialiser » l'appareil (page Appareil Greaseweazle)."),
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
        reessai, self._reessai_index = getattr(self, "_reessai_index", None), None
        if reessai and echec and not self._dernier_arret and analyse.no_index_avant_toute_piste(sortie):
            args_r, titre_r, apres_r = reessai
            self.journaliser(_("« No Index » avant la première piste : le disque n'avait sans doute pas fini de "
                               "prendre sa vitesse. Rien n'a été lu ni écrit ; GreasED réinitialise le "
                               "Greaseweazle et recommence une fois."), "alerte")
            self._muet = False
            self.racine.after(300, lambda: self.executer(
                commandes.reset(self.prefixe, self.var_device.get()), _("Réinitialisation de l'appareil"),
                apres=lambda c, s: self.executer(args_r, titre_r + _(" (nouvel essai)"), apres=apres_r)))
            return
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
            rien = analyse.absence_de_secteurs(sortie)
            if rien and not decale:
                motif = "⚠ " + analyse.texte_absence_de_secteurs(rien)
                self.journaliser(_("Aucun signal : le lecteur n'envoie rien.") if rien == "muet" else
                                 _("Signal présent, mais aucun secteur reconnu : format à vérifier d'abord."), "alerte")
            elif decale:
                # le diagnostic précis remplace les causes génériques (disquette abîmée, têtes sales…)
                motif = "⚠ " + _("Mauvais pas de tête") + "\n" + analyse.texte_pas_de_tete_decale(decale[0])
                self.journaliser(analyse.texte_pas_de_tete_decale(decale[0]), "alerte")
            elif motif:
                self.journaliser(_("Secteurs manquants regroupés : protection anti-copie ou zone abîmée (voir le rapport)."), "alerte")
            # pendant une duplication, l'assistant pose lui-même la question (relire ou copier quand même)
            # pendant un redécodage (plusieurs essais), le résumé final suffit : pas une fenêtre par essai
            if not getattr(self, "_silencieux", False) and not getattr(self, "_dup", None) \
                    and not getattr(self, "_redecodage", None):
                Dialogue(self.racine, _f('{0} — lecture incomplète', self._titre),
                         _f("Le fichier a été créé, mais {0} : leur contenu manque dans l'image.\n\nLes pistes en orange ou en rouge sur la vue disquette, en bas à droite, sont celles qui posent problème ; survolez-les pour le détail.\n\n", detail)
                         + (motif + "\n\n" if motif else
                            "\n\n".join(analyse.texte_fiche(f) for f in fiches)), hauteur=16)
        else:
            self.barre["value"] = 1000
            muet = ex and self._action(ex.args) == "read" and "(0 flux in" in (sortie or "")
            if muet:
                # gw n'a pas échoué, mais la tête n'a rien lu : « ✔ succès » sous « aucun signal lu » prêtait à
                # confusion (Shugart SA400 d'Emmanuel, 17/12/2026)
                self.var_statut.set(_f('{0} : terminé, mais aucun signal lu.', self._titre))
                self.journaliser(_("⚠ Commande terminée, mais la tête n'a lu aucun signal sur au moins une piste."),
                                 "alerte")
            else:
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

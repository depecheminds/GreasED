"""Vue « disquette » : chaque face est un disque, chaque piste un anneau.

Les anneaux se colorent au fil de l'opération ; un bras de lecture suit la piste en
cours et un repère tourne au centre tant que l'opération dure (la rotation est
symbolique). Au survol, une info-bulle donne le détail de la piste.

Pendant l'opération, gw indique seulement combien de secteurs de chaque piste ont été lus :
l'anneau est alors coloré en entier. À la fin d'une lecture ou d'une conversion décodée, gw
affiche la grille secteur par secteur (analyse.grille_secteurs) : chaque anneau est alors
découpé en ses secteurs. Ils sont dessinés dans l'ordre de leur numéro, ce qui approche leur
place réelle sans la reproduire exactement (décalage et entrelacement varient selon le format).

Le centre du disque imite la disquette choisie : 5¼" (grand trou renforcé et trou d'index),
3½" (moyeu métallique) ou 3" (petit moyeu clair).
"""

from .langue import _, _f
import math
import time
import tkinter as tk

FOND = "#0b1220"
ATTENTE = "#3a3129"           # piste pas encore lue : surface magnétique un peu plus claire
SURFACE = "#2a231e"           # couche magnétique (brun sombre) entre les pistes
COULEURS = {"ok": "#22c55e", "relue": "#eab308", "partiel": "#eab308", "incomplet": "#f97316",
            "echec": "#ef4444", "fait": "#60a5fa"}
LIBELLES = (("ok", _("lue")), ("relue", _("relue")), ("incomplet", _("incomplète")), ("echec", _("illisible")),
            ("fait", _("écrite")))
TEXTE = "#94a3b8"
TETE = "#a5b4fc"


class CarteDisque(tk.Canvas):
    LARGEUR, HAUTEUR = 430, 214
    R_EXT, R_INT = 86, 24

    def __init__(self, parent):
        super().__init__(parent, width=self.LARGEUR, height=self.HAUTEUR, background=FOND,
                         highlightthickness=0)
        self.taille = "3½"      # « 3½ », « 5¼ » ou « 3 » : dessin du centre
        self.test = None        # mode test (outils de dépannage) : {"rpm", "mesures", "piste", "cible"}
        self.grille = {}        # (c, h) -> [True/False par secteur], après une opération décodée
        self.secteurs = {}      # (c, h) -> ids des arcs de secteurs
        self.anneaux = {}       # (c, h) -> id de l'anneau
        self.renforts = {}      # (c, h) -> id du trait épais (pistes difficiles / en échec)
        self.details = {}       # (c, h) -> texte de l'info-bulle
        self.etats = {}
        self.centres = {}       # h -> (x, y)
        self.cyl_max, self.faces = 79, [0, 1]
        self.r_ext, self.r_int = self.R_EXT, self.R_INT
        self.avec_grille = True     # opérations : disque + grille pistes × secteurs ; outils : disques seuls
        self.blocs = {}             # h -> (x0, y0, x1, y1) de la grille de cette face
        self.colonnes = {}          # (c, h) -> ids des cases de la grille
        self.courante = None
        self._angle = 0
        self._anime = None
        self._bulle = []
        self.bind("<Motion>", self._survol)
        self.bind("<Leave>", lambda e: self._effacer_bulle())
        self.dessiner_vide(_("La vue disquette s'anime pendant les opérations."))

    # -- largeur suivant la fenêtre -------------------------------------------------------
    def redimensionner(self, largeur):
        """Élargit (ou rétrécit) la vue : la grille pistes × secteurs prend la place gagnée.
        L'état de l'opération en cours est redessiné à l'identique."""
        largeur = max(int(largeur), CarteDisque.LARGEUR)
        if largeur == self.LARGEUR:
            return
        self.LARGEUR = largeur
        self.configure(width=largeur)
        if self.test is not None:
            return      # outil en cours : la nouvelle largeur servira au prochain dessin
        if not self.anneaux:
            self.dessiner_vide(self._texte_vide)
            return
        etats, details, grille = dict(self.etats), dict(self.details), dict(self.grille)
        courante, animee = self.courante, self._anime is not None
        self.preparer(self.cyl_max, self.faces)
        for (c, h), e in etats.items():
            self.marquer(c, h, e, details.get((c, h)))
        if grille:
            self.afficher_secteurs(grille)
        if not animee:
            self.terminer()
        elif courante:
            self.courante = courante
            for h in self.centres:
                self._placer_tete(h, courante[0])

    # -- géométrie ---------------------------------------------------------------
    def _pas(self):
        return (self.r_ext - self.r_int) / (self._pistes() + 1)

    def _pistes(self):
        """Dernière piste DESSINÉE : celle du disque réel, pas seulement de la lecture en cours. Une
        vérification qui ne lit que la piste 0 peignait tout le disque en vert (11/12/2026)."""
        return getattr(self, "pistes_dessin", None) or self.cyl_max

    def _dessiner_surface(self, x, y):
        """Disque magnétique : bord sombre, oxyde en bandes concentriques, reflet, limite intérieure."""
        re_, ri = self.r_ext, self.r_int
        self.create_oval(x - re_ - 4, y - re_ - 4, x + re_ + 4, y + re_ + 4, fill="#151210", outline="#3a332c")
        bandes = 6
        for k in range(bandes):
            rr = re_ + 1 - k * (re_ - ri + 3) / bandes
            self.create_oval(x - rr, y - rr, x + rr, y + rr, outline="",
                             fill="#3b2e25" if k % 2 == 0 else "#35291f")
        # reflet « brossé » : fins arcs concentriques plus clairs, deux secteurs opposés (lumière en haut à gauche)
        pas_reflet = max((re_ - ri) / 12, 2)
        rr = ri + 4
        while rr < re_ - 1:
            for debut, coul in ((105, "#4b3b2f"), (285, "#44352a")):
                self.create_arc(x - rr, y - rr, x + rr, y + rr, start=debut, extent=55, style="arc",
                                outline=coul, width=1)
            self.create_arc(x - rr, y - rr, x + rr, y + rr, start=120, extent=22, style="arc",
                            outline="#5b493b", width=1)
            rr += pas_reflet
        self.create_oval(x - ri + 2, y - ri + 2, x + ri - 2, y + ri - 2, fill="#1c1714", outline="#2a231e")

    def _rayon(self, c):
        return self.r_ext - (c + 0.5) * self._pas()

    # -- dessin ---------------------------------------------------------------------
    def dessiner_vide(self, texte):
        self.arreter_animation()
        self.delete("all")
        self.anneaux, self.renforts, self.details, self.etats, self.centres = {}, {}, {}, {}, {}
        self.courante = None
        self._texte_vide = texte
        self.create_text(self.LARGEUR // 2, self.HAUTEUR // 2, text=texte, fill="#64748b",
                         font=("TkDefaultFont", 9))

    def definir_taille(self, taille):
        self.taille = taille if taille in ("3½", "5¼", "3") else "3½"

    def _dessiner_centre(self, x, y):
        """Centre de la disquette selon sa taille (sous le repère tournant)."""
        r = self.r_int - 2
        def rond(rr, **k):
            return self.create_oval(x - rr, y - rr, x + rr, y + rr, **k)
        if self.taille == "5¼":
            rond(r, fill="#1c1917", outline="")
            rond(r - 1, fill="", outline="#a8a29e", width=3)
            rond(r - 5, fill=FOND, outline="#57534e")
            ix, iy = x, y - r - 1
            self.create_oval(ix - 2.5, iy - 2.5, ix + 2.5, iy + 2.5, fill=FOND, outline="#78716c")
        elif self.taille == "3":
            rond(r, fill=FOND, outline="#374151")
            rond(r - 4, fill="#d6d3d1", outline="#a8a29e")
            rond(r - 8, fill="#e7e5e4", outline="")
            rond(3, fill=FOND, outline="")
            self.create_oval(x + 7, y - 2, x + 11, y + 2, fill=FOND, outline="")
        else:
            rond(r, fill="#9ca3af", outline="#6b7280")
            rond(r - 2, fill="#d1d5db", outline="")
            rond(r - 7, fill="#e5e7eb", outline="#9ca3af")
            self.create_rectangle(x - 4, y - 4, x + 4, y + 4, fill=FOND, outline="")
            self.create_rectangle(x + 6, y - 2, x + 13, y + 7, fill=FOND, outline="")

    def preparer(self, cyl_max, faces, grille=None):
        """Dessine les disques (et, pour une opération, la grille pistes × secteurs à côté).
        grille=None garde la disposition en cours (agrandissement pendant l'opération)."""
        self.delete("all")
        if grille is not None:
            self.avec_grille = grille
        self.test = None
        self.grille, self.secteurs, self.colonnes, self.blocs = {}, {}, {}, {}
        self.anneaux, self.renforts, self.details, self.etats = {}, {}, {}, {}
        self.cyl_max, self.faces = cyl_max, list(faces)
        # disque entier dessiné : 80 pistes par défaut, 40 pour un format court ; la lecture en allume une partie
        self.pistes_dessin = 79 if cyl_max == 0 else max(cyl_max, 39) if cyl_max <= 42 else max(cyl_max, 79)
        self.courante = None
        n = len(self.faces)
        bas = self.HAUTEUR - 20                     # au-dessus de la légende
        if not self.avec_grille:
            self.r_ext, self.r_int = self.R_EXT, self.R_INT
            y = 8 + self.r_ext
            centres = [(self.LARGEUR // 2, y)] if n == 1 else [(self.LARGEUR // 4 + 8, y),
                                                             (3 * self.LARGEUR // 4 - 8, y)]
        elif n == 1:
            self.r_ext, self.r_int = 80, 20
            centres = [(14 + self.r_ext, 6 + self.r_ext)]
            self.blocs = {self.faces[0]: (196, 22, self.LARGEUR - 8, bas - 14)}
        else:
            self.r_ext, self.r_int = 38, 10
            centres = [(12 + self.r_ext, 4 + self.r_ext), (12 + self.r_ext, 3 * self.r_ext + 20)]
            haut = (bas - 14 - 22 - 16) / 2
            self.blocs = {self.faces[0]: (112, 22, self.LARGEUR - 8, 22 + haut),
                          self.faces[1]: (112, 22 + haut + 16, self.LARGEUR - 8, bas - 14)}
        pas = self._pas()
        for (x, y), h in zip(centres, self.faces):
            self.centres[h] = (x, y)
            # le disque réel ; les pistes, invisibles tant qu'elles ne sont pas lues, s'allument une à une
            self._dessiner_surface(x, y)
            for c in range(cyl_max + 1):
                r = self._rayon(c)
                self.anneaux[(c, h)] = self.create_oval(x - r, y - r, x + r, y + r, outline="",
                                                        width=max(pas * (0.72 if pas >= 1.6 else 1.0), 1))
            self._dessiner_centre(x, y)
            if self.avec_grille:
                self.create_text(x, y + self.r_ext + 9, text=_f('Face {0}', h), fill=TEXTE,
                                 font=("TkDefaultFont", 8))
            else:
                self.create_text(x, y + self.r_ext + 12, text=_f('Face {0}', h), fill=TEXTE,
                                 font=("TkDefaultFont", 8))
            self.create_line(0, 0, 0, 0, fill="#334155", width=3, tags=(f"repere{h}",))
            self.create_line(x + self.r_ext + 10, y, x + self.r_ext + 10, y, fill="#cbd5e1", width=3,
                             capstyle="round", tags=(f"bras{h}",))
            self.create_oval(0, 0, 0, 0, fill=TETE, outline="", tags=(f"tete{h}",))
            self._placer_tete(h, None)
        for h, (x0, y0, x1, y1) in self.blocs.items():
            self._dessiner_bloc(h, x0, y0, x1, y1)
        x = 12
        for etat, lib in LIBELLES:
            self.create_rectangle(x, self.HAUTEUR - 13, x + 8, self.HAUTEUR - 5, fill=COULEURS[etat], width=0)
            t = self.create_text(x + 12, self.HAUTEUR - 9, text=lib, anchor="w", fill=TEXTE,
                                 font=("TkDefaultFont", 8))
            x = self.bbox(t)[2] + 12
        self._dessiner_repere()
        self.demarrer_animation()

    # -- grille pistes × secteurs -------------------------------------------------------------
    def _colonne(self, h, c):
        x0, y0, x1, y1 = self.blocs[h]
        l = (x1 - x0) / max(self.cyl_max + 1, 40)      # une seule piste lue : pas un énorme rectangle
        return x0 + c * l, y0, x0 + (c + 1) * l, y1

    def _dessiner_bloc(self, h, x0, y0, x1, y1):
        """Grille d'une face : une colonne par piste (bord à gauche, centre à droite), une case par secteur
        dès que gw donne le détail. Beaucoup plus lisible que les anneaux quand il y a 80 pistes."""
        self.create_rectangle(x0 - 2, y0 - 2, x1 + 2, y1 + 2, fill="#111827", outline="#1f2937")
        self.create_text(x0, y0 - 9, anchor="w", fill=TEXTE, font=("TkDefaultFont", 8),
                         text=_f("Face {0} — pistes →, secteurs ↓", h)
                         if len(self.blocs) == 1 else _f("Face {0}", h))
        for c in range(self.cyl_max + 1):
            cx0, cy0, cx1, cy1 = self._colonne(h, c)
            marge = 0.6 if cx1 - cx0 >= 3 else 0
            self.colonnes[(c, h)] = [self.create_rectangle(cx0 + marge, cy0, cx1 - marge, cy1, fill=ATTENTE,
                                                           width=0)]
        # repères de pistes sous la dernière grille
        if h == self.faces[-1]:
            pas = 10 if self.cyl_max >= 30 else 5
            for c in range(0, self.cyl_max + 1, pas):
                cx0, _y, cx1, _y2 = self._colonne(h, c)
                self.create_text((cx0 + cx1) / 2, y1 + 8, text=str(c), fill="#64748b", font=("TkDefaultFont", 7))
        self.create_polygon(0, 0, 0, 0, 0, 0, fill=TETE, outline="", tags=(f"curseur{h}",))

    def _placer_curseur(self, h, c):
        if h not in self.blocs:
            return
        if c is None:
            self.coords(f"curseur{h}", 0, 0, 0, 0, 0, 0)
            return
        cx0, cy0, cx1, _cy1 = self._colonne(h, c)
        m = (cx0 + cx1) / 2
        self.coords(f"curseur{h}", m - 4, cy0 - 7, m + 4, cy0 - 7, m, cy0 - 2)

    def _placer_tete(self, h, c):
        x, y = self.centres[h]
        r = self.r_ext + 10 if c is None else self._rayon(c)
        self.coords(f"bras{h}", x + self.r_ext + 10, y, x + r, y)
        self.coords(f"tete{h}", x + r - 4, y - 4, x + r + 4, y + 4)
        actif = c is not None and self.courante is not None and self.courante[1] == h
        self.itemconfigure(f"tete{h}", fill=TETE if actif else "#475569")
        self._placer_curseur(h, c)

    def _dessiner_repere(self):
        a = math.radians(self._angle)
        for h, (x, y) in self.centres.items():
            r1, r2 = self.r_int - 6, self.r_int - 14
            self.coords(f"repere{h}", x + r1 * math.cos(a), y + r1 * math.sin(a),
                        x + r2 * math.cos(a), y + r2 * math.sin(a))

    # -- animation ---------------------------------------------------------------
    def demarrer_animation(self):
        if self._anime is None:
            self._tourner()

    def _tourner(self):
        if self.test is not None:
            rpm = self.test["rpm"]
            if rpm:
                # 300 tr/min = 5 tours par seconde : ralenti 8 fois pour rester lisible. Temps réellement
                # écoulé et non 60 ms supposées : sous Windows la minuterie est moins précise (12/12/2026).
                maintenant = time.monotonic()
                ecoule = min(maintenant - (getattr(self, "_dernier_tic", None) or maintenant - 0.06), 0.25)
                self._dernier_tic = maintenant
                avant = self._angle
                self._angle = (self._angle + rpm / 60 * 360 * ecoule / 8) % 360
                # un éclair à chaque tour du disque animé : gw rpm envoie souvent ses mesures d'un coup, à la
                # fin, et les éclairs liés aux mesures passaient inaperçus (« aucun point jaune », 13/12/2026)
                # l'éclair est dessiné en haut du moyeu (angle 270° à l'écran) : il part quand le repère y passe,
                # pas à 0° (le trait était « complètement ailleurs », 13/12/2026)
                parcouru = (self._angle - avant) % 360
                if (270 - avant) % 360 < parcouru:
                    self._eclair()
            self._animer_tete()
        else:
            self._angle = (self._angle + 30) % 360
        self._dessiner_repere()
        self._anime = self.after(60, self._tourner)

    def arreter_animation(self):
        if self._anime is not None:
            self.after_cancel(self._anime)
            self._anime = None

    def terminer(self):
        """Fin d'opération : le disque s'arrête et les bras reviennent au repos (sauf en mode test,
        où la tête reste là où on l'a envoyée entre deux commandes)."""
        if self.test is not None:
            return
        self.arreter_animation()
        self.courante = None
        for h in self.centres:
            self._placer_tete(h, None)

    # -- mode test : vitesse et position de la tête en direct -------------------------------
    def mode_test(self, cyl_max, faces=(0,), titre=""):
        """Prépare la vue pour un outil de dépannage : à gauche la vitesse et sa courbe, au centre le disque
        (la tête sur son rail, la piste visée allumée), à droite une règle des pistes qui utilise la largeur.
        La rotation suit les vitesses mesurées ; la tête montre la piste DEMANDÉE par GreasED (gw ne renvoie
        pas sa position réelle). Redessiné le 11/12/2026 : 80 anneaux fins sur fond brun, « pas attrayant »."""
        self.arreter_animation()
        self.delete("all")
        self.grille, self.secteurs, self.colonnes, self.blocs = {}, {}, {}, {}
        self.anneaux, self.renforts, self.details, self.etats, self.centres = {}, {}, {}, {}, {}
        # avec_grille reste vrai : une lecture lancée ensuite par l'outil (test de surface du bilan) s'affiche
        # en grille pistes × secteurs, pas en anneaux pleins (deux disques tout verts, 11/12/2026).
        self.cyl_max, self.faces, self.avec_grille, self.courante = cyl_max, [0], True, None
        self.pistes_dessin = cyl_max
        self.test = {"rpm": None, "mesures": [], "piste": 0.0, "cible": 0, "titre": titre, "etat": None,
                     "vu": None, "regle": None, "courbe": None}
        W, H = self.LARGEUR, self.HAUTEUR
        large = W >= 700
        gauche = 270 if large else 150
        # -- à gauche : titre, vitesse, courbe, explication
        self.create_text(16, 14, anchor="nw", fill="#e2e8f0", font=("TkDefaultFont", 10, "bold"), text=titre,
                         tags=("t_titre",))
        self.create_text(16, 36, anchor="nw", fill="#f8fafc", font=("TkDefaultFont", 22 if large else 16, "bold"),
                         text="", tags=("t_rpm",))
        cx0, cy0, cx1, cy1 = 16, 82, gauche - 16, 122
        self.create_rectangle(cx0, cy0, cx1, cy1, fill="#0f172a", outline="#1e293b")
        self.create_line(cx0, (cy0 + cy1) / 2, cx1, (cy0 + cy1) / 2, fill="#334155", dash=(3, 3))
        self.create_line(0, 0, 0, 0, fill="#22c55e", width=2, tags=("t_courbe",), smooth=True)
        self.test["courbe"] = (cx0, cy0, cx1, cy1)
        self.create_text(16, 132, anchor="nw", fill=TEXTE, font=("TkDefaultFont", 9), width=gauche - 28,
                         tags=("t_tete",), text="")
        # -- au centre : le disque
        r = min(90, (H - 20) // 2)
        x, y = gauche + r + 24, H // 2
        self.centres[0] = (x, y)
        self.r_ext, self.r_int = r - 6, max(18, int(r * 0.30))
        self._dessiner_surface(x, y)                  # même disque que pendant les lectures
        for c in (0, cyl_max):                       # limites de la zone des pistes
            rr = self._rayon(c)
            self.create_oval(x - rr, y - rr, x + rr, y + rr, outline="#57534e", dash=(2, 4))
        self.create_oval(0, 0, 0, 0, outline=TETE, width=3, tags=("t_piste",))
        self._dessiner_centre(x, y)
        self.create_line(0, 0, 0, 0, fill="#334155", width=3, tags=("repere0",))
        self.create_line(x + self.r_int, y, x + r + 26, y, fill="#475569", width=2)          # le rail
        self.create_line(x + r + 26, y, x + r + 26, y, fill="#cbd5e1", width=3, capstyle="round", tags=("bras0",))
        self.create_rectangle(0, 0, 0, 0, fill=TETE, outline="#e0e7ff", tags=("tete0",))
        # -- à droite : la règle des pistes, si la place le permet
        rx0, rx1 = x + r + 60, W - 28
        if rx1 - rx0 >= 200:
            ry = y + 6
            self.create_text(rx0, ry - 52, anchor="w", fill="#e2e8f0", font=("TkDefaultFont", 9, "bold"),
                             text=_("Position de la tête"))
            self.create_text(rx0, ry + 40, anchor="w", fill=TEXTE, font=("TkDefaultFont", 8), text=_("← bord"))
            self.create_text(rx1, ry + 40, anchor="e", fill=TEXTE, font=("TkDefaultFont", 8), text=_("centre →"))
            self.create_rectangle(rx0, ry - 9, rx1, ry + 9, fill="#111827", outline="#334155")
            self.create_rectangle(rx0, ry - 9, rx0, ry + 9, fill="#1e3a8a", outline="", tags=("t_parcours",))
            pas = 10 if cyl_max >= 30 else 5
            for c in range(0, cyl_max + 1, pas):
                xx = rx0 + (rx1 - rx0) * c / max(cyl_max, 1)
                self.create_line(xx, ry + 9, xx, ry + 14, fill="#475569")
                self.create_text(xx, ry + 24, text=str(c), fill="#64748b", font=("TkDefaultFont", 8))
            self.create_line(0, 0, 0, 0, fill=TETE, width=3, tags=("t_marque",))
            self.create_text(0, 0, text="", fill="#f8fafc", font=("TkDefaultFont", 9, "bold"), tags=("t_num",))
            self.test["regle"] = (rx0, rx1, ry)
        self.demarrer_animation()
        self._animer_tete()

    def mesure_vitesse(self, rpm):
        """Une mesure de gw rpm : la rotation suit, le trou d'index s'allume, la courbe s'allonge."""
        if self.test is None:
            return
        self.test["rpm"] = rpm
        self.test["mesures"] = (self.test["mesures"] + [rpm])[-30:]
        self.test["eclairs"] = self.test.get("eclairs", 0) + 1
        if self._anime is None:
            self._eclair()
        self._maj_textes_test()

    def _eclair(self):
        """Éclair du trou d'index (le capteur du lecteur est fixe : l'éclair aussi) ; un seul à la fois, au
        premier plan et assez long pour être vu."""
        self.delete("eclair")
        for h, (x, y) in self.centres.items():
            r = self.r_int - 2
            self.create_oval(x - 4, y - r - 5, x + 4, y - r + 3, fill="#fde047", outline="",
                             tags=("eclair",))
        self.tag_raise("eclair")
        self.after(350, lambda: self.delete("eclair"))

    def etat_tete(self):
        """Position de la tête (0 = piste 0, 1 = dernière piste), angle du disque et nombre d'éclairs
        d'index : la fenêtre du bilan en direct se cale dessus. None hors mode test."""
        t = self.test
        if t is None:
            return None
        return {"fraction": max(0.0, min(1.0, t["piste"] / max(self.cyl_max, 1))),
                "angle": self._angle if t.get("rpm") else None, "eclairs": t.get("eclairs", 0)}

    def aller_a(self, cyl, delai_ms=0, ms_par_piste=3.0):
        """La tête part vers la piste demandée. delai_ms : temps avant que le lecteur ne bouge vraiment
        (démarrage de gw) ; ms_par_piste : délai de pas réglé dans l'appareil (3 ms par défaut). Le
        dessin suit ainsi le bruit du lecteur au lieu de le devancer."""
        if self.test is None:
            return
        if self.test.get("depart"):
            self.after_cancel(self.test["depart"])
        self.test["depart"] = None
        self.test["etat"] = None
        self.test["vitesse"] = max(0.5, 60.0 / max(ms_par_piste, 0.1))   # pistes par image (60 ms)

        def partir():
            if self.test is not None:
                self.test["depart"] = None
                self.test["cible"] = max(0, min(cyl, self.cyl_max))
        if delai_ms > 0:
            self.test["depart"] = self.after(int(delai_ms), partir)
        else:
            partir()
        self.demarrer_animation()

    def resultat_tete(self, ok):
        """Couleur de la tête après une demande : verte si le capteur a confirmé, rouge sinon."""
        if self.test is not None:
            self.test["etat"] = ok
            self._animer_tete()

    def fin_test(self):
        self.delete("eclair")
        if self.test is not None:
            self.test["rpm"] = None
            self.arreter_animation()

    def _animer_tete(self):
        t = self.test
        ecart = t["cible"] - t["piste"]
        if abs(ecart) > 0.01:
            v = t.get("vitesse", 3.0)
            t["piste"] += max(-v, min(v, ecart))
        p = min(max(t["piste"], 0), self.cyl_max)
        couleur = {True: "#22c55e", False: "#ef4444"}.get(t["etat"], TETE)
        for h, (x, y) in self.centres.items():
            r = self._rayon(p)
            self.coords(f"bras{h}", x + self.r_ext + 32, y, x + r + 5, y)
            self.coords(f"tete{h}", x + r - 5, y - 8, x + r + 5, y + 8)
            self.itemconfigure(f"tete{h}", fill=couleur)
            self.coords("t_piste", x - r, y - r, x + r, y + r)
            self.itemconfigure("t_piste", outline=couleur)
        if t.get("regle"):
            rx0, rx1, ry = t["regle"]
            vu = t["vu"] or [p, p]
            vu = t["vu"] = [min(vu[0], p), max(vu[1], p)]
            echelle = (rx1 - rx0) / max(self.cyl_max, 1)
            self.coords("t_parcours", rx0 + vu[0] * echelle, ry - 9, rx0 + vu[1] * echelle, ry + 9)
            mx = rx0 + p * echelle
            self.coords("t_marque", mx, ry - 14, mx, ry + 14)
            self.itemconfigure("t_marque", fill=couleur)
            self.coords("t_num", min(max(mx, rx0 + 24), rx1 - 24), ry - 26)
            self.itemconfigure("t_num", text=_f("piste {0}", round(p)))
        self._maj_textes_test()

    def _maj_textes_test(self):
        t = self.test
        if t is None:
            return
        if t["rpm"]:
            from . import langue
            self.itemconfigure("t_rpm", text=langue.nombre(t["rpm"], 1) + " " + _("tr/min"))
            m = t["mesures"]
            if len(m) > 1:
                pts = []
                cx0, cy0, cx1, cy1 = t.get("courbe") or (10, 50, 160, 74)
                demi = (cy1 - cy0) / 2 - 3
                pas_x = (cx1 - cx0 - 8) / 29
                for k, v in enumerate(m):
                    ecart = (v - 300 if v < 330 else v - 360) / 6          # ±6 tr/min = pleine hauteur
                    pts += [cx0 + 4 + k * pas_x, (cy0 + cy1) / 2 - max(-1, min(1, ecart)) * demi]
                self.coords("t_courbe", *pts)
                ecart = max(m) - min(m)
                self.itemconfigure("t_courbe", fill="#22c55e" if ecart < 3 else "#f97316")
        if t["rpm"]:
            # mesure de vitesse : la tête ne bouge pas, on explique plutôt l'éclair jaune
            # pendant les deux mesures de la double vitesse, la légende remplace l'explication du point jaune
            # (les deux ensemble débordaient sous le chiffre)
            self.itemconfigure("t_tete", text=t.get("legende") or
                               _("Point jaune : le trou d'index passe devant le capteur, une fois par tour "
                                 "(au ralenti)."))
        else:
            self.itemconfigure("t_tete", text=_f('Tête : piste {0} (position demandée)', round(t["piste"])))

    # -- données -----------------------------------------------------------------------
    def marquer(self, c, h, etat, detail=None):
        if (c, h) not in self.anneaux:
            if c > self.cyl_max or h not in self.faces:
                anciens = (dict(self.etats), dict(self.details))
                self.preparer(max(c, self.cyl_max), sorted(set(self.faces) | {h}))
                for (cc, hh), e in anciens[0].items():
                    self.marquer(cc, hh, e, anciens[1].get((cc, hh)))
            else:
                return
        self.etats[(c, h)] = etat
        if detail:
            self.details[(c, h)] = detail
        self.itemconfigure(self.anneaux[(c, h)], outline=COULEURS[etat])
        for i in self.colonnes.get((c, h), ()):
            self.itemconfigure(i, fill=COULEURS[etat])
        # Les pistes à problème sont soulignées d'un trait plus épais, pour rester visibles.
        if (c, h) in self.renforts:
            self.delete(self.renforts.pop((c, h)))
        if etat in ("incomplet", "echec"):
            x, y = self.centres[h]
            r = self._rayon(c)
            epais = min(2.5, max(self._pas() * 2.2, 1.2))      # petits disques : trait fin, sinon tout est rouge
            self.renforts[(c, h)] = self.create_oval(x - r, y - r, x + r, y + r, outline=COULEURS[etat], width=epais)
            for tag in (f"bras{h}", f"tete{h}"):
                self.tag_raise(tag)
        self.courante = (c, h)
        for hh in self.centres:
            self._placer_tete(hh, c)

    def afficher_secteurs(self, grille):
        """Découpe chaque anneau en ses secteurs (vert = trouvé, rouge = manquant)."""
        self.grille = dict(grille)
        for ids in self.secteurs.values():
            for i in ids:
                self.delete(i)
        self.secteurs = {}
        ecart = 2.0
        for (c, h), secteurs in self.grille.items():
            if (c, h) not in self.anneaux or not secteurs:
                continue
            x, y = self.centres[h]
            r = self._rayon(c)
            epaisseur = max(self._pas() * (0.72 if self._pas() >= 1.6 else 1.0), 1)
            self.itemconfigure(self.anneaux[(c, h)], outline="")
            if (c, h) in self.renforts:
                self.delete(self.renforts.pop((c, h)))
            n = len(secteurs)
            part = 360.0 / n
            bon = COULEURS["relue"] if self.etats.get((c, h)) == "relue" else COULEURS["ok"]
            ids = []
            for k, trouve in enumerate(secteurs):
                debut = 90 - (k + 1) * part + ecart / 2
                ids.append(self.create_arc(x - r, y - r, x + r, y + r, start=debut, extent=part - ecart,
                                           style="arc", outline=bon, width=epaisseur))
                if not trouve:
                    # Trait épais au-dessus des pistes voisines : un secteur manquant doit sauter aux yeux.
                    ids.append(self.create_arc(x - r, y - r, x + r, y + r, start=debut, extent=part - ecart,
                                               style="arc", outline=COULEURS["echec"], width=4,
                                               tags=("manquant",)))
            self.secteurs[(c, h)] = ids
            if (c, h) in self.colonnes:
                for i in self.colonnes[(c, h)]:
                    self.delete(i)
                cx0, cy0, cx1, cy1 = self._colonne(h, c)
                marge = 0.6 if cx1 - cx0 >= 3 else 0
                hc = (cy1 - cy0) / n
                self.colonnes[(c, h)] = [
                    self.create_rectangle(cx0 + marge, cy0 + k * hc + (0.6 if hc >= 4 else 0), cx1 - marge,
                                          cy0 + (k + 1) * hc, width=0, fill=bon if trouve else COULEURS["echec"])
                    for k, trouve in enumerate(secteurs)]
        self.tag_raise("manquant")
        for h in self.centres:
            for tag in (f"repere{h}", f"bras{h}", f"tete{h}"):
                self.tag_raise(tag)

    def tout_verifie(self):
        for cle, etat in list(self.etats.items()):
            if etat == "fait":
                self.marquer(*cle, "ok", self.details.get(cle))

    # -- info-bulle --------------------------------------------------------------------
    def _effacer_bulle(self):
        for i in self._bulle:
            self.delete(i)
        self._bulle = []

    def _bulle_secteurs(self, e, c, h):
        """Fiche d'une piste découpée : un carré par secteur, celui sous la souris entouré."""
        secteurs = self.grille[(c, h)]
        n, ok = len(secteurs), sum(secteurs)
        x0, y0 = self.centres[h]
        angle = (90 - math.degrees(math.atan2(-(e.y - y0), e.x - x0))) % 360
        vise = int(angle / (360.0 / n)) % n
        cote = 11 if n <= 12 else 8
        titre = self.create_text(0, 0, anchor="nw", fill="#f8fafc", font=("TkDefaultFont", 9, "bold"),
                                 text=_f('Piste {0}, face {1}', c, h))
        resume = _f('{0} secteurs sur {1}', ok, n) + (
            _f(' · secteur {0} : {1}', vise + 1, _("trouvé") if secteurs[vise] else _("manquant")))
        ligne = self.create_text(0, 0, anchor="nw", font=("TkDefaultFont", 8),
                                 fill="#86efac" if ok == n else "#fdba74", text=resume)
        larg = max(n * (cote + 2) + 12, self.bbox(titre)[2] + 12, self.bbox(ligne)[2] + 12)
        haut = 54
        bx = min(e.x + 12, self.LARGEUR - larg - 6)
        if bx < 4:
            bx = 4
        by = max(min(e.y - haut - 10, self.HAUTEUR - haut - 6), 4)
        self.coords(titre, bx + 6, by + 4)
        self.coords(ligne, bx + 6, by + 19)
        items = [self.create_rectangle(bx, by, bx + larg, by + haut, fill="#1e293b", outline="#6366f1"), titre, ligne]
        for k, trouve in enumerate(secteurs):
            sx = bx + 6 + k * (cote + 2)
            items.append(self.create_rectangle(sx, by + 36, sx + cote, by + 36 + cote, width=2 if k == vise else 0,
                                               outline="#f8fafc", fill=COULEURS["ok"] if trouve else COULEURS["echec"]))
        r = self._rayon(c)
        ep = self._pas() / 2 + 0.8
        for rr in (r - ep, r + ep):
            items.append(self.create_oval(x0 - rr, y0 - rr, x0 + rr, y0 + rr, outline="#f8fafc", width=1))
        for i in items[:-2]:
            self.tag_raise(i)
        self._bulle = items

    def _a_probleme(self, c, h):
        if (c, h) in self.grille:
            return not all(self.grille[(c, h)])
        return self.etats.get((c, h)) in ("incomplet", "echec", "relue")

    def _survol_grille(self, e):
        for h, (x0, y0, x1, y1) in self.blocs.items():
            if x0 <= e.x <= x1 and y0 <= e.y <= y1:
                c = min(int((e.x - x0) / ((x1 - x0) / (self.cyl_max + 1))), self.cyl_max)
                secteurs = self.grille.get((c, h))
                if secteurs:
                    k = min(int((e.y - y0) / ((y1 - y0) / len(secteurs))), len(secteurs) - 1)
                    texte = _f('Piste {0}, face {1}', c, h) + _f(' · secteur {0} : {1}', k + 1,
                                                                   _("trouvé") if secteurs[k] else _("manquant"))
                    texte += "\n" + _f('{0} secteurs sur {1}', sum(secteurs), len(secteurs))
                else:
                    texte = self.details.get((c, h)) or _f('Piste {0}, face {1} : {2}', c, h, {
                        "ok": _("lue"), "relue": _("lue après relecture"), "partiel": _("relecture en cours"),
                        "incomplet": _("incomplète"), "echec": _("illisible"), "fait": _("traitée")}.get(
                        self.etats.get((c, h)), _("pas encore lue")))
                t = self.create_text(0, 0, text=texte, fill="#f8fafc", anchor="nw", font=("TkDefaultFont", 9),
                                     width=240)
                bx1, by1, bx2, by2 = self.bbox(t)
                l, ht = bx2 - bx1, by2 - by1
                bx = min(e.x + 12, self.LARGEUR - l - 10)
                by = max(min(e.y - ht - 10, self.HAUTEUR - ht - 8), 4)
                self.coords(t, bx, by)
                fond = self.create_rectangle(bx - 6, by - 4, bx + l + 6, by + ht + 4, fill="#334155",
                                             outline="#475569")
                cx0, cy0, cx1, cy1 = self._colonne(h, c)
                cadre = self.create_rectangle(cx0 - 1, cy0 - 1, cx1 + 1, cy1 + 1, outline="#f8fafc")
                self.tag_raise(t, fond)
                self._bulle = [cadre, fond, t]
                return True
        return False

    def _survol(self, e):
        self._effacer_bulle()
        if self.blocs and self._survol_grille(e):
            return
        for h, (x, y) in self.centres.items():
            r = math.hypot(e.x - x, e.y - y)
            # marge autour du disque : les pistes 0 à 3 sont collées au bord extérieur, et leurs marques
            # rouges débordent du trait ; sans cette marge, elles étaient impossibles à survoler.
            if self.r_int - 4 <= r <= self.r_ext + 7:
                c = int((self.r_ext - r) / self._pas())
                c = min(max(c, 0), self.cyl_max)
                # Les pistes font moins d'un pixel : on « aimante » la souris vers la piste à problème
                # la plus proche (jusqu'à 5 pistes, environ 4 pixels), sinon elle serait presque
                # impossible à viser.
                voisines = [cc for cc in range(max(c - 5, 0), min(c + 5, self.cyl_max) + 1)
                            if self._a_probleme(cc, h)]
                if voisines:
                    c = min(voisines, key=lambda cc: abs(cc - c))
                if (c, h) in self.grille:
                    return self._bulle_secteurs(e, c, h)
                texte = self.details.get((c, h)) or {
                    "ok": _("lue"), "relue": _("lue après relecture"), "partiel": _("relecture en cours"),
                    "incomplet": _("incomplète"), "echec": _("illisible"), "fait": _("traitée")}.get(
                    self.etats.get((c, h)), _("pas encore lue"))
                if not texte.lower().startswith((_("piste"), "piste")):
                    texte = _f('Piste {0}, face {1} : {2}', c, h, texte)
                t = self.create_text(0, 0, text=texte, fill="#f8fafc", anchor="nw", font=("TkDefaultFont", 9),
                                     width=260)
                x1, y1, x2, y2 = self.bbox(t)
                l, ht = x2 - x1, y2 - y1
                bx = min(e.x + 12, self.LARGEUR - l - 10)
                by = max(min(e.y - ht - 10, self.HAUTEUR - ht - 8), 4)
                self.coords(t, bx, by)
                fond = self.create_rectangle(bx - 6, by - 4, bx + l + 6, by + ht + 4, fill="#334155",
                                             outline="#475569")
                self.tag_raise(t, fond)
                self._bulle = [fond, t]
                return

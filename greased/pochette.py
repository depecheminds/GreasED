"""Dessin animé d'une disquette pendant le bilan de santé du lecteur (5¼", 3½" vue de dos, 3" Amstrad).

Chaque test montre le repère physique concerné : trou ou fenêtre d'index, fenêtre et tête, protection
contre l'écriture. L'animation suit les vraies mesures de gw (vitesse, position de la tête, état de la
protection) ; la rotation est montrée au ralenti pour qu'on puisse suivre le trou d'index. Le
pointillé désigne ce qu'on teste ; les couleurs vert / orange / rouge sont réservées au verdict.

Dessin générique : aucune marque, aucun logo. Repères 3" d'après la notice de la disquette CF2.
"""
import math
import time
import tkinter as tk

from .langue import _

COQUE = "#444441"
NOIR = "#2c2c2a"
SUPPORT = "#7a6a52"          # couche magnétique (brun)
SUPPORT_CLAIR = "#9c8a6e"
METAL = "#b4b2a9"
METAL_CLAIR = "#d3d1c7"
PAPIER = "#f1efe8"
VOLET_3 = "#a9aaa6"          # volet interne de la 3" : métal gris sur les Amsoft, beige sur d'autres marques (photos du 10/12)
ECLAIR = "#ffffff"      # la lumière passe par le trou : blanc (jaune pâle avant le 12/12/2026)
CUIVRE = "#ba7517"
VERT, ORANGE, ROUGE, BLEU, GRIS = "#639922", "#ef9f27", "#e24b4a", "#378add", "#b4b2a9"

FORMATS = ("5", "35", "3")
NOMS = {"5": '5¼"', "35": '3½"', "3": '3"'}

RALENTI = 8          # un tour affiché = un vrai tour, montré 8 fois plus lentement
TICK_MS = 40


class Pochette(tk.Canvas):
    """Disquette vue de face (3½ : vue de dos), bord d'insertion en haut. Coordonnées logiques 320 × 300."""

    def __init__(self, parent, fond="#ffffff", echelle=1.25):
        self.k = echelle
        super().__init__(parent, width=int(320 * echelle), height=int(300 * echelle), background=fond,
                         highlightthickness=0)
        self.fond = fond
        self.format = "5"
        self.angle = 0.0
        self._dernier_tic = None
        self.rpm = None              # None : le disque ne tourne pas
        self.tete_y = self.tete_cible = 0.0      # 0 = piste 0 (bord), 1 = dernière piste
        self.protegee = None
        self.face = 1
        self.volet_ouvert = True
        self.retournable = False     # 5¼" « flippy » : 2 encoches et 2 trous d'index, une face à la fois
        self.tours = 0
        # Synchro sur la vue disquette du journal (même tête, même rotation, mêmes éclairs) :
        # fonction qui renvoie {"fraction", "angle", "eclairs"} ou None. Les deux dessins bougeaient
        # chacun à son rythme (11/12/2026).
        self.synchro = None
        self._eclairs_vus = None
        self._apres = None
        self.dessiner("5")
        self._tic()

    # -- outils ---------------------------------------------------------------------------
    def _c(self, *xy):
        return [v * self.k for v in xy]

    def rect(self, x, y, l, h, **o):
        return self.create_rectangle(*self._c(x, y, x + l, y + h), **o)

    def rond(self, x, y, r, **o):
        return self.create_oval(*self._c(x - r, y - r, x + r, y + r), **o)

    def texte(self, x, y, t, **o):
        o.setdefault("font", ("TkDefaultFont", 8))
        return self.create_text(*self._c(x, y), text=t, **o)

    # -- données par format -------------------------------------------------------------------
    def geometrie(self):
        """Repères du format courant : centre du moyeu, rayon du repère tournant, index, fenêtre de tête,
        protection (rectangle à surligner)."""
        return {
            "5": {"moyeu": (160, 135), "rayon": 24, "index": (124, 128), "fenetre": (150, 33, 20, 66),
                  "protection": (54, 181, 26, 28)},
            "35": {"moyeu": (160, 150), "rayon": 21, "index": (196, 150), "fenetre": (143, 38, 14, 56),
                   "protection": (75, 180, 24, 38)},
            "3": {"moyeu": (170, 145), "rayon": 16, "index": (170, 186), "fenetre": (158, 36, 24, 72),
                  "protection": (70, 16, 26, 38)},
        }[self.format]

    # -- dessin --------------------------------------------------------------------------------
    def dessiner(self, f):
        self.format = f if f in FORMATS else "5"
        self.delete("all")
        getattr(self, "_dessiner_" + {"5": "cinq", "35": "trois_demi", "3": "trois"}[self.format])()
        self.create_line(*self._c(20, 10, 320, 10), fill=GRIS, dash=(4, 4))
        self.texte(300, 4, _("vers le lecteur ↑"), anchor="e", fill="#888780")
        self.surligneur = self.rect(0, 0, 0, 0, outline="#2c2c2a", width=2, dash=(5, 3))
        self.ralenti = self.texte(300, 292, "", anchor="e", fill="#888780")
        self.index_couleur = self.itemcget(self.index, "fill")
        self.surligner(None)
        self.placer_protection(self.protegee)
        self._placer_volet()

    def _dessiner_cinq(self):
        self.clou = ()
        self.rect(60, 30, 200, 200, fill=COQUE, outline="")
        self.rect(150, 33, 20, 66, fill=SUPPORT, outline="")
        for x in (128, 186):          # petites entailles du bord d'insertion, de part et d'autre de la fenêtre
            self.rect(x, 30, 3, 3, fill=self.fond, outline="")
        self.tete = self.rect(152, 35, 16, 10, fill=METAL_CLAIR, outline="", state="hidden")
        self.rond(160, 135, 28, fill=SUPPORT, outline="")
        self.rond(160, 135, 20, fill=SUPPORT_CLAIR, outline="")
        self.rond(160, 135, 13, fill=self.fond, outline="")
        self.repere = self.create_polygon(0, 0, 0, 0, 0, 0, fill="#5f5e5a")
        # Vue côté étiquette, fenêtre de tête vers le lecteur (en haut) : trou d'index à gauche du moyeu,
        # encoche de protection sur le bord gauche près de l'étiquette, étiquette en bas à droite
        # (disquette tenue étiquette en haut à gauche, fenêtre en bas, puis tournée d'un demi-tour).
        self.rond(124, 128, 5, fill=NOIR, outline="")
        self.index = self.rond(124, 128, 3, fill=SUPPORT, outline="")
        if self.retournable:
            # disquette retournable (C64, Apple II…) : encoche et trou d'index de l'autre face, symétriques
            self.rond(196, 128, 5, fill=NOIR, outline="")
            self.rond(196, 128, 3, fill=SUPPORT, outline="")
            self.rect(252, 187, 8, 16, fill=self.fond, outline="")
        self.rect(60, 187, 8, 16, fill=self.fond, outline="")
        self.adhesif = self.rect(58, 183, 16, 24, fill=METAL, outline="", state="hidden")
        self.rect(140, 182, 110, 40, fill=PAPIER, outline="")
        for y in (198, 210):
            self.create_line(*self._c(148, y, 242, y), fill=GRIS)
        self.volet = None

    def _dessiner_trois_demi(self):
        self.clou = ()
        self.rect(70, 30, 180, 190, fill=COQUE, outline="")
        self.rect(143, 38, 14, 56, fill=SUPPORT, outline="")
        self.tete = self.rect(145, 40, 10, 9, fill=METAL_CLAIR, outline="", state="hidden")
        self.volet = self.rect(118, 30, 64, 72, fill=METAL, outline="")
        self.rond(160, 150, 30, fill=NOIR, outline="")
        self.rond(160, 150, 24, fill=METAL, outline="")
        self.rect(156, 146, 8, 8, fill=NOIR, outline="")
        self.repere = self.create_polygon(0, 0, 0, 0, 0, 0, fill=CUIVRE)
        self.index = self.rond(196, 150, 3.5, fill="#5f5e5a", outline="")
        self.texte(196, 162, _("capteur"), fill="#d3d1c7", font=("TkDefaultFont", 6))
        self.rect(79, 184, 16, 30, fill=NOIR, outline="")
        self.rect(81, 200, 12, 12, fill=self.fond, outline="")
        self.glissiere = self.rect(81, 200, 12, 12, fill="#888780", outline="")
        self.rect(226, 200, 12, 12, fill=self.fond, outline="")
        self.texte(232, 194, "HD", fill=METAL, font=("TkDefaultFont", 7))

    def _dessiner_trois(self):
        self.rect(70, 20, 200, 250, fill=COQUE, outline="")
        self.rect(104, 20, 10, 5, fill=self.fond, outline="")
        self.rect(158, 36, 24, 72, fill=NOIR, outline="")
        self.tete = self.rect(161, 40, 18, 12, fill=METAL_CLAIR, outline="", state="hidden")
        self.volet = self.rect(158, 36, 24, 72, fill=VOLET_3, outline="")
        for x in (122, 218):
            self.rond(x, 52, 8, fill=NOIR, outline="#888780", width=2)
        self.rond(170, 145, 22, fill=METAL_CLAIR, outline="")
        self.rond(170, 145, 8, fill=METAL, outline="")
        self.repere = self.create_polygon(0, 0, 0, 0, 0, 0, fill=METAL)
        self.rond(170, 186, 7, fill=NOIR, outline="#888780", width=2)
        self.index = self.rond(170, 186, 3, fill="#5f5e5a", outline="")
        self.rect(76, 22, 14, 26, fill=NOIR, outline="")
        self.rect(78, 24, 10, 10, fill=self.fond, outline="")
        self.loquet = self.rect(77, 23, 12, 12, fill=PAPIER, outline="")
        # trou de protection de l'autre face : on y voit le loquet blanc de l'autre face (photos du 10/12)
        self.rond(259, 28, 4, fill=NOIR, outline="")
        self.rond(259, 28, 2.5, fill=PAPIER, outline="")
        self.rect(78, 204, 184, 60, fill=PAPIER, outline="")
        self.rect(78, 204, 184, 18, fill="#d85a30", outline="")
        self.num_face = self.texte(246, 213, "↑ 1", fill="#faece7", font=("TkDefaultFont", 9, "bold"))
        for y in (236, 250):
            self.create_line(*self._c(86, y, 254, y), fill=GRIS)
        # le « clou » du lecteur qui tâte le trou de protection (montré à l'étape protection)
        self.clou = [self.create_line(*self._c(30, 29, 74, 29), fill=CUIVRE, width=3 * self.k),
                     self.rond(74, 29, 3, fill=CUIVRE, outline=""),
                     self.texte(30, 42, _("clou du lecteur"), anchor="w", fill=CUIVRE)]

    # -- états -----------------------------------------------------------------------------------
    def surligner(self, cle):
        """Pointillé autour du repère testé : "index", "tete", "protection" ou None."""
        g = self.geometrie()
        for e in getattr(self, "clou", ()) if self.format == "3" else ():
            self.itemconfigure(e, state="normal" if cle == "protection" else "hidden")
        if cle == "index":
            x, y = g["index"]
            r = (x - 12, y - 12, 24, 24)
        elif cle == "tete":
            x, y, l, h = g["fenetre"]
            r = (x - 6, y - 4, l + 12, h + 8)
        elif cle == "protection":
            r = g["protection"]
        elif cle == "moyeu":
            x, y = g["moyeu"]
            r = (x - 32, y - 32, 64, 64)
        else:
            self.itemconfigure(self.surligneur, state="hidden")
            return
        x, y, l, h = r
        self.coords(self.surligneur, *self._c(x, y, x + l, y + h))
        self.itemconfigure(self.surligneur, state="normal")
        self.tag_raise(self.surligneur)

    def tourner(self, rpm):
        """Fait tourner le disque à la vitesse mesurée (montrée au ralenti) ; None pour l'arrêter."""
        self.rpm = rpm
        self.tours = 0
        self.itemconfigure(self.ralenti, text=(_("rotation montrée au ralenti ×") + str(RALENTI)) if rpm else "")

    def montrer_tete(self, visible=True):
        self.itemconfigure(self.tete, state="normal" if visible else "hidden")
        self.tag_raise(self.tete)
        if self.volet:
            self.tag_raise(self.volet)

    def aller(self, fraction):
        """Envoie la tête vers une position (0 = piste 0, au bord ; 1 = dernière piste, vers le centre)."""
        self.tete_cible = max(0.0, min(1.0, fraction))

    def placer_protection(self, protegee):
        """True : protégée ; False : écriture autorisée ; None : inconnu (dessin « autorisée »)."""
        self.protegee = protegee
        p = bool(protegee)
        if self.format == "5":
            self.itemconfigure(self.adhesif, state="normal" if p else "hidden")
        elif self.format == "35":
            x, y = 81, (186 if p else 200)
            self.coords(self.glissiere, *self._c(x, y, x + 12, y + 12))
        else:
            y = 35 if p else 23
            self.coords(self.loquet, *self._c(77, y, 89, y + 12))

    def retourner(self):
        """3" : la disquette est retournée (face 1 ↔ face 2)."""
        if self.format != "3":
            return
        self.face = 2 if self.face == 1 else 1
        self.itemconfigure(self.num_face, text="↑ " + str(self.face))

    def ouvrir_volet(self, ouvert=True):
        self.volet_ouvert = ouvert
        self._placer_volet()

    def _placer_volet(self):
        if not getattr(self, "volet", None):
            return
        if self.format == "35":
            x = 168 if self.volet_ouvert else 118
            self.coords(self.volet, *self._c(x, 30, x + 64, 102))
        else:                       # 3" : volet interne, il disparaît dans la coque
            h = 0 if self.volet_ouvert else 72
            self.coords(self.volet, *self._c(158, 36, 182, 36 + h))
            self.itemconfigure(self.volet, state="normal" if h else "hidden")

    # -- animation --------------------------------------------------------------------------------
    def _tic(self):
        try:
            if not self.winfo_exists():
                return
        except tk.TclError:
            return
        g = self.geometrie()
        etat = None
        if self.synchro is not None:
            try:
                etat = self.synchro()
            except tk.TclError:
                etat = None
        avant_tour = self.angle
        if etat is not None:
            if etat.get("fraction") is not None:
                self.tete_cible = max(0.0, min(1.0, etat["fraction"]))
                self.tete_y = self.tete_cible + 1     # forcer le dessin à la position exacte (pas de lissage)
            if self.rpm and etat.get("angle") is not None:
                self.angle = etat["angle"]
            if etat.get("eclairs") != self._eclairs_vus:
                if self._eclairs_vus is not None:
                    self.tours += 1
                self._eclairs_vus = etat.get("eclairs")
        elif self.rpm:
            avant = self.angle
            # temps réellement écoulé : sous Windows, une image de 40 ms en dure davantage, et la rotation
            # ralentissait et devenait irrégulière (éclairs à 1,53–1,77 s au lieu de 1,33 s, vidéo du 12/12/2026)
            maintenant = time.monotonic()
            ecoule = min(maintenant - (self._dernier_tic or maintenant - TICK_MS / 1000.0), 0.25)
            self._dernier_tic = maintenant
            self.angle = (self.angle + 360.0 * self.rpm / 60.0 * ecoule / RALENTI) % 360
            if self.angle < avant:
                self.tours += 1
        cx, cy = g["moyeu"]
        # Le trou s'éclaire quand le repère du disque passe devant lui, à chaque tour affiché : avant, il
        # s'éclairait à chaque mesure de vitesse reçue (par paquets, et jamais hors des mesures), donc pas
        # toujours au bon moment ni à chaque tour (remarqué le 12/12/2026).
        if self.rpm and self._passe_devant_index(avant_tour, self.angle, g):
            self._eclair()
        r = g["rayon"]
        a = math.radians(self.angle)
        pts = []
        for da, rr in ((0, r + 3), (0.25, r - 5), (-0.25, r - 5)):
            pts += self._c(cx + rr * math.cos(a + da), cy + rr * math.sin(a + da))
        self.coords(self.repere, *pts)
        if abs(self.tete_y - self.tete_cible) > 0.002:
            if etat is not None and etat.get("fraction") is not None:
                self.tete_y = self.tete_cible
            else:
                self.tete_y += (self.tete_cible - self.tete_y) * 0.12
            x, y, l, h = g["fenetre"]
            th = {"5": 10, "35": 9, "3": 12}[self.format]
            ty = y + 2 + (h - th - 4) * self.tete_y
            x1, _y1, x2, _y2 = self.coords(self.tete)
            self.coords(self.tete, x1, ty * self.k, x2, (ty + th) * self.k)
        self._apres = self.after(TICK_MS, self._tic)

    @staticmethod
    def _angle_index(g):
        (cx, cy), (ix, iy) = g["moyeu"], g["index"]
        return math.degrees(math.atan2(iy - cy, ix - cx)) % 360

    def _passe_devant_index(self, avant, apres, g):
        """Le repère tournant a-t-il franchi la direction du trou d'index entre deux images ?"""
        parcouru = (apres - avant) % 360
        if parcouru == 0 or parcouru > 180:      # immobile, ou saut en arrière : pas un passage
            return False
        ecart = (self._angle_index(g) - avant) % 360
        return 0 < ecart <= parcouru

    def _eclair(self):
        avant = self.index_couleur
        self.itemconfigure(self.index, fill=ECLAIR)
        self.after(160, lambda: self.winfo_exists() and self.itemconfigure(self.index, fill=avant))

    def destroy(self):
        if self._apres:
            try:
                self.after_cancel(self._apres)
            except tk.TclError:
                pass
        super().destroy()


class SignalFaces(tk.Canvas):
    """Régularité du signal lu par chaque tête : des pics nets pour un enregistrement, une bosse plate pour du
    bruit. Abscisse : durée entre deux transitions magnétiques (0 à 12 µs)."""

    def __init__(self, parent, fond="#ffffff", largeur=420, hauteur=150):
        super().__init__(parent, width=largeur, height=hauteur, background=fond, highlightthickness=0)
        self.l, self.h = largeur, hauteur

    def afficher(self, histos, regs, noms=None):
        self.delete("all")
        faces = sorted(histos)
        if not faces:
            self.create_text(self.l / 2, self.h / 2, text=_("Pas de mesure du signal."), fill="#888780")
            return
        noms = noms or {0: _("Tête du bas"), 1: _("Tête du haut")}
        bande = self.h / len(faces)
        for n, f in enumerate(faces):
            cases = histos[f]
            haut = max(cases) or 1
            y0 = n * bande + 16
            hb = bande - 30
            r = regs.get(f)
            couleur = GRIS if r is None else VERT if r >= 0.6 else ORANGE if r >= 0.45 else ROUGE
            verdict = ("" if r is None else
                       (" — " + _("enregistrement net") if r >= 0.6 else
                        " — " + _("signal douteux") if r >= 0.45 else " — " + _("du bruit")))
            self.create_text(4, y0 - 8, anchor="w", font=("TkDefaultFont", 9, "bold"), fill="#2c2c2a",
                             text=noms.get(f, str(f)) + ("" if r is None else f" : {round(100 * r)} %") + verdict)
            pas = (self.l - 8) / len(cases)
            for k, v in enumerate(cases):
                if v:
                    hh = hb * v / haut
                    x = 4 + k * pas
                    self.create_rectangle(x, y0 + hb - hh, x + max(pas - 0.5, 1), y0 + hb, fill=couleur, width=0)
            self.create_line(4, y0 + hb, self.l - 4, y0 + hb, fill=GRIS)
            for us in (2, 4, 6, 8, 10):
                x = 4 + us / 12 * (self.l - 8)
                self.create_text(x, y0 + hb + 7, text=f"{us} µs", font=("TkDefaultFont", 6), fill="#888780")

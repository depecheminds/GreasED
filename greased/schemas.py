"""Schémas dessinés (originaux) pour aider au branchement du matériel."""

from .langue import _
import tkinter as tk

ENCRE = "#0f172a"
GRIS = "#64748b"
NAPPE = "#cbd5e1"
NAPPE_BORD = "#94a3b8"
ROUGE = "#dc2626"
ACCENT = "#4f46e5"
VERT = "#16a34a"
BOITIER = "#e2e8f0"


class SchemaNappe(tk.Canvas):
    """Nappe PC à torsade : Greaseweazle → connecteur du milieu (B) → torsade → bout (A)."""

    LARGEUR, HAUTEUR = 700, 330

    def __init__(self, parent, fond="#ffffff", lecteur_actif=None):
        super().__init__(parent, width=self.LARGEUR, height=self.HAUTEUR, background=fond,
                         highlightthickness=0)
        self.fond = fond
        self.dessiner(lecteur_actif)

    def _texte(self, x, y, t, taille=9, gras=False, couleur=ENCRE, ancre="center"):
        self.create_text(x, y, text=t, fill=couleur, anchor=ancre, justify="center",
                         font=("TkDefaultFont", taille, "bold" if gras else "normal"))

    def _connecteur(self, x, y, libelle, actif=False):
        coul = ACCENT if actif else ENCRE
        self.create_rectangle(x - 26, y - 13, x + 26, y + 13, fill="#334155", outline=coul,
                              width=3 if actif else 1)
        for i in range(8):
            self.create_rectangle(x - 22 + i * 5.6, y - 4, x - 19 + i * 5.6, y + 4, fill="#94a3b8", width=0)
        self._texte(x, y - 26, libelle, 9, True, coul)

    def _lecteur(self, x, y, nom, legende, actif=False):
        coul = ACCENT if actif else ENCRE
        self.create_rectangle(x - 62, y, x + 62, y + 58, fill=BOITIER, outline=coul, width=3 if actif else 1)
        self.create_rectangle(x - 40, y + 20, x + 40, y + 27, fill="#475569", width=0)  # fente
        self.create_oval(x + 44, y + 40, x + 52, y + 48, fill=VERT, width=0)  # voyant
        self._texte(x, y + 74, nom, 10, True, coul)
        self._texte(x, y + 92, legende, 8, False, GRIS)

    def dessiner(self, lecteur_actif=None):
        self.delete("all")
        y = 70  # hauteur de la nappe
        # Greaseweazle
        self.create_rectangle(10, y - 34, 128, y + 34, fill="#1e293b", outline=ENCRE)
        self._texte(69, y - 12, "Greaseweazle", 9, True, "#ffffff")
        self._texte(69, y + 8, _("USB vers le PC"), 8, False, "#cbd5e1")
        self.create_rectangle(126, y - 13, 134, y + 13, fill="#334155", width=0)
        # Nappe : segment droit, connecteur du milieu, torsade, connecteur du bout
        xb, xt1, xt2, xa = 320, 410, 510, 620
        self.create_rectangle(134, y - 9, xb - 26, y + 9, fill=NAPPE, outline=NAPPE_BORD)
        self.create_line(134, y - 9, xb - 26, y - 9, fill=ROUGE, width=3)  # fil rouge = broche 1
        self.create_rectangle(xb + 26, y - 9, xt1, y + 9, fill=NAPPE, outline=NAPPE_BORD)
        self.create_line(xb + 26, y - 9, xt1, y - 9, fill=ROUGE, width=3)
        # torsade : quelques fils croisés
        for d in (-8, -3, 2, 7):
            self.create_line(xt1, y + d, xt2, y - d, fill=NAPPE_BORD, width=2)
        self.create_line(xt1, y - 9, (xt1 + xt2) / 2, y - 2, xt2, y - 9, fill=ROUGE, width=3, smooth=True)
        self._texte((xt1 + xt2) / 2, y + 26, _("torsade"), 9, True, GRIS)
        self.create_rectangle(xt2, y - 9, xa - 26, y + 9, fill=NAPPE, outline=NAPPE_BORD)
        self.create_line(xt2, y - 9, xa - 26, y - 9, fill=ROUGE, width=3)
        self._connecteur(xb, y, "B", lecteur_actif == "B")
        self._connecteur(xa, y, "A", lecteur_actif == "A")
        # Lecteurs reliés aux connecteurs
        for x, nom, leg, code in ((xb, _("Lecteur B"), _("au milieu de la nappe,\navant la torsade"), "B"),
                                  (xa, _("Lecteur A"), _("en bout de nappe,\naprès la torsade"), "A")):
            self.create_line(x, y + 13, x, 140, fill=NAPPE_BORD, width=2, dash=(4, 3))
            self._lecteur(x, 140, nom, leg, lecteur_actif == code)
        # Alimentation
        self.create_rectangle(90, 156, 220, 200, fill="#fef3c7", outline="#d97706")
        self._texte(155, 167, _("Alimentation"), 9, True, "#92400e")
        self._texte(155, 181, _("de chaque lecteur :"), 8, False, "#92400e")
        self._texte(155, 193, _("5 V (+ 12 V en 5¼\")"), 8, False, "#92400e")
        self.create_line(220, 178, xb - 64, 178, fill="#d97706", width=2, arrow="last")
        # Légende
        self.create_line(14, 266, 44, 266, fill=ROUGE, width=3)
        self._texte(52, 266, _("Fil rouge = broche 1 : du même côté que la broche 1 sur le Greaseweazle"), 8, False,
                    GRIS, "w")
        self._texte(52, 282, _("et sur le lecteur (souvent repérée par « 1 » ou par un petit triangle)."), 8, False,
                    GRIS, "w")
        self._texte(14, 306, _("Câble droit (sans torsade) : un lecteur de PC répond en B. Lecteur d'Amiga, d'Atari"),
                    8, False, GRIS, "w")
        self._texte(14, 322, _("ou réglé sur DS0 : choisissez « 0 ». Dans le doute : « Lecteur pas trouvé ? »."),
                    8, False, GRIS, "w")


def ORDRE_BRANCHEMENT():
    """Ordre conseillé par la documentation officielle (V4) pour ne rien abîmer."""
    return _("Ordre de branchement, pour ne rien abîmer :\n"
             "  1. nappe entre l'appareil et le lecteur ;\n"
             "  2. câble USB vers l'ordinateur ;\n"
             "  3. alimentation du lecteur, s'il en a une à part.\n"
             "Pour débrancher, faites l'inverse. Si l'appareil décroche quand le disque démarre, "
             "alimentez le lecteur à part (5 V, et 12 V pour un 5¼\").")


def fenetre_schema(parent, lecteur_actif=None):
    """Fenêtre indépendante montrant le schéma de branchement."""
    f = tk.Toplevel(parent, background="#ffffff")
    f.title(_("Schéma de branchement du lecteur"))
    f.transient(parent)
    tk.Label(f, text=_("Comment brancher un lecteur sur une nappe PC à torsade"), bg="#ffffff",
             fg=ENCRE, font=("TkDefaultFont", 12, "bold")).pack(anchor="w", padx=16, pady=(14, 4))
    SchemaNappe(f, lecteur_actif=lecteur_actif).pack(padx=16, pady=(0, 8))
    tk.Label(f, text=ORDRE_BRANCHEMENT(), bg="#ffffff", fg=ENCRE, justify="left", anchor="w",
             wraplength=560).pack(fill="x", padx=16, pady=(0, 8))
    tk.Button(f, text=_("Fermer"), command=f.destroy).pack(anchor="e", padx=16, pady=(0, 14))
    f.bind("<Escape>", lambda e: f.destroy())
    from .composants import placer
    placer(f, parent)
    return f


COULEURS_DENSITE = {"SD": "#64748b", "DD": "#2563eb", "HD": "#4f46e5", "ED": "#9333ea"}


class BadgeDisquette(tk.Canvas):
    """Petit dessin de disquette (3½", 5¼", 3" ou indéterminée) portant sa densité.
    protegee : True / False dessine l'onglet ou l'encoche de protection dans l'état lu."""

    def __init__(self, parent, taille=None, densite="DD", fond="#ffffff", cote=64, protegee=None):
        super().__init__(parent, width=cote, height=cote, background=fond, highlightthickness=0)
        self.cote = cote
        self.dessiner(taille, densite, protegee)

    def dessiner(self, taille, densite, protegee=None):
        self.delete("all")
        k = self.cote / 64
        coul = COULEURS_DENSITE.get(densite, "#2563eb")
        R = lambda x0, y0, x1, y1, **o: self.create_rectangle(x0*k, y0*k, x1*k, y1*k, **o)
        O = lambda x0, y0, x1, y1, **o: self.create_oval(x0*k, y0*k, x1*k, y1*k, **o)
        if taille == "3½":
            # coque avec le coin biseauté, volet métallique, étiquette, trous HD et de protection
            self.create_polygon(5*k, 3*k, 55*k, 3*k, 61*k, 9*k, 61*k, 61*k, 5*k, 61*k, fill="#2b3647",
                                outline="#3d4a5e")
            R(6, 58, 60, 60, fill="#1f2937", outline="")                    # ombre du bas
            R(17, 3, 47, 25, fill="#cbd5e1", outline="#94a3b8")              # volet
            R(17, 3, 47, 6, fill="#e2e8f0", outline="")                      # reflet
            R(35, 7, 41, 21, fill="#1f2937", outline="")                     # fenêtre de tête
            R(11, 31, 55, 61, fill="#f8fafc", outline="")                    # étiquette
            R(11, 31, 55, 35, fill=coul, outline="")
            for y in (52, 56):
                R(15, y, 51, y + 0.6, fill="#cbd5e1", outline="")
            self.create_text(33*k, 44*k, text=densite, fill=coul, font=("TkDefaultFont", max(int(13*k), 7), "bold"))
            if protegee is not None:   # onglet coulissant : trou ouvert = protégée
                R(6, 52, 10, 58, fill="#0f172a" if protegee else "#64748b", outline="")
            if densite in ("HD", "ED"):
                R(56, 52, 60, 58, fill="#0f172a", outline="")
        elif taille == "5¼":
            # pochette souple : étiquette en haut, moyeu renforcé, trou d'index, fenêtre de tête, encoche
            R(3, 3, 61, 61, fill="#141414", outline="#2d2d2d")
            R(6, 5, 58, 18, fill="#f8fafc", outline="")
            R(6, 5, 58, 8, fill=coul, outline="")
            self.create_text(32*k, 13*k, text=densite, fill=coul, font=("TkDefaultFont", max(int(9*k), 6), "bold"))
            O(21, 24, 43, 46, fill="#1c1917", outline="#a8a29e", width=max(2*k, 1))   # anneau de renfort
            O(26, 29, 38, 41, fill=self["background"], outline="#57534e")             # trou central
            O(15, 32, 18, 35, fill=self["background"], outline="")                     # trou d'index
            O(29, 48, 35, 60, fill="#3f3f46", outline="")                              # fenêtre de tête
            # encoche de protection sur le bord droit : couverte (argent) = protégée
            R(57, 9, 61, 15, fill="#cbd5e1" if protegee else self["background"], outline="")
        elif taille == "3":
            # disquette 3" (Amstrad CF2) : coque rigide plus haute que large, volet en haut
            R(12, 2, 52, 62, fill="#1f2937", outline="#374151")
            R(12, 2, 52, 6, fill="#374151", outline="")
            R(24, 6, 40, 24, fill="#cbd5e1", outline="#94a3b8")
            R(30, 9, 34, 21, fill="#1f2937", outline="")
            R(16, 30, 48, 58, fill="#fde68a", outline="")
            self.create_text(32*k, 39*k, text='3"', fill="#92400e", font=("TkDefaultFont", max(int(8*k), 6), "bold"))
            self.create_text(32*k, 51*k, text=densite, fill=coul, font=("TkDefaultFont", max(int(11*k), 6), "bold"))
            if protegee is not None:
                O(14, 26, 18, 30, fill="#0f172a" if protegee else "#64748b", outline="")
        else:
            self.create_rectangle(6*k, 6*k, 58*k, 58*k, fill="#f1f5f9", outline="#94a3b8", dash=(3, 2))
            self.create_text(32*k, 26*k, text=densite, fill=coul, font=("TkDefaultFont", int(13*k), "bold"))
            self.create_text(32*k, 44*k, text=(_(taille) + '"') if taille else "3½ · 5¼ · 3",
                             fill="#64748b", font=("TkDefaultFont", int(7*k)))

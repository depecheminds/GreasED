"""Schémas dessinés (originaux) pour aider au branchement du matériel."""

from .langue import _, _f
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
        self._texte(14, 306, _("Câble droit (sans torsade) ou lecteur Amiga / Mac : choisissez « 0 » ou « 1 »"),
                    8, False, GRIS, "w")
        self._texte(14, 322, _("au lieu de A / B."), 8, False, GRIS, "w")


def fenetre_schema(parent, lecteur_actif=None):
    """Fenêtre indépendante montrant le schéma de branchement."""
    f = tk.Toplevel(parent, background="#ffffff")
    f.title(_("Schéma de branchement du lecteur"))
    f.transient(parent)
    tk.Label(f, text=_("Comment brancher un lecteur sur une nappe PC à torsade"), bg="#ffffff",
             fg=ENCRE, font=("TkDefaultFont", 12, "bold")).pack(anchor="w", padx=16, pady=(14, 4))
    SchemaNappe(f, lecteur_actif=lecteur_actif).pack(padx=16, pady=(0, 8))
    tk.Button(f, text=_("Fermer"), command=f.destroy).pack(anchor="e", padx=16, pady=(0, 14))
    f.bind("<Escape>", lambda e: f.destroy())
    return f


COULEURS_DENSITE = {"SD": "#64748b", "DD": "#2563eb", "HD": "#4f46e5", "ED": "#9333ea"}


class BadgeDisquette(tk.Canvas):
    """Petit dessin de disquette (3½", 5¼" ou indéterminée) portant sa densité."""

    def __init__(self, parent, taille=None, densite="DD", fond="#ffffff", cote=64):
        super().__init__(parent, width=cote, height=cote, background=fond, highlightthickness=0)
        self.cote = cote
        self.dessiner(taille, densite)

    def dessiner(self, taille, densite):
        self.delete("all")
        k = self.cote / 64
        coul = COULEURS_DENSITE.get(densite, "#2563eb")
        if taille == "3½":
            self.create_polygon(6*k, 4*k, 52*k, 4*k, 60*k, 12*k, 60*k, 60*k, 6*k, 60*k, fill="#1e293b", outline="")
            self.create_rectangle(18*k, 4*k, 46*k, 22*k, fill="#cbd5e1", outline="")      # volet métallique
            self.create_rectangle(36*k, 7*k, 41*k, 19*k, fill="#1e293b", outline="")
            self.create_rectangle(12*k, 30*k, 54*k, 60*k, fill="#ffffff", outline="")      # étiquette
            if densite in ("HD", "ED"):
                self.create_rectangle(52*k, 52*k, 57*k, 57*k, fill="#0f172a", outline="")  # trou HD
            self.create_text(33*k, 45*k, text=densite, fill=coul, font=("TkDefaultFont", int(14*k), "bold"))
        elif taille == "5¼":
            self.create_rectangle(4*k, 4*k, 60*k, 60*k, fill="#111827", outline="")
            self.create_rectangle(4*k, 4*k, 60*k, 18*k, fill="#e2e8f0", outline="")       # étiquette
            self.create_text(32*k, 11*k, text=densite, fill=coul, font=("TkDefaultFont", int(10*k), "bold"))
            self.create_oval(23*k, 25*k, 41*k, 43*k, fill="#374151", outline="#4b5563")   # moyeu
            self.create_oval(28*k, 30*k, 36*k, 38*k, fill="#ffffff", outline="")
            self.create_oval(28*k, 46*k, 36*k, 58*k, fill="#4b5563", outline="")          # fenêtre de tête
            self.create_oval(16*k, 31*k, 19*k, 34*k, fill="#ffffff", outline="")          # trou d'index
            self.create_rectangle(60*k - 4*k, 10*k, 60*k, 16*k, fill="#ffffff", outline="")  # encoche
        elif taille == "3":
            # disquette 3" (Amstrad CF2) : coque rigide plus haute que large, volet en haut
            self.create_rectangle(12*k, 2*k, 52*k, 62*k, fill="#1f2937", outline="")
            self.create_rectangle(12*k, 2*k, 52*k, 6*k, fill="#374151", outline="")
            self.create_rectangle(24*k, 6*k, 40*k, 24*k, fill="#cbd5e1", outline="")      # volet
            self.create_rectangle(30*k, 9*k, 34*k, 21*k, fill="#1f2937", outline="")
            self.create_rectangle(16*k, 30*k, 48*k, 58*k, fill="#fde68a", outline="")      # étiquette
            self.create_text(32*k, 39*k, text='3"', fill="#92400e", font=("TkDefaultFont", int(8*k), "bold"))
            self.create_text(32*k, 51*k, text=densite, fill=coul, font=("TkDefaultFont", int(11*k), "bold"))
        else:
            self.create_rectangle(6*k, 6*k, 58*k, 58*k, fill="#f1f5f9", outline="#94a3b8", dash=(3, 2))
            self.create_text(32*k, 26*k, text=densite, fill=coul, font=("TkDefaultFont", int(13*k), "bold"))
            self.create_text(32*k, 44*k, text=(_(taille) + '"') if taille else "3½ · 5¼ · 3",
                             fill="#64748b", font=("TkDefaultFont", int(7*k)))

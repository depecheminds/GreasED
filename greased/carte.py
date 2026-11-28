"""Vue « disquette » : chaque face est un disque, chaque piste un anneau.

Les anneaux se colorent au fil de l'opération ; un bras de lecture suit la piste en
cours et un repère tourne au centre tant que l'opération dure (la rotation est
symbolique). Au survol, une info-bulle donne le détail de la piste.

Greaseweazle indique combien de secteurs d'une piste ont été lus, pas lesquels :
un anneau est donc coloré en entier, sans prétendre localiser le défaut sur la piste.
"""

from .langue import _, _f
import math
import tkinter as tk

FOND = "#0b1220"
ATTENTE = "#1e293b"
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
        self.anneaux = {}       # (c, h) -> id de l'anneau
        self.renforts = {}      # (c, h) -> id du trait épais (pistes difficiles / en échec)
        self.details = {}       # (c, h) -> texte de l'info-bulle
        self.etats = {}
        self.centres = {}       # h -> (x, y)
        self.cyl_max, self.faces = 79, [0, 1]
        self.courante = None
        self._angle = 0
        self._anime = None
        self._bulle = []
        self.bind("<Motion>", self._survol)
        self.bind("<Leave>", lambda e: self._effacer_bulle())
        self.dessiner_vide(_("La vue disquette s'anime pendant les opérations."))

    # -- géométrie ---------------------------------------------------------------
    def _pas(self):
        return (self.R_EXT - self.R_INT) / (self.cyl_max + 1)

    def _rayon(self, c):
        return self.R_EXT - (c + 0.5) * self._pas()

    # -- dessin ---------------------------------------------------------------------
    def dessiner_vide(self, texte):
        self.arreter_animation()
        self.delete("all")
        self.anneaux, self.renforts, self.details, self.etats, self.centres = {}, {}, {}, {}, {}
        self.courante = None
        self.create_text(self.LARGEUR // 2, self.HAUTEUR // 2, text=texte, fill="#64748b",
                         font=("TkDefaultFont", 9))

    def preparer(self, cyl_max, faces):
        self.delete("all")
        self.anneaux, self.renforts, self.details, self.etats = {}, {}, {}, {}
        self.cyl_max, self.faces = cyl_max, list(faces)
        self.courante = None
        n = len(self.faces)
        y = 8 + self.R_EXT
        xs = [self.LARGEUR // 2] if n == 1 else [self.LARGEUR // 4 + 8, 3 * self.LARGEUR // 4 - 8]
        pas = self._pas()
        for x, h in zip(xs, self.faces):
            self.centres[h] = (x, y)
            self.create_oval(x - self.R_EXT - 3, y - self.R_EXT - 3, x + self.R_EXT + 3, y + self.R_EXT + 3,
                             fill="#111827", outline="#1f2937")
            for c in range(cyl_max + 1):
                r = self._rayon(c)
                self.anneaux[(c, h)] = self.create_oval(x - r, y - r, x + r, y + r, outline=ATTENTE,
                                                        width=max(pas * 0.9, 1))
            self.create_oval(x - self.R_INT + 4, y - self.R_INT + 4, x + self.R_INT - 4, y + self.R_INT - 4,
                             fill=FOND, outline="#334155")
            self.create_text(x, y + self.R_EXT + 12, text=_f('Face {0}', h), fill=TEXTE, font=("TkDefaultFont", 8))
            self.create_line(0, 0, 0, 0, fill="#475569", width=3, tags=(f"repere{h}",))
            self.create_line(x + self.R_EXT + 14, y, x + self.R_EXT + 14, y, fill="#cbd5e1", width=3,
                             capstyle="round", tags=(f"bras{h}",))
            self.create_oval(0, 0, 0, 0, fill=TETE, outline="", tags=(f"tete{h}",))
            self._placer_tete(h, None)
        x = 12
        for etat, lib in LIBELLES:
            self.create_rectangle(x, self.HAUTEUR - 13, x + 8, self.HAUTEUR - 5, fill=COULEURS[etat], width=0)
            t = self.create_text(x + 12, self.HAUTEUR - 9, text=lib, anchor="w", fill=TEXTE,
                                 font=("TkDefaultFont", 8))
            x = self.bbox(t)[2] + 12
        self._dessiner_repere()
        self.demarrer_animation()

    def _placer_tete(self, h, c):
        x, y = self.centres[h]
        r = self.R_EXT + 14 if c is None else self._rayon(c)
        self.coords(f"bras{h}", x + self.R_EXT + 14, y, x + r, y)
        self.coords(f"tete{h}", x + r - 4, y - 4, x + r + 4, y + 4)
        actif = c is not None and self.courante is not None and self.courante[1] == h
        self.itemconfigure(f"tete{h}", fill=TETE if actif else "#475569")

    def _dessiner_repere(self):
        a = math.radians(self._angle)
        for h, (x, y) in self.centres.items():
            r1, r2 = self.R_INT - 6, self.R_INT - 14
            self.coords(f"repere{h}", x + r1 * math.cos(a), y + r1 * math.sin(a),
                        x + r2 * math.cos(a), y + r2 * math.sin(a))

    # -- animation ---------------------------------------------------------------
    def demarrer_animation(self):
        if self._anime is None:
            self._tourner()

    def _tourner(self):
        self._angle = (self._angle + 30) % 360
        self._dessiner_repere()
        self._anime = self.after(60, self._tourner)

    def arreter_animation(self):
        if self._anime is not None:
            self.after_cancel(self._anime)
            self._anime = None

    def terminer(self):
        """Fin d'opération : le disque s'arrête et les bras reviennent au repos."""
        self.arreter_animation()
        self.courante = None
        for h in self.centres:
            self._placer_tete(h, None)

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
        # Les pistes à problème sont soulignées d'un trait plus épais, pour rester visibles.
        if (c, h) in self.renforts:
            self.delete(self.renforts.pop((c, h)))
        if etat in ("incomplet", "echec"):
            x, y = self.centres[h]
            r = self._rayon(c)
            self.renforts[(c, h)] = self.create_oval(x - r, y - r, x + r, y + r, outline=COULEURS[etat], width=2.5)
            for tag in (f"bras{h}", f"tete{h}"):
                self.tag_raise(tag)
        self.courante = (c, h)
        for hh in self.centres:
            self._placer_tete(hh, c)

    def tout_verifie(self):
        for cle, etat in list(self.etats.items()):
            if etat == "fait":
                self.marquer(*cle, "ok", self.details.get(cle))

    # -- info-bulle --------------------------------------------------------------------
    def _effacer_bulle(self):
        for i in self._bulle:
            self.delete(i)
        self._bulle = []

    def _survol(self, e):
        self._effacer_bulle()
        for h, (x, y) in self.centres.items():
            r = math.hypot(e.x - x, e.y - y)
            if self.R_INT <= r <= self.R_EXT:
                c = int((self.R_EXT - r) / self._pas())
                c = min(max(c, 0), self.cyl_max)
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

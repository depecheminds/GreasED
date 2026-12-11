"""« Mes lecteurs » : tout ce que GreasED sait de chaque lecteur, au même endroit, et modifiable.

Jusqu'ici ces informations étaient éparpillées : type de disquette (bilan ou clic droit), 40 ou 80 pistes
(question posée avant une lecture), simple face (bouton du bilan), vitesse et dernier bilan (colonne de gauche).
Rien ne se mesure ici : c'est ce que l'utilisateur sait de son matériel, qui complète ce que GreasED a mesuré.
"""
import tkinter as tk
from tkinter import ttk

import webbrowser
import urllib.parse

from . import base_lecteurs, execution, langue
from .langue import _, _f
from .schemas import BadgeDisquette

PAPIER, CADRE, FOND = "#fbf8f3", "#e4ddd2", "#ffffff"


def types():
    return (("", _("non indiqué")), ("35", '3½"'), ("5", '5¼"'), ("3", '3"'))


def pistes_possibles():
    return (("", _("non indiqué")), ("80", _("80 pistes")), ("40", _("40 pistes")))


def faces_possibles():
    return (("", _("non indiqué")), ("2", _("double face")), ("1", _("simple face")))


TAILLE_TYPE = {"5": "5¼", "35": "3½", "3": "3"}


def lire(config, code):
    """Ce que l'utilisateur a indiqué pour ce lecteur : (nom, type, pistes, faces), chaînes vides si rien."""
    fmt = str(config.get("format_lecteur", {}).get(code) or "").rstrip("r")
    pistes = str(config.get("pistes_lecteur", {}).get(code) or "").partition("@")[0]
    faces = config.get("faces_lecteur", {}).get(code)
    faces = "1" if faces == 1 or str(faces or "").startswith("1") else ("2" if str(faces or "").startswith("2") else "")
    return (str(config.get("nom_lecteur", {}).get(code) or ""), fmt if fmt in TAILLE_TYPE else "",
            pistes if pistes in ("40", "80") else "", faces)


def ecrire(config, code, nom, fmt, pistes, faces, classe=None):
    """Enregistre les réponses ; la vitesse du moment (classe « 300 » / « 360 ») accompagne 40/80 et les faces,
    pour que GreasED repose la question si un autre lecteur prend un jour cette adresse."""
    suffixe = ("@" + classe) if classe else ""

    def poser(cle, valeur):
        d = config.setdefault(cle, {})
        if valeur:
            d[code] = valeur
        else:
            d.pop(code, None)
    poser("nom_lecteur", nom.strip())
    ancien = str(config.get("format_lecteur", {}).get(code) or "")
    poser("format_lecteur", fmt + ("r" if fmt == "5" and ancien.endswith("r") else "") if fmt else "")
    ancien_p = str(config.get("pistes_lecteur", {}).get(code) or "")
    if pistes and ancien_p.partition("@")[0] == pistes:
        pass                                    # inchangé : on garde la vitesse notée à l'époque
    else:
        poser("pistes_lecteur", (pistes + suffixe) if pistes else "")
    poser("faces_lecteur", (faces + suffixe) if faces else "")
    execution.enregistrer_config(config)


class FenetreMesLecteurs(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app.racine, background=FOND)
        self.app = app
        self.title(_("Mes lecteurs"))
        self.transient(app.racine)
        self.resizable(False, False)
        cadre = tk.Frame(self, background=FOND)
        cadre.pack(fill="both", padx=22, pady=18)
        tk.Label(cadre, text=_("Mes lecteurs"), background=FOND, anchor="w",
                 font=("TkDefaultFont", 14, "bold")).pack(fill="x")
        tk.Label(cadre, background=FOND, anchor="w", justify="left", wraplength=640, foreground="#6b6458", text=_(
            "Ce que GreasED a mesuré, et ce que vous savez de vos lecteurs. Certaines choses ne se mesurent pas : "
            "un lecteur 5¼\" double densité tourne comme un 3½\", et un lecteur simple face ressemble à un "
            "double face qui lit une disquette écrite d'un seul côté. Vos réponses servent partout : bilan de "
            "santé, lectures en 40 pistes, icônes.")).pack(fill="x", pady=(4, 12))
        self.champs, self.fiches = {}, {}
        codes = [c for c in app.ORDRE_LECTEURS
                 if app.lecteurs.get(c, {}).get("etat") not in (None, "absent") or any(lire(app.config, c))]
        if not codes:
            tk.Label(cadre, text=_("Aucun lecteur connu pour l'instant : lancez « Vérifier l'installation »."),
                     background=FOND, anchor="w").pack(fill="x", pady=8)
        for code in codes:
            self._carte(cadre, code)
        bas = tk.Frame(cadre, background=FOND)
        bas.pack(fill="x", pady=(14, 0))
        ttk.Button(bas, text=_("Enregistrer"), style="Primaire.TButton", command=self._enregistrer).pack(side="right")
        ttk.Button(bas, text=_("Annuler"), command=self.destroy).pack(side="right", padx=(0, 8))
        self.bind("<Escape>", lambda e: self.destroy())
        self.update_idletasks()
        fen = app.racine
        x = fen.winfo_rootx() + max((fen.winfo_width() - self.winfo_reqwidth()) // 2, 0)
        y = fen.winfo_rooty() + max((fen.winfo_height() - self.winfo_reqheight()) // 5, 0)
        self.geometry(f"+{x}+{y}")
        self.grab_set()

    def _carte(self, parent, code):
        app = self.app
        l = app.lecteurs.get(code, {})
        nom, fmt, pistes, faces = lire(app.config, code)
        carte = tk.Frame(parent, background=PAPIER, highlightthickness=1, highlightbackground=CADRE)
        carte.pack(fill="x", pady=4)
        taille = app._taille_lecteur(code, l) if l else TAILLE_TYPE.get(fmt)
        badge = BadgeDisquette(carte, taille, l.get("densite") or "?", fond=PAPIER, cote=52)
        badge.grid(row=0, column=0, rowspan=4, padx=(12, 14), pady=12, sticky="n")
        tk.Label(carte, text=_f("Lecteur {0}", code), background=PAPIER, anchor="w",
                 font=("TkDefaultFont", 12, "bold")).grid(row=0, column=1, sticky="w", pady=(10, 0))
        mesure = app._description_lecteur(l, code) if l else _("pas détecté lors de la dernière vérification")
        if l.get("bilan"):
            b = l["bilan"]
            etat = {"ok": _("bon état"), "alerte": _("à surveiller")}.get(b["niveau"], _("problème"))
            mesure += " · " + _f("Santé : {0} ({1})", etat, langue.date_lisible(b["date"], courte=True))
        tk.Label(carte, text=_("Mesuré : ") + mesure, background=PAPIER, anchor="w", foreground="#6b6458",
                 wraplength=470, justify="left").grid(row=1, column=1, columnspan=4, sticky="w")
        v_nom = tk.StringVar(value=nom)
        ligne = tk.Frame(carte, background=PAPIER)
        ligne.grid(row=2, column=1, columnspan=4, sticky="w", pady=(8, 0))
        tk.Label(ligne, text=_("Nom :"), background=PAPIER).pack(side="left")
        ttk.Entry(ligne, textvariable=v_nom, width=34).pack(side="left", padx=(6, 0))
        ttk.Button(ligne, text=_("Chercher la fiche technique"),
                   command=lambda: self._chercher_web(v_nom.get())).pack(side="left", padx=(8, 0))
        # Fiche du modèle : base livrée avec GreasED (sources constructeur) ou modèle déjà décrit par l'utilisateur
        fiche = tk.Frame(carte, background=PAPIER)
        fiche.grid(row=4, column=1, columnspan=4, sticky="we", pady=(0, 10))
        choix = tk.Frame(carte, background=PAPIER)
        choix.grid(row=3, column=1, columnspan=4, sticky="w", pady=(8, 12))
        variables = []
        for titre, options, valeur in ((_("Disquettes :"), types(), fmt), (_("Pistes :"), pistes_possibles(), pistes),
                                       (_("Faces :"), faces_possibles(), faces)):
            tk.Label(choix, text=titre, background=PAPIER).pack(side="left", padx=(0, 4))
            libelles = [lib for _v, lib in options]
            cb = ttk.Combobox(choix, values=libelles, state="readonly", width=12)
            cb.set(dict(options).get(valeur, libelles[0]))
            cb.pack(side="left", padx=(0, 14))
            variables.append((cb, options))
        self.champs[code] = (v_nom, variables)
        maj = lambda *a, c=code: self._maj_fiche(c)
        v_nom.trace_add("write", maj)
        self.fiches[code] = (fiche, None)
        self._maj_fiche(code)

    def _maj_fiche(self, code):
        cadre, _ancienne = self.fiches[code]
        for w in cadre.winfo_children():
            w.destroy()
        v_nom, variables = self.champs[code]
        f = base_lecteurs.chercher(v_nom.get(), self.app.config.get("modeles_perso"))
        self.fiches[code] = (cadre, f)
        if not v_nom.get().strip():
            return
        if not f:
            tk.Label(cadre, background=PAPIER, anchor="w", justify="left", wraplength=560, foreground="#8a8378",
                     font=("TkDefaultFont", 8), text=_(
                         "Modèle absent de la base de GreasED. Indiquez ce que vous savez ci-dessus : ce sera "
                         "retenu pour ce modèle, et « Chercher la fiche technique » ouvre une recherche sur le web."
                     )).pack(fill="x")
            return
        origine = _("votre description") if f.get("perso") else _("fiche constructeur")
        tk.Label(cadre, background=PAPIER, anchor="w", justify="left", wraplength=560, foreground="#3b6d11",
                 font=("TkDefaultFont", 9, "bold"),
                 text=_f("{0} ({1}) : ", f["modele"], origine) + base_lecteurs.resume(f)).pack(fill="x")
        for n in f.get("notes", []):
            tk.Label(cadre, background=PAPIER, anchor="w", justify="left", wraplength=560, foreground="#5f5e5a",
                     font=("TkDefaultFont", 8), text="• " + n).pack(fill="x")
        bas = tk.Frame(cadre, background=PAPIER)
        bas.pack(fill="x", pady=(4, 0))
        ttk.Button(bas, text=_("Appliquer cette fiche"), command=lambda: self._appliquer(code, f)).pack(side="left")
        if f.get("source"):
            lien = tk.Label(bas, text=_("Source"), background=PAPIER, foreground="#c2540a", cursor="hand2",
                            font=("TkDefaultFont", 8, "underline"))
            lien.pack(side="left", padx=(10, 0))
            lien.bind("<Button-1>", lambda e, u=f["source"]: webbrowser.open(u))

    def _appliquer(self, code, f):
        """Remplit type, pistes et faces d'après la fiche (l'utilisateur garde la main avant d'enregistrer)."""
        _v_nom, variables = self.champs[code]
        valeurs = (f.get("format") or "", str(f.get("pistes") or "") if f.get("pistes") in (40, 80) else "",
                   str(f.get("faces") or ""))
        for (cb, options), v in zip(variables, valeurs):
            if v:
                cb.set(dict(options).get(v, cb.get()))

    @staticmethod
    def _chercher_web(nom):
        nom = (nom or "").strip()
        if nom:
            webbrowser.open("https://duckduckgo.com/?q=" + urllib.parse.quote(f'"{nom}" floppy drive specification'))

    def _enregistrer(self):
        app = self.app
        for code, (v_nom, variables) in self.champs.items():
            valeurs = []
            for cb, options in variables:
                inverse = {lib: v for v, lib in options}
                valeurs.append(inverse.get(cb.get(), ""))
            ecrire(app.config, code, v_nom.get(), *valeurs, classe=app._classe_vitesse(code))
            nom = v_nom.get().strip()
            if nom and not base_lecteurs.chercher(nom) and any(valeurs):
                # modèle inconnu de la base : ce que l'utilisateur en sait est gardé, pour ce modèle
                fmt, pistes, faces = valeurs
                app.config.setdefault("modeles_perso", {})[nom] = {
                    "format": fmt or None, "pistes": int(pistes) if pistes else None,
                    "faces": int(faces) if faces else None, "notes": [], "source": ""}
                execution.enregistrer_config(app.config)
        app.journaliser(_("Mes lecteurs : réglages enregistrés."), "info")
        self.destroy()
        app._afficher_lecteurs()
        app._maj_pas_fiche()

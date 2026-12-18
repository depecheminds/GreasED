"""« Mes lecteurs » : tout ce que GreasED sait de chaque lecteur, au même endroit, et modifiable.

Jusqu'ici ces informations étaient éparpillées : type de disquette (bilan ou clic droit), 40 ou 80 pistes
(question posée avant une lecture), simple face (bouton du bilan), vitesse et dernier bilan (colonne de gauche).
Rien ne se mesure ici : c'est ce que l'utilisateur sait de son matériel, qui complète ce que GreasED a mesuré.
"""
import tkinter as tk
from tkinter import ttk

import webbrowser
import urllib.parse

from . import base_lecteurs, execution, inventaire, langue
from .langue import _, _f
from .schemas import BadgeDisquette
from .composants import Bouton, placer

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
    ancien_nom = str(config.get("nom_lecteur", {}).get(code) or "")
    nom = base_lecteurs.uniforme(nom)
    poser("nom_lecteur", nom)
    inventaire.suivre_double_vitesse(config, code, ancien_nom, nom)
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
    def __init__(self, app, focus=None, fiche=False):
        """focus : lecteur dont on veut saisir le modèle (curseur dans son champ) ; fiche : ouvrir aussi sa
        fiche technique (clic sur « ⓘ fiche » dans la colonne des lecteurs)."""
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
        # Lecteurs branchés d'abord ; et une zone qui défile : avec une carte par adresse connue (A, B, 0, 1…),
        # la fenêtre dépassait l'écran et coupait les modèles proposés (« toshiba », 12/12/2026).
        branches = [c for c in codes if app.lecteurs.get(c, {}).get("etat") not in (None, "absent")]
        codes = branches + [c for c in codes if c not in branches]
        absents = [c for c in codes if c not in branches]
        if absents and branches:
            # bandeau en haut : les cartes des adresses fantômes étaient cachées en bas de la liste (15/12/2026)
            self._bandeau_absents = tk.Frame(cadre, background="#fff4e5", highlightthickness=1,
                                             highlightbackground="#f5c28a")
            self._bandeau_absents.pack(fill="x", pady=(0, 10))
            tk.Label(self._bandeau_absents, background="#fff4e5", anchor="w", justify="left", wraplength=470,
                     text=_f("Adresse(s) qui n'ont pas répondu à la dernière vérification : {0}. Si aucun lecteur "
                             "n'y est branché, vous pouvez les oublier (le lecteur reste dans « Tous mes lecteurs »).",
                             ", ".join(absents))).pack(side="left", padx=10, pady=8, fill="x", expand=True)
            Bouton(self._bandeau_absents, icone="supprimer", text=_("Oublier ces adresses…"),
                       command=lambda a=list(absents): self._oublier_plusieurs(a)).pack(side="right", padx=10, pady=8)
        zone = tk.Canvas(cadre, background=FOND, highlightthickness=0, borderwidth=0)
        barre = ttk.Scrollbar(cadre, orient="vertical", command=zone.yview)
        interieur = tk.Frame(zone, background=FOND)
        fenetre_int = zone.create_window((0, 0), window=interieur, anchor="nw")
        zone.configure(yscrollcommand=barre.set)
        self.saisies = {}            # aucun lecteur encore (première utilisation) : la fenêtre plantait
        for code in codes:
            self._carte(interieur, code)
        bas = tk.Frame(cadre, background=FOND)
        bas.pack(side="bottom", fill="x", pady=(14, 0))
        zone.pack(side="left", fill="both", expand=True)
        interieur.update_idletasks()
        # place laissée au titre, au texte d'intro et au bas de fenêtre (deux lignes depuis le 15/12/2026) :
        # mesurée plus bas ; 430 px en attendant (Annuler / Enregistrer sortaient de l'écran)
        hauteur_max = max(260, self.winfo_screenheight() - 430)
        zone.configure(width=interieur.winfo_reqwidth(), height=min(interieur.winfo_reqheight(), hauteur_max))

        def recalculer(_e=None):
            zone.configure(scrollregion=zone.bbox("all"))
            besoin = interieur.winfo_reqheight()
            zone.configure(height=min(besoin, hauteur_max))
            if besoin > hauteur_max + 1:
                if not barre.winfo_ismapped():
                    barre.pack(side="right", fill="y", before=zone)
            elif barre.winfo_ismapped():
                barre.pack_forget()
        interieur.bind("<Configure>", recalculer)
        zone.bind("<Configure>", lambda e: zone.itemconfigure(fenetre_int, width=e.width))
        recalculer()

        zone.configure(yscrollincrement=24)   # la molette (gérée pour toute l'application) avance de 3 × 24 px
        self._zone_cartes = zone
        # deux lignes : les outils, puis Annuler / Enregistrer (« Mes fiches » touchait « Annuler », 15/12/2026)
        outils = tk.Frame(bas, background=FOND)
        outils.pack(fill="x")
        Bouton(outils, text="📋 " + _f("Tous mes lecteurs ({0})…", len(inventaire.lecteurs(app.config))),
               command=lambda: FenetreInventaire(self)).pack(side="left")
        Bouton(outils, icone="etiquette", text=_("Étiquettes à imprimer…"), command=self._etiquettes).pack(side="left", padx=(8, 0))
        if app.config.get("modeles_perso"):
            Bouton(outils, text="🗂 " + _("Mes fiches…"), command=lambda: FenetreMesFiches(self)).pack(side="left",
                                                                                                padx=(8, 0))
        tk.Frame(bas, background=CADRE, height=1).pack(fill="x", pady=10)
        valider = tk.Frame(bas, background=FOND)
        valider.pack(fill="x")
        ttk.Button(valider, text=_("Enregistrer"), style="Primaire.TButton", command=self._enregistrer).pack(side="right")
        ttk.Button(valider, text=_("Annuler"), command=self.destroy).pack(side="right", padx=(0, 8))
        self.bind("<Escape>", lambda e: self.destroy())
        self.update_idletasks()
        # hauteur réelle autour de la zone des cartes : la zone prend ce qui reste de l'écran (marge 80 px)
        autour = self.winfo_reqheight() - zone.winfo_reqheight()
        # et pas plus de 520 px : la liste défile, inutile de prendre tout l'écran (demande du 15/12/2026)
        hauteur_max = max(260, min(460 if getattr(self, "_bandeau_absents", None) else 520,
                                    self.winfo_screenheight() - autour - 80))
        recalculer()
        placer(self, app.racine)
        self.grab_set()
        if focus in self.saisies:
            self.saisies[focus].focus_set()
            if fiche:
                self.after(80, lambda: self._ouvrir_fiche(focus))

    def _carte(self, parent, code):
        app = self.app
        l = app.lecteurs.get(code, {})
        nom, fmt, pistes, faces = lire(app.config, code)
        carte = tk.Frame(parent, background=PAPIER, highlightthickness=1, highlightbackground=CADRE)
        carte.pack(fill="x", pady=4)
        self._cartes = getattr(self, "_cartes", {})
        self._cartes[code] = carte
        taille = app._taille_lecteur(code, l) if l else TAILLE_TYPE.get(fmt)
        badge = BadgeDisquette(carte, taille, l.get("densite") or "?", fond=PAPIER, cote=52)
        badge.grid(row=0, column=0, rowspan=4, padx=(12, 14), pady=12, sticky="n")
        tk.Label(carte, text=_f("Lecteur {0}", code), background=PAPIER, anchor="w",
                 font=("TkDefaultFont", 12, "bold")).grid(row=0, column=1, sticky="w", pady=(10, 0))
        if l.get("etat") in (None, "absent"):
            # adresse gardée d'un ancien branchement (TEAC vu en 1 et 2 par l'adressage Shugart, 15/12/2026)
            lien = tk.Label(carte, text=_("Oublier cette adresse"), background=PAPIER, foreground="#c2540a",
                            cursor="hand2", font=("TkDefaultFont", 9, "underline"))
            lien.grid(row=0, column=4, sticky="e", padx=(0, 12), pady=(10, 0))
            lien.bind("<Button-1>", lambda e, c=code, w=carte: self._oublier(c, w))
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
        # menu déroulant de la base, mais on peut aussi taper librement (modèle absent de la base)
        perso = app.config.get("modeles_perso")
        cb_nom = ttk.Combobox(ligne, textvariable=v_nom, width=34, values=self._liste(base_lecteurs.modeles(perso)))
        self.saisies[code] = cb_nom
        cb_nom.pack(side="left", padx=(6, 0))
        # étoile : marquer ce modèle comme préféré, il remonte en tête de liste (idée du 12/12/2026)
        etoile = tk.Label(ligne, text="☆", background=PAPIER, foreground="#c2540a", cursor="hand2",
                          font=("TkDefaultFont", 15))
        etoile.pack(side="left", padx=(4, 0))
        etoile.bind("<Button-1>", lambda e, c=code: self._basculer_favori(c))
        self.etoiles = getattr(self, "etoiles", {})
        self.etoiles[code] = etoile
        cb_nom.bind("<<ComboboxSelected>>", lambda e, c=code: self._choisi_dans_liste(c))
        cb_nom.bind("<KeyRelease>", lambda e, cb=cb_nom: self._filtrer(cb))
        Bouton(ligne, icone="fiches", text=_("Fiche technique"),
                   command=lambda c=code: self._ouvrir_fiche(c)).pack(side="left", padx=(8, 0))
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

    def _oublier_plusieurs(self, codes):
        from .composants import question
        noms = sorted({self.champs[c][0].get().strip() for c in codes if c in self.champs} - {""})
        texte = _f("Oublier les adresses {0} ? Aucun lecteur n'y a répondu lors de la dernière vérification.",
                   ", ".join(codes))
        if noms:
            modele = (_("{0} reste dans « Tous mes lecteurs », avec ses mesures et ses écritures testées : seules "
                        "les adresses sont oubliées.") if len(noms) == 1 else
                      _("{0} restent dans « Tous mes lecteurs », avec leurs mesures et leurs écritures testées : "
                        "seules les adresses sont oubliées."))
            texte += "\n\n" + modele.format(", ".join(noms))
        if not question(self, _("Oublier ces adresses"), texte, oui=_("Oublier")):
            return
        for c in codes:
            carte = self._cartes.get(c)
            self._oublier(c, carte, confirmer=False)
        if getattr(self, "_bandeau_absents", None):
            self._bandeau_absents.destroy()

    def _oublier(self, code, carte, confirmer=True):
        """Retire une adresse qui ne répond plus : ses réglages disparaissent, le lecteur reste dans
        « Tous mes lecteurs » (son modèle, ses mesures, ses écritures testées)."""
        from .composants import question
        nom = self.champs[code][0].get().strip()
        texte = _f("Oublier l'adresse {0} ? Aucun lecteur n'y a répondu lors de la dernière vérification.", code)
        if nom:
            texte += "\n\n" + _f("« {0} » reste dans « Tous mes lecteurs », avec ses mesures et ses écritures "
                                  "testées : seule l'adresse est oubliée.", nom)
        if confirmer and not question(self, _("Oublier cette adresse"), texte, oui=_("Oublier")):
            return
        app = self.app
        for cle in ("nom_lecteur", "format_lecteur", "pistes_lecteur", "faces_lecteur"):
            app.config.get(cle, {}).pop(code, None)
        if (app.lecteurs.get(code) or {}).get("etat") in (None, "absent"):
            app.lecteurs.pop(code, None)
        execution.enregistrer_config(app.config)
        for d in (self.champs, self.fiches, getattr(self, "saisies", {}), getattr(self, "etoiles", {})):
            d.pop(code, None)
        if carte is not None:
            carte.destroy()
        app.journaliser(_f("Mes lecteurs : adresse {0} oubliée.", code), "info")
        app._afficher_lecteurs()

    def _favoris(self):
        return list(self.app.config.get("modeles_favoris") or [])

    def _liste(self, noms):
        return base_lecteurs.avec_favoris(noms, self._favoris())

    def _modele_saisi(self, code):
        """Nom du modèle dans le champ : celui de la base s'il est reconnu, sinon le texte tapé (sans étoile)."""
        texte = base_lecteurs.sans_etoile(self.champs[code][0].get())
        f = base_lecteurs.chercher(texte, self.app.config.get("modeles_perso")) if texte else None
        return f["modele"] if f else texte

    def _basculer_favori(self, code):
        modele = self._modele_saisi(code)
        if not modele:
            return
        favoris = self._favoris()
        if modele in favoris:
            favoris.remove(modele)
        else:
            favoris.append(modele)
        self.app.config["modeles_favoris"] = favoris
        execution.enregistrer_config(self.app.config)
        perso = self.app.config.get("modeles_perso")
        for cb in self.saisies.values():
            cb.configure(values=self._liste(base_lecteurs.modeles(perso)))
        for c in self.etoiles:
            self._maj_etoile(c)

    def _maj_etoile(self, code):
        e = getattr(self, "etoiles", {}).get(code)
        if e is not None and e.winfo_exists():
            favori = self._modele_saisi(code) in self._favoris()
            e.configure(text="★" if favori else "☆")

    def _maj_fiche(self, code):
        self._maj_etoile(code)
        cadre, _ancienne = self.fiches[code]
        for w in cadre.winfo_children():
            w.destroy()
        v_nom, variables = self.champs[code]
        f = base_lecteurs.chercher(base_lecteurs.sans_etoile(v_nom.get()), self.app.config.get("modeles_perso"))
        self.fiches[code] = (cadre, f)
        if not v_nom.get().strip():
            return
        if not f:
            proposes = base_lecteurs.suggestions(v_nom.get(), self.app.config.get("modeles_perso"))[:8]
            if proposes:
                # « SONY » tapé : on propose tout de suite les Sony connus, cliquables
                tk.Label(cadre, background=PAPIER, anchor="w", foreground="#3d3a35", font=("TkDefaultFont", 9),
                         text=_("Modèles connus qui correspondent — cliquez pour choisir :")).pack(fill="x")
                rang = tk.Frame(cadre, background=PAPIER)
                rang.pack(fill="x", pady=(4, 2))
                for m in proposes:
                    b = tk.Label(rang, text=m, background="white", foreground="#c2540a", cursor="hand2", padx=8,
                                 pady=3, highlightthickness=1, highlightbackground="#e4ddd2")
                    b.pack(side="left", padx=(0, 6))
                    b.bind("<Button-1>", lambda e, m=m, c=code: self._prendre(c, m))
                return
            tk.Label(cadre, background=PAPIER, anchor="w", justify="left", wraplength=560, foreground="#8a8378",
                     font=("TkDefaultFont", 8), text=_(
                         "Modèle absent de la base de GreasED (ouvrez la liste ▾ pour voir ceux qu'elle connaît). "
                         "Indiquez ce que vous savez ci-dessus : ce sera retenu pour ce modèle, et « Chercher la "
                         "fiche technique » ouvre une recherche sur le web."
                     )).pack(fill="x")
            return
        # « fiche constructeur » seulement s'il y a un document du fabricant (Toshiba FDD 5623A0K, 13/12/2026)
        sans_doc = f.get("constructeur") is False
        origine = ((_("fiche complétée par vous") if sans_doc else _("fiche constructeur complétée par vous"))
                   if f.get("complete") else _("votre description") if f.get("perso") else
                   _("fiche sans document du fabricant") if sans_doc else _("fiche constructeur"))
        tk.Label(cadre, background=PAPIER, anchor="w", justify="left", wraplength=560, foreground="#3b6d11",
                 font=("TkDefaultFont", 9, "bold"),
                 text=_f("{0} ({1}) : ", f["modele"], origine) + base_lecteurs.resume(f)).pack(fill="x")
        for n in f.get("notes", []):
            tk.Label(cadre, background=PAPIER, anchor="w", justify="left", wraplength=560, foreground="#5f5e5a",
                     font=("TkDefaultFont", 8), text="• " + n).pack(fill="x")
        bas = tk.Frame(cadre, background=PAPIER)
        bas.pack(fill="x", pady=(4, 0))
        Bouton(bas, icone="appliquer", text=_("Appliquer cette fiche"), command=lambda: self._appliquer(code, f)).pack(side="left")
        if f.get("source"):
            lien = tk.Label(bas, text=_("Source"), background=PAPIER, foreground="#c2540a", cursor="hand2",
                            font=("TkDefaultFont", 8, "underline"))
            lien.pack(side="left", padx=(10, 0))
            lien.bind("<Button-1>", lambda e, u=f["source"]: webbrowser.open(u))

    def _filtrer(self, cb):
        """La liste déroulante ne garde que les modèles qui correspondent à ce qui est tapé."""
        perso = self.app.config.get("modeles_perso")
        texte = cb.get()
        cb.configure(values=self._liste(base_lecteurs.suggestions(texte, perso) or base_lecteurs.modeles(perso)
                                        if texte.strip() else base_lecteurs.modeles(perso)))

    def _prendre(self, code, modele):
        self.champs[code][0].set(modele)
        self._choisi_dans_liste(code)

    def _choisi_dans_liste(self, code):
        """Un modèle choisi dans la liste : ses caractéristiques remplissent les réglages tout de suite."""
        v_nom, _variables = self.champs[code]
        if v_nom.get().startswith(base_lecteurs.ETOILE.strip()):
            v_nom.set(base_lecteurs.uniforme(base_lecteurs.sans_etoile(v_nom.get())))     # l'étoile n'est qu'un repère dans la liste
        f = base_lecteurs.chercher(v_nom.get(), self.app.config.get("modeles_perso"))
        if f:
            self._appliquer(code, f)

    def _appliquer(self, code, f):
        """Remplit type, pistes et faces d'après la fiche (l'utilisateur garde la main avant d'enregistrer)."""
        _v_nom, variables = self.champs[code]
        valeurs = (f.get("format") or "", str(f.get("pistes") or "") if f.get("pistes") in (40, 80) else "",
                   str(f.get("faces") or ""))
        for (cb, options), v in zip(variables, valeurs):
            if v:
                cb.set(dict(options).get(v, cb.get()))

    def _ouvrir_fiche(self, code):
        FenetreFiche(self, code, self.champs[code][0].get())

    @staticmethod
    def _chercher_web(nom):
        nom = (nom or "").strip()
        if nom:
            webbrowser.open("https://duckduckgo.com/?q=" + urllib.parse.quote(f'"{nom}" floppy drive specification'))

    def _valeurs_saisies(self, code):
        """(nom, type, pistes, faces) tels qu'affichés, enregistrés ou non."""
        v_nom, variables = self.champs[code]
        valeurs = []
        for cb, options in variables:
            inverse = {lib: v for v, lib in options}
            valeurs.append(inverse.get(cb.get(), ""))
        return (base_lecteurs.sans_etoile(v_nom.get()).strip(), *valeurs)

    def _etiquettes(self):
        """Une étiquette par lecteur, à coller sur son boîtier (DYMO 99012, demande du 12/12/2026). On prend
        ce qui est affiché : pas besoin d'enregistrer d'abord."""
        from . import etiquettes
        app = self.app
        inv = inventaire.lecteurs(app.config)
        # une étiquette par lecteur réel, pas par adresse : un lecteur vu un jour à une autre adresse (TEAC
        # vu par l'adresse Shugart 1 le 13/12) donnait deux étiquettes identiques (constaté le 15/12/2026).
        # À nom égal, on garde l'adresse où le lecteur répond en ce moment, sinon la première.
        retenus = {}
        for code in self.champs:
            nom = (self._valeurs_saisies(code)[0] or "").strip()
            cle = nom.lower() or "#" + code
            branche = (app.lecteurs.get(code) or {}).get("etat") not in (None, "absent")
            if cle not in retenus or (branche and not retenus[cle][1]):
                retenus[cle] = (code, branche)
        codes = [c for c in self.champs if any(c == r[0] for r in retenus.values())]
        def mesure_de(code):
            m = dict(app.lecteurs.get(code) or {})
            if m.get("rpm") and app.double_vitesse(code):
                m["vitesses"] = "300/360"
            elif app.vitesse_fixe_360(code):
                m["vitesse_fixe"] = True
            return m
        liste = [etiquettes.donnees(code, *self._valeurs_saisies(code), mesure=mesure_de(code),
                                    perso=app.config.get("modeles_perso"),
                                    ecritures=inv.get(self._valeurs_saisies(code)[0], {}).get("ecritures"),
                                    note=inv.get(self._valeurs_saisies(code)[0], {}).get("note"))
                 for code in codes]
        # puis tous les lecteurs de l'inventaire qui ne sont pas branchés en ce moment (12/12/2026 : neuf lecteurs
        # testés, seuls les deux derniers branchés apparaissaient)
        deja = {d["modele"] for d in liste if not d.get("vide")}
        for nom, f in sorted(inventaire.lecteurs(app.config).items(), key=lambda x: base_lecteurs.cle_tri(x[0])):
            if nom in deja:
                continue
            mesure = {"etat": "disquette", "rpm": f.get("rpm"), "bilan": f.get("bilan"),
                      "vitesses": f.get("vitesses")} if f.get("rpm") else {"bilan": f.get("bilan")}
            liste.append(etiquettes.donnees(f.get("adresse") or "?", nom, f.get("format") or "",
                                            str(f.get("pistes") or ""), str(f.get("faces") or ""), mesure=mesure,
                                            perso=app.config.get("modeles_perso"), ecritures=f.get("ecritures"),
                                            note=f.get("note")))
        if not liste:
            return
        chemin = etiquettes.ouvrir(liste)
        app.journaliser(_f("Étiquettes des lecteurs ouvertes dans le navigateur ({0}).", chemin), "info")

    def _enregistrer(self):
        app = self.app
        for code, (v_nom, variables) in self.champs.items():
            v_nom.set(base_lecteurs.uniforme(base_lecteurs.sans_etoile(v_nom.get())))     # jamais d'étoile dans le nom enregistré
            valeurs = []
            for cb, options in variables:
                inverse = {lib: v for v, lib in options}
                valeurs.append(inverse.get(cb.get(), ""))
            ecrire(app.config, code, v_nom.get(), *valeurs, classe=app._classe_vitesse(code))
            nom = v_nom.get().strip()
            if nom and not base_lecteurs.chercher(nom) and any(valeurs):
                # modèle inconnu de la base : ce que l'utilisateur en sait est gardé, pour ce modèle
                fmt, pistes, faces = valeurs
                fiche = app.config.setdefault("modeles_perso", {}).setdefault(nom, {})
                fiche.update({k: v for k, v in (("format", fmt or None), ("pistes", int(pistes) if pistes else None),
                                                ("faces", int(faces) if faces else None)) if v})
                execution.enregistrer_config(app.config)
        for code in self.champs:
            inventaire.depuis_adresse(app.config, code, app.lecteurs.get(code))
        execution.enregistrer_config(app.config)
        app.journaliser(_("Mes lecteurs : réglages enregistrés."), "info")
        self.destroy()
        app._afficher_lecteurs()
        app._maj_pas_fiche()


class FenetreFiche(tk.Toplevel):
    """Fiche technique succincte d'un lecteur, dans GreasED : caractéristiques en tableau, remarques, source.
    La base livrée couvre les lecteurs les plus courants ; chacun peut la compléter ou la corriger
    (« ✎ Compléter ou corriger »), ou créer la fiche d'un modèle absent. Ces ajouts restent dans les
    réglages de l'utilisateur et l'emportent sur la base (demandes du 12/12/2026)."""

    def __init__(self, mes, code, saisie):
        super().__init__(mes, background=FOND)
        self.mes, self.app, self.code, self.saisie = mes, mes.app, code, saisie
        self.transient(mes)
        self.resizable(False, False)
        self.title(_("Fiche technique"))
        self.cadre = tk.Frame(self, background=FOND)
        self.cadre.pack(fill="both", padx=22, pady=18)
        self.bind("<Escape>", lambda e: self.destroy())
        self._lire()
        self._afficher()
        placer(self, mes)
        self._parent = mes
        self.grab_set()

    def _lire(self):
        self.fiche = base_lecteurs.chercher(self.saisie, self.app.config.get("modeles_perso"))

    def _vider(self):
        for w in self.cadre.winfo_children():
            w.destroy()

    def _lignes(self, f):
        nd = _("non documenté")
        return nd, [
            (_("Format"), {"5": '5¼"', "35": '3½"', "3": '3"'}.get(f.get("format"), nd)),
            (_("Pistes par face"), str(f["pistes"]) if f.get("pistes") else nd),
            (_("Faces (têtes)"), {1: _("1 — simple face"), 2: _("2 — double face")}.get(f.get("faces"), nd)),
            (_("Densités"), f.get("densites") or nd),
            (_("Vitesse de rotation"), base_lecteurs.vitesse(f["rpm"]) if f.get("rpm") else nd),
            (_("Tolérance de vitesse"), _f("± {0} %", langue.nombre(f["tolerance_pct"], 0 if float(f["tolerance_pct"]).is_integer() else 1)) if f.get("tolerance_pct") else nd),
            (_("Densité de pistes"), (str(f["tpi"]) + " tpi") if f.get("tpi") else nd),
            (_("Temps piste à piste"), _f("{0} ms", f["pas_ms"]) if f.get("pas_ms") else nd),
            (_("Stabilisation de la tête"), _f("{0} ms", f["stabilisation_ms"]) if f.get("stabilisation_ms") else nd),
        ]

    def _afficher(self):
        self._vider()
        f, cadre = self.fiche, self.cadre
        if not f:
            tk.Label(cadre, text=self.saisie.strip() or _("Lecteur sans nom"), background=FOND, anchor="w",
                     font=("TkDefaultFont", 14, "bold")).pack(fill="x")
            tk.Label(cadre, background=FOND, anchor="w", justify="left", wraplength=470, text=_(
                "Ce modèle n'est pas (encore) dans la base de GreasED. Choisissez-le dans la liste ▾ s'il y "
                "figure sous un autre nom ; sinon, créez sa fiche avec ce que vous savez (étiquette du lecteur, "
                "manuel, recherche sur le web) : elle sera retenue pour ce modèle.")).pack(fill="x", pady=(8, 0))
        else:
            self.title(_f("Fiche technique — {0}", f["modele"]))
            tete = tk.Frame(cadre, background=FOND)
            tete.pack(fill="x")
            BadgeDisquette(tete, TAILLE_TYPE.get(f.get("format")), "HD" if "HD" in (f.get("densites") or "") else "DD",
                           fond=FOND, cote=56).pack(side="left", padx=(0, 14))
            col = tk.Frame(tete, background=FOND)
            col.pack(side="left", fill="x")
            tk.Label(col, text=f["modele"], background=FOND, anchor="w", font=("TkDefaultFont", 15, "bold")).pack(fill="x")
            if f.get("complete") and f.get("constructeur", True):
                origine = _f("Fiche constructeur — {0}, complétée par vous", f.get("fabricant") or "")
            elif f.get("complete"):
                origine = _f("{0} — complétée par vous", f.get("modele") or "")
            elif f.get("perso"):
                origine = _("Votre fiche")
            elif f.get("constructeur", True):
                origine = _f("Fiche constructeur — {0}", f.get("fabricant") or "")
            else:
                # pas de document du fabricant trouvé : le dire plutôt que laisser croire à une fiche officielle
                origine = (_f("{0} — sans fiche du fabricant : d'après la source indiquée", f.get("fabricant") or "")
                           if f.get("source") else
                           _f("{0} — sans fiche du fabricant : voir « À savoir »", f.get("fabricant") or ""))
            tk.Label(col, text=origine, background=FOND, foreground="#6b6458", anchor="w").pack(fill="x")
            table = tk.Frame(cadre, background=CADRE)
            table.pack(fill="x", pady=(14, 0))
            nd, lignes = self._lignes(f)
            for n, (titre, valeur) in enumerate(lignes):
                fond = "#ffffff" if n % 2 == 0 else PAPIER
                tk.Label(table, text=titre, background=fond, anchor="w", padx=10, pady=5, width=24,
                         foreground="#5f5e5a").grid(row=n, column=0, sticky="nsew", padx=(1, 0), pady=(1 if n == 0 else 0, 1))
                tk.Label(table, text=valeur, background=fond, anchor="w", padx=10, pady=5, width=36,
                         foreground="#8a8378" if valeur == nd else "#1f1d1a",
                         font=("TkDefaultFont", 10, "normal" if valeur == nd else "bold")
                         ).grid(row=n, column=1, sticky="nsew", padx=(0, 1), pady=(1 if n == 0 else 0, 1))
            if f.get("notes"):
                tk.Label(cadre, text=_("À savoir"), background=FOND, anchor="w",
                         font=("TkDefaultFont", 11, "bold")).pack(fill="x", pady=(14, 4))
                for note in f["notes"]:
                    tk.Label(cadre, text="•  " + note, background=FOND, anchor="w", justify="left",
                             wraplength=480).pack(fill="x", pady=1)
            if f.get("pas_ms"):
                tk.Label(cadre, background="#fff8ee", anchor="w", justify="left", wraplength=480, padx=10, pady=6,
                         text=_f("Réglage conseillé : la tête ne doit pas être déplacée plus vite que {0} ms par "
                                 "pas (Lecteurs → « Vitesse de déplacement de la tête »). Plus lent ne "
                                 "gêne jamais.", f["pas_ms"])).pack(fill="x", pady=(12, 0))
        bas = tk.Frame(cadre, background=FOND)
        bas.pack(fill="x", pady=(16, 0))
        ttk.Button(bas, text=_("Fermer"), command=self.destroy).pack(side="right")
        if f:
            Bouton(bas, icone="appliquer", text=_("Appliquer à ce lecteur"), style="Primaire.TButton",
                       command=lambda: (self.mes._appliquer(self.code, f), self.destroy())).pack(side="right", padx=(0, 8))
        Bouton(bas, text=_("✎  Compléter ou corriger") if f else _("✎  Créer la fiche"),
                   command=self._modifier).pack(side="right", padx=(0, 8))
        liens = tk.Frame(cadre, background=FOND)
        liens.pack(fill="x", pady=(8, 0))
        if f and f.get("source"):
            self._lien(liens, _("Source"), lambda u=f["source"]: webbrowser.open(u))
        self._lien(liens, _("Rechercher sur le web"),
                   lambda: FenetreMesLecteurs._chercher_web((f or {}).get("modele") or self.saisie))

    @staticmethod
    def _lien(parent, texte, action):
        l = tk.Label(parent, text=texte, background=FOND, foreground="#c2540a", cursor="hand2",
                     font=("TkDefaultFont", 9, "underline"))
        l.pack(side="left", padx=(0, 14))
        l.bind("<Button-1>", lambda e: action())

    def _modifier(self):
        """Mode édition : tous les champs, les remarques, la source. Rien n'est imposé : un champ vide = non documenté."""
        self._vider()
        f = self.fiche or {}
        cadre = self.cadre
        tk.Label(cadre, text=_f("Fiche de « {0} »", f.get("modele") or self.saisie.strip()), background=FOND,
                 anchor="w", font=("TkDefaultFont", 14, "bold")).pack(fill="x")
        tk.Label(cadre, background=FOND, anchor="w", justify="left", wraplength=480, foreground="#6b6458", text=_(
            "Laissez vide ce que vous ne savez pas. Vos valeurs restent dans votre GreasED et passent avant "
            "celles de la base. Indiquez la source (manuel, étiquette, page web) : c'est ce qui permettra de "
            "partager la fiche.")).pack(fill="x", pady=(4, 10))
        g = tk.Frame(cadre, background=FOND)
        g.pack(fill="x")
        self.saisies = {}

        def champ(r, titre, cle, largeur=30, valeurs=None, valeur=""):
            tk.Label(g, text=titre, background=FOND, anchor="w").grid(row=r, column=0, sticky="w", pady=3)
            if valeurs:
                w = ttk.Combobox(g, values=[l for _v, l in valeurs], state="readonly", width=largeur - 2)
                w.set(dict(valeurs).get(valeur, valeurs[0][1]))
                self.saisies[cle] = (w, valeurs)
            else:
                w = ttk.Entry(g, width=largeur)
                w.insert(0, "" if valeur in (None, "") else str(valeur))
                self.saisies[cle] = (w, None)
            w.grid(row=r, column=1, sticky="w", padx=(10, 0), pady=3)

        champ(0, _("Fabricant"), "fabricant", valeur=f.get("fabricant"))
        champ(1, _("Format"), "format", valeurs=types(), valeur=f.get("format") or "")
        champ(2, _("Pistes par face"), "pistes", 8, valeur=f.get("pistes"))
        champ(3, _("Faces (têtes)"), "faces", valeurs=faces_possibles(), valeur=str(f.get("faces") or ""))
        champ(4, _("Densités (ex. DD / HD)"), "densites", valeur=f.get("densites"))
        champ(5, _("Vitesse (tr/min)"), "rpm", valeur=f.get("rpm"))
        champ(10, _("Tolérance de vitesse (± %)"), "tolerance_pct", 8, valeur=f.get("tolerance_pct"))
        champ(6, _("Densité de pistes (tpi)"), "tpi", 8, valeur=f.get("tpi"))
        champ(7, _("Temps piste à piste (ms)"), "pas_ms", 8, valeur=f.get("pas_ms"))
        champ(8, _("Stabilisation de la tête (ms)"), "stabilisation_ms", 8, valeur=f.get("stabilisation_ms"))
        champ(9, _("Source (adresse ou référence)"), "source", 48, valeur=f.get("source"))
        tk.Label(cadre, text=_("Remarques (une par ligne)"), background=FOND, anchor="w").pack(fill="x", pady=(10, 2))
        self.t_notes = tk.Text(cadre, height=5, width=60, wrap="word", relief="solid", borderwidth=1)
        self.t_notes.insert("1.0", "\n".join(f.get("notes") or []))
        self.t_notes.pack(fill="x")
        bas = tk.Frame(cadre, background=FOND)
        bas.pack(fill="x", pady=(14, 0))
        Bouton(bas, icone="appliquer", text=_("Enregistrer la fiche"), style="Primaire.TButton",
                   command=self._enregistrer).pack(side="right")
        ttk.Button(bas, text=_("Annuler"), command=self._afficher).pack(side="right", padx=(0, 8))
        if self.fiche and self.fiche.get("perso"):
            Bouton(bas, icone="reinit", text=_("Revenir à la fiche d'origine") if self.fiche.get("complete")
                       else _("Supprimer ma fiche"), command=self._oublier).pack(side="left")

    def _valeurs(self):
        v = {}
        for cle, (w, valeurs) in self.saisies.items():
            texte = w.get().strip()
            if valeurs:
                texte = {l: x for x, l in valeurs}.get(texte, "")
            if cle in ("pistes", "tpi", "faces"):
                try:
                    texte = int(texte) if texte else None
                except ValueError:
                    texte = None
            elif cle in ("pas_ms", "stabilisation_ms", "tolerance_pct"):
                try:
                    n = float(texte.replace(",", ".")) if texte else None
                    texte = int(n) if n is not None and n == int(n) else n
                except ValueError:
                    texte = None
            v[cle] = texte if texte not in ("",) else None
        v["notes"] = [l.strip() for l in self.t_notes.get("1.0", "end").splitlines() if l.strip()]
        return v

    def _modele(self):
        return (self.fiche or {}).get("modele") or base_lecteurs.uniforme(self.saisie)

    def _enregistrer(self):
        modele = self._modele()
        if not modele:
            return
        valeurs = self._valeurs()
        base = next((b for b in base_lecteurs.fiches() if b["modele"] == modele), None)
        if base:                                    # ne garder que ce qui diffère de la base
            valeurs = {c: x for c, x in valeurs.items() if x not in (None, [], "") and x != base.get(c)}
        self.app.config.setdefault("modeles_perso", {})[modele] = valeurs
        execution.enregistrer_config(self.app.config)
        self.app.journaliser(_f("Fiche du lecteur « {0} » enregistrée.", modele), "info")
        self._apres_changement()

    def _oublier(self):
        self.app.config.get("modeles_perso", {}).pop(self._modele(), None)
        execution.enregistrer_config(self.app.config)
        self._apres_changement()

    def _apres_changement(self):
        self._lire()
        self._afficher()
        try:
            self.mes._maj_fiche(self.code)
        except tk.TclError:
            pass

    def destroy(self):
        parent = getattr(self, "_parent", None)
        super().destroy()
        try:
            if parent is not None and parent.winfo_exists():
                parent.grab_set()               # « Mes lecteurs » reste au premier plan
        except tk.TclError:
            pass


class FenetreMesFiches(tk.Toplevel):
    """Les fiches que l'utilisateur a créées ou corrigées, et elles seules : les supprimer sans jamais toucher à
    celles livrées avec GreasED (demande du 12/12/2026, après la fiche « Tandon » qui masquait le TM50-1).
    Une fiche de la base corrigée revient simplement à l'origine."""

    def __init__(self, mes):
        super().__init__(mes, background=FOND)
        self.mes, self.app = mes, mes.app
        self.transient(mes)
        self.title(_("Mes fiches"))
        self.resizable(False, False)
        self._parent = mes
        self.cadre = tk.Frame(self, background=FOND, padx=20, pady=16)
        self.cadre.pack(fill="both", expand=True)
        self._afficher()
        placer(self, mes)
        self.grab_set()
        self.bind("<Escape>", lambda e: self.destroy())

    def _afficher(self):
        for w in self.cadre.winfo_children():
            w.destroy()
        tk.Label(self.cadre, text=_("Mes fiches"), font=("TkDefaultFont", 14, "bold"), background=FOND,
                 anchor="w").pack(fill="x")
        tk.Label(self.cadre, text=_("Les fiches que vous avez créées ou corrigées. Celles livrées avec GreasED ne "
                                    "figurent pas ici : elles ne peuvent pas être supprimées."),
                 background=FOND, anchor="w", justify="left", wraplength=460).pack(fill="x", pady=(4, 12))
        perso = self.app.config.get("modeles_perso", {})
        base = {f["modele"] for f in base_lecteurs.fiches()}
        if not perso:
            tk.Label(self.cadre, text=_("Aucune fiche à vous pour l'instant."), background=FOND,
                     anchor="w").pack(fill="x", pady=6)
        for modele in sorted(perso, key=base_lecteurs.cle_tri):
            ligne = tk.Frame(self.cadre, background=PAPIER, highlightbackground=CADRE, highlightthickness=1,
                             padx=10, pady=6)
            ligne.pack(fill="x", pady=3)
            corrigee = modele in base
            col = tk.Frame(ligne, background=PAPIER)
            col.pack(side="left", fill="x", expand=True)
            tk.Label(col, text=modele, font=("TkDefaultFont", 10, "bold"), background=PAPIER, anchor="w").pack(fill="x")
            tk.Label(col, text=_("correction d'une fiche livrée avec GreasED") if corrigee
                     else _("fiche créée par vous"), background=PAPIER, fg="#6b7280", anchor="w").pack(fill="x")
            Bouton(ligne, icone="reinit", text=_("Revenir à l'origine") if corrigee else _("Supprimer"),
                       command=lambda m=modele, c=corrigee: self._supprimer(m, c)).pack(side="right")
        bas = tk.Frame(self.cadre, background=FOND)
        bas.pack(fill="x", pady=(14, 0))
        ttk.Button(bas, text=_("Fermer"), command=self.destroy).pack(side="right")

    def _supprimer(self, modele, corrigee):
        from .composants import question
        texte = (_f("Oublier vos corrections de la fiche « {0} » ? La fiche livrée avec GreasED reste.", modele)
                 if corrigee else
                 _f("Supprimer votre fiche « {0} » ? Les lecteurs qui portent ce nom gardent leur nom, mais "
                    "n'auront plus de fiche.", modele))
        if not question(self, _("Mes fiches"), texte, oui=_("Revenir à l'origine") if corrigee else _("Supprimer")):
            return
        self.app.config.get("modeles_perso", {}).pop(modele, None)
        favoris = self.app.config.get("modeles_favoris") or []
        if not corrigee and modele in favoris:
            favoris.remove(modele)
        execution.enregistrer_config(self.app.config)
        self.app.journaliser(_f("Mes fiches : « {0} » supprimée.", modele) if not corrigee
                             else _f("Mes fiches : « {0} » revenue à l'origine.", modele), "info")
        perso = self.app.config.get("modeles_perso")
        for code, cb in getattr(self.mes, "saisies", {}).items():
            cb.configure(values=self.mes._liste(base_lecteurs.modeles(perso)))
            try:
                self.mes._maj_fiche(code)
            except tk.TclError:
                pass
        self._afficher()

    def destroy(self):
        parent = getattr(self, "_parent", None)
        super().destroy()
        try:
            if parent is not None and parent.winfo_exists():
                parent.grab_set()
        except tk.TclError:
            pass


class FenetreInventaire(tk.Toplevel):
    """Tous les lecteurs de l'utilisateur, branchés ou non (inventaire), avec leurs dernières mesures.
    Retirer un lecteur, importer ou exporter la liste (JSON)."""

    def __init__(self, mes):
        super().__init__(mes, background=FOND)
        self.mes, self.app = mes, mes.app
        self.transient(mes)
        self.title(_("Tous mes lecteurs"))
        self._parent = mes
        self.cadre = tk.Frame(self, background=FOND, padx=20, pady=16)
        self.cadre.pack(fill="both", expand=True)
        self._afficher()
        placer(self, mes)
        self.grab_set()
        self.bind("<Escape>", lambda e: self.destroy())

    def _afficher(self):
        position = self._zone.yview()[0] if getattr(self, "_zone", None) is not None else 0
        for w in self.cadre.winfo_children():
            w.destroy()
        tk.Label(self.cadre, text=_("Tous mes lecteurs"), font=("TkDefaultFont", 14, "bold"), background=FOND,
                 anchor="w").pack(fill="x")
        tk.Label(self.cadre, text=_("Chaque lecteur nommé dans « Mes lecteurs » est ajouté ici quand il passe une "
                                    "vérification ou un bilan, et y reste même débranché. Les étiquettes reprennent "
                                    "toute la liste."),
                 background=FOND, anchor="w", justify="left", wraplength=560).pack(fill="x", pady=(4, 10))
        inv = inventaire.lecteurs(self.app.config)
        # Pied posé en premier, liste qui défile : avec dix lecteurs, la fenêtre dépassait l'écran et « Fermer »,
        # « Importer… » et les derniers lecteurs étaient hors d'atteinte (18/12/2026).
        bas = tk.Frame(self.cadre, background=FOND)
        bas.pack(side="bottom", fill="x", pady=(14, 0))
        contenant = tk.Frame(self.cadre, background=FOND)
        contenant.pack(fill="both", expand=True)
        self._zone = toile = tk.Canvas(contenant, background=FOND, highlightthickness=0, borderwidth=0,
                                       yscrollincrement=24)
        barre = ttk.Scrollbar(contenant, orient="vertical", command=toile.yview)
        toile.configure(yscrollcommand=barre.set)
        toile.pack(side="left", fill="both", expand=True)
        zone = tk.Frame(toile, background=FOND)
        interieur = toile.create_window((0, 0), window=zone, anchor="nw")
        toile.bind("<Configure>", lambda e: toile.itemconfigure(interieur, width=e.width))
        if not inv:
            tk.Label(zone, text=_("Aucun lecteur pour l'instant."), background=FOND, anchor="w").pack(fill="x", pady=6)
        etats = {"ok": _("bon état"), "alerte": _("à surveiller")}
        for nom in sorted(inv, key=base_lecteurs.cle_tri):
            f = inv[nom]
            ligne = tk.Frame(zone, background=PAPIER, highlightbackground=CADRE, highlightthickness=1, padx=10, pady=5)
            ligne.pack(fill="x", pady=2)
            col = tk.Frame(ligne, background=PAPIER)
            col.pack(side="left", fill="x", expand=True)
            haut = tk.Frame(col, background=PAPIER)
            haut.pack(fill="x")
            tk.Label(haut, text=nom, font=("TkDefaultFont", 10, "bold"), background=PAPIER, anchor="w").pack(side="left")
            if any(f.get(c) for c in inventaire.MESURES):
                # lien discret sur la ligne du nom (la place y est libre) : mesures d'un autre lecteur après un
                # renommage (17/12/2026)
                lien = tk.Label(haut, text=_("Mesures fausses ?"), background=PAPIER, foreground="#c2540a",
                                cursor="hand2", font=("TkDefaultFont", 8, "underline"))
                lien.pack(side="right", padx=(0, 12))
                lien.bind("<Button-1>", lambda e, n=nom: self._effacer_mesures(n))
            morceaux = [TAILLE_TYPE.get(str(f.get("format") or ""), "") and TAILLE_TYPE[str(f["format"])] + '"',
                        _f("{0} pistes", f["pistes"]) if f.get("pistes") else "",
                        (_("simple face") if str(f.get("faces")) == "1" else _("double face")) if f.get("faces") else "",
                        _f("{0} tr/min (double vitesse)", f["vitesses"]) if f.get("vitesses") else
                        _f("{0} tr/min", langue.nombre(f["rpm"], 1)) if f.get("rpm") else "",
                        _f("adresse {0}", f["adresse"]) if f.get("adresse") else ""]
            b = f.get("bilan") or {}
            if b:
                morceaux.append(_f("santé : {0} ({1})", etats.get(b.get("niveau"), _("problème")),
                                   langue.date_lisible(b.get("date", ""), courte=True)))
            if f.get("depuis_nettoyage") is not None:
                # protection des disquettes (0.25) : lectures faites depuis le dernier nettoyage des têtes
                morceaux.append(_f("{0} lecture(s) depuis le dernier nettoyage", f["depuis_nettoyage"])
                                if f.get("nettoyage") else _f("{0} lecture(s), nettoyage non noté",
                                                              f["depuis_nettoyage"]))
            tk.Label(col, text=" · ".join(m for m in morceaux if m), background=PAPIER, fg="#6b7280",
                     anchor="w", justify="left", wraplength=560).pack(fill="x")
            note = str(f.get("note") or "")
            if note:
                tk.Label(col, text=_f("Note : {0}", note), background=PAPIER, foreground="#1f2937", anchor="w",
                         justify="left", wraplength=560).pack(anchor="w")
            lien_note = tk.Label(col, text=_("Modifier la note") if note else "＋ " + _("Ajouter une note"),
                                 background=PAPIER, foreground="#c2540a", cursor="hand2", anchor="w",
                                 font=("TkDefaultFont", 9, "underline"))
            lien_note.pack(anchor="w")
            lien_note.bind("<Button-1>", lambda e, n=nom: self._modifier_note(n))
            Bouton(ligne, icone="supprimer", text=_("Retirer"), command=lambda n=nom: self._retirer(n)).pack(side="right")
        Bouton(bas, icone="importer", text=_("Importer…"), command=self._importer).pack(side="left")
        Bouton(bas, icone="exporter", text=_("Exporter…"), command=self._exporter).pack(side="left", padx=(8, 0))
        ttk.Button(bas, text=_("Fermer"), command=self.destroy).pack(side="right")
        zone.update_idletasks()
        besoin = zone.winfo_reqheight()
        hauteur = min(besoin, 520, max(200, self.winfo_screenheight() - 330))
        toile.configure(width=zone.winfo_reqwidth(), height=hauteur, scrollregion=(0, 0, zone.winfo_reqwidth(), besoin))
        if besoin > hauteur:
            barre.pack(side="right", fill="y", before=toile)
        toile.yview_moveto(position)

    def _modifier_note(self, nom):
        """Note libre sur un exemplaire : sa provenance, une réparation (« Vient du TRS-80 Model 4P », 18/12/2026)."""
        f = tk.Toplevel(self, background=FOND, padx=20, pady=16)
        f.title(_("Note sur ce lecteur"))
        f.transient(self)
        f.resizable(False, False)
        tk.Label(f, text=nom, font=("TkDefaultFont", 12, "bold"), background=FOND, anchor="w").pack(fill="x")
        tk.Label(f, text=_("Sa provenance, une réparation, un réglage… Elle s'imprime aussi sur l'étiquette : "
                           "restez court (120 caractères au plus)."), background=FOND, anchor="w", justify="left",
                 wraplength=440).pack(fill="x", pady=(4, 8))
        v = tk.StringVar(value=str(inventaire.lecteurs(self.app.config).get(nom, {}).get("note") or ""))
        v.trace_add("write", lambda *a: len(v.get()) > 120 and v.set(v.get()[:120]))
        champ = ttk.Entry(f, textvariable=v, width=60)
        champ.pack(fill="x")

        def valider(_e=None):
            inventaire.changer_note(self.app.config, nom, v.get())
            execution.enregistrer_config(self.app.config)
            f.destroy()
            self._afficher()
        bas = tk.Frame(f, background=FOND)
        bas.pack(fill="x", pady=(14, 0))
        ttk.Button(bas, text=_("Enregistrer"), style="Primaire.TButton", command=valider).pack(side="right")
        ttk.Button(bas, text=_("Annuler"), command=f.destroy).pack(side="right", padx=(0, 8))
        f.bind("<Return>", valider)
        f.bind("<Escape>", lambda e: f.destroy())
        placer(f, self)
        f.grab_set()
        f.bind("<Destroy>", lambda e: e.widget is f and self.winfo_exists() and self.grab_set())
        champ.focus_set()

    def _effacer_mesures(self, nom):
        from .composants import question
        if not question(self, _("Mesures fausses ?"),
                        _f("Effacer la vitesse, l'adresse et le bilan notés pour « {0} » ?\n\nÀ faire si ces mesures "
                           "viennent d'un autre lecteur, par exemple après avoir renommé un lecteur. Les lectures et "
                           "les écritures testées restent. Le prochain bilan de ce lecteur remettra des mesures "
                           "justes, et son étiquette avec.", nom), oui=_("Effacer ces mesures")):
            return
        inventaire.effacer_mesures(self.app.config, nom)
        execution.enregistrer_config(self.app.config)
        self._afficher()

    def _retirer(self, nom):
        from .composants import question
        if not question(self, _("Tous mes lecteurs"), _f("Retirer « {0} » de la liste ? Ses réglages dans « Mes "
                                                        "lecteurs » ne changent pas.", nom), oui=_("Retirer")):
            return
        inventaire.retirer(self.app.config, nom)
        execution.enregistrer_config(self.app.config)
        self._afficher()

    def _importer(self):
        from tkinter import filedialog
        from .composants import info
        chemin = filedialog.askopenfilename(parent=self, title=_("Importer une liste de lecteurs"),
                                            filetypes=[(_("Liste de lecteurs"), "*.json"), (_("Tous les fichiers"), "*")])
        if not chemin:
            return
        try:
            n = inventaire.importer(self.app.config, chemin)
        except (OSError, ValueError) as err:
            return info(self, _("Tous mes lecteurs"), _f("Ce fichier ne contient pas de liste de lecteurs lisible "
                                                         "({0}).", err))
        execution.enregistrer_config(self.app.config)
        self.app.journaliser(_f("Tous mes lecteurs : {0} lecteur(s) importé(s).", n), "info")
        self._afficher()

    def _exporter(self):
        from tkinter import filedialog
        chemin = filedialog.asksaveasfilename(parent=self, title=_("Exporter la liste de lecteurs"),
                                              defaultextension=".json", initialfile="mes-lecteurs.json",
                                              filetypes=[(_("Liste de lecteurs"), "*.json")])
        if chemin:
            n = inventaire.exporter(self.app.config, chemin)
            self.app.journaliser(_f("Tous mes lecteurs : {0} lecteur(s) exporté(s) vers {1}.", n, chemin), "info")

    def destroy(self):
        parent = getattr(self, "_parent", None)
        super().destroy()
        try:
            if parent is not None and parent.winfo_exists():
                parent.grab_set()
        except tk.TclError:
            pass

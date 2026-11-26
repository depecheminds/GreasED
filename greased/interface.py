"""Fenêtre principale de GreasED (Tkinter, bibliothèque standard de Python)."""

import os
import re
import threading
import tkinter as tk
from tkinter import filedialog, ttk

from . import VERSION, VERSION_GW_REFERENCE, analyse, commandes, execution, formats

TITRE = "GreasED — interface pour Greaseweazle"
SEPARATEUR = "─── Tous les profils disponibles ───"

COULEURS = {"info": "#1f2937", "ok": "#166534", "alerte": "#9a5b00", "erreur": "#b91c1c",
            "commande": "#1d4ed8", "titre": "#111827"}


# --- Petits composants réutilisables ---------------------------------------------

class CadreDefilant(ttk.Frame):
    """Cadre avec barre de défilement verticale (pour les onglets longs)."""

    def __init__(self, parent):
        super().__init__(parent)
        self.canvas = tk.Canvas(self, highlightthickness=0, borderwidth=0)
        barre = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.interieur = ttk.Frame(self.canvas, padding=12)
        self._id = self.canvas.create_window((0, 0), window=self.interieur, anchor="nw")
        self.canvas.configure(yscrollcommand=barre.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        barre.pack(side="right", fill="y")
        self.interieur.bind("<Configure>", lambda e: self.canvas.configure(
            scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self._id, width=e.width))
        self.interieur.bind("<Enter>", lambda e: self._molette(True))
        self.interieur.bind("<Leave>", lambda e: self._molette(False))

    def _molette(self, actif):
        if actif:
            self.canvas.bind_all("<MouseWheel>", self._defiler)
            self.canvas.bind_all("<Button-4>", lambda e: self.canvas.yview_scroll(-3, "units"))
            self.canvas.bind_all("<Button-5>", lambda e: self.canvas.yview_scroll(3, "units"))
        else:
            for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                self.canvas.unbind_all(seq)

    def _defiler(self, e):
        self.canvas.yview_scroll(int(-e.delta / 120) or (-1 if e.delta > 0 else 1), "units")


def explication(parent, texte, **kw):
    """Texte d'aide gris qui se replie à la largeur disponible."""
    lab = ttk.Label(parent, text=texte, style="Aide.TLabel", justify="left", **kw)
    lab.bind("<Configure>", lambda e: lab.configure(wraplength=max(e.width - 10, 200)))
    return lab


def etape(parent, numero, titre):
    cadre = ttk.LabelFrame(parent, text=f"  {numero}. {titre}  ", padding=10)
    cadre.pack(fill="x", pady=(0, 10))
    cadre.columnconfigure(1, weight=1)
    return cadre


class Dialogue(tk.Toplevel):
    """Boîte de dialogue en français (les boîtes standard ne le sont pas partout)."""

    def __init__(self, parent, titre, texte, boutons=(("OK", True),), danger=False,
                 case_a_cocher=None, largeur=70, hauteur=None):
        super().__init__(parent)
        self.title(titre)
        self.transient(parent)
        self.resultat = None
        self.resizable(True, True)
        cadre = ttk.Frame(self, padding=14)
        cadre.pack(fill="both", expand=True)
        if danger:
            tk.Label(cadre, text="⚠  " + titre, fg="#b91c1c", font=("TkDefaultFont", 12, "bold"),
                     anchor="w").pack(fill="x", pady=(0, 8))
        lignes = texte.count("\n") + 1
        zone = tk.Text(cadre, wrap="word", width=largeur, height=hauteur or min(max(lignes + 1, 4), 24),
                       relief="flat", background=self.cget("background"), font="TkDefaultFont")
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


def question(parent, titre, texte, oui="Oui", non="Annuler", danger=False, case=None):
    return Dialogue(parent, titre, texte, boutons=((non, False), (oui, True)),
                    danger=danger, case_a_cocher=case).resultat is True


# --- Application ------------------------------------------------------------------

class Application:

    def __init__(self, racine):
        self.racine = racine
        racine.title(TITRE)
        racine.geometry("1000x780")
        racine.minsize(820, 600)
        try:
            racine.tk.call("::msgcat::mclocale", "fr")
        except tk.TclError:
            pass
        self._styles()

        self.config = execution.charger_config()
        self.prefixe = None
        self.version_gw = None
        self.profils_disponibles = []
        self.execution = None
        self.progression = None
        self.sortie_courante = []
        self.derniere_erreur = ""
        self.boutons_action = []

        self.var_device = tk.StringVar(value=self.config.get("device", ""))
        self.var_etat_gw = tk.StringVar(value="Recherche de Greaseweazle…")
        self.var_statut = tk.StringVar(value="Prêt.")
        self.var_progression = tk.StringVar(value="")

        self._construire()
        self.racine.protocol("WM_DELETE_WINDOW", self._quitter)
        self.racine.after(100, self.localiser_gw)
        self.racine.after(100, self._lire_file)

    # -- Mise en forme ----------------------------------------------------------
    def _styles(self):
        st = ttk.Style()
        if "vista" not in st.theme_names() and "clam" in st.theme_names():
            st.theme_use("clam")
        st.configure("Aide.TLabel", foreground="#4b5563")
        st.configure("Titre.TLabel", font=("TkDefaultFont", 13, "bold"))
        st.configure("Danger.TLabel", foreground="#b91c1c", font=("TkDefaultFont", 10, "bold"))
        st.configure("Horizontal.TProgressbar", background="#2563eb", troughcolor="#e5e7eb")
        st.configure("Action.TButton", font=("TkDefaultFont", 10, "bold"), padding=(12, 6))

    def _construire(self):
        haut = ttk.Frame(self.racine, padding=(12, 8))
        haut.pack(fill="x")
        ttk.Label(haut, text="GreasED", style="Titre.TLabel").pack(side="left")
        ttk.Label(haut, textvariable=self.var_etat_gw, style="Aide.TLabel").pack(side="left", padx=12)
        ttk.Button(haut, text="Choisir gw…", command=self.choisir_gw).pack(side="right")

        panneau = ttk.PanedWindow(self.racine, orient="vertical")
        panneau.pack(fill="both", expand=True, padx=8)

        self.onglets = ttk.Notebook(panneau)
        panneau.add(self.onglets, weight=5)
        self._onglet_lire()
        self._onglet_ecrire()
        self._onglet_convertir()
        self._onglet_appareil()
        self._onglet_journal()
        self._remplir_profils()

        bas = ttk.Frame(panneau, padding=(4, 6))
        panneau.add(bas, weight=1)
        ligne = ttk.Frame(bas)
        ligne.pack(fill="x")
        self.barre = ttk.Progressbar(ligne, mode="determinate", maximum=1000)
        self.barre.pack(side="left", fill="x", expand=True)
        ttk.Label(ligne, textvariable=self.var_progression, width=18).pack(side="left", padx=8)
        self.bouton_arreter = ttk.Button(ligne, text="Arrêter", command=self.arreter, state="disabled")
        self.bouton_arreter.pack(side="left")
        ttk.Label(bas, textvariable=self.var_statut).pack(fill="x", pady=(4, 2))
        self.mini_journal = tk.Text(bas, height=5, wrap="word", state="disabled", font="TkFixedFont")
        self.mini_journal.pack(fill="both", expand=True)
        for niveau, couleur in COULEURS.items():
            self.mini_journal.tag_configure(niveau, foreground=couleur)

    # -- Sélecteurs communs -----------------------------------------------------------
    def _selecteur_lecteur(self, cadre, ligne, variable):
        ttk.Label(cadre, text="Lecteur :").grid(row=ligne, column=0, sticky="w", padx=(0, 8))
        cb = ttk.Combobox(cadre, state="readonly", values=[l for _, l in formats.DRIVES], width=60)
        cb.grid(row=ligne, column=1, sticky="we")
        valeur = variable.get() or self.config.get("drive", "A")
        for code, lib in formats.DRIVES:
            if code == valeur:
                cb.set(lib)
        cb.bind("<<ComboboxSelected>>", lambda e: variable.set(cb.get().split(" ")[0]))
        variable.set(cb.get().split(" ")[0] if cb.get() else "A")
        return cb

    def _valeurs_profils(self):
        valeurs = [lib for _, lib, _ in formats.PROFILS_COURANTS]
        tous = self.profils_disponibles or formats.tous_les_profils_connus()
        return valeurs + [SEPARATEUR] + tous

    def _profil_depuis_affichage(self, texte):
        for nom, lib, _ in formats.PROFILS_COURANTS:
            if texte == lib:
                return nom
        if texte == SEPARATEUR:
            return None
        return texte.strip()

    def _description_profil(self, nom):
        if nom is None:
            return "Choisissez un profil dans la liste (la ligne de séparation n'en est pas un)."
        if nom == formats.AUCUN_PROFIL:
            return ("Aucun décodage : Greaseweazle enregistre le signal magnétique brut, quelle que "
                    "soit la machine d'origine. Choix recommandé si vous ne connaissez pas le format "
                    "ou si la disquette est protégée. Exige une archive flux (.scp) ou une image de "
                    "pistes (.hfe).")
        geo = formats.geometrie(nom)
        lib = formats.LIBELLES_PROFILS.get(nom, "")
        texte = f"Profil « {nom} »" + (f" — {lib}" if lib else "")
        if geo:
            texte += f". Géométrie : {geo[0]} cylindres, {geo[1]} face(s)."
        if self.profils_disponibles and nom not in self.profils_disponibles:
            texte += " ⚠ Ce profil n'existe pas dans la version de gw installée."
        return texte

    def _choisir_dossier(self, variable):
        d = filedialog.askdirectory(parent=self.racine, title="Choisir un dossier",
                                    initialdir=variable.get() or os.path.expanduser("~"))
        if d:
            variable.set(d)

    def _types_fichiers_image(self):
        exts = " ".join("*" + e for e in formats.EXTENSIONS)
        return [("Images de disquette", exts), ("Tous les fichiers", "*")]

    def _cadre_avance(self, parent, texte="Options avancées"):
        """Section repliable : les options avancées n'encombrent pas le parcours principal."""
        conteneur = ttk.Frame(parent)
        conteneur.pack(fill="x", pady=(0, 10))
        interieur = ttk.LabelFrame(conteneur, text=f"  {texte}  ", padding=10)
        interieur.columnconfigure(2, weight=1)
        var = tk.BooleanVar(value=False)

        def basculer():
            if var.get():
                interieur.pack(fill="x", pady=(6, 0))
                bouton.configure(text=f"▾ Masquer les {texte.lower()}")
            else:
                interieur.pack_forget()
                bouton.configure(text=f"▸ Afficher les {texte.lower()} (facultatif)")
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
        self._champ(cadre, ligne0, "Cylindres :", vc,
                    "Laisser vide = ceux du profil. Exemples : 0-79 (toute une disquette 80 pistes), "
                    "0-39 (disquette 40 pistes), 0 (seulement la première, pour un test rapide).")
        ttk.Label(cadre, text="Faces :").grid(row=ligne0 + 1, column=0, sticky="nw", padx=(0, 8), pady=3)
        ttk.Combobox(cadre, textvariable=vf, values=["", "0-1", "0", "1"], width=8,
                     state="readonly").grid(row=ligne0 + 1, column=1, sticky="nw", pady=3)
        explication(cadre, "Vide = celles du profil. 0-1 : les deux faces ; 0 : face inférieure "
                    "seulement (disquettes simple face).").grid(row=ligne0 + 1, column=2, sticky="we", padx=(10, 0))
        ttk.Label(cadre, text="Pas de tête :").grid(row=ligne0 + 2, column=0, sticky="nw", padx=(0, 8), pady=3)
        ttk.Combobox(cadre, textvariable=vp, values=["1", "2"], width=8,
                     state="readonly").grid(row=ligne0 + 2, column=1, sticky="nw", pady=3)
        explication(cadre, "1 normalement. Choisissez 2 pour une disquette 5¼\" 40 pistes (360 Ko, "
                    "Commodore 1541…) dans un lecteur 80 pistes (1,2 Mo) : la tête saute alors "
                    "une piste sur deux (step=2).").grid(row=ligne0 + 2, column=2, sticky="we", padx=(10, 0))

    def _champ_densel(self, cadre, ligne, variable):
        ttk.Label(cadre, text="Signal de densité :").grid(row=ligne, column=0, sticky="nw", padx=(0, 8), pady=3)
        ttk.Combobox(cadre, textvariable=variable, values=["", "H", "L"], width=8,
                     state="readonly").grid(row=ligne, column=1, sticky="nw", pady=3)
        explication(cadre, "Vide (recommandé) = ne pas toucher. Force la broche 2 (--densel) : utile "
                    "seulement pour certains lecteurs qui ne détectent pas seuls la densité. "
                    "Sur un lecteur PC, L sélectionne généralement la haute densité.").grid(
            row=ligne, column=2, sticky="we", padx=(10, 0))

    # -- Onglet Lire -----------------------------------------------------------------
    def _onglet_lire(self):
        cd = CadreDefilant(self.onglets)
        self.onglets.add(cd, text="  Lire une disquette  ")
        p = cd.interieur
        explication(p, "Copie le contenu d'une disquette vers un fichier image sur votre ordinateur. "
                    "La disquette n'est pas modifiée.").pack(fill="x", pady=(0, 10))

        self.l_drive = tk.StringVar()
        c = etape(p, 1, "Choisir le lecteur")
        self._selecteur_lecteur(c, 0, self.l_drive)
        explication(c, "Comment savoir ? Avec un câble PC à torsade, le lecteur branché sur le "
                    "connecteur au bout de la nappe (après la partie croisée) est A ; celui du milieu "
                    "est B. Avec un câble droit, ou un lecteur Amiga/Mac adapté, utilisez 0 ou 1. "
                    "En cas de doute, essayez A puis vérifiez avec « Mesurer la vitesse » "
                    "(onglet Appareil et outils).").grid(row=1, column=0, columnspan=2, sticky="we", pady=(6, 0))

        c = etape(p, 2, "Choisir le type de disquette (profil de format)")
        self.l_profil_cb = ttk.Combobox(c, state="readonly", width=70)
        self.l_profil_cb.grid(row=0, column=0, columnspan=2, sticky="we")
        self.l_profil_aide = explication(c, "")
        self.l_profil_aide.grid(row=1, column=0, columnspan=2, sticky="we", pady=(6, 0))
        explication(c, "Comment déterminer le profil ? Regardez l'étiquette (HD/DD, 1,44 Mo, 720 Ko) "
                    "et l'ordinateur d'origine. Une disquette 3½\" HD a deux trous en bas (un de "
                    "chaque côté), une DD n'en a qu'un. Si vous hésitez, choisissez « Aucun profil » "
                    "avec une archive .scp : vous pourrez la convertir plus tard dans l'onglet "
                    "« Convertir une image ».").grid(row=2, column=0, columnspan=2, sticky="we", pady=(6, 0))
        self.l_profil_cb.bind("<<ComboboxSelected>>", lambda e: self._maj_profil_lecture(True))

        c = etape(p, 3, "Choisir le fichier à créer")
        self.l_dossier = tk.StringVar(value=self.config.get("dossier_lecture", os.path.expanduser("~")))
        self.l_nom = tk.StringVar(value="disquette")
        self.l_ext_cb = ttk.Combobox(c, state="readonly", width=70,
                                     values=[formats.libelle_extension(e) for e in formats.extensions_creables()])
        ttk.Label(c, text="Dossier :").grid(row=0, column=0, sticky="w", padx=(0, 8))
        f = ttk.Frame(c)
        f.grid(row=0, column=1, sticky="we", pady=2)
        ttk.Entry(f, textvariable=self.l_dossier).pack(side="left", fill="x", expand=True)
        ttk.Button(f, text="Parcourir…", command=lambda: self._choisir_dossier(self.l_dossier)).pack(side="left", padx=(6, 0))
        ttk.Label(c, text="Nom du fichier :").grid(row=1, column=0, sticky="w", padx=(0, 8))
        ttk.Entry(c, textvariable=self.l_nom).grid(row=1, column=1, sticky="we", pady=2)
        ttk.Label(c, text="Type d'image :").grid(row=2, column=0, sticky="w", padx=(0, 8))
        self.l_ext_cb.grid(row=2, column=1, sticky="we", pady=2)
        self.l_ext_aide = explication(c, "")
        self.l_ext_aide.grid(row=3, column=0, columnspan=2, sticky="we", pady=(6, 0))
        self.l_ext_cb.bind("<<ComboboxSelected>>", lambda e: self._maj_ext_lecture())

        a = self._cadre_avance(p)
        self.l_revs, self.l_retries, self.l_seek = tk.StringVar(), tk.StringVar(), tk.StringVar()
        self.l_cyl, self.l_faces, self.l_pas = tk.StringVar(), tk.StringVar(), tk.StringVar(value="1")
        self.l_raw, self.l_reverse, self.l_densel = tk.BooleanVar(), tk.BooleanVar(), tk.StringVar()
        self._champ(a, 0, "Rotations par piste :", self.l_revs,
                    "Vide = valeur du profil (souvent 2 ou 3). Plus de rotations donnent une archive "
                    "flux plus fiable pour une disquette fatiguée (ex. 5), au prix d'un fichier plus gros.")
        self._champ(a, 1, "Nouvelles tentatives :", self.l_retries,
                    "Vide = 3. Nombre de relectures d'une piste dont des secteurs sont illisibles.")
        self._champ(a, 2, "Repositionnements :", self.l_seek,
                    "Vide = 0. Nombre de fois où la tête est ramenée à la piste 0 puis repositionnée "
                    "avant d'abandonner une piste difficile. Essayez 2 sur une disquette récalcitrante.")
        self._champs_pistes(a, 3, self.l_cyl, self.l_faces, self.l_pas)
        self._case(a, 6, "Flux brut non décodé (--raw)", self.l_raw,
                   "Avec un profil et une archive .scp : conserve tout le flux lu, y compris pendant les "
                   "nouvelles tentatives, au lieu de garder seulement la meilleure lecture.")
        self._case(a, 7, "Inverser les pistes (--reverse)", self.l_reverse,
                   "Pour la face B d'une disquette « flippy » retournée dans le lecteur.")
        self._champ_densel(a, 8, self.l_densel)

        b = ttk.Button(p, text="Lire la disquette…", style="Action.TButton", command=self.lancer_lecture)
        b.pack(anchor="e", pady=(4, 0))
        self.boutons_action.append(b)

    def _maj_profil_lecture(self, changer_ext):
        nom = self._profil_depuis_affichage(self.l_profil_cb.get())
        self.l_profil_aide.configure(text=self._description_profil(nom))
        if changer_ext and nom is not None:
            conseil = next((e for n, _, e in formats.PROFILS_COURANTS if n == nom), None)
            if conseil is None:
                conseil = ".img" if nom and not nom.startswith("raw.") else ".scp"
            self.l_ext_cb.set(formats.libelle_extension(conseil))
            self._maj_ext_lecture()

    def _ext_lecture(self):
        return self.l_ext_cb.get().split(" ")[0] if self.l_ext_cb.get() else ".scp"

    def _maj_ext_lecture(self):
        ext = self._ext_lecture()
        cat = formats.categorie(ext)
        texte = f"{formats.CATEGORIES[cat][0]} : {formats.CATEGORIES[cat][1]}" if cat else ""
        nom = self._profil_depuis_affichage(self.l_profil_cb.get())
        if cat in (formats.SECTEURS, formats.SECTEURS_PLUS) and nom == formats.AUCUN_PROFIL:
            if formats.profil_requis(ext):
                texte += "\n⚠ Ce type d'image exige un profil : choisissez le type de disquette à l'étape 2."
            else:
                texte += f"\nSans profil, Greaseweazle utilisera « {formats.PROFIL_PAR_DEFAUT[ext]} »."
        if ext == ".raw":
            texte += ("\nNote : le format KryoFlux crée un fichier par piste. Le nom indiqué sert de "
                      "préfixe ; prévoyez un dossier dédié.")
        self.l_ext_aide.configure(text=texte)

    def _remplir_profils(self):
        valeurs = self._valeurs_profils()
        for cb in (getattr(self, "l_profil_cb", None), getattr(self, "e_profil_cb", None),
                   getattr(self, "c_profil_cb", None)):
            if cb is not None:
                actuel = cb.get()
                cb.configure(values=valeurs)
                if not actuel:
                    cb.set(valeurs[0])
        if self.l_ext_cb.get() == "":
            self._maj_profil_lecture(True)
        else:
            self._maj_profil_lecture(False)
        if hasattr(self, "e_profil_cb"):
            self._maj_fichier_ecriture()
        if hasattr(self, "c_profil_cb"):
            self._maj_conversion()

    def lancer_lecture(self):
        if not self._gw_pret():
            return
        nom = self._profil_depuis_affichage(self.l_profil_cb.get())
        if nom is None:
            return info(self.racine, "Profil manquant", self._description_profil(None))
        base = self.l_nom.get().strip()
        if not base or re.search(r'[\\/:*?"<>|]', base):
            return info(self.racine, "Nom de fichier invalide",
                        "Indiquez un nom de fichier sans les caractères \\ / : * ? \" < > |.")
        ext = self._ext_lecture()
        if base.lower().endswith(ext):
            base = base[: -len(ext)]
        chemin = os.path.join(self.l_dossier.get().strip(), base + ext)
        try:
            args = commandes.lire(self.prefixe, chemin, self.l_drive.get(), nom,
                                  self.l_revs.get(), self.l_retries.get(), self.l_seek.get(),
                                  self.l_cyl.get(), self.l_faces.get(), self.l_pas.get(),
                                  self.l_raw.get(), self.var_device.get(), self.l_densel.get(),
                                  self.l_reverse.get())
        except commandes.ErreurParametre as err:
            return info(self.racine, "Réglage à corriger", str(err))
        cat = formats.categorie(ext)
        recap = [
            "Vous allez LIRE une disquette. Elle ne sera pas modifiée.",
            "",
            f"Lecteur : {self.l_drive.get()}",
            f"Profil : {nom or 'aucun (flux brut)'}" + (f" — {formats.LIBELLES_PROFILS.get(nom, '')}" if nom else ""),
            f"Fichier créé : {chemin}",
            f"Type : {formats.CATEGORIES[cat][0]} ({ext})",
            "",
            "Résultat attendu : un fichier image sur votre ordinateur. Le journal indique, piste par "
            "piste, les secteurs lus et ceux qui posent problème.",
            "",
            "Commande exécutée :",
            execution.texte_commande(args),
        ]
        if os.path.exists(chemin):
            recap.insert(0, f"⚠ Le fichier {os.path.basename(chemin)} existe déjà et sera remplacé.\n")
        if not question(self.racine, "Récapitulatif de la lecture", "\n".join(recap), oui="Lancer la lecture"):
            return
        self.config["dossier_lecture"] = self.l_dossier.get().strip()
        self.config["drive"] = self.l_drive.get()
        self.executer(args, "Lecture de la disquette")

    # -- Onglet Écrire ------------------------------------------------------------------
    def _onglet_ecrire(self):
        cd = CadreDefilant(self.onglets)
        self.onglets.add(cd, text="  Écrire une disquette  ")
        p = cd.interieur
        ttk.Label(p, text="⚠ Attention : l'écriture efface et remplace définitivement le contenu "
                  "actuel de la disquette.", style="Danger.TLabel").pack(anchor="w", pady=(0, 10))

        c = etape(p, 1, "Choisir le fichier image à écrire")
        self.e_fichier = tk.StringVar()
        f = ttk.Frame(c)
        f.grid(row=0, column=0, columnspan=2, sticky="we")
        ttk.Entry(f, textvariable=self.e_fichier).pack(side="left", fill="x", expand=True)
        ttk.Button(f, text="Parcourir…", command=self._choisir_fichier_ecriture).pack(side="left", padx=(6, 0))
        self.e_fichier_aide = explication(c, "Formats acceptés : toutes les images que Greaseweazle sait "
                                          "lire (.scp, .hfe, .img, .adf, .st, .d64…). Un .ipf exige en "
                                          "plus la bibliothèque CAPS.")
        self.e_fichier_aide.grid(row=1, column=0, columnspan=2, sticky="we", pady=(6, 0))
        self.e_fichier.trace_add("write", lambda *a: self._maj_fichier_ecriture())

        self.e_drive = tk.StringVar()
        c = etape(p, 2, "Choisir le lecteur")
        self._selecteur_lecteur(c, 0, self.e_drive)
        explication(c, "Même repérage que pour la lecture : A après la torsade du câble PC, B avant ; "
                    "0 ou 1 pour un bus Shugart.").grid(row=1, column=0, columnspan=2, sticky="we", pady=(6, 0))

        c = etape(p, 3, "Profil de format (si nécessaire)")
        self.e_profil_cb = ttk.Combobox(c, state="readonly", width=70)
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
        self._champ(a, 3, "Nouvelles tentatives :", self.e_retries,
                    "Vide = 3. Nombre de réécritures d'une piste dont la vérification échoue.")
        self._case(a, 4, "Effacer chaque piste avant de l'écrire (--pre-erase)", self.e_preerase,
                   "Recommandé pour une disquette qui a déjà servi à un autre format ou si la "
                   "vérification échoue. Rallonge un peu l'opération.")
        self._case(a, 5, "Effacer les pistes vides (--erase-empty)", self.e_eraseempty,
                   "Efface aussi les pistes que l'image ne contient pas, pour ne laisser aucune trace "
                   "de l'ancien contenu.")
        self._case(a, 6, "Ne pas vérifier (--no-verify)", self.e_noverify,
                   "Déconseillé : sans relecture, vous ne saurez pas si l'écriture a réussi.")
        self._case(a, 7, "Inverser les pistes (--reverse)", self.e_reverse,
                   "Pour écrire la face B d'une disquette « flippy ».")
        self._champ_densel(a, 8, self.e_densel)

        c = etape(p, 4, "Confirmer")
        self.e_compris = tk.BooleanVar(value=False)
        ttk.Checkbutton(c, text="J'ai compris que tout le contenu actuel de la disquette sera effacé.",
                        variable=self.e_compris).grid(row=0, column=0, sticky="w")
        explication(c, "Vérifiez que la disquette n'est pas protégée en écriture et qu'elle ne contient "
                    "rien d'important. Conseil : lisez-la d'abord vers un fichier .scp pour en garder "
                    "une copie.").grid(row=1, column=0, sticky="we", pady=(6, 0))
        b = ttk.Button(p, text="Écrire sur la disquette…", style="Action.TButton", command=self.lancer_ecriture)
        b.pack(anchor="e", pady=(4, 0))
        self.boutons_action.append(b)

    def _choisir_fichier_ecriture(self):
        f = filedialog.askopenfilename(parent=self.racine, title="Choisir l'image à écrire",
                                       initialdir=self.config.get("dossier_lecture", os.path.expanduser("~")),
                                       filetypes=self._types_fichiers_image())
        if f:
            self.e_fichier.set(f)

    def _maj_fichier_ecriture(self):
        ext = formats.extension(self.e_fichier.get())
        nom = self._profil_depuis_affichage(self.e_profil_cb.get())
        if not ext:
            self.e_profil_aide.configure(text="Choisissez d'abord le fichier image.")
            return
        cat = formats.categorie(ext)
        if cat is None:
            self.e_profil_aide.configure(text=f"⚠ Extension {ext} non reconnue par Greaseweazle.")
            return
        lignes = [f"{formats.CATEGORIES[cat][0]} ({ext}) : {formats.CATEGORIES[cat][1]}"]
        if cat in (formats.FLUX, formats.PISTES):
            lignes.append("Profil : facultatif. Laissez « Aucun profil » pour écrire le flux tel quel "
                          "(recommandé). Un profil re-décode et réencode les pistes.")
        elif ext in formats.PROFIL_PAR_DEFAUT:
            lignes.append(f"Profil : facultatif. Sans choix, Greaseweazle utilise « "
                          f"{formats.PROFIL_PAR_DEFAUT[ext]} ».")
        else:
            lignes.append("Profil : OBLIGATOIRE pour ce type d'image, car le fichier ne dit pas comment "
                          "les secteurs sont organisés sur la disquette. Exemple : ibm.1440 pour une "
                          "image PC de 1,44 Mo (taille du fichier : 1 474 560 octets).")
            taille = self._taille(self.e_fichier.get())
            conseil = {1474560: "ibm.1440", 737280: "ibm.720", 1228800: "ibm.1200",
                       368640: "ibm.360", 1720320: "ibm.dmf", 2949120: "ibm.2880"}.get(taille)
            if conseil:
                lignes.append(f"D'après la taille du fichier ({taille:,} octets), le profil probable est "
                              f"« {conseil} ».".replace(",", " "))
        if nom:
            lignes.append(self._description_profil(nom))
        self.e_profil_aide.configure(text="\n".join(lignes))

    @staticmethod
    def _taille(chemin):
        try:
            return os.path.getsize(chemin)
        except OSError:
            return None

    def lancer_ecriture(self):
        if not self._gw_pret():
            return
        nom = self._profil_depuis_affichage(self.e_profil_cb.get())
        if nom is None:
            return info(self.racine, "Profil manquant", self._description_profil(None))
        if not self.e_compris.get():
            return info(self.racine, "Confirmation nécessaire",
                        "Cochez la case de l'étape 4 pour confirmer que vous acceptez l'effacement "
                        "du contenu de la disquette.")
        try:
            args = commandes.ecrire(self.prefixe, self.e_fichier.get(), self.e_drive.get(), nom,
                                    self.e_cyl.get(), self.e_faces.get(), self.e_pas.get(),
                                    self.e_noverify.get(), self.e_retries.get(), self.e_preerase.get(),
                                    self.e_eraseempty.get(), self.var_device.get(), self.e_densel.get(),
                                    self.e_reverse.get())
        except commandes.ErreurParametre as err:
            return info(self.racine, "Réglage à corriger", str(err))
        chemin = args[-1]
        recap = "\n".join([
            "Vous allez ÉCRIRE sur une disquette.",
            "",
            "CONSÉQUENCE : tout le contenu actuel de la disquette du lecteur "
            f"{self.e_drive.get()} sera définitivement effacé et remplacé. Cette opération ne peut "
            "pas être annulée.",
            "",
            f"Image écrite : {chemin}",
            f"Lecteur : {self.e_drive.get()}",
            f"Profil : {nom or 'aucun (celui de l’image ou par défaut)'}",
            f"Vérification après écriture : {'NON' if self.e_noverify.get() else 'oui'}",
            "",
            "Résultat attendu : la disquette contiendra une copie de l'image. Chaque piste est relue "
            "pour vérification ; le journal signale les pistes en échec.",
            "",
            "Commande exécutée :",
            execution.texte_commande(args),
        ])
        if not question(self.racine, "Confirmer l'écriture sur la disquette", recap,
                        oui="Effacer et écrire", danger=True,
                        case="Oui, je veux effacer cette disquette et y écrire l'image."):
            return
        self.e_compris.set(False)
        self.executer(args, "Écriture de la disquette")

    # -- Onglet Convertir ------------------------------------------------------------------
    def _onglet_convertir(self):
        cd = CadreDefilant(self.onglets)
        self.onglets.add(cd, text="  Convertir une image  ")
        p = cd.interieur
        explication(p, "Transforme un fichier image en un autre format, sans lecteur ni disquette. "
                    "Exemple typique : une archive flux .scp vers une image de secteurs .img ou .adf "
                    "pour un émulateur, ou vers .hfe pour un Gotek.").pack(fill="x", pady=(0, 10))

        c = etape(p, 1, "Fichier d'entrée")
        self.c_entree = tk.StringVar()
        f = ttk.Frame(c)
        f.grid(row=0, column=0, columnspan=2, sticky="we")
        ttk.Entry(f, textvariable=self.c_entree).pack(side="left", fill="x", expand=True)
        ttk.Button(f, text="Parcourir…", command=self._choisir_entree_conversion).pack(side="left", padx=(6, 0))
        self.c_entree.trace_add("write", lambda *a: self._maj_conversion())

        c = etape(p, 2, "Fichier de sortie")
        self.c_dossier, self.c_nom = tk.StringVar(), tk.StringVar()
        self.c_ext_cb = ttk.Combobox(c, state="readonly", width=70,
                                     values=[formats.libelle_extension(e) for e in formats.extensions_creables()])
        self.c_ext_cb.set(formats.libelle_extension(".img"))
        ttk.Label(c, text="Dossier :").grid(row=0, column=0, sticky="w", padx=(0, 8))
        f = ttk.Frame(c)
        f.grid(row=0, column=1, sticky="we", pady=2)
        ttk.Entry(f, textvariable=self.c_dossier).pack(side="left", fill="x", expand=True)
        ttk.Button(f, text="Parcourir…", command=lambda: self._choisir_dossier(self.c_dossier)).pack(side="left", padx=(6, 0))
        ttk.Label(c, text="Nom du fichier :").grid(row=1, column=0, sticky="w", padx=(0, 8))
        ttk.Entry(c, textvariable=self.c_nom).grid(row=1, column=1, sticky="we", pady=2)
        ttk.Label(c, text="Type d'image :").grid(row=2, column=0, sticky="w", padx=(0, 8))
        self.c_ext_cb.grid(row=2, column=1, sticky="we", pady=2)
        self.c_ext_cb.bind("<<ComboboxSelected>>", lambda e: self._maj_conversion())

        c = etape(p, 3, "Profil de format")
        self.c_profil_cb = ttk.Combobox(c, state="readonly", width=70)
        self.c_profil_cb.grid(row=0, column=0, columnspan=2, sticky="we")
        self.c_profil_cb.bind("<<ComboboxSelected>>", lambda e: self._maj_conversion())
        self.c_aide = explication(c, "")
        self.c_aide.grid(row=1, column=0, columnspan=2, sticky="we", pady=(6, 0))

        a = self._cadre_avance(p)
        self.c_cyl, self.c_faces, self.c_pas = tk.StringVar(), tk.StringVar(), tk.StringVar(value="1")
        self._champs_pistes(a, 0, self.c_cyl, self.c_faces, self.c_pas)

        b = ttk.Button(p, text="Convertir…", style="Action.TButton", command=self.lancer_conversion)
        b.pack(anchor="e", pady=(4, 0))
        self.boutons_action.append(b)

    def _choisir_entree_conversion(self):
        f = filedialog.askopenfilename(parent=self.racine, title="Choisir l'image à convertir",
                                       initialdir=self.config.get("dossier_lecture", os.path.expanduser("~")),
                                       filetypes=self._types_fichiers_image())
        if f:
            self.c_entree.set(f)
            self.c_dossier.set(os.path.dirname(f))
            self.c_nom.set(os.path.splitext(os.path.basename(f))[0])

    def _ext_conversion(self):
        return self.c_ext_cb.get().split(" ")[0] if self.c_ext_cb.get() else ".img"

    def _maj_conversion(self):
        src = formats.extension(self.c_entree.get())
        dst = self._ext_conversion()
        cs, cd = formats.categorie(src), formats.categorie(dst)
        lignes = []
        if src and cs is None:
            lignes.append(f"⚠ Extension d'entrée {src} non reconnue par Greaseweazle.")
        if cs and cd:
            lignes.append(f"Conversion : {formats.CATEGORIES[cs][0].lower()} ({src}) → "
                          f"{formats.CATEGORIES[cd][0].lower()} ({dst}).")
            if cs in (formats.FLUX, formats.PISTES) and cd in (formats.SECTEURS, formats.SECTEURS_PLUS):
                lignes.append("Pour extraire des secteurs d'un flux, Greaseweazle doit savoir quel format "
                              "décoder : choisissez le profil correspondant à la disquette d'origine."
                              + ("" if not formats.profil_requis(dst) else " (obligatoire ici)"))
            elif cs in (formats.SECTEURS, formats.SECTEURS_PLUS) and cd in (formats.FLUX, formats.PISTES):
                lignes.append("D'une image de secteurs vers un flux : Greaseweazle reconstruit des pistes "
                              "standard. Le profil est nécessaire si l'image d'entrée ne l'indique pas "
                              "(ex. .img : précisez ibm.1440, ibm.720…).")
            if cs in (formats.SECTEURS, formats.SECTEURS_PLUS) and cd == formats.FLUX:
                lignes.append("Rappel : convertir des secteurs en flux ne récupère aucune information "
                              "perdue (protections, défauts).")
        nom = self._profil_depuis_affichage(self.c_profil_cb.get())
        if nom is not None and nom != formats.AUCUN_PROFIL:
            lignes.append(self._description_profil(nom))
        self.c_aide.configure(text="\n".join(lignes) or "Choisissez le fichier d'entrée.")

    def lancer_conversion(self):
        if not self._gw_pret():
            return
        nom = self._profil_depuis_affichage(self.c_profil_cb.get())
        if nom is None:
            return info(self.racine, "Profil manquant", self._description_profil(None))
        base = self.c_nom.get().strip()
        if not base or re.search(r'[\\/:*?"<>|]', base):
            return info(self.racine, "Nom de fichier invalide",
                        "Indiquez un nom de fichier de sortie sans les caractères \\ / : * ? \" < > |.")
        ext = self._ext_conversion()
        if base.lower().endswith(ext):
            base = base[: -len(ext)]
        sortie = os.path.join(self.c_dossier.get().strip() or ".", base + ext)
        try:
            args = commandes.convertir(self.prefixe, self.c_entree.get(), sortie, nom,
                                       self.c_cyl.get(), self.c_faces.get(), self.c_pas.get())
        except commandes.ErreurParametre as err:
            return info(self.racine, "Réglage à corriger", str(err))
        recap = [
            "Vous allez CONVERTIR une image. Le fichier d'entrée n'est pas modifié.",
            "",
            f"Entrée : {args[-2]}",
            f"Sortie : {args[-1]}",
            f"Profil : {nom or 'aucun'}",
            "",
            "Commande exécutée :",
            execution.texte_commande(args),
        ]
        if os.path.exists(args[-1]):
            recap.insert(0, f"⚠ Le fichier {os.path.basename(args[-1])} existe déjà et sera remplacé.\n")
        if question(self.racine, "Récapitulatif de la conversion", "\n".join(recap), oui="Convertir"):
            self.executer(args, "Conversion de l'image")

    # -- Onglet Appareil et outils ------------------------------------------------------------
    def _onglet_appareil(self):
        cd = CadreDefilant(self.onglets)
        self.onglets.add(cd, text="  Appareil et outils  ")
        p = cd.interieur

        c = etape(p, 1, "Outil Greaseweazle (gw)")
        self.lbl_gw = explication(c, "")
        self.lbl_gw.grid(row=0, column=0, columnspan=2, sticky="we")
        f = ttk.Frame(c)
        f.grid(row=1, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Button(f, text="Choisir gw…", command=self.choisir_gw).pack(side="left")
        ttk.Button(f, text="Recherche automatique", command=self.recherche_auto).pack(side="left", padx=6)
        ttk.Button(f, text="Actualiser", command=self.localiser_gw).pack(side="left")

        c = etape(p, 2, "Appareil Greaseweazle")
        ttk.Label(c, text="Port (facultatif) :").grid(row=0, column=0, sticky="w", padx=(0, 8))
        ttk.Entry(c, textvariable=self.var_device, width=24).grid(row=0, column=1, sticky="w")
        explication(c, "Laissez vide : Greaseweazle trouve l'appareil seul. Renseignez-le seulement si "
                    "plusieurs appareils sont branchés (ex. COM3 sous Windows, visible dans le Gestionnaire "
                    "de périphériques ; /dev/ttyACM0 sous Linux). Ce port est utilisé par tous les "
                    "onglets.").grid(row=1, column=0, columnspan=2, sticky="we", pady=(6, 0))
        f = ttk.Frame(c)
        f.grid(row=2, column=0, columnspan=2, sticky="w", pady=(8, 0))
        b = ttk.Button(f, text="Détecter l'appareil", command=self.detecter)
        b.pack(side="left")
        self.boutons_action.append(b)
        self.tableau_info = ttk.Treeview(c, columns=("valeur",), height=7)
        self.tableau_info.heading("#0", text="Information")
        self.tableau_info.heading("valeur", text="Valeur")
        self.tableau_info.column("#0", width=180, stretch=False)
        self.tableau_info.grid(row=3, column=0, columnspan=2, sticky="we", pady=(8, 0))

        c = etape(p, 3, "Lecteurs de disquettes")
        explication(c, "Greaseweazle ne peut pas lister les lecteurs : il connaît seulement les positions "
                    "possibles sur le câble (A, B, ou 0 à 3). Pour vérifier qu'un lecteur répond, insérez "
                    "une disquette et mesurez sa vitesse : un lecteur 3½\" tourne normalement à 300 "
                    "tours/min, un lecteur 5¼\" HD à 360 tours/min.").grid(row=0, column=0, columnspan=2, sticky="we")
        self.t_drive = tk.StringVar()
        self._selecteur_lecteur(c, 1, self.t_drive)
        f = ttk.Frame(c)
        f.grid(row=2, column=0, columnspan=2, sticky="w", pady=(8, 0))
        for texte, cmd in (("Mesurer la vitesse (disquette insérée)", self.mesurer_rpm),
                           ("Ramener la tête au cylindre 0", self.tete_zero)):
            b = ttk.Button(f, text=texte, command=cmd)
            b.pack(side="left", padx=(0, 6))
            self.boutons_action.append(b)

        c = etape(p, 4, "Réinitialiser l'appareil")
        explication(c, "Remet l'appareil dans son état de démarrage (moteurs arrêtés, lecteurs "
                    "désélectionnés). Utile après une opération interrompue ou si un lecteur reste "
                    "allumé.").grid(row=0, column=0, columnspan=2, sticky="we")
        b = ttk.Button(c, text="Réinitialiser", command=self.reinitialiser)
        b.grid(row=1, column=0, sticky="w", pady=(8, 0))
        self.boutons_action.append(b)

        c = etape(p, 5, "Mettre à jour le firmware")
        explication(c, "Installe dans l'appareil le firmware fourni avec les outils (ou téléchargé depuis "
                    "GitHub). Risques : si le câble est débranché ou l'ordinateur s'éteint pendant "
                    "l'opération, l'appareil peut rester en mode mise à jour ; il faudra alors relancer "
                    "la mise à jour (sur certains modèles, en plaçant le cavalier de mise à jour). Ne mettez "
                    "à jour que si « Détecter l'appareil » signale un firmware ancien ou si Greaseweazle le "
                    "demande.").grid(row=0, column=0, columnspan=2, sticky="we")
        self.m_fichier, self.m_tag = tk.StringVar(), tk.StringVar()
        self.m_force, self.m_boot = tk.BooleanVar(), tk.BooleanVar()
        ttk.Label(c, text="Fichier .upd :").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=(8, 2))
        f = ttk.Frame(c)
        f.grid(row=1, column=1, sticky="we", pady=(8, 2))
        ttk.Entry(f, textvariable=self.m_fichier).pack(side="left", fill="x", expand=True)
        ttk.Button(f, text="Parcourir…", command=self._choisir_upd).pack(side="left", padx=(6, 0))
        explication(c, "Facultatif : laissez vide pour utiliser la dernière version publiée (connexion "
                    "Internet nécessaire).").grid(row=2, column=1, sticky="we")
        ttk.Label(c, text="Version précise :").grid(row=3, column=0, sticky="w", padx=(0, 8), pady=2)
        ttk.Entry(c, textvariable=self.m_tag, width=12).grid(row=3, column=1, sticky="w", pady=2)
        explication(c, "Facultatif, réservé aux cas particuliers (ex. v1.6 pour revenir à une version "
                    "précédente).").grid(row=4, column=1, sticky="we")
        ttk.Checkbutton(c, text="Forcer même si la version est identique (--force)",
                        variable=self.m_force).grid(row=5, column=0, columnspan=2, sticky="w", pady=2)
        ttk.Checkbutton(c, text="Mettre à jour le chargeur d'amorçage (--bootloader) — experts seulement, "
                        "risque plus élevé", variable=self.m_boot).grid(row=6, column=0, columnspan=2, sticky="w")
        b = ttk.Button(c, text="Mettre à jour le firmware…", command=self.mettre_a_jour)
        b.grid(row=7, column=0, sticky="w", pady=(8, 0))
        self.boutons_action.append(b)

    def _choisir_upd(self):
        f = filedialog.askopenfilename(parent=self.racine, title="Choisir le fichier de firmware",
                                       filetypes=[("Firmware Greaseweazle", "*.upd"), ("Tous les fichiers", "*")])
        if f:
            self.m_fichier.set(f)

    def detecter(self):
        if not self._gw_pret():
            return
        try:
            args = commandes.info(self.prefixe, self.var_device.get())
        except commandes.ErreurParametre as err:
            return info(self.racine, "Réglage à corriger", str(err))
        self.executer(args, "Détection de l'appareil", apres=self._afficher_info)

    def _afficher_info(self, code, sortie):
        self.tableau_info.delete(*self.tableau_info.get_children())
        lignes, absent = analyse.analyser_info(sortie)
        for lib, val in lignes:
            self.tableau_info.insert("", "end", text=lib, values=(val,))
        d = dict(lignes)
        if not absent and "Modèle" in d:
            self.journaliser(f"Appareil détecté : {d['Modèle']}, firmware {d.get('Firmware', '?')}, "
                             f"port {d.get('Port', '?')}.", "ok")
        if absent:
            self.tableau_info.insert("", "end", text="Appareil", values=("non trouvé",))
            fiche = analyse.diagnostiquer("Cannot find the Greaseweazle device")[0]
            info(self.racine, "Appareil non trouvé", analyse.texte_fiche(fiche))
        self.config["device"] = self.var_device.get().strip()

    def mesurer_rpm(self):
        if not self._gw_pret():
            return
        try:
            args = commandes.rpm(self.prefixe, self.t_drive.get(), 3, self.var_device.get())
        except commandes.ErreurParametre as err:
            return info(self.racine, "Réglage à corriger", str(err))
        self.executer(args, "Mesure de la vitesse de rotation")

    def tete_zero(self):
        if not self._gw_pret():
            return
        try:
            args = commandes.seek(self.prefixe, self.t_drive.get(), 0, self.var_device.get())
        except commandes.ErreurParametre as err:
            return info(self.racine, "Réglage à corriger", str(err))
        self.executer(args, "Retour de la tête au cylindre 0")

    def reinitialiser(self):
        if not self._gw_pret():
            return
        try:
            args = commandes.reset(self.prefixe, self.var_device.get())
        except commandes.ErreurParametre as err:
            return info(self.racine, "Réglage à corriger", str(err))
        self.executer(args, "Réinitialisation de l'appareil")

    def mettre_a_jour(self):
        if not self._gw_pret():
            return
        try:
            args = commandes.mise_a_jour(self.prefixe, self.var_device.get(), self.m_fichier.get(),
                                         self.m_tag.get(), self.m_force.get(), self.m_boot.get())
        except commandes.ErreurParametre as err:
            return info(self.racine, "Réglage à corriger", str(err))
        source = (self.m_fichier.get().strip() or
                  (f"version {self.m_tag.get().strip()} téléchargée depuis GitHub" if self.m_tag.get().strip()
                   else "dernière version, téléchargée depuis GitHub"))
        recap = "\n".join([
            "Vous allez METTRE À JOUR le firmware de l'appareil Greaseweazle.",
            "",
            f"Source du firmware : {source}",
            f"Chargeur d'amorçage : {'OUI — opération à risque élevé' if self.m_boot.get() else 'non'}",
            "",
            "CONSÉQUENCES ET RISQUES :",
            "• Le programme interne de l'appareil sera remplacé.",
            "• Ne débranchez pas l'appareil et ne fermez pas GreasED pendant l'opération "
            "(généralement moins d'une minute).",
            "• En cas d'échec, l'appareil peut rester en mode mise à jour : relancez simplement la mise à jour.",
            "",
            "Commande exécutée :",
            execution.texte_commande(args),
        ])
        if question(self.racine, "Confirmer la mise à jour du firmware", recap, oui="Mettre à jour",
                    danger=True, case="Oui, je veux mettre à jour le firmware maintenant."):
            self.executer(args, "Mise à jour du firmware")

    # -- Onglet Journal et aide --------------------------------------------------------------
    def _onglet_journal(self):
        cadre = ttk.Frame(self.onglets, padding=8)
        self.onglets.add(cadre, text="  Journal et aide  ")
        sous = ttk.Notebook(cadre)
        sous.pack(fill="both", expand=True)

        j = ttk.Frame(sous, padding=6)
        sous.add(j, text="Journal")
        barre = ttk.Frame(j)
        barre.pack(fill="x", pady=(0, 6))
        ttk.Button(barre, text="Copier le journal", command=self.copier_journal).pack(side="left")
        ttk.Button(barre, text="Copier les détails de la dernière erreur",
                   command=self.copier_erreur).pack(side="left", padx=6)
        ttk.Button(barre, text="Enregistrer…", command=self.enregistrer_journal).pack(side="left")
        ttk.Button(barre, text="Effacer", command=self.effacer_journal).pack(side="right")
        panneau = ttk.PanedWindow(j, orient="vertical")
        panneau.pack(fill="both", expand=True)
        f1 = ttk.LabelFrame(panneau, text="  Déroulement (en français)  ", padding=4)
        f2 = ttk.LabelFrame(panneau, text="  Détails techniques : commandes exécutées et sortie brute "
                            "de Greaseweazle (non traduite)  ", padding=4)
        panneau.add(f1, weight=3)
        panneau.add(f2, weight=2)
        self.journal = self._zone_texte(f1)
        self.brut = self._zone_texte(f2)

        d = ttk.Frame(sous, padding=6)
        sous.add(d, text="Dépannage")
        explication(d, "Après un échec, les pistes correspondant aux messages rencontrés apparaissent en "
                    "premier. Ce sont des causes possibles, pas un diagnostic certain.").pack(fill="x", pady=(0, 6))
        self.depannage = self._zone_texte(d)
        self._afficher_depannage([])

        g = ttk.Frame(sous, padding=6)
        sous.add(g, text="Comprendre les termes")
        zone = self._zone_texte(g)
        zone.configure(state="normal")
        zone.insert("end", GLOSSAIRE)
        zone.configure(state="disabled")

    def _zone_texte(self, parent):
        f = ttk.Frame(parent)
        f.pack(fill="both", expand=True)
        t = tk.Text(f, wrap="word", state="disabled", font="TkFixedFont", height=8)
        s = ttk.Scrollbar(f, command=t.yview)
        t.configure(yscrollcommand=s.set)
        t.pack(side="left", fill="both", expand=True)
        s.pack(side="right", fill="y")
        for niveau, couleur in COULEURS.items():
            t.tag_configure(niveau, foreground=couleur)
        t.tag_configure("titre", font=("TkDefaultFont", 10, "bold"))
        return t

    def _ecrire(self, zone, texte, niveau="info", defiler=True):
        zone.configure(state="normal")
        zone.insert("end", texte + "\n", niveau)
        if defiler:
            zone.see("end")
        zone.configure(state="disabled")

    def journaliser(self, texte, niveau="info"):
        self._ecrire(self.journal, texte, niveau)
        self._ecrire(self.mini_journal, texte, niveau)

    def _afficher_depannage(self, fiches):
        z = self.depannage
        z.configure(state="normal")
        z.delete("1.0", "end")
        if fiches:
            z.insert("end", "Pistes pour la dernière erreur\n\n", "titre")
            for f in fiches:
                z.insert("end", analyse.texte_fiche(f) + "\n\n")
            z.insert("end", "Autres problèmes courants\n\n", "titre")
        for f in analyse.DEPANNAGE:
            if f not in fiches:
                z.insert("end", analyse.texte_fiche(f) + "\n\n")
        z.configure(state="disabled")

    def _texte(self, zone):
        return zone.get("1.0", "end").strip()

    def _copier(self, texte):
        self.racine.clipboard_clear()
        self.racine.clipboard_append(texte)
        self.var_statut.set("Copié dans le presse-papiers.")

    def copier_journal(self):
        self._copier(self._texte(self.journal) + "\n\n--- Détails techniques ---\n" + self._texte(self.brut))

    def copier_erreur(self):
        if not self.derniere_erreur:
            return info(self.racine, "Aucune erreur", "Aucune erreur n'a été enregistrée pendant cette session.")
        self._copier(self.derniere_erreur)

    def enregistrer_journal(self):
        f = filedialog.asksaveasfilename(parent=self.racine, title="Enregistrer le journal",
                                         defaultextension=".txt", initialfile="journal-greased.txt",
                                         filetypes=[("Fichier texte", "*.txt")])
        if f:
            try:
                with open(f, "w", encoding="utf-8") as h:
                    h.write(self._texte(self.journal) + "\n\n--- Détails techniques ---\n" + self._texte(self.brut))
            except OSError as err:
                info(self.racine, "Enregistrement impossible", str(err))

    def effacer_journal(self):
        for z in (self.journal, self.brut, self.mini_journal):
            z.configure(state="normal")
            z.delete("1.0", "end")
            z.configure(state="disabled")

    # -- Localisation de gw ---------------------------------------------------------------
    def localiser_gw(self):
        self.prefixe, desc = execution.trouver_gw(self.config.get("gw", ""))
        if self.prefixe is None:
            self.var_etat_gw.set("Greaseweazle introuvable — cliquez sur « Choisir gw… »")
            self.lbl_gw.configure(text=desc)
            self.journaliser("Greaseweazle (gw) est introuvable. Voir l'onglet Appareil et outils.", "erreur")
            return
        self.var_etat_gw.set("Vérification de Greaseweazle…")
        self.lbl_gw.configure(text=f"Utilisé : {desc}\nVérification de la version…")
        prefixe = list(self.prefixe)

        def verifier():
            version, sortie = execution.lire_version(prefixe)
            profils = execution.lister_profils(prefixe) if version else []
            self.racine.after(0, lambda: self._gw_verifie(desc, version, profils, sortie))
        threading.Thread(target=verifier, daemon=True).start()

    def _gw_verifie(self, desc, version, profils, sortie):
        if not version:
            self.var_etat_gw.set("⚠ gw ne répond pas correctement")
            self.lbl_gw.configure(text=f"{desc}\n⚠ Impossible d'obtenir la version : ce fichier n'est "
                                  "peut-être pas l'outil Greaseweazle, ou il est endommagé.\n\n"
                                  + execution.AIDE_INSTALLATION)
            self._ecrire(self.brut, sortie or "(aucune sortie)", "info")
            self.prefixe = None
            return
        self.version_gw = version
        self.profils_disponibles = profils
        self.var_etat_gw.set(f"Greaseweazle {version} prêt")
        remarque = ""
        if version.split("+")[0] != VERSION_GW_REFERENCE:
            remarque = (f"\nRemarque : GreasED a été préparé avec la version {VERSION_GW_REFERENCE}. "
                        "Les options utilisées existent depuis longtemps, mais signalez tout écart.")
        self.lbl_gw.configure(text=f"Utilisé : {desc}\nVersion des outils : {version} — "
                              f"{len(profils) or 'liste des'} profils disponibles.{remarque}")
        self.journaliser(f"Greaseweazle {version} détecté ({len(profils)} profils de format).", "ok")
        self._remplir_profils()

    def choisir_gw(self):
        types = [("Greaseweazle", "gw.exe"), ("Programmes", "*.exe")] if execution.EST_WINDOWS else [("Tous les fichiers", "*")]
        f = filedialog.askopenfilename(parent=self.racine, title="Sélectionner l'outil gw de Greaseweazle",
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
            info(self.racine, "Opération en cours",
                 "Une opération est déjà en cours. Attendez qu'elle se termine ou cliquez sur « Arrêter ».")
            return False
        if self.prefixe is None:
            info(self.racine, "Greaseweazle introuvable", execution.AIDE_INSTALLATION)
            return False
        return True

    # -- Exécution ---------------------------------------------------------------------
    def executer(self, args, titre, apres=None):
        execution.enregistrer_config(self.config)
        self.sortie_courante = []
        self.progression = analyse.Progression()
        self._titre = titre
        self._apres = apres
        self.journaliser("")
        self.journaliser(f"▶ {titre}", "titre")
        self._ecrire(self.brut, f"\n$ {execution.texte_commande(args)}", "commande")
        self.var_statut.set(f"{titre} en cours…")
        self.var_progression.set("")
        self.barre.configure(mode="indeterminate")
        self.barre.start(15)
        self.bouton_arreter.state(["!disabled"])
        for b in self.boutons_action:
            b.state(["disabled"])
        self.execution = execution.Execution(args)
        self.execution.demarrer()

    def arreter(self):
        if self.execution and question(self.racine, "Arrêter l'opération ?",
                                       "L'opération en cours va être interrompue. Si une écriture était en "
                                       "cours, la disquette sera incomplète. Pensez ensuite à "
                                       "« Réinitialiser » l'appareil (onglet Appareil et outils).",
                                       oui="Arrêter", non="Continuer"):
            self.execution.arreter()
            self.journaliser("Arrêt demandé par l'utilisateur.", "alerte")

    def _lire_file(self):
        ex = self.execution
        if ex is not None:
            try:
                while True:
                    genre, valeur = ex.file.get_nowait()
                    if genre == "ligne":
                        self._traiter_ligne(valeur)
                    elif genre == "erreur_lancement":
                        self.journaliser(f"Impossible de lancer gw : {valeur}", "erreur")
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
        self.progression.lire_ligne(ligne)
        tr = analyse.traduire(ligne)
        if tr:
            self.journaliser(tr[0], tr[1])
        fr = self.progression.fraction
        if fr is not None:
            if str(self.barre.cget("mode")) != "determinate":
                self.barre.stop()
                self.barre.configure(mode="determinate")
            self.barre["value"] = fr * 1000
        self.var_progression.set(self.progression.texte())

    def _terminer(self, code):
        ex, self.execution = self.execution, None
        self.barre.stop()
        self.barre.configure(mode="determinate")
        self.bouton_arreter.state(["disabled"])
        for b in self.boutons_action:
            b.state(["!disabled"])
        sortie = "\n".join(self.sortie_courante)
        echec = code != 0 or analyse.echec_detecte(sortie)
        if ex and ex.arret_demande:
            self.var_statut.set(f"{self._titre} : interrompu.")
            self.journaliser("■ Opération interrompue.", "alerte")
        elif echec:
            self.barre["value"] = 0
            self.var_statut.set(f"{self._titre} : ÉCHEC (code {code}). Voir Journal et aide.")
            self.journaliser(f"✖ Échec (code de retour {code}).", "erreur")
            self.derniere_erreur = (f"Opération : {self._titre}\nCommande : "
                                    f"{execution.texte_commande(ex.args) if ex else ''}\n"
                                    f"Code de retour : {code}\n\nSortie de Greaseweazle :\n{sortie}")
            fiches = analyse.diagnostiquer(sortie)
            self._afficher_depannage(fiches)
            texte = "L'opération a échoué."
            if fiches:
                texte += "\n\n" + "\n\n".join(analyse.texte_fiche(f) for f in fiches)
            else:
                texte += ("\n\nAucune cause connue n'a été reconnue. Consultez les détails techniques "
                          "dans l'onglet « Journal et aide ».")
            Dialogue(self.racine, f"{self._titre} — échec", texte, hauteur=16)
        else:
            self.barre["value"] = 1000
            self.var_statut.set(f"{self._titre} : terminé avec succès.")
            self.journaliser("✔ Terminé avec succès.", "ok")
            fiches = analyse.diagnostiquer(sortie)
            if fiches:
                self.journaliser("Des avertissements ont été rencontrés : voir l'onglet Dépannage.", "alerte")
                self._afficher_depannage(fiches)
        if self._apres:
            self._apres(code, sortie)

    def _quitter(self):
        if self.execution is not None:
            if not question(self.racine, "Quitter GreasED ?",
                            "Une opération est en cours. Quitter maintenant l'interrompra.",
                            oui="Quitter", non="Rester"):
                return
            self.execution.arreter()
        execution.enregistrer_config(self.config)
        self.racine.destroy()


GLOSSAIRE = """Image de secteurs (.img, .adf, .st, .d64…)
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
"""


def lancer():
    racine = tk.Tk()
    Application(racine)
    racine.mainloop()

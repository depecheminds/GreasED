"""Page « Lire une disquette » : réglages, lecture, examen et choix du format."""

from ..langue import _, _f
import datetime
import os
import re
import tkinter as tk
from tkinter import ttk
from .. import VERSION, BUILD, langue, analyse, commandes, geometrie, profils_perso, execution, formats, machines, rapport, schemas, identification, inventaire, lecture_ciblee
from ..composants import Bouton, PAGE_CONVERTIR, PAGE_ECRIRE, PAGE_LECTEURS, PAGE_LIRE, CadreDefilant, Dialogue, SelecteurProfil, aide_repliable, etape, explication, info, ouvrir_dossier, question, replier_auto, schema_repliable


class LectureMixin:
    """Page « Lire une disquette » : réglages, lecture, examen et choix du format."""

    # -- Onglet Lire -----------------------------------------------------------------
    def _onglet_lire(self):
        p = self._page(_("Lire une disquette"), _("Copie le contenu d'une disquette vers un fichier image sur "
                       "votre ordinateur. La disquette n'est pas modifiée."))

        self._cadre_favoris(p)
        self.l_drive = tk.StringVar()
        c = etape(p, 1, _("Choisir le lecteur"))
        self._selecteur_lecteur(c, 0, self.l_drive)
        aide_repliable(c, _("Comment savoir quel lecteur choisir ?"),
                       _("Avec un câble PC à torsade, le lecteur branché sur le connecteur au bout de la "
                       "nappe (après la partie croisée) est A ; celui du milieu est B. Avec un câble "
                       "droit, ou un lecteur Amiga/Mac adapté, utilisez 0 ou 1. En cas de doute, essayez "
                       "A puis vérifiez avec « Mesurer la vitesse » (page Lecteurs).")
                       ).grid(row=1, column=0, columnspan=2, sticky="we", pady=(6, 0))
        schema_repliable(c, _("Voir le schéma de branchement")).grid(row=2, column=0, columnspan=2,
                                                                  sticky="we", pady=(2, 0))

        c = etape(p, 2, _("Choisir le type de disquette (profil de format)"))
        self.l_profil_cb = SelecteurProfil(c)
        self.l_profil_cb.grid(row=0, column=0, columnspan=2, sticky="we")
        self.l_profil_aide = explication(c, "")
        self.l_profil_aide.grid(row=1, column=0, columnspan=2, sticky="we", pady=(6, 0))
        aide_repliable(c, _("Comment choisir ?"),
                       _("Choisissez d'abord l'ordinateur sur lequel la disquette était utilisée, puis le "
                       "format : la fiche indique les machines concernées et comment reconnaître la "
                       "disquette (étiquette HD/DD, capacité, simple ou double face). Une disquette 3½\" "
                       "HD a deux trous en bas, une DD n'en a qu'un. En cas de doute, choisissez « Je ne "
                       "sais pas » : la copie flux .scp garde tout et pourra être convertie plus tard.")
                       ).grid(row=2, column=0, columnspan=2, sticky="we", pady=(6, 0))
        f = ttk.Frame(c)
        f.grid(row=3, column=0, columnspan=2, sticky="we", pady=(8, 0))
        b = Bouton(f, text=_("🔍  Examiner la disquette"), command=self.examiner_disquette)
        b.pack(side="left")
        self.boutons_action.append(b)
        explication(f, _("Lit seulement quelques pistes (quelques secondes), devine le format et, si possible, "
                    "affiche le contenu (nom du disque, fichiers). Rien n'est enregistré.")).pack(
            side="left", fill="x", expand=True, padx=(10, 0))
        self.l_profil_cb.bind("<<ComboboxSelected>>", lambda e: self._maj_profil_lecture(True))

        c = etape(p, 3, _("Choisir le fichier à créer"))
        self.l_dossier = tk.StringVar(value=self.config.get("dossier_lecture", os.path.expanduser("~")))
        # Le nom n'est pas repris d'une session à l'autre : il change à chaque disquette, et un nom
        # oublié faisait enregistrer une nouvelle disquette sous le titre de la précédente.
        self.l_nom = tk.StringVar(value=_("disquette"))     # nom de fichier par défaut (« disk » en anglais)
        self.l_date = tk.BooleanVar(value=self.config.get("date_lecture", False))
        self.l_serie = tk.BooleanVar(value=self.config.get("serie_lecture", False))
        self.l_rapport = tk.BooleanVar(value=self.config.get("rapport_lecture", True))
        self.l_archive = tk.BooleanVar(value=self.config.get("archive_lecture", False))
        self.l_apercu = tk.StringVar()
        self.l_ext_cb = ttk.Combobox(c, state="readonly", width=70,
                                     values=[formats.libelle_extension(e) for e in formats.extensions_creables()])
        ttk.Label(c, text=_("Dossier :")).grid(row=0, column=0, sticky="w", padx=(0, 8))
        f = ttk.Frame(c)
        f.grid(row=0, column=1, sticky="we", pady=2)
        ttk.Entry(f, textvariable=self.l_dossier).pack(side="left", fill="x", expand=True)
        Bouton(f, icone="dossier", text=_("Parcourir…"), command=lambda: self._choisir_dossier(self.l_dossier)).pack(side="left", padx=(6, 0))
        ttk.Label(c, text=_("Nom du fichier :")).grid(row=1, column=0, sticky="w", padx=(0, 8))
        ttk.Entry(c, textvariable=self.l_nom).grid(row=1, column=1, sticky="we", pady=2)
        ttk.Label(c, text=_("Type d'image :")).grid(row=2, column=0, sticky="w", padx=(0, 8))
        self.l_ext_cb.grid(row=2, column=1, sticky="we", pady=2)
        self.l_ext_aide = explication(c, "")
        self.l_ext_aide.grid(row=3, column=0, columnspan=2, sticky="we", pady=(6, 0))
        aide_repliable(c, _("Image de secteurs, image de pistes ou archive flux : laquelle choisir ?"),
                       "\n\n".join(f"{t} : {d}" for t, d in (formats.CATEGORIES[k] for k in
                                   (formats.SECTEURS, formats.SECTEURS_PLUS, formats.PISTES, formats.FLUX)))
                       ).grid(row=4, column=0, columnspan=2, sticky="we", pady=(4, 0))
        options = ttk.Frame(c)
        options.grid(row=5, column=0, columnspan=2, sticky="we", pady=(8, 0))
        ttk.Checkbutton(options, text=_("Ajouter la date au nom"), variable=self.l_date,
                        command=self._maj_apercu_nom).pack(side="left")
        ttk.Checkbutton(options, text=_("Série de disquettes : numéroter et enchaîner (-001, -002…)"),
                        variable=self.l_serie, command=self._maj_apercu_nom).pack(side="left", padx=(18, 0))
        # Ordre (24/12/2026) : d'abord tout ce qui fait le NOM (date, série, Gotek), puis ce qui est GARDÉ
        # (original, archive, rapport), et en dernier la liste des fichiers qui seront créés, qui dépend
        # de tout le reste. Avant, « Nommer pour un Gotek » venait après cette liste.
        options2 = ttk.Frame(c)
        options2.grid(row=8, column=0, columnspan=2, sticky="we", pady=(10, 0))
        # original du commerce (0.25) : archive flux d'office et rappel de protection en écriture. Pas
        # mémorisé d'une session à l'autre : c'est une question sur la disquette, pas un réglage.
        self.l_original = tk.BooleanVar(value=False)
        orig = ttk.Frame(options2)
        orig.pack(fill="x", pady=(0, 4))
        ttk.Checkbutton(orig, text=_("Original du commerce (jeu ou logiciel acheté)"), variable=self.l_original,
                        command=self._original_change).pack(side="left")
        ttk.Label(orig, text=_("→ archive flux gardée, protection en écriture vérifiée avant la lecture"),
                  style="Aide.TLabel").pack(side="left", padx=(10, 0))
        options2 = ttk.Frame(options2)
        options2.pack(fill="x")
        self.l_archive_case = ttk.Checkbutton(
            options2, text=_("Mode archivage : garder aussi l'archive flux .scp"), variable=self.l_archive,
            command=self._maj_apercu_nom)
        self.l_archive_case.pack(side="left")
        ttk.Checkbutton(options2, text=_("Créer un rapport de lecture (.txt)"), variable=self.l_rapport,
                        command=self._maj_apercu_nom).pack(side="left", padx=(18, 0))
        self.l_gotek = tk.BooleanVar(value=self.config.get("gotek_lecture", False))
        options3 = ttk.Frame(c)
        options3.grid(row=6, column=0, columnspan=2, sticky="we", pady=(4, 0))
        ttk.Checkbutton(options3, text=_("Nommer pour un Gotek (DSKA0000, DSKA0001…)"), variable=self.l_gotek,
                        command=self._maj_apercu_nom).pack(side="left")
        aide_repliable(c, _("Quand nommer les fichiers pour un Gotek ?"),
                       _("Le Gotek remplace le lecteur de disquette par une clé USB. Avec son firmware "
                         "d'origine, ou avec FlashFloppy réglé en mode « indexed », il ne reconnaît que des "
                         "fichiers nommés DSKA0000, DSKA0001…, dont le numéro correspond à celui de son "
                         "afficheur. Cochez cette case : GreasED prend le premier numéro libre du dossier "
                         "choisi (choisissez directement la clé USB, ou copiez les fichiers ensuite). Le nom "
                         "saisi plus haut est alors ignoré.\n\n"
                         "Avec FlashFloppy en mode normal, n'importe quel nom convient : inutile de cocher. "
                         "FlashFloppy lit le .hfe pour presque tous les formats ; le firmware d'origine "
                         "n'accepte souvent que des images .img.")).grid(row=7, column=0, columnspan=2, sticky="we", pady=(4, 0))
        aide_repliable(c, _("À quoi servent le mode archivage et le rapport ?"),
                       _("Mode archivage : la disquette est lue une seule fois vers une archive flux .scp "
                       "(la copie la plus fidèle), puis l'image choisie (.adf, .st, .img…) est fabriquée à "
                       "partir de cette archive. Vous obtenez les deux fichiers sans relire la disquette : "
                       "l'image pour l'émulateur, l'archive pour la conservation.\n\n"
                       "Rapport de lecture : un fichier texte à côté de l'image, qui indique la date, le "
                       "lecteur, le format, les commandes, le résultat, la carte des pistes et les "
                       "empreintes (CRC32, MD5, SHA-1) des fichiers. Les empreintes permettent de vérifier "
                       "plus tard qu'une copie est intacte, ou de comparer l'image à une base de données "
                       "de préservation.")).grid(row=9, column=0, columnspan=2, sticky="we", pady=(4, 0))
        ttk.Label(c, textvariable=self.l_apercu, style="Aide.TLabel", justify="left").grid(
            row=10, column=0, columnspan=2, sticky="w", pady=(8, 0))
        self.l_ext_cb.bind("<<ComboboxSelected>>", lambda e: self._maj_ext_lecture())
        for v in (self.l_nom, self.l_dossier):
            v.trace_add("write", lambda *a: self._maj_apercu_nom())
        ext_memo = self.config.get("ext_lecture")
        if ext_memo in formats.extensions_creables():
            self.l_ext_cb.set(formats.libelle_extension(ext_memo))

        a = self._cadre_avance(p)
        self.l_revs, self.l_retries, self.l_seek = tk.StringVar(), tk.StringVar(), tk.StringVar()
        self.l_cyl, self.l_faces, self.l_pas = tk.StringVar(), tk.StringVar(), tk.StringVar(value="1")
        self.l_raw, self.l_reverse, self.l_densel = tk.BooleanVar(), tk.BooleanVar(), tk.StringVar()
        self._champ(a, 0, _("Rotations par piste :"), self.l_revs,
                    _("Vide = valeur du profil (souvent 2 ou 3). Plus de rotations donnent une archive "
                    "flux plus fiable pour une disquette fatiguée (ex. 5), au prix d'un fichier plus gros."))
        self._champ(a, 1, _("Nouvelles tentatives :"), self.l_retries,
                    _("Vide = 3. Nombre de relectures d'une piste dont des secteurs sont illisibles."))
        self._champ(a, 2, _("Repositionnements :"), self.l_seek,
                    _("Vide = 0. Nombre de fois où la tête est ramenée à la piste 0 puis repositionnée "
                    "avant d'abandonner une piste difficile. Essayez 2 sur une disquette récalcitrante."))
        self._champs_pistes(a, 3, self.l_cyl, self.l_faces, self.l_pas)
        self._case(a, 6, _("Flux brut non décodé (--raw)"), self.l_raw,
                   _("Avec un profil et une archive .scp : conserve tout le flux lu, y compris pendant les "
                   "nouvelles tentatives, au lieu de garder seulement la meilleure lecture."))
        self._case(a, 7, _("Inverser les pistes (--reverse)"), self.l_reverse,
                   _("Pour la face B d'une disquette « flippy » retournée dans le lecteur."))
        self._champ_densel(a, 8, self.l_densel)
        self.l_hard = tk.BooleanVar()
        self._case(a, 9, _("Secteurs matériels (--hard-sectors)"), self.l_hard,
                   _("Pour les disquettes « hard-sectored » (un trou d'index par secteur : North Star, "
                   "Micropolis…). Cochée automatiquement quand vous choisissez un tel format."))
        self.l_fake = tk.StringVar()
        self._champ_index_fictif(a, 10, self.l_fake)

        boutons, self.l_resume = self._cd_courant.pied()
        b = Bouton(boutons, icone="lire", text=_("Lire la disquette  →"), style="Primaire.TButton", command=self.lancer_lecture)
        b.pack(side="right")
        self.boutons_action.append(b)
        self.l_drive.trace_add("write", lambda *a: self._maj_apercu_nom())

        self.suite = tk.Frame(p, background="#f0fdf4", highlightthickness=1, highlightbackground="#bbf7d0")
        haut = tk.Frame(self.suite, background="#f0fdf4")
        haut.pack(fill="x", padx=14, pady=(10, 4))
        self.suite_badge = schemas.BadgeDisquette(haut, None, "DD", fond="#f0fdf4", cote=58)
        self.suite_badge.pack(side="left", anchor="n", padx=(0, 12))
        colonne = tk.Frame(haut, background="#f0fdf4")
        colonne.pack(side="left", fill="x", expand=True)
        self.suite_texte = tk.Label(colonne, text="", bg="#f0fdf4", fg="#166534", anchor="w",
                                    justify="left", font=(self.police, 10, "bold"))
        self.suite_texte.pack(fill="x")
        self.suite_infos = []
        for coul in ("#14532d", "#14532d", "#9a3412"):
            l = tk.Label(colonne, text="", bg="#f0fdf4", fg=coul, anchor="w", justify="left")
            l.pack(fill="x")
            replier_auto(l)
            self.suite_infos.append(l)
        tk.Label(self.suite, text=_("Et maintenant ?"), bg="#f0fdf4", fg="#166534", anchor="w").pack(
            fill="x", padx=14)
        boutons = tk.Frame(self.suite, background="#f0fdf4")
        boutons.pack(fill="x", padx=14, pady=(6, 12))
        Bouton(boutons, icone="collection", text=_("Ranger dans ma collection…"), style="Primaire.TButton",
                   command=self.ranger_disquette).pack(side="left", padx=(0, 6))
        Bouton(boutons, text=_("↗  Ouvrir le dossier"),
                   command=lambda: ouvrir_dossier(os.path.dirname(self._fichier_lu))).pack(side="left")
        self.bouton_suite_conv = Bouton(boutons, text=_("⇄  Convertir ce fichier…"),
                                            command=self._suite_convertir)
        self.bouton_suite_conv.pack(side="left", padx=6)
        self.bouton_suite_ecr = Bouton(boutons, text=_("⤒  L'écrire sur une autre disquette…"),
                                           command=self._suite_ecrire)
        self.bouton_suite_ecr.pack(side="left")
        Bouton(boutons, text=_("✉  Signaler le résultat…"), command=self.signaler_resultat).pack(side="right")
        self.bouton_suite_conseil = Bouton(boutons, icone="convertir", text="", style="Primaire.TButton",
                                               command=self._suite_conseil)
        self.bouton_suite_deviner = Bouton(boutons, text=_("🔍  Deviner le format…"),
                                               command=lambda: self.deviner_format(self._fichier_lu))
        self._fichier_lu = ""
        self._suite_ident = None

    def _maj_profil_lecture(self, changer_ext):
        nom = self.l_profil_cb.get()
        self._maj_apercu_nom()
        if hasattr(self, "l_hard") and nom is not None:
            self.l_hard.set(commandes.secteurs_materiels(nom))
        texte = "" if nom is not None else _("Choisissez l'ordinateur d'origine, puis le format de la disquette.")
        self.l_profil_aide.configure(text=texte)
        (self.l_profil_aide.grid if texte else self.l_profil_aide.grid_remove)()
        self._conseil_trois_pouces()
        self._reglages_proposes(nom)
        self._archivage_conseille(nom)
        if changer_ext and nom is not None:
            e = self.l_profil_cb._entree_courante(nom)
            conseil = e[5] if e else machines.extension_conseillee(nom)
            if conseil not in formats.extensions_creables():
                conseil = ".img" if nom else ".scp"
            self.l_ext_cb.set(formats.libelle_extension(conseil))
            self._maj_ext_lecture()

    def _archivage_conseille(self, nom):
        """Formats encore peu sûrs (jamais testés, profil personnel, signal brut) : on coche d'office le
        mode archivage, pour garder la copie flux .scp si l'image se révèle mauvaise. Décochée
        automatiquement si l'on revient à un format courant, sauf si l'utilisateur l'a cochée lui-même."""
        fid = self.l_profil_cb._fid()
        conseille = bool(nom) and ((fid, nom) in machines.ARCHIVAGE_CONSEILLE or profils_perso.est_perso(nom))
        auto = getattr(self, "_archive_auto", False)
        if conseille and not self.l_archive.get():
            self.l_archive.set(True)
            self._archive_auto = True
            self.journaliser(_("Format encore peu testé : le mode archivage est coché, pour garder aussi la "
                               "copie flux .scp. Si l'image ne fonctionne pas, la disquette n'aura pas à être "
                               "relue : le .scp pourra être retraité plus tard."), "info")
        elif not conseille and auto:
            self.l_archive.set(False)
            self._archive_auto = False
        self._maj_apercu_nom()

    def _reglages_proposes(self, nom):
        """Remplit Cylindres / Faces / Pas pour les entrées qui en ont besoin (ex. Epson PF-10),
        seulement si l'utilisateur ne les a pas déjà renseignés ; les retire si on change d'entrée."""
        cle = (self.l_profil_cb._fid(), nom)
        preset = machines.PRESETS.get(cle)
        ancien = getattr(self, "_preset_auto", None)
        if ancien and ancien != cle:
            c, f, p_, _ign = machines.PRESETS[ancien]
            if (self.l_cyl.get(), self.l_faces.get(), self.l_pas.get()) == (c, f, p_):
                self.l_cyl.set("")
                self.l_faces.set("")
                self.l_pas.set("1")
            self._preset_auto = None
        if preset and ancien != cle and not self.l_cyl.get().strip() and not self.l_faces.get().strip() \
                and self.l_pas.get() in ("", "1"):
            c, f, p_, message = preset
            self.l_cyl.set(c)
            self.l_faces.set(f)
            self.l_pas.set(p_)
            self._preset_auto = cle
            self.journaliser(message, "info")

    def _conseil_trois_pouces(self):
        """Amstrad CPC / PCW : lecteur 3" à 40 pistes et une seule tête. On limite la lecture pour ne
        pas pousser la tête contre sa butée et ne pas lire deux fois la même face."""
        if self.l_profil_cb._fid() != "cpc":
            if getattr(self, "_trois_pouces_auto", False) and (self.l_cyl.get(), self.l_faces.get()) == ("0-41", "0"):
                self.l_cyl.set("")
                self.l_faces.set("")
            self._trois_pouces_auto = False
            return
        if not self.l_cyl.get().strip() and not self.l_faces.get().strip():
            self.l_cyl.set("0-41")
            self.l_faces.set("0")
            self._trois_pouces_auto = True
            self.journaliser(_("Amstrad : lecture limitée aux pistes 0 à 41, face 0 (lecteur 3\" à 40 pistes, "
                             "une seule tête). Voir les options avancées pour modifier."), "info")
        texte = (_("Lecteur 3\" (Amstrad) : il n'a que 40 pistes et une seule tête. GreasED lit donc les pistes "
                 "0 à 41, face 0 (options avancées), pour ne pas forcer la tête contre sa butée. Chaque côté "
                 "d'une disquette 3\" est une disquette à part : pour la face B, retournez-la et faites une "
                 "seconde lecture (en ajoutant par exemple « -faceB » au nom). Avec un lecteur 3½\" ou 5¼\" "
                 "80 pistes double face, videz les champs Pistes et Faces des options avancées."))
        self.l_profil_aide.configure(text=texte)
        self.l_profil_aide.grid()

    def _archivage_actif(self):
        return self.l_archive.get() and formats.categorie(self._ext_lecture()) != formats.FLUX

    def _fichiers_lecture(self, chemin):
        """(image, archive .scp ou None, rapport ou None) pour un chemin d'image donné."""
        base = os.path.splitext(chemin)[0]
        scp = base + ".scp" if self._archivage_actif() else None
        rapp = base + "_rapport.txt" if self.l_rapport.get() else None
        return chemin, scp, rapp

    def _nom_lecture(self, numero=None):
        """Nom complet du fichier à créer, selon les options date/série, sans écraser
        un fichier existant (un suffixe « (2) », « (3) »… est ajouté au besoin).
        L'archive .scp et le rapport éventuels doivent eux aussi être libres."""
        base = self.l_nom.get().strip()
        ext = self._ext_lecture()
        base = formats.sans_extension(base, ext)     # « jeu.scp » tapé : pas de « jeu.scp.scp »
        if self.l_date.get():
            base += "_" + datetime.date.today().isoformat()
        dossier = self.l_dossier.get().strip()

        def libre(chemin):
            return not any(f and os.path.exists(f) for f in self._fichiers_lecture(chemin))
        if getattr(self, "l_gotek", None) is not None and self.l_gotek.get():
            n = numero if numero is not None else 0
            while numero is None and n < 9999 and not libre(os.path.join(dossier, f"DSKA{n:04d}{ext}")):
                n += 1
            return os.path.join(dossier, f"DSKA{n:04d}{ext}"), (n if self.l_serie.get() else None)
        if self.l_serie.get():
            n = numero or 1
            while numero is None and not libre(os.path.join(dossier, f"{base}-{n:03d}{ext}")):
                n += 1
            return os.path.join(dossier, f"{base}-{n:03d}{ext}"), n
        chemin = os.path.join(dossier, base + ext)
        k = 2
        while not libre(chemin):
            chemin = os.path.join(dossier, f"{base} ({k}){ext}")
            k += 1
        return chemin, None

    def _maj_apercu_nom(self):
        if not hasattr(self, "l_ext_cb") or not hasattr(self, "l_archive_case"):
            return
        flux = formats.categorie(self._ext_lecture()) == formats.FLUX
        self.l_archive_case.state(["disabled"] if flux else ["!disabled"])
        base = self.l_nom.get().strip()
        if not base or re.search(r'[\\/:*?"<>|]', base):
            self.l_apercu.set("")
            if hasattr(self, "l_resume"):
                self.l_resume.configure(text=_("Indiquez un nom de fichier valide à l'étape 3."))
            return
        chemin, _ign = self._nom_lecture()
        noms = [os.path.basename(f) for f in self._fichiers_lecture(chemin) if f]
        if hasattr(self, "l_resume"):
            fmt = self.l_profil_cb.cb_format.get() if hasattr(self, "l_profil_cb") else ""
            self.l_resume.configure(text=_f('Lecteur {0}  ·  {1}\n→  ', self.l_drive.get(), fmt) + ", ".join(noms))
        texte = _("Fichier(s) qui seront créés : ") + ", ".join(noms)
        if self.l_serie.get():
            texte += _("\n(le numéro augmente à chaque disquette)")
        if flux and self.l_archive.get():
            texte += _("\nLe mode archivage est sans objet : le fichier choisi est déjà une archive flux.")
        self.l_apercu.set(texte)

    def _ext_lecture(self):
        return self.l_ext_cb.get().split(" ")[0] if self.l_ext_cb.get() else ".scp"

    def _maj_ext_lecture(self):
        ext = self._ext_lecture()
        cat = formats.categorie(ext)
        texte = f"{formats.CATEGORIES[cat][0]} — {formats.RESUMES[cat]}" if cat else ""
        nom = self.l_profil_cb.get()
        if cat in (formats.SECTEURS, formats.SECTEURS_PLUS) and nom == formats.AUCUN_PROFIL:
            if formats.profil_requis(ext):
                texte += _("\n⚠ Ce type d'image exige un profil : choisissez le type de disquette à l'étape 2.")
            else:
                texte += _f('\nSans profil, Greaseweazle utilisera « {0} ».', formats.PROFIL_PAR_DEFAUT[ext])
        if ext == ".raw":
            texte += (_("\nNote : le format KryoFlux crée un fichier par piste. Le nom indiqué sert de "
                      "préfixe ; prévoyez un dossier dédié."))
        self.l_ext_aide.configure(text=texte)
        self._maj_apercu_nom()

    def _remplir_profils(self):
        for cb in (getattr(self, "l_profil_cb", None), getattr(self, "e_profil_cb", None),
                   getattr(self, "c_profil_cb", None)):
            if cb is not None:
                cb.disponibles(self.profils_disponibles)
        memo = self.config.get("profil_lecture")
        if memo is not None and not getattr(self, "_profil_memo_applique", False):
            self._profil_memo_applique = True
            self.l_profil_cb.set(memo)
        if self.l_ext_cb.get() == "":
            self._maj_profil_lecture(True)
        else:
            self._maj_profil_lecture(False)
        if hasattr(self, "e_profil_cb"):
            self._maj_fichier_ecriture()
        if hasattr(self, "c_profil_cb"):
            self._maj_conversion()

    def _pas_pour_format_40_pistes(self, code, profil, pas_var, cyl_var, image=None):
        """Format de 40 pistes ou moins (Apple II, PC 360 Ko, Zorba…) : dans un lecteur 80 pistes, il faut un pas
        de tête de 2. GreasED ne peut pas deviner le type du lecteur : il le demande une fois, s'en souvient pour ce
        lecteur, puis règle le pas de tête tout seul. Renvoie False si l'utilisateur annule ou veut examiner."""
        cyls = commandes._cyl_profil(profil) if profil else (formats.cylindres_image(image) if image else None)
        if not cyls or cyls > 42 or (cyl_var.get() or "").strip() or (pas_var.get() or "").strip() not in ("", "1"):
            return True
        types = self.config.setdefault("pistes_lecteur", {})
        # Réponse mémorisée par adresse, avec la vitesse du lecteur à ce moment-là (« 80@360 ») : si un autre
        # lecteur est branché à la même adresse et tourne à une autre vitesse, la question est reposée (cas réel :
        # Tandon 40 pistes à 300 tr/min mis en B à la place du Teac 80 pistes à 360, 6/12/2026).
        choix, _sep, classe_memo = str(types.get(code) or "").partition("@")
        classe = self._classe_vitesse(code)
        change = ""
        douteux = getattr(self, "_modele_douteux", {}).get(code)
        if douteux and choix in ("40", "80") and code not in getattr(self, "_pistes_confirmees", set()):
            change = _f("Le lecteur branché en {0} n'est peut-être plus celui que vous aviez décrit ({1}). Votre "
                        "réponse « {2} pistes » était pour l'autre.\n\n", code, douteux, choix)
            choix = None
        if choix in ("40", "80") and classe_memo and classe and classe_memo != classe:
            change = _f("Le lecteur {0} tourne maintenant à {1} tours/min ; quand vous aviez répondu « {2} pistes », "
                        "il tournait à {3} : il a sans doute été changé.\n\n", code, classe, choix, classe_memo)
            choix = None
        elif choix in ("40", "80") and classe_memo and not classe \
                and code not in getattr(self, "_pistes_confirmees", set()):
            # Vitesse pas encore mesurée aujourd'hui : impossible de savoir si c'est le même lecteur. On redemande
            # (une fois par séance) plutôt que d'appliquer l'ancienne réponse sans contrôle.
            change = _f("La dernière fois, vous aviez répondu « {0} pistes » pour le lecteur {1} (il tournait alors à "
                        "{2} tours/min). Sa vitesse n'a pas encore été mesurée aujourd'hui : si vous avez changé de "
                        "lecteur entre-temps, la réponse n'est peut-être plus la bonne. Confirmez, s'il vous plaît.\n\n",
                        choix, code, classe_memo)
            choix = None
        elif choix in ("40", "80") and not classe_memo and classe:
            # Réponse enregistrée par une version précédente, sans vitesse : on la complète avec la vitesse
            # mesurée aujourd'hui, pour pouvoir reposer la question si le lecteur change ensuite.
            types[code] = choix + "@" + classe
            execution.enregistrer_config(self.config)
        # le modèle indiqué dans « Mes lecteurs » donne souvent la réponse (fiche constructeur)
        from .. import base_lecteurs
        fiche = base_lecteurs.chercher(str(self.config.get("nom_lecteur", {}).get(code) or ""),
                                       self.config.get("modeles_perso"))
        preuve = self._preuve_80_pistes(code, fiche)
        if choix != "80" and preuve:
            # Un lecteur qui tourne à 360 tr/min est un 5¼" haute densité, donc 96 tpi : le pas simple y est toujours faux pour un format 40 pistes. Constaté le 21/12/2026 :
            # TEAC FD-55GFR noté « 40 pistes », DiagED écrit puis relu en pas simple (« piste 2 » vue en piste 1).
            if choix == "40":
                self.journaliser(_f("Lecteur {0} : noté « 40 pistes », mais {1} : c'est un lecteur 80 pistes. "
                                    "Réponse corrigée, double pas utilisé.", code, preuve), "alerte")
            types[code] = "80" + ("@" + classe if classe else "")
            execution.enregistrer_config(self.config)
            choix = "80"
        if choix in ("40", "80") and fiche and fiche.get("pistes") in (40, 80) and str(fiche["pistes"]) != choix \
                and code not in getattr(self, "_pistes_confirmees", set()):
            # Réponse mémorisée contraire à la fiche du modèle déclaré : un Tandon 40 pistes et un TEAC 80 pistes
            # réglé à 300 tr/min tournent à la même vitesse, le contrôle par la vitesse ne les distingue pas.
            change = _f("Vous aviez répondu « {0} pistes » pour le lecteur {1}, mais le modèle indiqué dans « Mes "
                        "lecteurs » ({2}) est un lecteur {3} pistes.\n\n", choix, code, fiche["modele"],
                        fiche["pistes"])
            choix = None
        if choix not in ("40", "80"):
            if fiche and fiche.get("pistes") in (40, 80):
                change += _f("D'après la fiche de votre {0} : lecteur {1} pistes.\n\n", fiche["modele"],
                             fiche["pistes"])
            choix = Dialogue(self.racine, _("Lecteur 40 ou 80 pistes ?"), change + _f(
                "Ce format n'a que {0} pistes. Pour le lire ou l'écrire correctement, GreasED doit savoir quel type de lecteur "
                "est branché en {1} :\n\n"
                "• 80 pistes : lecteur 5¼\" 1,2 Mo (haute densité) ou 720 Ko, et tous les lecteurs 3½\". C'est le cas "
                "le plus courant sur un PC. GreasED fera sauter une piste sur deux à la tête (pas de tête 2).\n"
                "• 40 pistes : lecteur 5¼\" 360 Ko (double densité, souvent marqué « 360K » ou venant d'un vieux PC "
                "ou d'un Apple II).\n\n"
                "Dans le doute, « Examiner la disquette » le trouve tout seul. Votre réponse est mémorisée pour ce "
                "lecteur.", cyls, code), boutons=((_("Annuler"), None), (_("Je ne sais pas — examiner"), "examen"),
                                                  (_("40 pistes"), "40"), (_("80 pistes"), "80"))).resultat
            if choix is None:
                return False
            if choix == "examen":
                self.racine.after_idle(self.examiner_disquette)
                return False
            ancienne = str(types.get(code) or "").partition("@")
            types[code] = choix + ("@" + classe if classe else
                                   "@" + ancienne[2] if ancienne[2] and ancienne[0] == choix else "")
            execution.enregistrer_config(self.config)
            if not hasattr(self, "_pistes_confirmees"):
                self._pistes_confirmees = set()
            self._pistes_confirmees.add(code)
        if choix == "80":
            pas_var.set("2")
            self.journaliser(_f("Lecteur {0} : 80 pistes (mémorisé) — pas de tête réglé sur 2 pour ce format de "
                                "{1} pistes.", code, cyls))
            # Pour ce lancement seulement : resté écrit dans le champ, ce « 2 » s'appliquait aux disquettes
            # suivantes et la question n'était plus posée (constaté le 6/12/2026). La commande est construite
            # avant que la boucle d'événements ne reprenne la main.
            self.racine.after_idle(lambda: pas_var.get() == "2" and pas_var.set(""))
        return True

    def _classe_vitesse(self, code):
        """« 300 » ou « 360 » d'après la dernière vitesse mesurée du jour pour ce lecteur, sinon None."""
        l = self.lecteurs.get(code, {})
        rpm = l.get("rpm")
        if not rpm or l.get("etat") == "absent" or \
                not str(l.get("date", "")).startswith(datetime.date.today().strftime("%d/%m")):
            return None
        if self.double_vitesse(code) and abs(rpm - 300) <= 15:
            return "360"        # double vitesse : 300 avec la broche 2 basse, c'est le même lecteur
        return "360" if rpm >= 330 else "300"

    def _original_change(self):
        """Un original se conserve en archive flux : la copie qui garde les protections."""
        if self.l_original.get() and not self.l_archive.get() and \
                formats.categorie(self._ext_lecture()) != formats.FLUX:
            self.l_archive.set(True)
            self.journaliser(_("Original du commerce : mode archivage coché, l'archive flux .scp garde les "
                               "protections."), "info")
        self._maj_apercu_nom()

    def lancer_lecture(self, numero_serie=None, protection_lue=False):
        if not self._gw_pret():
            return
        if numero_serie is None and not protection_lue and not self._verifier_adresse(self.l_drive):
            return
        if numero_serie is None and not protection_lue and not self._rappel_disquettes_anciennes():
            return
        if numero_serie is None and self.l_original.get():
            if not protection_lue:
                # broche 28 relue juste avant : un original non protégé peut être abîmé par une fausse manœuvre
                self._protection_lue = None
                return self._verifier_protection(self.l_drive.get(),
                                                 suite=lambda: self.lancer_lecture(protection_lue=True))
            if self._protection_lue == (self.l_drive.get(), False):
                choix = Dialogue(self.racine, _("Original non protégé en écriture"),
                                 _f("La disquette du lecteur {0} n'est pas protégée en écriture. La lecture ne "
                                    "l'abîme pas, mais une fausse manœuvre plus tard (mauvais lecteur choisi "
                                    "pour une écriture, jeu qui enregistre sur sa disquette) pourrait effacer "
                                    "l'original.\n\nProtégez-le avant de continuer : 5¼\" : couvrez l'encoche "
                                    "avec un autocollant ; 3½\" : ouvrez le taquet (on voit à travers). Puis "
                                    "« Vérifier à nouveau ».", self.l_drive.get()),
                                 boutons=((_("Annuler"), None), (_("Lire quand même"), "lire"),
                                          (_("Vérifier à nouveau"), "verifier"))).resultat
                if choix == "verifier":
                    return self.racine.after(100, self.lancer_lecture)
                if choix != "lire":
                    return
        nom = self.l_profil_cb.get()
        if nom is None:
            return self._proposer_examen_lecture(numero_serie)
        base = self.l_nom.get().strip()
        if not base or re.search(r'[\\/:*?"<>|]', base):
            return info(self.racine, _("Nom de fichier invalide"),
                        _("Indiquez un nom de fichier sans les caractères \\ / : * ? \" < > |."))
        ext = self._ext_lecture()
        chemin, numero = self._nom_lecture(numero_serie)
        image, scp, chemin_rapport = self._fichiers_lecture(chemin)
        if scp and nom == "" and formats.profil_requis(ext):
            return self._proposer_examen_lecture(numero_serie, _f(
                "Pour fabriquer une image {0} en plus de l'archive flux, Greaseweazle doit savoir quel "
                "format décoder.", ext))
        cible = scp or image
        if not self._dossier_de_sortie(cible):
            return
        if not self._pas_pour_format_40_pistes(self.l_drive.get(), nom, self.l_pas, self.l_cyl):
            return
        if self.l_faces.get() == "1" and nom and geometrie.GEOMETRIE_V123.get(nom, (0, 2))[1] == 1:
            return info(self.racine, _("Réglage à corriger"),
                        _f("Le profil « {0} » ne décrit qu'une face : Greaseweazle ne peut pas y ranger la "
                           "face 1. Pour lire la face B dans une image séparée, choisissez « hswap » dans "
                           "Faces (options avancées).", nom))
        try:
            args = commandes.lire(self.prefixe, cible, self.l_drive.get(), nom,
                                  self.l_revs.get(), self.l_retries.get(), self.l_seek.get(),
                                  self.l_cyl.get(), self.l_faces.get(), self.l_pas.get(),
                                  self.l_raw.get(), self.var_device.get(),
                                  self._densel_effectif(self.l_drive.get(), nom, self.l_densel.get()),
                                  self.l_reverse.get(), self.l_hard.get(), self.l_fake.get())
            if scp:  # contrôle des paramètres de conversion avant de lire
                commandes.specification_pistes(self.l_cyl.get(), self.l_faces.get(), self.l_pas.get())
        except commandes.ErreurParametre as err:
            return info(self.racine, _("Réglage à corriger"), str(err))
        cat = formats.categorie(ext)
        fam, fmt = self.l_profil_cb.cb_famille.get(), self.l_profil_cb.cb_format.get()
        recap = [
            _("Vous allez LIRE une disquette. Elle ne sera pas modifiée."),
            "",
            _f('Lecteur : {0}', self.l_drive.get()),
            _f('Ordinateur : {0}', fam),
            _f('Format : {0}', fmt) + (_f('  (profil gw « {0} »)', profils_perso.nom_gw(nom)) if nom else ""),
            "",
        ]
        if scp:
            recap += [
                _("Mode archivage — une seule lecture, deux fichiers :"),
                _f('  1. archive flux : {0}', scp),
                _f("  2. image {0} fabriquée à partir de l'archive : {1}", ext, image),
            ]
        else:
            recap += [_f('Fichier créé : {0}', image), _f('Type : {0} ({1})', formats.CATEGORIES[cat][0], ext)]
        if chemin_rapport:
            recap.append(_f('Rapport : {0}', chemin_rapport))
        recap += [
            "",
            _("Résultat attendu : ") + (_("l'archive puis l'image") if scp else _("un fichier image")) +
            _(" sur votre ordinateur. La carte des pistes montre l'état de chaque piste."),
            "",
            _("Commande exécutée :"),
            execution.texte_commande(args),
        ]
        if scp:
            recap.append(_("puis : gw convert (archive → image), avec le même format"))
        if self.l_original.get():
            recap[2:2] = [_("Original du commerce : l'archive flux est gardée, avec ses protections. Jouez "
                            "ensuite sur une copie, jamais sur l'original."), ""]
        alertes = self._alertes_lecteur(self.l_drive.get(), nom, self.l_pas.get(), self.l_profil_cb._entree_courante(nom))
        if alertes:
            recap[6:6] = [_("⚠ À vérifier avant de lancer :")] + ["  • " + a for a in alertes] + [""]
        recap += ["", _("Conseil : ouvrez le volet (ou regardez par la fenêtre de la pochette) avant de lire. Des "
                        "taches ou un voile blanchâtre signalent de la moisissure : ne lisez pas cette disquette "
                        "telle quelle, elle encrasserait la tête et pourrait contaminer les suivantes."),
                  _("Pendant la lecture : un sifflement aigu ou un raclement signale une tête qui arrache la "
                    "couche magnétique. Cliquez aussitôt « Arrêter », puis nettoyez les têtes.")]
        base_tapee = formats.sans_extension(self.l_nom.get().strip(), ext)
        if numero is None and not self.l_gotek.get() and not self.l_date.get() \
                and os.path.splitext(os.path.basename(image))[0] != base_tapee:
            recap[2:2] = [_f("⚠ Un fichier « {0} » existe déjà dans ce dossier : celui-ci s'appellera « {1} ». "
                             "Si c'est une autre disquette, annulez et changez le nom à l'étape 3.",
                             base_tapee, os.path.basename(image)), ""]
        if numero is not None:
            recap.insert(2, _f('Série de disquettes : disquette n° {0}. Après chaque lecture réussie, GreasED proposera de lire la suivante.', numero))
        if numero_serie is None and not question(self.racine, _("Récapitulatif de la lecture"),
                                                 "\n".join(recap), oui=_("Lancer la lecture")):
            return
        self.config.update({
            "dossier_lecture": self.l_dossier.get().strip(), "drive": self.l_drive.get(),
            "nom_lecture": self.l_nom.get().strip(), "ext_lecture": ext, "profil_lecture": nom,
            "date_lecture": self.l_date.get(), "serie_lecture": self.l_serie.get(),
            "rapport_lecture": self.l_rapport.get(), "archive_lecture": self.l_archive.get(),
            "gotek_lecture": self.l_gotek.get()})
        titre = _("Lecture de la disquette") + (f" n° {numero}" if numero else "")
        self.suite.pack_forget()
        contexte = {"image": image, "scp": scp, "rapport": chemin_rapport, "numero": numero,
                    "lecteur": self.l_drive.get(), "fid": self.l_profil_cb._fid(),
                    "profil": nom, "famille": fam, "format": fmt, "commandes": [execution.texte_commande(args)],
                    "debut": datetime.datetime.now()}

        def apres_lecture(code, sortie):
            contexte.update(sortie=sortie, etats=dict(self.etats_pistes), plage=self._plage_courante,
                            details=dict(self.carte.details),
                            echec=self._dernier_echec, arret=self._dernier_arret)
            if scp and not self._dernier_echec:
                try:
                    faces_conv = "0" if self.l_faces.get() == "hswap" else self.l_faces.get()  # déjà inversée dans le .scp
                    # Pas de « step » ici : avec un pas de tête de 2, l'archive .scp range déjà les pistes à leur
                    # numéro logique (piste 1 = piste physique 2). Le redonner à gw convert lui ferait lire une piste
                    # sur deux de l'archive (constaté le 5/12/2026 : 560/560 à la lecture, 16/288 dans le .do).
                    conv = commandes.convertir(self.prefixe, scp, image, nom, self.l_cyl.get(), faces_conv, None)
                except commandes.ErreurParametre as err:
                    self.journaliser(_f('Image {0} non créée : {1}', ext, err), "erreur")
                    return self._fin_lecture(contexte)
                contexte["commandes"].append(execution.texte_commande(conv))
                self.executer(conv, _f("Création de l'image {0} à partir de l'archive", ext),
                              apres=lambda c, s: (contexte.update(sortie_conv=s), self._fin_lecture(contexte)))
            else:
                self._fin_lecture(contexte)
        self._taille_carte(self.l_profil_cb, nom)
        self.executer(args, titre, apres=apres_lecture)

    def _signaler_secteurs_marques(self, image, sortie=""):
        """Image de secteurs contenant des secteurs « -=[BAD SECTOR]=- ». Si gw vient d'annoncer des secteurs
        illisibles (sortie), ce sont eux : on explique simplement la marque. Sinon gw a annoncé 100 % alors que
        l'image est marquée : cas d'une archive .scp recodée par une ancienne version de GreasED."""
        if formats.categorie(formats.extension(image)) not in (formats.SECTEURS, formats.SECTEURS_PLUS):
            return 0
        n = analyse.octets_marques_illisibles(image)
        if n and analyse.secteurs_illisibles(sortie):
            self.journaliser(_f("Les secteurs illisibles ({0} Ko) sont remplis dans l'image par la marque "
                                "« -=[BAD SECTOR]=- » : un émulateur ou un logiciel qui les lit verra des "
                                "données abîmées. Pour les récupérer, relisez la disquette avec un autre lecteur "
                                "ou après nettoyage de la tête.", langue.nombre(n / 1024, 1)), "alerte")
        elif n:
            self.journaliser(_f("⚠ Attention : {0} Ko de l'image ne contiennent que la marque "
                                "« -=[BAD SECTOR]=- » : ces secteurs n'ont pas été lus, malgré le bilan affiché. "
                                "L'archive d'origine ne contenait probablement pas le signal brut de la "
                                "disquette : relisez-la avec cette version de GreasED.", langue.nombre(n / 1024, 1)), "erreur")
        return n

    def _fin_lecture(self, ctx):
        """Dernière étape d'une lecture : rapport, « Et maintenant ? », disquette suivante."""
        if ctx.get("arret"):
            return
        if getattr(self, "_pas_pour_cette_disquette", False) and not ctx.get("numero"):
            # double pas trouvé par l'examen : valable pour cette disquette seulement (sinon la suivante,
            # souvent 80 pistes, serait lue une piste sur deux sans que personne ne pense à le remettre à 1)
            self._pas_pour_cette_disquette = False
            if self.l_pas.get() == "2":
                self.l_pas.set("1")
                self.journaliser(_("« Pas de tête » remis à 1 : le double pas trouvé par l'examen ne valait que "
                                   "pour cette disquette."), "info")
        if ctx["scp"] and ctx.get("plage"):
            # La carte doit montrer le résultat de la LECTURE, pas celui de la conversion.
            self.carte.preparer(*ctx["plage"])
            for (c, h), etat in ctx.get("etats", {}).items():
                self.carte.marquer(c, h, etat, ctx.get("details", {}).get((c, h)))
            self.carte.terminer()
            if getattr(self, "_derniere_grille", None):
                self.carte.afficher_secteurs(self._derniere_grille)
        ctx["grille"] = getattr(self, "_derniere_grille", None) or {}
        if not ctx["echec"]:
            manque = analyse.secteurs_illisibles(ctx.get("sortie", ""))
            produits = " + ".join(os.path.basename(f) for f in (ctx["scp"], ctx["image"])
                                  if f and os.path.exists(f))
            if manque:
                self.var_statut.set(_f('Lecture terminée ({0}), mais {1} secteur(s) illisible(s).', produits, manque[0]))
            elif ctx["scp"] and produits:
                self.var_statut.set(_f('Lecture terminée avec succès : {0}.', produits))
        # Vitesse : celle mesurée par « gw rpm » juste avant la lecture, plus sûre qu'une estimation.
        # Seulement une mesure du jour : le lecteur a pu être changé depuis.
        connu = self.lecteurs.get(ctx.get("lecteur"), {})
        rpm = (connu.get("rpm") if connu.get("etat") in ("disquette", "vide", "defaut")
               and str(connu.get("date", "")).startswith(datetime.date.today().strftime("%d/%m")) else None)
        sup = analyse.support(ctx.get("sortie", ""), rpm=rpm, famille=ctx.get("fid"), profil=ctx.get("profil"))
        ident = None
        if not ctx["echec"] and formats.categorie(formats.extension(ctx["image"])) in (
                formats.SECTEURS, formats.SECTEURS_PLUS):
            ident = identification.identifier(ctx["image"])
            self._signaler_secteurs_marques(ctx["image"], ctx.get("sortie_conv") or ctx.get("sortie", ""))
        if sup and ctx.get("lecteur"):
            self._noter_lecteur(ctx["lecteur"], "disquette", sup=sup)
        self._noter_lecture(ctx)
        self.racine.after(300, lambda c=ctx: self._conseil_nettoyage(c))
        if sup:
            ctx["support"] = analyse.texte_support(sup) + f" ({sup['raison']})"
            self.journaliser(_("Disquette : ") + analyse.texte_support(sup) + ".", "info")
        if analyse.face_1_muette(ctx.get("sortie", "")):
            self.journaliser(_("Toute la face 1 est illisible, alors que la face 0 se lit bien. Trois "
                               "explications possibles : la disquette n'a été enregistrée que sur une face ; "
                               "le lecteur est simple face (une seule tête) ; ou sa tête du haut est sale ou "
                               "défectueuse. Pour trancher, lisez la même disquette dans un autre lecteur."),
                             "alerte")
        if ident:
            ctx["identification"] = ident.resume() + (_f('. Fichiers : {0}', ident.liste_fichiers(30))
                                                       if ident.fichiers else "")
            self.journaliser(_("Contenu : ") + ident.resume() + ".", "ok")
        if not ctx["echec"] and str(ctx.get("profil") or "").startswith("apple2"):
            # Constaté sur des originaux Activision et Hayden : 560/560 et pourtant écran noir au démarrage.
            self.journaliser(_("Apple II : les jeux du commerce étaient souvent protégés contre la copie. Même "
                               "complète, l'image .do peut ne pas démarrer : seule l'archive flux .scp garde "
                               "la protection.") + " " + (
                _("Gardez-la précieusement.") if ctx["scp"] else
                _("Pour un original du commerce, refaites une lecture en mode archivage (.scp).")), "info")
        if ctx["rapport"] and not ctx["echec"]:
            self._ecrire_rapport(ctx)
        self._ctx_suite = ctx
        self._proposer_suite(ctx["image"] if os.path.exists(ctx["image"]) or not ctx["scp"] else ctx["scp"],
                             ctx.get("sortie", ""), echec=ctx["echec"], ident=ident, sup=sup,
                             serie=bool(ctx["numero"]))
        if ctx["numero"]:
            self._apres_serie(ctx["numero"], ctx.get("sortie", ""), echec=ctx["echec"])

    # -- Protection des lecteurs contre les disquettes moisies (0.25) -------------------------------------
    # Sources : Herb Johnson (retrotechnology.com, « Dirty diskettes ») ; bibliothèques de Harvard et de
    # l'université du Michigan (2018, 2026). Le danger vient d'UNE disquette (moisie, ou qui perd son oxyde) :
    # elle encrasse la tête, qui raye ensuite les disquettes saines. Aucune source ne donne de nombre de lectures
    # entre deux nettoyages : rappel une fois par jour, et conseil après une lecture très mauvaise.
    def _rappel_disquettes_anciennes(self):
        """Une fois par jour, avant la première lecture : check-list de la disquette et état des têtes.
        Renvoie False si l'utilisateur préfère nettoyer d'abord ou ferme la fenêtre."""
        if self.config.get("rappel_disquettes") is False:
            return True
        aujourd_hui = datetime.date.today().isoformat()
        if self.config.get("rappel_disquettes_vu") == aujourd_hui:
            return True
        from .. import inventaire
        nom = inventaire._lire(self.config, self.l_drive.get())[0]
        fiche = inventaire.lecteurs(self.config).get(nom) or {}
        etat_tetes = ""
        if fiche.get("nettoyage"):
            etat_tetes = _f("Dernier nettoyage des têtes de ce lecteur : {0}, {1} lecture(s) depuis.",
                            langue.date_lisible(fiche["nettoyage"], courte=True), fiche.get("depuis_nettoyage") or 0)
        elif nom:
            etat_tetes = _("Aucun nettoyage des têtes de ce lecteur n'a été noté dans GreasED.")
        texte = "\n".join([
            _("Si vous lisez des disquettes anciennes, prenez une minute pour les regarder avant de les insérer. "
              "Une disquette moisie encrasse la tête du lecteur, et la tête encrassée raye ensuite les disquettes "
              "saines."),
            "",
            _("Pour chaque disquette :"),
            _("  • ouvrez le volet (3½\") ou regardez par la fenêtre de la pochette (5¼\"), et faites tourner le "
              "disque à la main par le moyeu ;"),
            _("  • cherchez des points noirs ou blancs, un voile blanchâtre, des anneaux, une surface terne ou "
              "collante, une odeur de moisi ;"),
            _("  • au moindre doute, ne la lisez pas dans votre bon lecteur : mettez-la de côté (ou utilisez un "
              "lecteur sacrifiable), et manipulez-la avec des gants."),
            "",
            _("Têtes du lecteur : propres ? Si le dernier nettoyage est ancien, ou si une disquette douteuse est "
              "passée depuis, nettoyez-les d'abord (disquette de nettoyage en tissu, jamais abrasive)."),
        ] + (["", etat_tetes] if etat_tetes else []) + [
            "",
            _("Ce rappel s'affiche une fois par jour, avant la première lecture."),
        ])
        choix = Dialogue(self.racine, _("Avant de lire des disquettes anciennes"), texte,
                         boutons=((_("Ne plus me le rappeler"), "jamais"), (_("Nettoyer les têtes d'abord"), "nettoyer"),
                                  (_("C'est vérifié, lire"), "lire"))).resultat
        if choix == "jamais":
            self.config["rappel_disquettes"] = False
        if choix in ("jamais", "lire"):
            self.config["rappel_disquettes_vu"] = aujourd_hui
            execution.enregistrer_config(self.config)
            return True
        if choix == "nettoyer":
            self._aller_au_nettoyage(self.l_drive.get())
        return False

    def _aller_au_nettoyage(self, lecteur):
        """Page Lecteurs, étape « Nettoyer les têtes », avec ce lecteur choisi."""
        from ..composants import PAGE_LECTEURS
        self._choisir_page(PAGE_LECTEURS)
        if lecteur and hasattr(self, "t_drive"):
            self.t_drive.set(lecteur)
        cd = self.onglets.nametowidget(self.onglets.tabs()[PAGE_LECTEURS])
        self.racine.after(100, lambda: cd.canvas.yview_moveto(1.0))

    def _conseil_nettoyage(self, ctx):
        """Lecture très mauvaise (beaucoup de secteurs illisibles) : la disquette a peut-être encrassé la tête."""
        manque = analyse.secteurs_illisibles(ctx.get("sortie", ""))
        if not manque:
            return
        n, total = manque
        if total and n < max(10, total * 0.05):
            return
        if not total and n < 10:
            return
        lecteur = ctx.get("lecteur")
        if analyse.protection_probable(ctx.get("sortie", "")):
            # Pistes entières illisibles, les autres parfaites : signature d'une protection (marqueurs changés,
            # format maison…), pas d'une tête sale. Exemple publié : un jeu Apple II protégé donne 496 secteurs
            # illisibles sur 560 avec une lecture standard (16/12/2026). Pas de conseil de nettoyage ici.
            return self.journaliser(_("Pistes entières illisibles, les autres parfaites : c'est la marque habituelle "
                                      "d'une protection contre la copie, pas d'une disquette sale. Gardez l'archive "
                                      "flux (.scp) : c'est elle qui conserve la protection."), "alerte")
        self.journaliser(_f("Beaucoup de secteurs illisibles : si cette disquette est vieille, moisie ou si elle a "
                            "crissé, nettoyez les têtes du lecteur {0} avant la suivante.", lecteur), "alerte")
        if ctx.get("numero"):
            return                      # série : le message du journal suffit, la série a son propre dialogue
        choix = Dialogue(self.racine, _("Nettoyer les têtes avant la disquette suivante ?"),
                         _("Cette lecture a laissé beaucoup de secteurs illisibles. La disquette est peut-être "
                           "simplement abîmée, mais si elle est ancienne, tachée ou si elle a crissé pendant la "
                           "lecture, elle a pu encrasser la tête du lecteur. Une tête encrassée raye les disquettes "
                           "saines : nettoyez-la avant d'insérer la suivante.\n\n"
                           "Regardez aussi la surface de cette disquette (volet ouvert) : des anneaux ou des "
                           "rayures circulaires confirment un frottement."),
                         boutons=((_("Plus tard"), False), (_("Nettoyer les têtes"), True))).resultat
        if choix:
            self._aller_au_nettoyage(lecteur)

    def _noter_lecture(self, ctx):
        """Base de compatibilité (0.25) : résultat de la lecture pour ce lecteur et ce format, dans l'inventaire.
        Rien n'est noté pour une lecture arrêtée ou en échec (lecteur absent, pas d'index…) : ce serait un
        problème de branchement, pas de compatibilité."""
        if ctx.get("arret") or ctx.get("echec") or not ctx.get("lecteur"):
            return
        sortie = ctx.get("sortie", "")
        trouves = attendus = None
        for m in re.finditer(r"Found (\d+) sectors of (\d+)", sortie):
            trouves, attendus = int(m.group(1)), int(m.group(2))
        if trouves is None:
            manque = analyse.secteurs_illisibles(sortie)
            if manque and manque[1]:
                attendus = int(manque[1]); trouves = attendus - int(manque[0])
        profil = ctx.get("profil") if attendus else None
        if inventaire.noter_lecture(self.config, ctx["lecteur"], profil, trouves, attendus):
            execution.enregistrer_config(self.config)

    def _ecrire_rapport(self, ctx):
        sortie = ctx.get("sortie", "")
        manque = analyse.secteurs_illisibles(sortie)
        if manque:
            resultat = _f('incomplet — {0} secteur(s) illisible(s)', manque[0]) + (_f(' sur {0}', manque[1]) if manque[1] else "")
        else:
            m = None
            for m in re.finditer(r"Found (\d+) sectors of (\d+)", sortie):
                pass
            resultat = _f('complet — {0} secteurs sur {1}', m.group(1), m.group(2)) if m else _("terminé (flux capturé)")
        motif = analyse.motif_regulier(sortie)
        infos = [
            (_("Date de la lecture"), _f("{0:%d/%m/%Y à %H:%M:%S}", ctx['debut'])),
            ("GreasED", VERSION + (_f(' (essai {0})', BUILD) if BUILD else "")),
            (_("Greaseweazle (outils)"), self.version_gw or "?"),
            (_("Appareil"), getattr(self, "appareil_txt", "") or _("non interrogé (bouton « Détecter l'appareil »)")),
            (_("Lecteur"), self.l_drive.get()),
            (_("Ordinateur"), ctx["famille"]),
            (_("Format"), ctx["format"] + (_f(' (profil gw « {0} »)', profils_perso.nom_gw(ctx['profil'])) if ctx["profil"] else "")),
            (_("Résultat"), resultat),
        ]
        if ctx.get("support"):
            infos.append((_("Disquette"), ctx["support"]))
        if motif:
            infos.append((_("Remarque"), motif))
        ident = ctx.get("identification")
        if ident:
            infos.append((_("Contenu identifié"), ident))
        fichiers = [f for f in (ctx["scp"], ctx["image"]) if f]
        try:
            texte = rapport.rediger(infos, fichiers, ctx.get("etats", {}), ctx.get("plage"),
                                    ctx["commandes"], sortie, ctx.get("grille"))
            rapport.ecrire(ctx["rapport"], texte)
            self.journaliser(_f('Rapport enregistré : {0}', os.path.basename(ctx['rapport'])), "ok")
        except OSError as err:
            self.journaliser(_f("Impossible d'enregistrer le rapport : {0}", err), "erreur")

    def _proposer_suite(self, chemin, sortie_lecture="", echec=False, ident=None, sup=None, serie=False):
        """Après une lecture réussie : ce qui a été lu, puis ouvrir, convertir ou écrire le fichier."""
        if echec or self._dernier_echec:
            self.suite.pack_forget()
            return
        self._fichier_lu = chemin
        self._suite_ident = ident
        existe = os.path.isfile(chemin)
        incomplet = analyse.secteurs_illisibles(sortie_lecture)
        texte = (_f('✔ Disquette lue : {0}', os.path.basename(chemin)) if existe else
                 _f('✔ Disquette lue (fichiers créés dans {0})', os.path.dirname(chemin)))
        if incomplet:
            texte = texte.replace("✔", "⚠") + _f('  —  {0} secteur(s) illisible(s)', incomplet[0])
        self.suite_texte.configure(text=texte, fg="#9a3412" if incomplet else "#166534")
        if sup:
            self.suite_badge.dessiner(sup["taille"], sup["densite"])
            self.suite_badge.pack(side="left", anchor="n", padx=(0, 12), before=self.suite_texte.master)
        else:
            self.suite_badge.pack_forget()
        lignes = [_("Disquette : ") + analyse.texte_support(sup) if sup else "",
                  (_("Contenu : ") + ident.resume() + (_f('. Fichiers : {0}', ident.liste_fichiers(8))
                                                     if ident.fichiers else "")) if ident else "",
                  ""]
        conseil = None
        choisie = machines.famille_de(self.l_profil_cb.get() or "")
        if ident and ident.famille and ident.profil and choisie != ident.famille:
            conseil = ident
            lignes[2] = (_f("Le contenu ressemble à une disquette {0}, mais le format choisi est celui d'une autre machine. Format conseillé : {1} (profil « {2} »).", ident.systeme, ident.extension, ident.profil))
        for l, t in zip(self.suite_infos, lignes):
            l.configure(text=t)
            if t:
                l.pack(fill="x")
            else:
                l.pack_forget()
        for b in (self.bouton_suite_conv, self.bouton_suite_ecr):
            b.state(["!disabled"] if existe else ["disabled"])
        if conseil:
            self.bouton_suite_conseil.configure(text=" " + _f("Créer l'image {0} conseillée…", conseil.extension))
            self.bouton_suite_conseil.pack(side="left", padx=(6, 0))
        else:
            self.bouton_suite_conseil.pack_forget()
        if existe and formats.categorie(formats.extension(chemin)) == formats.FLUX:
            self.bouton_suite_deviner.pack(side="left", padx=(6, 0))
        else:
            self.bouton_suite_deviner.pack_forget()
        self.suite.pack(fill="x", pady=(14, 0))
        self.racine.after(150, lambda: self._defiler_vers(self.suite))
        if existe and formats.categorie(formats.extension(chemin)) == formats.FLUX \
                and self.l_profil_cb.get() == "" and not serie:
            # « Je ne sais pas » : proposer tout de suite de trouver la machine d'origine
            self.racine.after(400, lambda c=chemin: self._proposer_deviner_apres_lecture(c))

    def _proposer_deviner_apres_lecture(self, chemin):
        if Dialogue(self.racine, _("Copie universelle terminée"),
                    _f("La disquette est sauvegardée dans {0} : rien n'est perdu.\n\n"
                       "Voulez-vous que GreasED cherche maintenant de quelle machine elle vient ? Il analyse "
                       "l'archive qu'il vient de créer, sans relire la disquette. S'il trouve, il vous propose "
                       "de créer en plus une image utilisable dans un émulateur.", os.path.basename(chemin)),
                    boutons=((_("Plus tard"), False), (_("Chercher le format"), True))).resultat:
            self.deviner_format(chemin)

    def _defiler_vers(self, widget):
        """Fait défiler la page qui contient « widget » jusqu'à lui (il était souvent hors de vue)."""
        w = widget.master
        while w is not None and not isinstance(w, CadreDefilant):
            w = w.master
        if w is None:
            return
        w.update_idletasks()
        hauteur = w.interieur.winfo_height() or 1
        y = widget.winfo_rooty() - w.interieur.winfo_rooty()
        w.canvas.yview_moveto(max(y - 20, 0) / hauteur)

    def _suite_conseil(self):
        """Prépare la conversion vers le format conseillé par l'identification du contenu."""
        ident = self._suite_ident
        if not ident:
            return
        source = self._fichier_lu
        scp = os.path.splitext(source)[0] + ".scp"
        self._preparer_conversion(scp if os.path.exists(scp) else source, ident.profil, ident.extension)

    CANDIDATS_FORMAT = [("ibm.1440", ".img"), ("ibm.720", ".img"), ("ibm.1200", ".img"), ("ibm.360", ".img"),
                         ("amiga.amigados", ".adf"), ("amiga.amigados_hd", ".adf"), ("atarist.800", ".st"),
                         ("atarist.880", ".st"), ("mac.800", ".img"), ("commodore.1581", ".d81"),
                         ("commodore.1541", ".d64"), ("apple2.appledos.140", ".do")]

    def examiner_disquette(self):
        """Lecture rapide de quelques pistes en flux brut, puis recherche du format et du contenu.
        Pistes lues : 0-1 (amorce, FAT, catalogue), 17-18 (catalogue Commodore 1541) et 40
        (bloc racine Amiga). Le fichier temporaire est supprimé à la fin."""
        import tempfile
        if not self._gw_pret():
            return
        self._suite_examen = getattr(self, "_suite_examen_prochaine", None)
        self._suite_examen_prochaine = None
        dossier = tempfile.mkdtemp(prefix="greased-examen-")
        scp = os.path.join(dossier, "examen.scp")
        pas = self.l_pas.get() if self.l_pas.get() in ("1", "2") else "1"
        cylindres = [0, 1, 17, 18] if pas == "2" else [0, 1, 17, 18, 40]
        self._examen_pas = pas
        try:
            args = lecture_ciblee.commande(self.prefixe, self.l_drive.get(), scp, cylindres, faces="", pas=pas,
                                           revs="2", device=self.var_device.get(), fake_index=self.l_fake.get())
        except commandes.ErreurParametre as err:
            return info(self.racine, _("Réglage à corriger"), str(err))
        self._examen = dossier

        def apres(code, sortie):
            if code != 0 or self._dernier_arret or not os.path.isfile(scp):
                import shutil
                shutil.rmtree(dossier, ignore_errors=True)
                self._examen = None
                return
            flux = [int(n) for n in re.findall(r"Raw Flux \((\d+) flux", sortie)]
            self._examen_flux = max(flux) if flux else None
            self.deviner_format(scp, examen=True)
        self.journaliser(_("Examen rapide : lecture de quelques pistes…"), "titre")
        self.executer(args, _("Examen rapide de la disquette"), apres=apres, reessai_index=True)

    def _proposer_examen_lecture(self, numero_serie=None, raison=None):
        """Format inconnu au moment de lire : plutôt que renvoyer l'utilisateur à l'étape 2,
        proposer de le trouver (Examiner la disquette) ; la lecture démarre ensuite toute seule."""
        texte = ((raison + "\n\n") if raison else _("Le format de la disquette n'est pas encore choisi.") + "\n\n") + _(
            "• Trouver le format (conseillé si vous ne le connaissez pas) : la disquette étant dans le "
            "lecteur, GreasED lit quelques pistes (rien n'est écrit), vous montre le format trouvé, puis la "
            "sauvegarde démarre.\n\n"
            "• Choisir moi-même : choisissez l'ordinateur d'origine, puis le format, à l'étape 2 de cette page.")
        choix = Dialogue(self.racine, _("Quel format ?"), texte,
                         boutons=((_("Choisir moi-même"), None), (_("Trouver le format"), True))).resultat
        if choix:
            self._suite_examen_prochaine = lambda: self.lancer_lecture(numero_serie)
            self.examiner_disquette()

    @staticmethod
    def tous_les_formats():
        """Tous les profils connus de GreasED (hors flux brut et profils perso), sauf les formats courants
        déjà essayés en premier : (profil, extension)."""
        deja = {p for p, _e in LectureMixin.CANDIDATS_FORMAT}
        res = []
        for p in sorted(machines.PAR_PROFIL):
            # zx.rocky.ss40 : définition défectueuse dans gw 1.23 (« cylinder out of range »), constaté le 5/12/2026
            if not p or p in deja or p.startswith("raw.") or p in ("ibm.scan", "zx.rocky.ss40") \
                    or machines.famille_de(p) == machines.PERSO:
                continue
            ext = machines.extension_conseillee(p)
            if formats.categorie(ext) not in (formats.SECTEURS, formats.SECTEURS_PLUS):
                ext = ".img"
            res.append((p, ext))
        return res

    def deviner_format(self, scp, examen=False, tous=False):
        """Essaie les formats courants sur les premières pistes d'une archive flux, puis
        identifie le contenu avec le meilleur. Aucun fichier de l'utilisateur n'est modifié."""
        import tempfile
        if not self._gw_pret():
            return
        if not os.path.isfile(scp) or formats.categorie(formats.extension(scp)) != formats.FLUX:
            return info(self.racine, _("Archive flux nécessaire"),
                        _("Choisissez d'abord une archive flux (.scp) comme fichier d'entrée."))
        self._devine = {"scp": scp, "dossier": tempfile.mkdtemp(prefix="greased-format-"),
                        "scores": [], "rang": 0, "examen": examen, "tous": tous,
                        "candidats": (list(self.CANDIDATS_FORMAT) + self.tous_les_formats()) if tous
                        else list(self.CANDIDATS_FORMAT)}
        self._silencieux = True
        self.journaliser(_f("Recherche du format : essai de {0} formats sur les pistes 0 et 1…",
                            len(self._devine["candidats"])) if tous else
                         _("Recherche du format : essai des formats courants sur les pistes 0 et 1…"), "titre")
        self._devine_suivant()

    def _devine_suivant(self):
        d = self._devine
        if d["rang"] >= len(d["candidats"]):
            return self._devine_complet()
        profil, ext = d["candidats"][d["rang"]]
        d["rang"] += 1
        sortie = os.path.join(d["dossier"], f"essai{d['rang']}{ext}")
        try:
            args = commandes.convertir(self.prefixe, d["scp"], sortie, profil, cylindres="0-1")
        except commandes.ErreurParametre:
            return self._devine_suivant()
        self.executer(args, _f('Recherche du format ({0}/{1}) : {2}', d['rang'], len(d["candidats"]), profil),
                      apres=lambda code, s, p=profil, e=ext: self._devine_score(p, e, s))

    def _devine_score(self, profil, ext, sortie):
        if self._dernier_arret:
            import shutil
            self._silencieux = False
            shutil.rmtree(self._devine["dossier"], ignore_errors=True)
            self._fin_examen()
            return self.journaliser(_("Recherche du format interrompue."), "alerte")
        lus = attendus = 0
        meilleur = {}
        for l in sortie.splitlines():
            sp = analyse.secteurs_piste(l)
            if sp:
                cle = sp[:2]
                if sp[3] >= meilleur.get(cle, (0, 0))[1]:
                    meilleur[cle] = (max(sp[2], meilleur.get(cle, (0, 0))[0]), sp[3])
        for a, b in meilleur.values():
            lus, attendus = lus + a, attendus + b
        if attendus:
            self._devine["scores"].append((lus / attendus, lus, profil, ext))
            self._devine.setdefault("pistes", {})[profil] = meilleur
        self._devine_suivant()

    def _devine_complet(self):
        """Décodage complet du meilleur format. Si plusieurs formats sont à égalité sur les pistes 0 et 1
        (ex. PC 360 Ko et PC 720 Ko : mêmes secteurs, nombre de pistes différent), on les décode tous
        entièrement (3 au plus) et on garde celui qui lit le mieux toute la disquette."""
        d = self._devine
        scores = sorted(d["scores"], reverse=True)
        if not scores or scores[0][0] < 0.5:
            self._devine_fin(None, None, scores)
            return
        egaux = [sc for sc in scores if sc[0] >= scores[0][0] - 0.02 and sc[1] >= scores[0][1]][:3]
        d["complets"] = []

        def suivant(i=0):
            if i >= len(egaux):
                # meilleur décodage complet (secteurs trouvés / attendus) ; à égalité, le profil dont le nombre
                # de cylindres est celui de l'archive (PC 360 Ko pris pour 720 Ko : gw ne compte que les
                # pistes présentes, les deux faisaient 100 %, constaté le 16/12/2026), puis l'ordre initial
                cyl_archive = formats.cylindres_scp(d["scp"])

                def accord(c):
                    geo = formats.geometrie(c[1][2])
                    return 1 if cyl_archive and geo and geo[0] == cyl_archive else 0
                meilleur = max(d["complets"], key=lambda c: (round(c[0], 3), accord(c))) if d["complets"] else None
                if not meilleur:
                    return self._devine_fin(scores[0], None, scores)
                _t, sc, sortie, s = meilleur
                ordre = [sc] + [x for x in scores if x is not sc]
                return self._devine_fin(sc, sortie, ordre, s)
            sc = egaux[i]
            _taux, _ign, profil, ext = sc
            sortie = os.path.join(d["dossier"], f"complet{i}" + ext)
            try:
                args = commandes.convertir(self.prefixe, d["scp"], sortie, profil)
            except commandes.ErreurParametre:
                return suivant(i + 1)

            def fini(code, s, sc=sc, sortie=sortie):
                if self._dernier_arret:
                    return self._devine_fin(sc, None, scores)
                m = analyse.secteurs_illisibles(s)
                taux_complet = (1 - m[0] / m[1]) if m and m[1] else (1.0 if code == 0 else 0.0)
                d["complets"].append((taux_complet, sc, sortie, s))
                suivant(i + 1)
            self.executer(args, _f('Recherche du format : décodage complet avec {0}', profil), apres=fini)
        suivant()

    def _preuve_80_pistes(self, code, fiche=None):
        """Raison certaine de savoir que le lecteur branché MAINTENANT a 80 pistes, sinon None. Seule la vitesse
        mesurée depuis moins de 30 minutes compte : aucun lecteur 40 pistes ne tourne à 360 tr/min. Le nom du
        modèle, la double vitesse ou la fiche ne suffisent pas : ils restent attachés à l'adresse quand on
        branche un autre lecteur à la place (TEAC remplacé par un Tandon 40 pistes en B, 21/12/2026)."""
        l = self.lecteurs.get(code, {})
        rpm = l.get("rpm")
        nom = str(self.config.get("nom_lecteur", {}).get(code) or "").strip()
        repos = (self.config.get("vitesse_repos") or {}).get(code) or {}
        if fiche and fiche.get("pistes") == 80 and nom and repos.get("nom") == nom \
                and code not in getattr(self, "_modele_douteux", {}):
            # modèle déclaré 80 pistes, et la vitesse vue à la dernière vérification lui correspond (sinon
            # _controler_modele l'aurait signalé comme un autre lecteur) : on peut s'y fier
            return _f("c'est un {0}, lecteur 80 pistes (fiche constructeur)", fiche["modele"])
        if not rpm or rpm < 330 or l.get("etat") == "absent":
            return None
        try:
            quand = datetime.datetime.strptime(str(l.get("date", "")), "%d/%m à %H:%M")
        except ValueError:
            return None
        maintenant = datetime.datetime.now()
        quand = quand.replace(year=maintenant.year)
        if not datetime.timedelta(0) <= maintenant - quand <= datetime.timedelta(minutes=30):
            return None
        return _f("il tourne à {0} tours/min (lecteur 5¼\" 1,2 Mo)", round(rpm))

    def _memoriser_lecteur_80_pistes(self, code):
        """L'examen vient de le prouver (la piste 1 d'une disquette 40 pistes relit la piste 0) : ce lecteur est un
        80 pistes. Mémorisé, pour que l'écriture d'un format 40 pistes s'y fasse en double pas : une réponse
        « 40 pistes » restée d'un autre lecteur faisait écrire en pas simple, et la disquette, pourtant vérifiée,
        ne lisait plus que la piste 0 sur la machine d'origine (DiagED sur //c, 21/12/2026).
        L'inverse (« 40 pistes ») ne se déduit pas d'un examen : une disquette déjà écrite en pas simple sur un
        80 pistes se lit comme un original dans un lecteur 40 pistes."""
        if not code:
            return
        types = self.config.setdefault("pistes_lecteur", {})
        avant = str(types.get(code) or "").partition("@")[0]
        if avant == "80":
            return
        classe = self._classe_vitesse(code)
        types[code] = "80" + ("@" + classe if classe else "")
        if not hasattr(self, "_pistes_confirmees"):
            self._pistes_confirmees = set()
        self._pistes_confirmees.add(code)
        execution.enregistrer_config(self.config)
        if avant == "40":
            self.journaliser(_f("Lecteur {0} : noté « 40 pistes », mais l'examen montre un lecteur 80 pistes. "
                                "Réponse corrigée : les formats 40 pistes s'y écriront en double pas.", code), "alerte")
        else:
            self.journaliser(_f("Lecteur {0} : lecteur 80 pistes (vu à l'examen), mémorisé.", code), "info")

    def _double_pas_probable(self, d, profil):
        """Signature d'une disquette 40 pistes lue dans un lecteur 80 pistes sans double pas : la piste 0
        se décode, mais la piste 1 relit la même piste 0 (mauvais numéro de piste) et rien ne passe."""
        pistes = d.get("pistes", {}).get(profil) or {}

        def taux(c):
            lus = sum(v[0] for (cc, _h), v in pistes.items() if cc == c)
            att = sum(v[1] for (cc, _h), v in pistes.items() if cc == c)
            return lus / att if att else None
        t0, t1 = taux(0), taux(1)
        return t0 is not None and t1 is not None and t0 >= 0.9 and t1 <= 0.1

    def _devine_fin(self, meilleur, image, scores, sortie_complete=""):
        import shutil
        self._silencieux = False
        d = self._devine
        ident = identification.identifier(image) if image else None
        shutil.rmtree(d["dossier"], ignore_errors=True)
        examen = d.get("examen")
        if not meilleur:
            return self._examen_sans_format(d)
        taux, _ign, profil, ext = meilleur
        if examen and getattr(self, "_examen_pas", "1") == "1" and not ident \
                and any(self._double_pas_probable(d, p) for t, _i, p, _e in scores[:3] if t > 0):
            # 40 pistes dans un lecteur 80 pistes : on recommence en double pas, sans rien demander
            suite = getattr(self, "_suite_examen", None)
            self._suite_examen = None
            self._fin_examen()
            self.journaliser(_("Examen : la piste 0 se lit mais la piste 1 relit la même piste — signe d'une "
                               "disquette 40 pistes dans un lecteur 80 pistes. Nouvel examen en « double pas » "
                               "(pas de tête 2, réglage gardé pour la lecture)."), "alerte")
            self.l_pas.set("2")
            self._pas_pour_cette_disquette = True     # remis à 1 après la lecture de cette disquette
            self._memoriser_lecteur_80_pistes(self.l_drive.get())
            self._suite_examen_prochaine = suite
            self._double_pas_auto = True
            return self.racine.after(200, self.examiner_disquette)
        complet = analyse.secteurs_illisibles(sortie_complete) if sortie_complete else None
        confiance = taux
        if complet and complet[1]:
            confiance = min(taux, 1 - complet[0] / complet[1])
        if not ident and confiance < 0.8:
            deux = self._deux_formats(d, scores)
            if deux:
                return self._dialogue_deux_formats(d, deux)
            return self._format_incertain(d, scores, profil, ext, confiance)
        if examen:
            self._fin_examen()     # (après les cas ci-dessus, qui peuvent encore avoir besoin de l'archive d'examen)
        if ident and ident.profil:
            profil, ext = ident.profil, ident.extension
        e = machines.entree(profil)
        fam = machines.famille(machines.famille_de(profil))
        nom_format = f"{fam[1]} — {e[1]}" if e and fam else profil
        lignes = [_f('Format probable : {0}', nom_format),
                  _f('Profil Greaseweazle : {0}   ·   image conseillée : {1}', profil, ext),
                  _f('Sur les pistes 0 et 1, {0} % des secteurs attendus ont été décodés avec ce format.', round(taux * 100))]
        if ident:
            lignes.append("")
            lignes.append(_("Contenu : ") + ident.resume() + ".")
            if ident.fichiers:
                lignes.append(_("Fichiers : ") + ident.liste_fichiers(20))
        autres = [f"{p} : {round(t * 100)} %" for t, _ign, p, _ign in scores[1:4] if t > 0]
        deux = self._deux_formats(d, scores)
        if deux and profil in (deux[0][0], deux[1][0]):
            autre_face = 1 if profil == deux[0][0] else 0
            p_autre = deux[autre_face][0]
            lignes += ["", _f("Remarque : la face {0} contient autre chose, qui se décode avec un autre format ({1}). "
                              "La disquette a sans doute été reformatée d'un seul côté par une autre machine ; "
                              "l'archive .scp garde les deux faces.", autre_face, p_autre)]
        if autres:
            lignes += ["", _("Autres formats essayés : ") + ", ".join(autres)]
        estimation = ["", _("C'est une estimation : vérifiez qu'elle correspond à la disquette d'origine.")]
        self.journaliser(_f('Recherche du format : {0} ({1}).', nom_format, profil), "ok")
        if examen:
            lignes[2] = _f('Sur les premières pistes, {0} % des secteurs attendus ont été décodés avec ce format.', round(taux * 100))
            if getattr(self, "_double_pas_auto", False):
                self._double_pas_auto = False
                lignes += ["", _("Disquette 40 pistes dans un lecteur 80 pistes : GreasED a réglé « Pas de tête » "
                                 "sur 2 (options avancées de la page Lire), la lecture l'utilisera.")]
            incomplet = taux < 0.95
            if incomplet:
                # secteurs manquants dès les premières pistes : disquette abîmée… ou protection anti-copie
                lignes += ["", _("Attention : certains secteurs n'ont pas pu être décodés. La disquette est peut-être "
                                 "abîmée, ou protégée contre la copie (fréquent pour les jeux). Une image de secteurs "
                                 "et la duplication ne reproduisent pas une protection : pour ne rien perdre, gardez "
                                 "une archive flux .scp. « Utiliser ce format » coche donc aussi le mode archivage.")]
                self.journaliser(_("Examen : secteurs manquants dès les premières pistes (disquette abîmée ou "
                                   "protégée) ; mode archivage conseillé."), "alerte")
            lignes += estimation
            suite = getattr(self, "_suite_examen", None)      # examen lancé par « Dupliquer une disquette »
            self._suite_examen = None
            choix = Dialogue(self.racine, _("Format probable de la disquette"), "\n".join(lignes),
                             boutons=((_("Annuler") if suite else _("Fermer"), False),
                                      (_("Utiliser ce format et continuer la copie")
                                       if getattr(suite, "copie", False) else
                                       _("Utiliser ce format et lancer la sauvegarde") if suite else
                                       _("Utiliser ce format pour la lecture"), True))).resultat
            if choix and suite:
                self.racine.after(200, suite)
            if choix:
                self.l_profil_cb.set(profil)
                self._maj_profil_lecture(True)
                if ext in formats.extensions_creables():
                    self.l_ext_cb.set(formats.libelle_extension(ext))
                    self._maj_ext_lecture()
                if incomplet:
                    self.l_archive.set(True)
                    self._archive_auto = False      # choix motivé : ne pas le décocher en changeant de format
                    self._maj_apercu_nom()
            return
        lignes += estimation
        choix = Dialogue(self.racine, _("Format probable de l'archive"), "\n".join(lignes),
                         boutons=((_("Fermer"), False), (_f("Créer l'image {0}…", ext), True))).resultat
        # Même en fermant la fenêtre, le format trouvé reste proposé sur la page Convertir
        self._preparer_conversion(d["scp"], profil, ext, aller=bool(choix), nom_format=nom_format)
        if not choix:
            self.journaliser(_("Format trouvé gardé sur la page Convertir : il suffit d'y cliquer sur "
                               "« Convertir » pour créer l'image."), "info")

    @staticmethod
    def _taux_faces(d, profil):
        """{face: taux de secteurs décodés} pour un profil essayé."""
        pistes = d.get("pistes", {}).get(profil) or {}
        res = {}
        for h in (0, 1):
            lus = sum(v[0] for (_c, hh), v in pistes.items() if hh == h)
            att = sum(v[1] for (_c, hh), v in pistes.items() if hh == h)
            if att:
                res[h] = lus / att
        return res

    def _deux_formats(self, d, scores):
        """Chaque face lue parfaitement, mais avec deux formats différents (disquette reformatée d'un seul côté
        par une autre machine, ou disquette « flippy ») : {face: (profil, extension)} ou None."""
        meilleurs = {}
        for _t, _l, p, e in scores:
            for h, t in self._taux_faces(d, p).items():
                if t >= 0.9 and t > meilleurs.get(h, (0,))[0]:
                    meilleurs[h] = (t, p, e)
        if len(meilleurs) == 2 and meilleurs[0][1] != meilleurs[1][1] \
                and self._taux_faces(d, meilleurs[0][1]).get(1, 0) < 0.5 \
                and self._taux_faces(d, meilleurs[1][1]).get(0, 0) < 0.5:
            return {h: (meilleurs[h][1], meilleurs[h][2]) for h in (0, 1)}
        return None

    def _nom_format(self, profil):
        e = machines.entree(profil)
        fam = machines.famille(machines.famille_de(profil))
        return f"{fam[1]} — {e[1]}" if e and fam else profil

    def _dialogue_deux_formats(self, d, deux):
        suite = getattr(self, "_suite_examen", None)
        self._suite_examen = None
        self._double_pas_auto = False
        p0, p1 = deux[0][0], deux[1][0]
        self.journaliser(_f("Recherche du format : deux formats différents — face 0 : {0}, face 1 : {1}.", p0, p1), "alerte")
        texte = _f("Les deux faces de cette disquette n'ont pas le même format :\n\n"
                   "• face 0 : {0} ({1}) — se décode parfaitement ;\n"
                   "• face 1 : {2} ({3}) — se décode parfaitement.\n\n"
                   "C'est le cas d'une disquette reformatée d'un seul côté par une autre machine (l'autre face garde "
                   "son ancien contenu), ou d'une disquette utilisée des deux côtés. Les formats indiqués sont des "
                   "estimations : plusieurs machines utilisent des secteurs semblables.\n\n"
                   "GreasED peut lire une seule face avec son format. L'archive flux .scp (cochée) garde de toute "
                   "façon les deux faces telles quelles.", self._nom_format(p0), p0, self._nom_format(p1), p1)
        boutons = [(_("Fermer"), None), (_f("Lire la face 1 ({0})", p1), 1), (_f("Lire la face 0 ({0})", p0), 0)]
        choix = Dialogue(self.racine, _("Deux formats sur la même disquette"), texte, boutons=tuple(boutons)).resultat
        if d.get("examen"):
            self._fin_examen()
        if choix is None:
            return
        profil, ext = deux[choix]
        if d.get("examen"):
            self.l_profil_cb.set(profil)
            self._maj_profil_lecture(True)
            self.l_faces.set(str(choix))
            if ext in formats.extensions_creables():
                self.l_ext_cb.set(formats.libelle_extension(ext))
                self._maj_ext_lecture()
            self.l_archive.set(True)
            self._archive_auto = False
            self._maj_apercu_nom()
            self.journaliser(_f("Réglage « Faces » mis sur {0} (options avancées de la page Lire).", choix), "info")
            if suite and not getattr(suite, "copie", False):
                self.racine.after(200, suite)
        else:
            self._preparer_conversion(d["scp"], profil, ext)

    def _format_incertain(self, d, scores, profil, ext, confiance):
        """Un format « gagne », mais mal : le présenter comme probable serait trompeur."""
        suite = getattr(self, "_suite_examen", None)
        self._suite_examen = None
        e = machines.entree(profil)
        fam = machines.famille(machines.famille_de(profil))
        nom_format = f"{fam[1]} — {e[1]}" if e and fam else profil
        proches = [f"{p} ({round(t * 100)} %)" for t, _ign, p, _ign in scores[1:4] if t > 0]
        faces = self._taux_faces(d, profil)
        une_face = len(faces) == 2 and max(faces.values()) >= 0.9 and min(faces.values()) <= 0.1
        if une_face:
            # une face parfaite, l'autre muette : le format est sans doute le bon ; c'est la face (ou la tête) qui pose
            # problème — très souvent une tête de lecteur encrassée, ou une face effacée / abîmée
            bonne = max(faces, key=faces.get)
            mauvaise = 1 - bonne
            self.journaliser(_f("Recherche du format : face {0} lue parfaitement, face {1} illisible avec {2}.",
                                bonne, mauvaise, profil), "alerte")
            texte = _f("Une seule face se lit : avec le format {0} ({1}), la face {2} se décode parfaitement, "
                       "mais la face {3} ne donne rien. Le format est donc probablement le bon, au moins pour la face {2} ; "
                       "c'est la face {3} qui pose question.\n\n"
                       "Trois explications possibles :\n"
                       "• la tête {3} du lecteur est sale ou défaillante — le plus fréquent. Vérifiez avec une "
                       "disquette que vous savez bonne, ou lancez le bilan de santé du lecteur, et nettoyez les "
                       "têtes au besoin ;\n"
                       "• la face {3} de la disquette est effacée ou abîmée (ou la disquette n'a été utilisée que "
                       "d'un côté) ;\n"
                       "• la face {3} a un autre format (disquette reformatée d'un seul côté par une autre machine) : "
                       "« Essayer tous les formats » le vérifie.\n\n"
                       "En attendant, l'archive .scp garde tout : rien n'est perdu.",
                       nom_format, profil, bonne, mauvaise)
            boutons = [(_("Fermer"), None), (_("Bilan de santé du lecteur"), "bilan")]
            if not d.get("tous"):
                boutons.append((_("Essayer tous les formats"), "tous"))
            if d.get("examen"):
                boutons.append((_("Utiliser ce format"), "utiliser"))
            else:
                boutons.append((_f("Créer l'image {0} quand même…", ext), "convertir"))
            choix = Dialogue(self.racine, _("Une seule face lisible"), texte, boutons=tuple(boutons)).resultat
            if choix == "tous":
                self._suite_examen = suite
                return self.deviner_format(d["scp"], examen=d.get("examen"), tous=True)
            if d.get("examen"):
                self._fin_examen()
            if choix == "bilan":
                self._choisir_page(PAGE_LECTEURS)
                self.racine.after(150, self.bilan_lecteur)
            elif choix == "convertir":
                self._preparer_conversion(d["scp"], profil, ext)
            elif choix == "utiliser":
                self.l_profil_cb.set(profil)
                self._maj_profil_lecture(True)
                self.l_archive.set(True)
                self._archive_auto = False
                self._maj_apercu_nom()
                if suite:
                    self.racine.after(200, suite)
            return
        if getattr(self, "_double_pas_auto", False) and not d.get("tous"):
            self._double_pas_auto = False
            self.l_pas.set("1")                       # le double pas n'a rien arrangé : on revient au réglage normal
        texte = _f("Aucun format ne décode bien cette disquette. Le plus proche, {0} ({1}), ne décode qu'environ "
                   "{2} % des secteurs", nom_format, profil, round(confiance * 100))
        texte += (_f(", et d'autres formats font presque aussi bien ({0}) : ce n'est donc probablement pas le bon.",
                     ", ".join(proches)) if proches else ".")
        if not d.get("examen") and any(self._double_pas_probable(d, p) for t, _i, p, _e in scores[:3] if t > 0):
            self.l_pas.set("2")
            self._pas_pour_cette_disquette = True
            texte += "\n\n" + _("Indice : la piste 0 se décode mais la piste 1 relit la même piste. C'est le signe "
                                 "d'une disquette 40 pistes lue dans un lecteur 80 pistes. Relisez-la avec « Pas de "
                                 "tête » sur 2 (GreasED vient de le régler dans les options avancées de la page Lire), "
                                 "ou dans un lecteur 40 pistes.")
        texte += "\n\n" + _("Causes possibles : disquette abîmée ou protégée contre la copie, format que "
                             "Greaseweazle ne sait pas décoder, ou lecteur mal adapté (une disquette 5¼\" 40 pistes "
                             "se lit mieux dans un lecteur 40 pistes, ou en « double pas » dans un lecteur 80 pistes).") \
            + "\n\n" + (_("Conseil : archivez-la en .scp. L'archive garde tout le signal magnétique et pourra être "
                           "décodée plus tard, quand on saura de quelle machine elle vient.") if d.get("examen") else
                         _("Gardez précieusement l'archive .scp : elle contient tout le signal magnétique et pourra "
                           "être décodée plus tard, quand on saura de quelle machine elle vient."))
        self.journaliser(_f("Recherche du format : résultat incertain (meilleur : {0}, {1} %).", profil,
                            round(confiance * 100)), "alerte")
        tous = () if d.get("tous") else ((_("Essayer tous les formats"), "tous"),)
        if not d.get("examen"):
            choix = Dialogue(self.racine, _("Format incertain"), texte,
                             boutons=((_("Fermer"), None),) + tous +
                                     ((_f("Créer l'image {0} quand même…", ext), "convertir"),)).resultat
            if choix == "tous":
                return self.deviner_format(d["scp"], tous=True)
            if choix == "convertir":
                self._preparer_conversion(d["scp"], profil, ext)
            return
        choix = Dialogue(self.racine, _("Format incertain"), texte,
                         boutons=((_("Fermer"), None),) + tous + ((_("Utiliser quand même"), "utiliser"),
                                  (_("Archiver en .scp"), "scp"))).resultat
        if choix == "tous":
            self._suite_examen = suite
            return self.deviner_format(d["scp"], examen=True, tous=True)
        self._fin_examen()
        if choix == "utiliser":
            self.l_profil_cb.set(profil)
            self._maj_profil_lecture(True)
            self.l_archive.set(True)
            self._archive_auto = False
            self._maj_apercu_nom()
            if suite:
                self.racine.after(200, suite)
        elif choix == "scp":
            self._preparer_archive_scp()

    def _preparer_archive_scp(self):
        """« Je ne sais pas » + archive flux, sur la page Lire : il ne reste qu'à cliquer sur Lire."""
        self.l_profil_cb.set("")
        self.l_ext_cb.set(formats.libelle_extension(".scp"))
        self._maj_ext_lecture()
        self._choisir_page(PAGE_LIRE)
        self.journaliser(_("Page Lire préparée pour une archive flux .scp : vérifiez le nom, puis cliquez "
                           "sur « Lire la disquette »."), "ok")

    def _examen_sans_format(self, d):
        """Aucun format reconnu à l'examen : dire ce qu'on peut en conclure, et proposer la suite
        (essayer tous les formats connus sans relire la disquette, ou l'archiver en flux .scp)."""
        suite = getattr(self, "_suite_examen", None)
        self._suite_examen = None
        if getattr(self, "_double_pas_auto", False) and not d.get("tous"):
            self._double_pas_auto = False
            self.l_pas.set("1")
        examen = d.get("examen")
        flux = getattr(self, "_examen_flux", None) if examen else None
        vierge = flux is not None and flux < 5000
        self.journaliser(_("Recherche du format : aucun format reconnu.") if d.get("tous") else
                         _("Recherche du format : aucun format courant reconnu."), "alerte")
        if vierge:
            texte = _("Le lecteur ne capte presque aucun signal sur cette disquette : elle est très probablement "
                      "vierge (jamais formatée) ou effacée. Il n'y a sans doute rien à sauvegarder.\n\n"
                      "Si vous pensez qu'elle contient quelque chose, nettoyez la tête du lecteur et "
                      "réessayez, ou essayez-la dans un autre lecteur.")
        elif d.get("tous"):
            texte = _f("Aucun des {0} formats connus de GreasED ne décode cette disquette. Elle est peut-être "
                       "protégée contre la copie, abîmée au début, ou d'un format que Greaseweazle ne sait pas "
                       "décoder.\n\nLa meilleure sauvegarde reste une archive flux .scp : elle enregistre le "
                       "signal magnétique tel quel, quel que soit le format, et pourra être décodée plus tard "
                       "(par exemple par un spécialiste de la machine, sur un forum).",
                       len(d["candidats"]))
        else:
            texte = _f("Aucun des {0} formats les plus courants ne correspond à cette disquette.\n\n"
                       "• Essayer tous les formats : GreasED teste les {1} autres formats qu'il connaît (Apple, "
                       "Acorn, MSX, Thomson, Kaypro, Tandy CoCo, Spectrum, PC-98…) sur ce qu'il vient de lire, "
                       "sans relire la disquette. Comptez une à deux minutes.\n\n"
                       "• Archiver en .scp : la sauvegarde qui marche toujours, quel que soit le format ; elle "
                       "pourra être décodée plus tard.", len(self.CANDIDATS_FORMAT), len(self.tous_les_formats()))
            if not examen:
                texte = texte.split("\n\n• " + _("Archiver en .scp"))[0]
        boutons = [(_("Fermer"), None)] + ([(_("Archiver en .scp"), "scp")] if examen else [])
        if not vierge and not d.get("tous"):
            boutons.append((_("Essayer tous les formats"), "tous"))
        choix = Dialogue(self.racine, _("Format inconnu"), texte, boutons=tuple(boutons)).resultat
        if choix == "tous":
            self._suite_examen = suite
            return self.deviner_format(d["scp"], examen=examen, tous=True)
        self._fin_examen()
        if choix == "scp":
            self._preparer_archive_scp()

    def _fin_examen(self):
        dossier = getattr(self, "_examen", None)
        if dossier:
            import shutil
            shutil.rmtree(dossier, ignore_errors=True)
        self._examen = None

    def _preparer_conversion(self, entree, profil, ext, aller=True, nom_format=None):
        """Remplit la page Convertir avec le format trouvé. Le résultat reste affiché sur la page
        (même si l'on ferme la fenêtre « Format probable » sans convertir)."""
        self.c_entree.set(entree)
        self.c_dossier.set(os.path.dirname(entree))
        self.c_nom.set(os.path.splitext(os.path.basename(entree))[0])
        if ext in formats.extensions_creables():
            self.c_ext_cb.set(formats.libelle_extension(ext))
        if profil:
            self.c_profil_cb.set(profil)
        self._maj_conversion()
        if profil:
            self.c_trouve.configure(text=_f("✔ Format trouvé : {0}. Le formulaire est rempli : il reste à "
                                            "cliquer sur « Convertir ».", nom_format or profil))
        if aller:
            self.onglets.select(PAGE_CONVERTIR)

    def _suite_convertir(self):
        f = self._fichier_lu
        self.c_entree.set(f)
        self.c_dossier.set(os.path.dirname(f))
        self.c_nom.set(os.path.splitext(os.path.basename(f))[0])
        p = self.l_profil_cb.get()
        if p:
            self.c_profil_cb.set(p)
        self._maj_conversion()
        self.onglets.select(PAGE_CONVERTIR)

    def _suite_ecrire(self):
        self._annuler_serie()
        self.e_fichier.set(self._fichier_lu)
        self.onglets.select(PAGE_ECRIRE)

    def _apres_serie(self, numero, sortie, echec=False):
        if echec or self._dernier_echec:
            return
        if question(self.racine, _("Disquette suivante ?"),
                    _f("La disquette n° {0} a été lue.\n\nRetirez-la, insérez la disquette n° {1}, puis cliquez sur « Lire la suivante ».\n\nLes réglages restent identiques ; le récapitulatif n'est plus affiché pour les disquettes suivantes.", numero, numero + 1),
                    oui=_("Lire la suivante"), non=_("Terminer la série")):
            self.lancer_lecture(numero_serie=numero + 1)
        else:
            self.journaliser(_f('Série terminée : {0} disquette(s) lue(s).', numero), "ok")

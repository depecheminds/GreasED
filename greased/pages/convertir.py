"""Page « Convertir une image »."""

from ..langue import _, _f
import os
import re
import tkinter as tk
from tkinter import filedialog, ttk
from .. import analyse, commandes, execution, formats, identification
from .. import theme as T
from ..composants import Bouton, SelecteurProfil, etape, explication, info, question, replier_auto


class ConversionMixin:
    """Page « Convertir une image »."""

    # -- Onglet Convertir ------------------------------------------------------------------
    def _onglet_convertir(self):
        p = self._page(_("Convertir une image"), _("Transforme un fichier image en un autre format, sans "
                       "lecteur ni disquette. Exemple typique : une archive flux .scp vers une image de "
                       "secteurs .img ou .adf pour un émulateur, ou vers .hfe pour un Gotek."))

        c = etape(p, 1, _("Fichier d'entrée"))
        self.c_entree = tk.StringVar()
        f = ttk.Frame(c)
        f.grid(row=0, column=0, columnspan=2, sticky="we")
        ttk.Entry(f, textvariable=self.c_entree).pack(side="left", fill="x", expand=True)
        Bouton(f, icone="dossier", text=_("Parcourir…"), command=self._choisir_entree_conversion).pack(side="left", padx=(6, 0))
        self.c_entree.trace_add("write", lambda *a: self._maj_conversion())

        # Ordre (24/12/2026) : fichier d'entrée, profil, puis fichier de sortie, comme dans « Lire une
        # disquette » (lecteur, profil, fichier). « Deviner le format » suit ainsi directement le choix de
        # l'archive, et le profil peut conseiller le type du fichier de sortie juste en dessous.
        c = etape(p, 2, _("Profil de format"))
        self.c_profil_cb = SelecteurProfil(c)
        self.c_profil_cb.grid(row=0, column=0, columnspan=2, sticky="we")
        self.c_profil_cb.bind("<<ComboboxSelected>>", lambda e: (self._maj_conversion(), self._proposer_deviner()))
        # le bouton juste sous les listes : plus bas, on ne le voyait pas (constaté le 16/12/2026)
        self.c_bouton_deviner = Bouton(c, text=_("🔍  Deviner le format de l'archive"),
                                           command=lambda: self.deviner_format(self.c_entree.get().strip()))
        self.c_bouton_deviner.grid(row=1, column=0, sticky="w", pady=(8, 0))
        explication(c, _("Pour une archive .scp dont on ignore l'origine : GreasED essaie les formats courants "
                    "sur les premières pistes et identifie le contenu. Rien n'est modifié.")).grid(
            row=2, column=0, columnspan=2, sticky="we", pady=(2, 0))
        self.c_trouve = ttk.Label(c, text="", style="Aide.TLabel", foreground=T.ACCENT, justify="left")
        self.c_trouve.grid(row=3, column=0, columnspan=2, sticky="we", pady=(6, 0))
        replier_auto(self.c_trouve)

        c = etape(p, 3, _("Fichier de sortie"))
        self.c_dossier, self.c_nom = tk.StringVar(), tk.StringVar()
        self.c_ext_cb = ttk.Combobox(c, state="readonly", width=70,
                                     values=[formats.libelle_extension(e) for e in formats.extensions_creables()])
        self.c_ext_cb.set(formats.libelle_extension(
            self.config.get("ext_conversion") if self.config.get("ext_conversion") in
            formats.extensions_creables() else ".img"))
        ttk.Label(c, text=_("Dossier :")).grid(row=0, column=0, sticky="w", padx=(0, 8))
        f = ttk.Frame(c)
        f.grid(row=0, column=1, sticky="we", pady=2)
        ttk.Entry(f, textvariable=self.c_dossier).pack(side="left", fill="x", expand=True)
        Bouton(f, icone="dossier", text=_("Parcourir…"), command=lambda: self._choisir_dossier(self.c_dossier)).pack(side="left", padx=(6, 0))
        ttk.Label(c, text=_("Nom du fichier :")).grid(row=1, column=0, sticky="w", padx=(0, 8))
        ttk.Entry(c, textvariable=self.c_nom).grid(row=1, column=1, sticky="we", pady=2)
        ttk.Label(c, text=_("Type d'image :")).grid(row=2, column=0, sticky="w", padx=(0, 8))
        self.c_ext_cb.grid(row=2, column=1, sticky="we", pady=2)
        self.c_ext_cb.bind("<<ComboboxSelected>>", lambda e: self._maj_conversion())
        # conseils sur la conversion choisie (entrée → sortie) : sous le type de sortie, qu'ils commentent
        self.c_aide = explication(c, "")
        self.c_aide.grid(row=3, column=0, columnspan=2, sticky="we", pady=(6, 0))

        a = self._cadre_avance(p)
        self.c_cyl, self.c_faces, self.c_pas = tk.StringVar(), tk.StringVar(), tk.StringVar(value="1")
        self._champs_pistes(a, 0, self.c_cyl, self.c_faces, self.c_pas)

        boutons, self.c_resume = self._cd_courant.pied()
        b = Bouton(boutons, icone="convertir", text=_("Convertir  →"), style="Primaire.TButton", command=self.lancer_conversion)
        b.pack(side="right")
        self.boutons_action.append(b)
        # variante de « Convertir » pour une archive flux : à côté de lui (l'étape 4 tout en bas n'était pas
        # logique, 16/12/2026) ; actif seulement archive flux → image de secteurs
        self.c_bouton_redecoder = Bouton(boutons, icone="loupe", text=_("Essayer plusieurs réglages…"),
                                         command=self.redecoder_archive)
        self.c_bouton_redecoder.pack(side="right", padx=(0, 8))
        self.boutons_action.append(self.c_bouton_redecoder)
        for v in (self.c_nom, self.c_dossier):
            v.trace_add("write", lambda *a: self._maj_conversion())

    def _choisir_entree_conversion(self):
        f = filedialog.askopenfilename(parent=self.racine, title=_("Choisir l'image à convertir"),
                                       initialdir=self.config.get("dossier_lecture", os.path.expanduser("~")),
                                       filetypes=self._types_fichiers_image())
        if f:
            dossier = os.path.dirname(f)
            f = self._depuis_archive(f)
            if not f:
                return
            self.c_entree.set(f)
            self.c_trouve.configure(text="")     # nouveau fichier : l'ancien format trouvé ne vaut plus
            self.c_dossier.set(dossier)          # le résultat va à côté de l'archive, pas dans le dossier temporaire
            self.c_nom.set(os.path.splitext(os.path.basename(f))[0])

    def _proposer_redecodage(self, n):
        if question(self.racine, _("Récupérer davantage de secteurs ?"),
                    _f("{0} secteur(s) n'ont pas pu être décodés. GreasED peut redécoder l'archive avec plusieurs "
                       "réglages de Greaseweazle et garder l'image la plus complète : la disquette n'est pas relue, "
                       "quelques secondes à une minute par essai. Le gain est réel sur certaines disquettes, nul "
                       "sur d'autres (secteurs vraiment abîmés).", n),
                    oui=_("Essayer plusieurs réglages"), non=_("Non merci")):
            self.redecoder_archive()

    def _proposer_deviner(self):
        """« Je ne sais pas » avec une archive flux : c'est exactement le cas où deviner le format sert."""
        entree = self.c_entree.get().strip()
        if self.c_profil_cb.get() == "" and formats.categorie(formats.extension(entree)) == formats.FLUX \
                and os.path.exists(entree):
            if question(self.racine, _("Deviner le format ?"),
                        _("Vous ne connaissez pas le format de cette archive. GreasED peut le deviner : il essaie "
                          "les formats courants sur les premières pistes et identifie le contenu (quelques "
                          "secondes, rien n'est modifié)."), oui=_("Deviner le format"), non=_("Non merci")):
                self.deviner_format(entree)

    def _ext_conversion(self):
        return self.c_ext_cb.get().split(" ")[0] if self.c_ext_cb.get() else ".img"

    def _maj_conversion(self):
        src = formats.extension(self.c_entree.get())
        dst = self._ext_conversion()
        cs, cd = formats.categorie(src), formats.categorie(dst)
        lignes = []
        if src and cs is None:
            lignes.append(_f("⚠ Extension d'entrée {0} non reconnue par Greaseweazle.", src))
        if cs and cd:
            lignes.append(_f('Conversion : {0} ({1}) → {2} ({3}).', formats.CATEGORIES[cs][0].lower(), src, formats.CATEGORIES[cd][0].lower(), dst))
            if cs in (formats.FLUX, formats.PISTES) and cd in (formats.SECTEURS, formats.SECTEURS_PLUS):
                lignes.append(_("Pour extraire des secteurs d'un flux, Greaseweazle doit savoir quel format "
                              "décoder : choisissez le profil correspondant à la disquette d'origine.")
                              + ("" if not formats.profil_requis(dst) else _(" (obligatoire ici)")))
            elif cs in (formats.SECTEURS, formats.SECTEURS_PLUS) and cd in (formats.FLUX, formats.PISTES):
                lignes.append(_("D'une image de secteurs vers un flux : Greaseweazle reconstruit des pistes "
                              "standard. Le profil est nécessaire si l'image d'entrée ne l'indique pas "
                              "(ex. .img : précisez ibm.1440, ibm.720…)."))
            if cs in (formats.SECTEURS, formats.SECTEURS_PLUS) and cd == formats.FLUX:
                lignes.append(_("Rappel : convertir des secteurs en flux ne récupère aucune information "
                              "perdue (protections, défauts)."))
        redecodable = cs == formats.FLUX and cd in (formats.SECTEURS, formats.SECTEURS_PLUS)
        if redecodable:
            lignes.append(_("La disquette avait des secteurs illisibles ? « Essayer plusieurs réglages… », à côté de "
                            "« Convertir », redécode l'archive avec plusieurs réglages de Greaseweazle et garde "
                            "l'image la plus complète, sans relire la disquette."))
        if hasattr(self, "c_bouton_redecoder") and not self.execution:
            self.c_bouton_redecoder.state(["!disabled"] if redecodable else ["disabled"])
        self.c_aide.configure(text="\n".join(lignes) or _("Choisissez le fichier d'entrée."))
        if hasattr(self, "c_resume"):
            e = os.path.basename(self.c_entree.get().strip())
            n = self.c_nom.get().strip()
            self.c_resume.configure(text=f"{e}  →  {n}{dst}" if e and n else
                                    _("Choisissez le fichier d'entrée (étape 1)."))

    # Réglages essayés, dans l'ordre (options officielles de gw convert --pll, vérifiées dans gw 1.23 :
    # period et phase en % de l'erreur de phase, lowpass en microsecondes). Le premier est celui de gw.
    @staticmethod
    def _liste_pll():
        return (("", _("Réglages de Greaseweazle (défaut, puis prudent)")),
                ("period=10:phase=80", _("Très souple : suit une vitesse qui varie beaucoup")),
                ("period=3:phase=30", _("Intermédiaire")),
                ("period=1:phase=5", _("Très stable : ignore davantage les parasites")),
                ("lowpass", _("Filtre anti-parasites (impulsions très courtes ignorées)")))

    def _reglages_pll(self, profil):
        """(option --pll ou None, libellé) ; le filtre dépend de la densité : il doit rester bien en dessous de
        l'intervalle le plus court d'une vraie donnée (environ 4 µs en double densité, 2 µs en haute densité)."""
        hd = any(m in (profil or "") for m in ("1440", "1200", "1680", "hd", "2880"))
        seuil = "0.8" if hd else "1.5"
        for spec, libelle in self._liste_pll():
            if spec == "lowpass":
                yield f"lowpass={seuil}", libelle + " · " + _f("moins de {0} µs", seuil.replace(".", ","))
            else:
                yield spec or None, libelle + (f" · {spec}" if spec else "")

    def redecoder_archive(self):
        if not self._gw_pret():
            return
        entree = self.c_entree.get().strip()
        if formats.categorie(formats.extension(entree)) != formats.FLUX:
            return info(self.racine, _("Archive flux nécessaire"),
                        _("Choisissez à l'étape 1 une archive flux (.scp, .raw…) : c'est elle qui contient le signal "
                          "brut que l'on peut redécoder. Une image de secteurs (.img, .st…) ne contient plus que "
                          "les données déjà décodées."))
        ext = self._ext_conversion()
        if formats.categorie(ext) not in (formats.SECTEURS, formats.SECTEURS_PLUS):
            return info(self.racine, _("Image de secteurs nécessaire"),
                        _("Choisissez à l'étape 3 un type d'image de secteurs (.img, .st, .adf, .po…) : c'est le "
                          "nombre de secteurs récupérés qui permet de comparer les réglages."))
        nom = self.c_profil_cb.get()
        if not nom:
            return info(self.racine, _("Profil manquant"),
                        _("Choisissez à l'étape 2 le format de la disquette d'origine (ou « Deviner le format »)."))
        base = self.c_nom.get().strip()
        if not base or re.search(r'[\\/:*?"<>|]', base):
            return info(self.racine, _("Nom de fichier invalide"),
                        _("Indiquez un nom de fichier de sortie sans les caractères \\ / : * ? \" < > |."))
        if base.lower().endswith(ext):
            base = base[: -len(ext)]
        dossier = self.c_dossier.get().strip() or "."
        sortie = os.path.join(dossier, base + ext)
        essais = list(self._reglages_pll(nom))
        try:
            commandes_essais = []
            for i, (spec, libelle) in enumerate(essais, 1):
                tmp = os.path.join(dossier, f"{base}.essai{i}{ext}")
                args = commandes.convertir(self.prefixe, entree, tmp, nom,
                                           self.c_cyl.get(), self.c_faces.get(), self.c_pas.get())
                if spec:
                    args[args.index("convert") + 1:args.index("convert") + 1] = ["--pll", spec]
                commandes_essais.append((args, tmp, libelle))
        except commandes.ErreurParametre as err:
            return info(self.racine, _("Réglage à corriger"), str(err))
        recap = [_("GreasED va redécoder l'archive avec plusieurs réglages et garder l'image la plus complète. "
                   "L'archive n'est pas modifiée ; aucune disquette n'est lue."), "",
                 _("Greaseweazle retrouve le rythme des données grâce à une « boucle de suivi » (PLL) : réglée "
                   "souple, elle suit une disquette dont la vitesse varie ; réglée stable, elle ignore les "
                   "parasites d'un support sale ou moisi. Greaseweazle essaie déjà deux réglages tout seul : "
                   "chaque essai s'y ajoute. Le gain est réel sur certaines disquettes, nul sur d'autres ; les "
                   "secteurs vraiment effacés ou rayés ne reviennent pas."), "",
                 _f("Archive : {0}", entree), _f("Image gardée : {0}", sortie), _f("Profil : {0}", nom), "",
                 _("Réglages essayés :")] + [f"  {i}. {l}" for i, (_a, _t, l) in enumerate(commandes_essais, 1)]
        recap += ["", _("Première commande :"), execution.texte_commande(commandes_essais[0][0])]
        if os.path.exists(sortie):
            recap.insert(0, _f('⚠ Le fichier {0} existe déjà et sera remplacé.\n', os.path.basename(sortie)))
        if not question(self.racine, _("Récupérer davantage de secteurs"), "\n".join(recap), oui=_("Lancer les essais")):
            return
        self.config["ext_conversion"] = ext
        self._taille_carte(self.c_profil_cb, nom)
        self._redecodage = {"essais": commandes_essais, "resultats": [], "sortie": sortie}
        self._essai_suivant()

    def _essai_suivant(self):
        etat = self._redecodage
        i = len(etat["resultats"])
        if i >= len(etat["essais"]):
            return self._fin_redecodage()
        args, tmp, libelle = etat["essais"][i]

        def apres(code, sortie_gw):
            trouves = attendus = None
            for m in re.finditer(r"Found (\d+) sectors of (\d+)", sortie_gw):
                trouves, attendus = int(m.group(1)), int(m.group(2))
            ok = code == 0 and not self._dernier_echec and os.path.exists(tmp)
            etat["resultats"].append({"libelle": libelle, "tmp": tmp, "ok": ok, "trouves": trouves,
                                      "attendus": attendus, "grille": analyse.grille_secteurs(sortie_gw)})
            if code != 0 and not os.path.exists(tmp):          # arrêt demandé ou échec : on s'arrête là
                return self._fin_redecodage(interrompu=True)
            self.racine.after(200, self._essai_suivant)
        self.executer(args, _f("Redécodage {0}/{1} : {2}", i + 1, len(etat["essais"]), libelle), apres=apres)

    def _fin_redecodage(self, interrompu=False):
        etat, self._redecodage = self._redecodage, None
        valides = [r for r in etat["resultats"] if r["ok"] and r["trouves"] is not None]
        if not valides:
            for r in etat["resultats"]:
                self._supprimer_si_existe(r["tmp"])
            return info(self.racine, _("Récupérer davantage de secteurs"),
                        _("Aucun essai n'a abouti. Regardez le journal : le profil choisi ne correspond peut-être pas "
                          "à l'archive (essayez « Deviner le format »)."))
        # le meilleur ; à égalité, le premier (réglages de Greaseweazle)
        meilleur = max(valides, key=lambda r: (r["trouves"], -etat["resultats"].index(r)))
        for r in etat["resultats"]:
            if r is not meilleur:
                self._supprimer_si_existe(r["tmp"])
        os.replace(meilleur["tmp"], etat["sortie"])
        # secteurs vus dans au moins un essai : ce qu'une combinaison piste par piste pourrait atteindre
        union = {}
        for r in valides:
            for cle, secteurs in r["grille"].items():
                u = union.setdefault(cle, [False] * len(secteurs))
                for k, vu in enumerate(secteurs[:len(u)]):
                    u[k] = u[k] or vu
        total_union = sum(sum(v) for v in union.values()) if union else None
        lignes = [_f("{0} : {1}/{2} secteurs", r["libelle"], r["trouves"], r["attendus"])
                  + ("   ← " + _("gardé") if r is meilleur else "") for r in valides]
        premier = etat["resultats"][0]
        gain = meilleur["trouves"] - premier["trouves"] if premier in valides else 0
        texte = [_("Résultat des essais :"), ""] + ["  • " + l for l in lignes] + [""]
        if meilleur["trouves"] >= (meilleur["attendus"] or 0):
            texte.append(_("Image complète : tous les secteurs ont été retrouvés."))
        elif gain > 0:
            texte.append(_f("Les réglages supplémentaires ont récupéré {0} secteur(s) de plus que ceux de "
                            "Greaseweazle.", gain))
        else:
            texte.append(_("Aucun réglage n'a fait mieux que ceux de Greaseweazle : les secteurs manquants sont "
                           "probablement abîmés sur la disquette elle-même."))
        if total_union and total_union > meilleur["trouves"]:
            texte.append(_f("En combinant les meilleurs essais piste par piste, {0} secteur(s) de plus seraient "
                            "lisibles : cette combinaison est prévue dans une prochaine version.",
                            total_union - meilleur["trouves"]))
        if interrompu:
            texte.append(_("Essais interrompus : seuls les essais terminés sont comparés."))
        texte += ["", _f("Image gardée : {0}", etat["sortie"])]
        self.journaliser(_f("Redécodage : {0}/{1} secteurs ({2}).", meilleur["trouves"], meilleur["attendus"],
                            meilleur["libelle"]), "ok")
        info(self.racine, _("Récupérer davantage de secteurs"), "\n".join(texte))

    @staticmethod
    def _supprimer_si_existe(chemin):
        try:
            if os.path.exists(chemin):
                os.remove(chemin)
        except OSError:
            pass

    def lancer_conversion(self):
        if not self._gw_pret():
            return
        nom = self.c_profil_cb.get()
        if nom is None:
            return info(self.racine, _("Profil manquant"), _("Choisissez l'ordinateur d'origine, puis le format de la disquette."))
        base = self.c_nom.get().strip()
        if not base or re.search(r'[\\/:*?"<>|]', base):
            return info(self.racine, _("Nom de fichier invalide"),
                        _("Indiquez un nom de fichier de sortie sans les caractères \\ / : * ? \" < > |."))
        ext = self._ext_conversion()
        if base.lower().endswith(ext):
            base = base[: -len(ext)]
        sortie = os.path.join(self.c_dossier.get().strip() or ".", base + ext)
        try:
            args = commandes.convertir(self.prefixe, self.c_entree.get(), sortie, nom,
                                       self.c_cyl.get(), self.c_faces.get(), self.c_pas.get())
        except commandes.ErreurParametre as err:
            return info(self.racine, _("Réglage à corriger"), str(err))
        recap = [
            _("Vous allez CONVERTIR une image. Le fichier d'entrée n'est pas modifié."),
            "",
            _f('Entrée : {0}', args[-2]),
            _f('Sortie : {0}', args[-1]),
            _f('Profil : {0}', nom or _('aucun')),
            "",
            _("Commande exécutée :"),
            execution.texte_commande(args),
        ]
        if os.path.exists(args[-1]):
            recap.insert(0, _f('⚠ Le fichier {0} existe déjà et sera remplacé.\n', os.path.basename(args[-1])))
        if question(self.racine, _("Récapitulatif de la conversion"), "\n".join(recap), oui=_("Convertir")):
            self.config["ext_conversion"] = ext

            def apres(code, sortie, image=args[-1], entree=args[-2]):
                if self._dernier_echec:
                    return
                manque = analyse.secteurs_illisibles(sortie)
                if manque and manque[0] and formats.categorie(formats.extension(entree)) == formats.FLUX:
                    # la question « peut-on récupérer plus ? » se pose ici, à la fin de la conversion
                    self.racine.after(300, lambda n=manque[0]: self._proposer_redecodage(n))
                self._signaler_secteurs_marques(image, sortie)
                ident = identification.identifier(image)
                if ident:
                    self.journaliser(_("Contenu : ") + ident.resume() + (_f('. Fichiers : {0}', ident.liste_fichiers(10))
                                                                      if ident.fichiers else ""), "ok")
            self._taille_carte(self.c_profil_cb, nom)
            self.executer(args, _("Conversion de l'image"), apres=apres)

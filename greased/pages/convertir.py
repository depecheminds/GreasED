"""Page « Convertir une image »."""

from ..langue import _, _f
import os
import re
import tkinter as tk
from tkinter import filedialog, ttk
from .. import commandes, execution, formats, identification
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

        c = etape(p, 2, _("Fichier de sortie"))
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

        c = etape(p, 3, _("Profil de format"))
        self.c_profil_cb = SelecteurProfil(c)
        self.c_profil_cb.grid(row=0, column=0, columnspan=2, sticky="we")
        self.c_profil_cb.bind("<<ComboboxSelected>>", lambda e: self._maj_conversion())
        self.c_aide = explication(c, "")
        self.c_aide.grid(row=1, column=0, columnspan=2, sticky="we", pady=(6, 0))
        self.c_bouton_deviner = Bouton(c, text=_("🔍  Deviner le format de l'archive"),
                                           command=lambda: self.deviner_format(self.c_entree.get().strip()))
        self.c_bouton_deviner.grid(row=2, column=0, sticky="w", pady=(8, 0))
        explication(c, _("Pour une archive .scp dont on ignore l'origine : GreasED essaie les formats courants "
                    "sur les premières pistes et identifie le contenu. Rien n'est modifié.")).grid(
            row=3, column=0, columnspan=2, sticky="we", pady=(2, 0))
        self.c_trouve = ttk.Label(c, text="", style="Aide.TLabel", foreground=T.ACCENT, justify="left")
        self.c_trouve.grid(row=4, column=0, columnspan=2, sticky="we", pady=(6, 0))
        replier_auto(self.c_trouve)

        a = self._cadre_avance(p)
        self.c_cyl, self.c_faces, self.c_pas = tk.StringVar(), tk.StringVar(), tk.StringVar(value="1")
        self._champs_pistes(a, 0, self.c_cyl, self.c_faces, self.c_pas)

        boutons, self.c_resume = self._cd_courant.pied()
        b = Bouton(boutons, icone="convertir", text=_("Convertir  →"), style="Primaire.TButton", command=self.lancer_conversion)
        b.pack(side="right")
        self.boutons_action.append(b)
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
        self.c_aide.configure(text="\n".join(lignes) or _("Choisissez le fichier d'entrée."))
        if hasattr(self, "c_resume"):
            e = os.path.basename(self.c_entree.get().strip())
            n = self.c_nom.get().strip()
            self.c_resume.configure(text=f"{e}  →  {n}{dst}" if e and n else
                                    _("Choisissez le fichier d'entrée (étape 1)."))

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

            def apres(code, sortie, image=args[-1]):
                if self._dernier_echec:
                    return
                self._signaler_secteurs_marques(image, sortie)
                ident = identification.identifier(image)
                if ident:
                    self.journaliser(_("Contenu : ") + ident.resume() + (_f('. Fichiers : {0}', ident.liste_fichiers(10))
                                                                      if ident.fichiers else ""), "ok")
            self._taille_carte(self.c_profil_cb, nom)
            self.executer(args, _("Conversion de l'image"), apres=apres)

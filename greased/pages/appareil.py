"""Pages « Appareil Greaseweazle » (outil gw, carte, firmware, profils) et « Lecteurs » (fiches, bilan, outils)."""

from ..langue import _, _f
import datetime
import os
import tkinter as tk
from tkinter import filedialog, ttk
from .. import VERSION, flux, analyse, commandes, lecture_ciblee, outils as catalogue_outils, profils_perso, execution, formats, machines
from .. import theme as T
from ..composants import Bouton, ACCENT, Dialogue, PAGE_VERIFICATION, aide_repliable, etape, explication, info, question, schema_repliable


class AppareilMixin:
    """Pages « Appareil Greaseweazle » (outil gw, carte, firmware, profils) et « Lecteurs » (fiches, bilan, outils)."""

    # -- Page Appareil Greaseweazle ------------------------------------------------------------
    def _onglet_appareil(self):
        p = self._page(_("Appareil Greaseweazle"), _("L'outil gw, la carte Greaseweazle, son firmware et vos "
                       "profils de format personnels. Les lecteurs de disquettes ont leur propre page : Lecteurs."))

        c = etape(p, None, _("Outil Greaseweazle (gw)"))
        self.lbl_gw = explication(c, "")
        self.lbl_gw.grid(row=0, column=0, columnspan=2, sticky="we")
        f = ttk.Frame(c)
        f.grid(row=1, column=0, columnspan=2, sticky="w", pady=(8, 0))
        Bouton(f, icone="dossier", text=_("Choisir gw…"), command=self.choisir_gw).pack(side="left")
        Bouton(f, icone="loupe", text=_("Recherche automatique"), command=self.recherche_auto).pack(side="left", padx=6)
        Bouton(f, icone="actualiser", text=_("Actualiser"), command=self.localiser_gw).pack(side="left")
        f = ttk.Frame(c)
        f.grid(row=2, column=0, columnspan=2, sticky="w", pady=(10, 0))
        Bouton(f, icone="mise_a_jour", text=_("Rechercher les mises à jour"), command=self.rechercher_maj).pack(side="left")
        self.var_maj_auto = tk.BooleanVar(value=self.config.get("maj_auto", True))

        def memoriser_maj():
            self.config["maj_auto"] = self.var_maj_auto.get()
            execution.enregistrer_config(self.config)
        ttk.Checkbutton(f, text=_("Rechercher au démarrage (une fois par jour)"), variable=self.var_maj_auto,
                        command=memoriser_maj).pack(side="left", padx=(12, 0))
        aide_repliable(c, _("Comment fonctionnent les mises à jour ?"),
                       _("GreasED demande à UpdatED, le dépôt public des versions de ses applications, puis à "
                         "GitHub pour les outils Greaseweazle (gw), quelles sont les dernières versions, et compare "
                         "avec celles que vous avez. S'il y a du nouveau, un bandeau apparaît en haut de la fenêtre. "
                         "Rien n'est installé sans votre accord : « Installer » télécharge la nouvelle version de "
                         "GreasED, vérifie qu'elle est intacte et signée par son auteur, puis GreasED se ferme, "
                         "remplace ses fichiers et redémarre ; l'ancienne version est gardée dans le dossier "
                         "« .ancienne-version ». Vos réglages et vos disquettes ne sont pas touchés. Pour les "
                         "outils gw, « Télécharger… » ouvre la page dans votre navigateur.\n\n"
                         "Seule votre adresse IP est connue de GitHub lors de cette demande, comme pour toute "
                         "page web ; aucune information sur vous ou vos disquettes n'est envoyée. Décochez la "
                         "case pour ne jamais faire de recherche automatique.")).grid(
            row=3, column=0, columnspan=2, sticky="we", pady=(6, 0))

        c = etape(p, None, _("Appareil Greaseweazle"))
        ttk.Label(c, text=_("Port (facultatif) :")).grid(row=0, column=0, sticky="w", padx=(0, 8))
        ttk.Entry(c, textvariable=self.var_device, width=24).grid(row=0, column=1, sticky="w")
        aide_repliable(c, _("Faut-il indiquer un port ?"),
                       _("Non, en général : laissez vide et Greaseweazle trouve l'appareil seul. Renseignez-le "
                       "seulement si plusieurs appareils sont branchés (ex. COM3 sous Windows, visible dans "
                       "le Gestionnaire de périphériques ; /dev/ttyACM0 sous Linux). Ce port est utilisé "
                       "par toutes les pages.")).grid(row=1, column=0, columnspan=2, sticky="we", pady=(6, 0))
        f = ttk.Frame(c)
        f.grid(row=2, column=0, columnspan=2, sticky="w", pady=(8, 0))
        b = Bouton(f, icone="loupe", text=_("Détecter l'appareil"), style="Primaire.TButton", command=self.detecter)
        b.pack(side="left")
        self.boutons_action.append(b)
        self.tableau_info = ttk.Treeview(c, columns=("valeur",), height=7)
        self.tableau_info.heading("#0", text=_("Information"))
        self.tableau_info.heading("valeur", text=_("Valeur"))
        self.tableau_info.column("#0", width=180, stretch=False)
        self.tableau_info.grid(row=3, column=0, columnspan=2, sticky="we", pady=(8, 0))

        c = etape(p, None, _("Réinitialiser l'appareil"))
        explication(c, _("Remet l'appareil dans son état de démarrage (moteurs arrêtés, lecteurs "
                    "désélectionnés). Utile après une opération interrompue ou si un lecteur reste "
                    "allumé.")).grid(row=0, column=0, columnspan=2, sticky="we")
        b = Bouton(c, icone="reinit", text=_("Réinitialiser"), command=self.reinitialiser)
        b.grid(row=1, column=0, sticky="w", pady=(8, 0))
        self.boutons_action.append(b)

        c = etape(p, None, _("Mettre à jour le firmware"))
        explication(c, _("Installe dans l'appareil le firmware fourni avec les outils (ou téléchargé depuis "
                    "GitHub). Risques : si le câble est débranché ou l'ordinateur s'éteint pendant "
                    "l'opération, l'appareil peut rester en mode mise à jour ; il faudra alors relancer "
                    "la mise à jour (sur certains modèles, en plaçant le cavalier de mise à jour). Ne mettez "
                    "à jour que si « Détecter l'appareil » signale un firmware ancien ou si Greaseweazle le "
                    "demande.")).grid(row=0, column=0, columnspan=2, sticky="we")
        self.m_fichier, self.m_tag = tk.StringVar(), tk.StringVar()
        self.m_force, self.m_boot = tk.BooleanVar(), tk.BooleanVar()
        ttk.Label(c, text=_("Fichier .upd :")).grid(row=1, column=0, sticky="w", padx=(0, 8), pady=(8, 2))
        f = ttk.Frame(c)
        f.grid(row=1, column=1, sticky="we", pady=(8, 2))
        ttk.Entry(f, textvariable=self.m_fichier).pack(side="left", fill="x", expand=True)
        Bouton(f, icone="dossier", text=_("Parcourir…"), command=self._choisir_upd).pack(side="left", padx=(6, 0))
        explication(c, _("Facultatif : laissez vide pour utiliser la dernière version publiée (connexion "
                    "Internet nécessaire).")).grid(row=2, column=1, sticky="we")
        ttk.Label(c, text=_("Version précise :")).grid(row=3, column=0, sticky="w", padx=(0, 8), pady=2)
        ttk.Entry(c, textvariable=self.m_tag, width=12).grid(row=3, column=1, sticky="w", pady=2)
        explication(c, _("Facultatif, réservé aux cas particuliers (ex. v1.6 pour revenir à une version "
                    "précédente).")).grid(row=4, column=1, sticky="we")
        ttk.Checkbutton(c, text=_("Forcer même si la version est identique (--force)"),
                        variable=self.m_force).grid(row=5, column=0, columnspan=2, sticky="w", pady=2)
        ttk.Checkbutton(c, text=_("Mettre à jour le chargeur d'amorçage (--bootloader) — experts seulement, "
                        "risque plus élevé"), variable=self.m_boot).grid(row=6, column=0, columnspan=2, sticky="w")
        b = Bouton(c, icone="puce", text=_("Mettre à jour le firmware…"), style="Danger.TButton", command=self.mettre_a_jour)
        b.grid(row=7, column=0, sticky="w", pady=(8, 0))
        self.boutons_action.append(b)

        self._etape_profils_perso(p, 5)


    # -- Page Lecteurs (0.25) : tout ce qui agit sur un lecteur de disquettes ---------------------
    def _onglet_lecteurs(self):
        p = self._page(_("Lecteurs"), _("Vos lecteurs de disquettes : fiches, inventaire et étiquettes, bilan de "
                       "santé, outils de dépannage et nettoyage des têtes. Rien n'est écrit sur une disquette ici, "
                       "sauf avec une disquette de nettoyage."))
        c = etape(p, None, _("Mes lecteurs"))
        explication(c, _("Le modèle de chaque lecteur, sa fiche technique et sa source, et la liste de tous vos "
                    "lecteurs, branchés ou non, avec leurs dernières mesures et les formats qu'ils ont réellement "
                    "écrits. Les étiquettes à coller sur les boîtiers en sont tirées.")).grid(
            row=0, column=0, columnspan=2, sticky="we")
        f = ttk.Frame(c)
        f.grid(row=1, column=0, columnspan=2, sticky="w", pady=(8, 0))
        # Quatre boutons sur une ligne, dans l'ordre d'usage. « Étiquettes à imprimer… » était coupé à 1240 px
        # (libellé du premier bouton trop long, « Partager » rangé à droite) : constaté le 24/12/2026.
        # Même icône et même libellé que « Mes lecteurs… » de l'accueil : une fonction, une icône.
        Bouton(f, text=_("Mes lecteurs…"), icone="lecteur", style="Primaire.TButton",
               command=self.mes_lecteurs).pack(side="left")
        Bouton(f, text=_("Tous mes lecteurs…"), icone="presse_papiers",
               command=lambda: self.mes_lecteurs(inventaire=True)).pack(
            side="left", padx=(8, 0))
        Bouton(f, text=_("Étiquettes à imprimer…"), icone="etiquette",
               command=lambda: self.mes_lecteurs(etiquettes=True)).pack(
            side="left", padx=(8, 0))
        Bouton(f, text=_("Partager mes résultats…"), icone="enveloppe", command=self.partager_resultats).pack(
            side="left", padx=(8, 0))

        c = etape(p, None, _("Lecteurs branchés"))
        f0 = ttk.Frame(c)
        f0.grid(row=0, column=0, columnspan=2, sticky="we")
        explication(f0, _("Le test complet d'un lecteur (rotation, tête, lecture d'une piste) se fait dans "
                    "« Vérifier l'installation », avec une disquette. Ici : « Mesurer la vitesse » fait seulement "
                    "tourner le disque, sans déplacer la tête.")).pack(side="left", fill="x", expand=True)
        Bouton(f0, text=_("✔  Vérifier l'installation…"), style="Primaire.TButton",
                   command=lambda: self._choisir_page(PAGE_VERIFICATION)).pack(side="right", padx=(10, 0))
        aide_repliable(c, _("Pourquoi les lecteurs ne sont-ils pas détectés automatiquement ?"),
                       _("Greaseweazle ne peut pas lister les lecteurs : il connaît seulement les positions "
                       "possibles sur le câble (A, B, ou 0 à 3). Un lecteur 3½\" tourne normalement à 300 "
                       "tours/min, un lecteur 5¼\" HD à 360 tours/min ; une valeur très différente "
                       "signale un lecteur à réviser (courroie, moteur).")).grid(
            row=3, column=0, columnspan=2, sticky="we", pady=(8, 0))
        schema_repliable(c, _("Voir le schéma de branchement")).grid(row=4, column=0, columnspan=2,
                                                                  sticky="we", pady=(2, 0))
        self.t_drive = tk.StringVar()
        self._selecteur_lecteur(c, 1, self.t_drive)
        f = ttk.Frame(c)
        f.grid(row=2, column=0, columnspan=2, sticky="w", pady=(8, 0))
        # mêmes icônes que les outils détaillés : vitesse = chronomètre, tête vers la piste 0 = flèche bleue
        for texte, cmd, ic in ((_("Mesurer la vitesse (disquette insérée)"), self.mesurer_rpm, "chrono"),
                               (_("Double vitesse ?"), self.tester_double_vitesse, "double_vitesse"),
                               (_("Ramener la tête au cylindre 0"), self.tete_zero, "exercer")):
            b = Bouton(f, text=texte, command=cmd, icone=ic)
            b.pack(side="left", padx=(0, 6))
            self.boutons_action.append(b)
        # sur sa propre ligne, avec son explication : avec « Double vitesse ? », la rangée débordait à 1240 px
        f5 = ttk.Frame(c)
        f5.grid(row=5, column=0, columnspan=2, sticky="we", pady=(8, 0))
        b = Bouton(f5, text=_("◉  Lecteur pas trouvé ?"), command=self.trouver_lecteur)
        b.pack(side="left", anchor="n")
        self.boutons_action.append(b)
        explication(f5, _("« Lecteur pas trouvé ? » essaie toutes les adresses (A, B, puis 0 à 3), sans écrire : "
                    "pour un lecteur branché qui n'apparaît pas dans la colonne de gauche.")).pack(
            side="left", fill="x", expand=True, padx=(10, 0))

        self._outils_depannage(p, 3)

        c = etape(p, None, _("Nettoyer les têtes du lecteur"))
        explication(c, _("Fait aller et venir la tête sur une disquette de nettoyage, dans le lecteur choisi dans "
                    "« Lecteurs branchés ». À faire si les lectures échouent sur plusieurs disquettes.")).grid(
            row=0, column=0, columnspan=2, sticky="we")
        self.nt_passes = tk.StringVar(value="3")
        f = ttk.Frame(c)
        f.grid(row=1, column=0, columnspan=2, sticky="w", pady=(6, 0))
        ttk.Label(f, text=_("Nombre de passages :")).pack(side="left")
        ttk.Combobox(f, textvariable=self.nt_passes, values=["1", "2", "3", "5", "8"], width=5,
                     state="readonly").pack(side="left", padx=(8, 0))
        aide_repliable(c, _("Comment nettoyer correctement ?"),
                       _("Utilisez une disquette de nettoyage (disque en tissu) légèrement humidifiée avec le "
                       "produit prévu ou de l'alcool isopropylique, jamais une disquette de données : elle "
                       "serait rayée. 3 passages suffisent en général ; laissez sécher quelques minutes "
                       "avant de lire une disquette. N'utilisez pas de disquette de nettoyage abrasive (surface "
                       "rugueuse) : elle use les têtes. Après une disquette moisie ou qui crisse, nettoyez avant "
                       "la disquette suivante : les dépôts sur la tête rayent les disquettes saines. Pour les "
                       "disquettes douteuses, gardez si possible un lecteur sacrifiable.")).grid(row=2, column=0, columnspan=2, sticky="we", pady=(4, 0))
        b = Bouton(c, icone="nettoyer", text=_("Nettoyer les têtes…"), command=self.nettoyer_tetes)
        b.grid(row=3, column=0, sticky="w", pady=(8, 0))
        self.boutons_action.append(b)


    def partager_resultats(self):
        """Base de compatibilité (0.25) : ce que vos lecteurs ont réellement lu et écrit, à partager."""
        import urllib.parse
        import webbrowser
        from .. import compatibilite
        texte = compatibilite.texte(self.config, VERSION, self.version_gw)
        if not texte:
            return info(self.racine, _("Partager mes résultats"),
                        _("Aucun résultat pour l'instant. GreasED note ce que chaque lecteur nommé réussit ou rate : "
                          "les écritures vérifiées et les lectures terminées. Lisez ou écrivez quelques disquettes, "
                          "puis revenez ici."))
        n = len({l[0] for l in compatibilite.resultats(self.config)})
        choix = Dialogue(self.racine, _("Partager mes résultats"),
                         _("Vos résultats aident les autres à choisir un lecteur pour un format donné (par exemple : "
                           "quel lecteur 3½\" écrit le format Apple 800 Ko). Ils alimenteront le tableau de "
                           "compatibilité de GreasED.\n\n"
                           "Seul le modèle du lecteur est envoyé, tel qu'il figure dans la base de GreasED : ni le "
                           "nom que vous lui avez donné, ni chemin, ni nom de fichier. Rien ne part tout seul :\n"
                           "• « Ouvrir sur GitHub » ouvre une page préremplie que vous relisez et validez vous-même "
                           "(compte GitHub gratuit nécessaire) ;\n"
                           "• « Copier le texte » le place dans le presse-papiers pour un e-mail ou un groupe.\n\n"
                           "Texte préparé :\n\n") + texte,
                         boutons=((_("Annuler"), None), (_("Copier le texte"), "copier"),
                                  (_("Ouvrir sur GitHub"), "github"))).resultat
        if choix == "copier":
            self._copier(texte)
        elif choix == "github":
            titre = _f("[Compatibilité] résultats de {0} lecteur(s)", n)
            corps = texte
            while len(urllib.parse.quote(corps)) > 6000 and "\n" in corps:
                corps = corps[:corps.rindex("\n")]
            if corps != texte:
                corps += "\n[…] " + _("(texte raccourci : collez le reste avec « Copier le texte »)")
            webbrowser.open(self.URL_ISSUES + "?" + urllib.parse.urlencode({"title": titre, "body": corps}))
            self.journaliser(_("Page de partage ouverte dans le navigateur : relisez-la avant de valider."), "info")

    def _section_effacer(self, p, numero, variable):
        """« Effacer » est une opération sur une disquette : page Écrire (0.25), avec le lecteur de cette page."""
        self._ef_drive = variable
        c = etape(p, None, _("Autre tâche : effacer une disquette (sans y écrire d'image)"))
        explication(c, _("Facultatif. Efface magnétiquement toutes les pistes de la disquette insérée dans le "
                    "lecteur choisi à l'étape 2, sans rien écrire ensuite. Utile avant de réutiliser une disquette "
                    "pour un autre système. Pour écrire une image, inutile : l'écriture remplace tout.")).grid(
            row=0, column=0, columnspan=2, sticky="we")
        self.ef_hfreq = tk.BooleanVar()
        ttk.Checkbutton(c, text=_("Effacement haute fréquence (--hfreq)"), variable=self.ef_hfreq).grid(
            row=1, column=0, columnspan=2, sticky="w", pady=(6, 0))
        aide_repliable(c, _("Quand utiliser l'effacement haute fréquence ?"),
                       _("Par défaut, Greaseweazle efface en coupant le signal d'écriture. L'option --hfreq "
                       "écrit à la place un signal à très haute fréquence, que certains lecteurs effacent "
                       "mieux. Laissez-la décochée sauf si une disquette effacée garde des traces de son "
                       "ancien contenu.")).grid(row=2, column=0, columnspan=2, sticky="we", pady=(4, 0))
        b = Bouton(c, icone="effacer", text=_("Effacer la disquette…"), style="Danger.TButton", command=self.effacer_disquette)
        b.grid(row=3, column=0, sticky="w", pady=(8, 0))
        self.boutons_action.append(b)


    # -- Mes réglages (favoris de lecture) -----------------------------------------------
    CHAMPS_FAVORI = ("l_drive", "l_dossier", "l_date", "l_serie", "l_rapport", "l_archive", "l_gotek",
                     "l_revs", "l_retries", "l_cyl", "l_faces", "l_pas", "l_densel", "l_fake")

    def _cadre_favoris(self, p):
        c = ttk.Frame(p, style="Favoris.TFrame", padding=(14, 8))
        c.pack(fill="x", pady=(0, 10))
        ttk.Label(c, text=_("★  Mes réglages :"), style="Favoris.TLabel").pack(side="left")
        self.cb_favoris = ttk.Combobox(c, state="readonly", width=30)
        self.cb_favoris.pack(side="left", padx=(8, 6))
        Bouton(c, icone="appliquer", text=_("Appliquer"), command=self.appliquer_favori).pack(side="left")
        Bouton(c, icone="exporter", text=_("Enregistrer…"), command=self.enregistrer_favori).pack(side="left", padx=6)
        Bouton(c, icone="supprimer", text=_("Supprimer"), command=self.supprimer_favori).pack(side="left")
        self.cb_favoris.bind("<<ComboboxSelected>>", lambda e: self.appliquer_favori())
        self._maj_liste_favoris()

    def _favoris(self):
        return self.config.setdefault("favoris_lecture", {})

    def _maj_liste_favoris(self):
        noms = sorted(self._favoris(), key=str.lower)
        self.cb_favoris.configure(values=noms)
        if not noms:
            self.cb_favoris.set(_("(aucun pour l'instant)"))

    def enregistrer_favori(self):
        from tkinter import simpledialog
        fid, profil, libelle = self.l_profil_cb.etat()
        proposition = self.cb_favoris.get() if self.cb_favoris.get() in self._favoris() else \
            (self.l_profil_cb.cb_famille.get().split(",")[0] + " — " + libelle)[:60]
        nom = simpledialog.askstring(
            _("Enregistrer mes réglages"),
            _("Nom de ces réglages (par exemple « Akai S950 vers Gotek » ou « Amiga, archive complète ») :\n\n"
              "Seront enregistrés : le lecteur, l'ordinateur et le format, le dossier, le type d'image, les "
              "cases cochées et les options avancées."),
            initialvalue=proposition, parent=self.racine)
        if not nom or not nom.strip():
            return
        nom = nom.strip()
        if nom in self._favoris() and not question(self.racine, _("Remplacer ?"),
                                                    _f("Des réglages s'appellent déjà « {0} ». Les remplacer ?", nom)):
            return
        valeurs = {k: getattr(self, k).get() for k in self.CHAMPS_FAVORI if hasattr(self, k)}
        valeurs.update({"famille": fid, "profil": profil or "", "libelle": libelle, "ext": self._ext_lecture()})
        self._favoris()[nom] = valeurs
        execution.enregistrer_config(self.config)
        self._maj_liste_favoris()
        self.cb_favoris.set(nom)
        self.journaliser(_f("Réglages « {0} » enregistrés.", nom), "ok")

    def appliquer_favori(self):
        nom = self.cb_favoris.get()
        v = self._favoris().get(nom)
        if not v:
            return
        self.l_profil_cb.restaurer(v.get("famille"), v.get("profil", ""), v.get("libelle", ""))
        self._maj_profil_lecture(True)
        for k in self.CHAMPS_FAVORI:
            if k in v and hasattr(self, k):
                getattr(self, k).set(v[k])
        self._archive_auto = False
        self._preset_auto = None
        if v.get("ext") in formats.extensions_creables():
            self.l_ext_cb.set(formats.libelle_extension(v["ext"]))
            self._maj_ext_lecture()
        self._maj_apercu_nom()
        self.journaliser(_f("Réglages « {0} » appliqués : vérifiez le récapitulatif avant de lire.", nom), "info")

    def supprimer_favori(self):
        nom = self.cb_favoris.get()
        if nom not in self._favoris():
            return
        if question(self.racine, _("Supprimer ?"), _f("Supprimer les réglages « {0} » ? Aucun fichier n'est touché.", nom)):
            del self._favoris()[nom]
            execution.enregistrer_config(self.config)
            self._maj_liste_favoris()
            self.cb_favoris.set("")

    # -- Profils personnels (fichier diskdefs) -------------------------------------------
    def _charger_profils_perso(self, chemin):
        """Déclare les profils du fichier ; renvoie un texte d'état (pas de journal : appelé au démarrage)."""
        commandes.FICHIER_PROFILS_PERSO = None
        machines.definir_profils_perso([])
        if not chemin:
            return _("Aucun fichier de profils personnels.")
        try:
            noms = profils_perso.noms(chemin)
        except profils_perso.ErreurProfilsPerso as err:
            return str(err)
        if not noms:
            return _f("Le fichier « {0} » ne contient aucune définition « disk … ».", chemin)
        commandes.FICHIER_PROFILS_PERSO = chemin
        machines.definir_profils_perso(noms, chemin)
        return _f("Fichier : {0}\n{1} profil(s) : {2}", chemin, len(noms), ", ".join(noms[:12]) + (" …" if len(noms) > 12 else ""))

    def _etape_profils_perso(self, p, numero):
        c = etape(p, None, _("Profils personnels (usage avancé)"))
        explication(c, _("Pour un format que Greaseweazle ne connaît pas (DEC RX50, machine rare…), vous pouvez "
                    "écrire vos propres définitions dans un fichier texte, avec la même syntaxe que les fichiers "
                    "diskdefs*.cfg de Greaseweazle. Ses profils apparaissent alors dans une famille « Profils "
                    "personnels » des pages Lire, Écrire et Convertir. GreasED ne transmet ce fichier à gw "
                    "(option --diskdefs) que lorsque vous choisissez l'un de ses profils.")).grid(
            row=0, column=0, columnspan=2, sticky="we")
        aide_repliable(c, _("À quoi ressemble une définition ?"),
                       _("Exemple pour une disquette 80 pistes, 2 faces, 10 secteurs de 512 octets en MFM "
                         "double densité, numérotés à partir de 1 :\n\n"
                         "disk mon.format\n    cyls = 80\n    heads = 2\n    tracks * ibm.mfm\n"
                         "        secs = 10\n        bps = 512\n        id = 1\n        rate = 250\n"
                         "    end\nend\n\n"
                         "Les fichiers diskdefs*.cfg fournis avec Greaseweazle (dossier data) donnent de "
                         "nombreux modèles. Après une modification du fichier, cliquez sur « Recharger ».")).grid(
            row=1, column=0, columnspan=2, sticky="we", pady=(6, 0))
        self.lbl_perso = explication(c, self._profils_perso_message)
        self.lbl_perso.grid(row=2, column=0, columnspan=2, sticky="we", pady=(8, 0))
        f = ttk.Frame(c)
        f.grid(row=3, column=0, columnspan=2, sticky="w", pady=(8, 0))
        Bouton(f, icone="dossier", text=_("Choisir un fichier…"), command=self._choisir_profils_perso).pack(side="left")
        Bouton(f, icone="actualiser", text=_("Recharger"), command=lambda: self._appliquer_profils_perso(
            self.config.get("diskdefs_perso", ""))).pack(side="left", padx=6)
        Bouton(f, icone="supprimer", text=_("Ne plus utiliser"), command=lambda: self._appliquer_profils_perso("")).pack(side="left")

    def _choisir_profils_perso(self):
        f = filedialog.askopenfilename(parent=self.racine, title=_("Fichier de définitions de formats"),
                                       filetypes=[(_("Définitions Greaseweazle"), "*.cfg"),
                                                  (_("Tous les fichiers"), "*")])
        if f:
            self._appliquer_profils_perso(f)

    def _appliquer_profils_perso(self, chemin):
        texte = self._charger_profils_perso(chemin)
        if chemin:
            self.config["diskdefs_perso"] = chemin
        else:
            self.config.pop("diskdefs_perso", None)
        execution.enregistrer_config(self.config)
        self.lbl_perso.configure(text=texte)
        self.journaliser(_("Profils personnels : ") + texte.replace("\n", " — "),
                         "ok" if commandes.FICHIER_PROFILS_PERSO else "info")
        self._remplir_profils()

    # -- Outils de dépannage du lecteur ---------------------------------------------------
    VITESSES_TETE = [("", _("D'origine (rétablie par « Réinitialiser »)")), ("6000", _("6 ms par pas")),
                     ("12000", _("12 ms par pas")), ("20000", _("20 ms par pas (lecteurs fatigués)")),
                     ("30000", _("30 ms par pas (très lent)"))]

    def _outils_depannage(self, p, numero=4):
        c = etape(p, None, _("Outils de dépannage du lecteur"))
        explication(c, _("Tests sans écriture, pour comprendre pourquoi un lecteur ne fonctionne pas. Ils "
                    "utilisent le lecteur choisi dans « Lecteurs branchés ». Ouvrez « Journal et carte » en bas pour suivre "
                    "les essais.")).grid(row=0, column=0, columnspan=3, sticky="we", pady=(0, 6))
        # Le plus simple d'abord : un encadré « Commencez par là » pour le bilan de santé
        carte_b = tk.Frame(c, background=T.ENCART, highlightbackground=T.ENCART_BORD, highlightthickness=1)
        carte_b.grid(row=1, column=0, columnspan=3, sticky="we", pady=(2, 10))
        carte_b.columnconfigure(1, weight=1)
        tk.Label(carte_b, text=_("Commencez par là"), bg=T.ENCART, fg=ACCENT,
                 font=("TkDefaultFont", 9, "bold"), anchor="w").grid(row=0, column=0, columnspan=2, sticky="w",
                                                                     padx=12, pady=(8, 2))
        b = Bouton(carte_b, text=_("✚  Bilan de santé du lecteur"), style="Primaire.TButton",
                       command=self.bilan_lecteur, width=30)
        b.grid(row=1, column=0, sticky="nw", padx=12, pady=(2, 10))
        self.boutons_action.append(b)
        tk.Label(carte_b, text=_("Avec une disquette, sans rien écrire, environ une minute. Vérifie tout à la suite : "
                                 "le lecteur répond, la vitesse et sa régularité, le déplacement de la tête, les deux "
                                 "têtes de lecture et la protection. Résultat en vert, orange ou rouge, avec quoi "
                                 "faire en clair."), bg=T.ENCART, fg=T.ENCRE_DOUCE, justify="left", anchor="w",
                 wraplength=520).grid(row=1, column=1, sticky="we", padx=(0, 12), pady=(2, 10))
        ttk.Label(c, text=_("Outils détaillés, pour aller plus loin :"), style="Aide.TLabel").grid(
            row=2, column=0, columnspan=3, sticky="w", pady=(0, 2))
        # textes du catalogue d'outils (0.25) : les mêmes que dans Journal et aide → « Quel outil ? »
        outils = [(_("⟳  Exercer la tête"), lambda: self.exercer_tete(self.t_drive.get()),
                   catalogue_outils.outil("exercer")["aide"]),
                  (_("↔  Balayer toute la course"), self.balayer_tete, catalogue_outils.outil("balayer")["aide"]),
                  (_("⏱  Mesure longue de la vitesse"), self.mesure_longue,
                   catalogue_outils.outil("mesure_longue")["aide"]),
                  (_("◉  Disquette ou lecteur ?"), self.disquette_ou_lecteur,
                   catalogue_outils.outil("disquette_ou_lecteur")["aide"]),
                  (_("◎  Test de surface rapide"), self.test_surface, catalogue_outils.outil("surface")["aide"]),
                  (_("✎  Le lecteur écrit-il ?"), self.lecteur_ecrit_il, catalogue_outils.outil("ecrit")["aide"]),
        ]
        # Le nombre de pistes, réglage utilisé par « Balayer » et « Test de surface », passe AVANT les boutons
        # qui s'en servent : placé après, on le découvrait une fois le test lancé (24/12/2026).
        self.d_cylmax = tk.StringVar(value="79")
        f = ttk.Frame(c)
        f.grid(row=3, column=0, columnspan=3, sticky="w", pady=(2, 0))
        ttk.Label(f, text=_("Nombre de pistes du lecteur :")).pack(side="left")
        cb = ttk.Combobox(f, state="readonly", width=40, values=[
            _("80 pistes (3½\", 5¼\" haute densité)"), _("40 pistes (5¼\" double densité, 3\" Amstrad)")])
        cb.current(0)
        cb.pack(side="left", padx=(8, 0))
        cb.bind("<<ComboboxSelected>>", lambda e: self.d_cylmax.set("79" if cb.current() == 0 else "39"))
        self.d_cylmax_cb = cb
        explication(c, _("Utilisé par « Balayer » et « Test de surface ». Dans le doute, choisissez 40 pistes : "
                    "un lecteur 40 pistes poussé jusqu'à la piste 79 force contre sa butée.")).grid(
            row=4, column=0, columnspan=3, sticky="we", pady=(0, 6))
        for n, (texte, cmd, aide) in enumerate(outils, 5):
            b = Bouton(c, text=texte, command=cmd, width=30)
            b.grid(row=n, column=0, sticky="nw", pady=4, padx=(0, 12))
            self.boutons_action.append(b)
            e = explication(c, aide)
            e.grid(row=n, column=1, columnspan=2, sticky="we", pady=4)
        n = len(outils) + 5
        f = ttk.Frame(c)
        f.grid(row=n, column=0, columnspan=3, sticky="w", pady=(10, 0))
        ttk.Label(f, text=_("Vitesse de déplacement de la tête :")).pack(side="left")
        self.d_vitesse = ttk.Combobox(f, state="readonly", width=40, values=[l for _ign, l in self.VITESSES_TETE])
        self.d_vitesse.current(0)
        self.d_vitesse.pack(side="left", padx=(8, 6))
        b = Bouton(f, icone="appliquer", text=_("Appliquer"), command=self.appliquer_vitesse_tete)
        b.pack(side="left")
        self.boutons_action.append(b)
        explication(c, _("Un lecteur ancien peut manquer des pas si la tête est déplacée trop vite : la "
                    "piste 0 n'est alors pas retrouvée, ou les lectures tombent à côté. Le réglage est gardé "
                    "par l'appareil jusqu'à sa réinitialisation ou son débranchement (gw delays --step).")
                    ).grid(row=n + 1, column=0, columnspan=3, sticky="we")
        # la fiche constructeur du lecteur choisi, quand « Mes lecteurs » le connaît
        self.l_pas_fiche = ttk.Label(c, text="", style="Aide.TLabel", wraplength=900, justify="left")
        self.l_pas_fiche.grid(row=n + 2, column=0, columnspan=3, sticky="we", pady=(4, 0))
        self.t_drive.trace_add("write", lambda *a: self._maj_pas_fiche())
        self._maj_pas_fiche()
        c.columnconfigure(1, weight=1)

    def _maj_pas_fiche(self):
        if not getattr(self, "l_pas_fiche", None):
            return
        from .. import base_lecteurs
        code = self.t_drive.get()
        nom = str(self.config.get("nom_lecteur", {}).get(code) or "")
        fiche = base_lecteurs.chercher(nom, self.config.get("modeles_perso")) if nom else None
        if fiche and fiche.get("pas_ms"):
            self.l_pas_fiche.configure(text=_f(
                "Fiche constructeur de votre {0} (lecteur {1}) : {2} ms par pas au minimum. Plus lent ne gêne "
                "jamais ; plus rapide fait perdre des pas.", fiche["modele"], code, fiche["pas_ms"]))
        else:
            self.l_pas_fiche.configure(text="")

    def appliquer_vitesse_tete(self):
        if not self._gw_pret():
            return
        valeur = self.VITESSES_TETE[max(self.d_vitesse.current(), 0)][0]
        if not valeur:
            return self.reinitialiser()
        self.executer(commandes.delais(self.prefixe, int(valeur), self.var_device.get()),
                      _f('Vitesse de la tête : {0} ms par pas', int(valeur) // 1000))

    def balayer_tete(self):
        if not self._gw_pret():
            return
        self._caler_pistes_outils(self.t_drive.get())
        lecteur, fin = self.t_drive.get(), int(self.d_cylmax.get())
        etapes = [0] + [fin, 0] * 3
        self._balayage = {"etapes": etapes, "n": 0, "lecteur": lecteur}
        self._afficher_details(True)
        self.carte.mode_test(fin, (0,), _("Balayage de la tête"))
        self.journaliser(_f('Balayage de la tête du lecteur {0} : 0 → {1} → 0, trois fois.', lecteur, fin), "titre")
        self._balayage_suivant()

    def _balayage_suivant(self, code=0, sortie=""):
        b = self._balayage
        echec = bool(b["n"]) and (self._dernier_arret or code != 0 or analyse.echec_detecte(sortie))
        if b["n"] and b["etapes"][b["n"] - 1] == 0:
            self.carte.resultat_tete(not echec)
        if echec:
            self.carte.fin_test()
            if not self._dernier_arret:
                Dialogue(self.racine, _("Balayage interrompu"),
                         _("La tête n'a pas pu aller jusqu'au bout du trajet. Si l'erreur parle de piste 0, "
                         "utilisez d'abord « Exercer la tête » ; sinon, voyez le détail dans le journal."))
            return
        if b["n"] >= len(b["etapes"]):
            self.carte.fin_test()
            self.journaliser(_("✔ Balayage terminé : la tête a parcouru toute sa course."), "ok")
            return info(self.racine, _("Balayage terminé"),
                        _("La tête a parcouru toute sa course sans erreur. Si le bruit était régulier, la "
                        "mécanique de la tête est en bon état."))
        cyl = b["etapes"][b["n"]]
        b["n"] += 1
        self._aller_tete(cyl)
        self.executer(commandes.seek(self.prefixe, b["lecteur"], cyl, self.var_device.get()),
                      _f('Balayage : piste {0} ({1}/{2})', cyl, b['n'], len(b['etapes'])),
                      apres=lambda c, s_: self.racine.after(900, lambda: self._balayage_suivant(c, s_)))

    def mesure_longue(self):
        if not self._gw_pret():
            return

        self._afficher_details(True)
        self.carte.mode_test(int(self.d_cylmax.get()), (0,), _("Mesure de la vitesse"))

        def apres(code, sortie):
            self.carte.fin_test()
            niveau, texte = analyse.verdict_stabilite(sortie)
            if niveau:
                self.journaliser(texte, niveau)
                Dialogue(self.racine, _("Régularité de la rotation"), texte)
        self.executer(commandes.rpm(self.prefixe, self.t_drive.get(), 20, self.var_device.get()),
                      _("Mesure longue de la vitesse (20 tours)"), apres=apres)

    def _lire_surface(self, titre, suite, points=3):
        """Signal brut au bord, au milieu et au centre, sur les deux faces ; suite(sortie) si non arrêté."""
        import tempfile
        import shutil
        self._caler_pistes_outils(self.t_drive.get())
        fin = int(self.d_cylmax.get())
        dossier = tempfile.mkdtemp(prefix="greased-surface-")
        try:
            # lecture ciblée commune (0.25) : bord, milieu et centre seulement
            args = lecture_ciblee.commande(self.prefixe, self.t_drive.get(), os.path.join(dossier, "surface.scp"),
                                           [round(fin * k / (points - 1)) for k in range(points)],
                                           faces="0" if self._simple_face(self.t_drive.get()) else "0-1",
                                           revs="1", device=self.var_device.get())
        except commandes.ErreurParametre as err:
            shutil.rmtree(dossier, ignore_errors=True)
            return info(self.racine, _("Réglage à corriger"), str(err))

        def apres(code, sortie):
            # régularité du signal par face : distingue un enregistrement du bruit d'une tête qui ne lit rien
            regs, histos = flux.analyser(os.path.join(dossier, "surface.scp")) if code == 0 else ({}, {})
            self._dernier_signal = (regs, histos)          # pour le dessin du signal (bilan visuel)
            shutil.rmtree(dossier, ignore_errors=True)
            if regs:
                sortie = (sortie or "") + "\n" + analyse.ligne_regularites(regs) + "\n"
            if not self._dernier_arret:
                suite(sortie)
        self.executer(args, titre, apres=apres)

    def test_surface(self):
        if not self._gw_pret():
            return

        def suite(sortie):
            niveau, texte = analyse.verdict_surface(sortie, self._simple_face(self.t_drive.get()))
            self.journaliser(_("Test de surface : ") + texte.replace("\n", " "), niveau)
            Dialogue(self.racine, _("Test de surface — résultat"),
                     texte + "\n\n" + _("Ce test vérifie le matériel (les têtes de lecture), pas le contenu "
                                          "de la disquette."), hauteur=16)
        self._lire_surface(_("Test de surface rapide"), suite)

    # -- Disquette ou lecteur ? ------------------------------------------------------------
    def disquette_ou_lecteur(self):
        if not self._gw_pret():
            return
        lecteur = self.t_drive.get()
        if not question(self.racine, _("Disquette ou lecteur ?"),
                        _f("Le test se fait en deux temps, dans le lecteur {0}, sans rien écrire :\n\n"
                           "  1. la disquette qui pose problème ;\n"
                           "  2. une disquette témoin qui se lit bien (de préférence du même type, double "
                           "face et remplie).\n\n"
                           "Insérez maintenant la disquette qui pose problème.", lecteur),
                        oui=_("Commencer")):
            return

        def temoin(sortie_suspecte):
            if not question(self.racine, _("Disquette ou lecteur ?"),
                            _("Première lecture terminée.\n\nRetirez la disquette et insérez la disquette "
                              "témoin, celle qui se lit bien."), oui=_("Continuer")):
                return
            self._lire_surface(_("Disquette ou lecteur ? (2/2 : disquette témoin)"),
                               lambda sortie: bilan(sortie_suspecte, sortie))

        def bilan(sortie_suspecte, sortie_temoin):
            niveau, texte, coupable = analyse.comparer_surfaces(sortie_suspecte, sortie_temoin)
            titre = {"disquette": _("Verdict : plutôt la disquette"), "lecteur": _("Verdict : plutôt le lecteur")
                     }.get(coupable, _("Verdict : matériel en bon état"))
            self.journaliser(titre + " — " + texte.replace("\n", " "), niveau)
            Dialogue(self.racine, titre, texte + _("\n\nC'est une piste, pas un diagnostic certain : le test "
                     "compare la quantité de transitions magnétiques lues, sans décoder les secteurs."), hauteur=14)
        self._lire_surface(_("Disquette ou lecteur ? (1/2 : disquette à tester)"), temoin)

    # -- Le lecteur écrit-il ? ------------------------------------------------------------
    def lecteur_ecrit_il(self):
        """Piste 0 lue, effacée, relue : le test fait à la main le 21/12/2026 pour trouver qu'un Greaseweazle
        n'écrivait plus (deux lecteurs, deux nappes, « Verify Failure » partout dès la piste 0)."""
        import tempfile
        import shutil
        if not self._gw_pret():
            return
        lecteur, device = self.t_drive.get(), self.var_device.get()
        if not question(self.racine, _("Le lecteur écrit-il ?"),
                        _f("GreasED va lire la piste 0 de la disquette du lecteur {0}, l'effacer, puis la relire. "
                           "Si l'ancien contenu est encore là, rien n'arrive à la tête.\n\n"
                           "⚠ La piste 0 (face 0) de cette disquette sera effacée : la disquette ne sera plus "
                           "lisible. Prenez une disquette sans valeur, déjà écrite, non protégée.", lecteur),
                        oui=_("Effacer la piste 0 et tester"), danger=True):
            return
        dossier = tempfile.mkdtemp(prefix="greased-ecrit-")

        def lire(titre, suite):
            try:
                args = lecture_ciblee.commande(self.prefixe, lecteur, os.path.join(dossier, "t0.scp"), [0],
                                               faces="0", revs="1", device=device)
            except commandes.ErreurParametre as err:
                shutil.rmtree(dossier, ignore_errors=True)
                return info(self.racine, _("Réglage à corriger"), str(err))
            self.executer(args, titre, apres=lambda c, s: suite(s) if not self._dernier_arret
                          else shutil.rmtree(dossier, ignore_errors=True))

        def effacer(avant):
            if analyse.flux_par_tour(avant) is None:
                return conclure(avant, "")
            self.executer(commandes.effacer(self.prefixe, lecteur, device, False, "0", "0"),
                          _("Le lecteur écrit-il ? (2/3 : effacement de la piste 0)"),
                          apres=lambda c, s: lire(_("Le lecteur écrit-il ? (3/3 : relecture)"),
                                                  lambda apres: conclure(avant, apres))
                          if not self._dernier_arret else shutil.rmtree(dossier, ignore_errors=True))

        def conclure(avant, apres):
            shutil.rmtree(dossier, ignore_errors=True)
            niveau, texte = analyse.verdict_ecriture(avant, apres)
            self.journaliser(_("Le lecteur écrit-il ? — ") + texte.replace("\n", " "), niveau)
            Dialogue(self.racine, _("Le lecteur écrit-il ?"), texte, hauteur=14)
        lire(_("Le lecteur écrit-il ? (1/3 : lecture de la piste 0)"), effacer)

    def _caler_pistes_outils(self, code):
        """« Lecteur à 40 / 80 pistes » des outils suit la réponse déjà donnée pour ce lecteur (question
        « 40 ou 80 pistes ? ») : un bilan de santé était allé jusqu'à la piste 79 sur un lecteur 40 pistes
        (Tandon, 6/12/2026), contre sa butée."""
        choix = str(self.config.get("pistes_lecteur", {}).get(code) or "").partition("@")[0]
        fin = {"40": "39", "80": "79"}.get(choix)
        if fin and fin != self.d_cylmax.get():
            self.d_cylmax.set(fin)
            if getattr(self, "d_cylmax_cb", None) is not None:
                self.d_cylmax_cb.current(0 if fin == "79" else 1)
            self.journaliser(_f("Lecteur {0} : {1} pistes (votre réponse mémorisée) — réglage « Lecteur à » "
                                "des outils ajusté.", code, int(fin) + 1), "info")


    def effacer_disquette(self):
        if not self._gw_pret():
            return
        try:
            lecteur = self._ef_drive.get()
            args = commandes.effacer(self.prefixe, lecteur, self.var_device.get(), self.ef_hfreq.get())
        except commandes.ErreurParametre as err:
            return info(self.racine, _("Réglage à corriger"), str(err))
        recap = "\n".join([
            _("Vous allez EFFACER une disquette."),
            "",
            _f('CONSÉQUENCE : tout le contenu de la disquette du lecteur {0} sera définitivement perdu. Cette opération ne peut pas être annulée.', lecteur),
            "",
            _f('Méthode : {0}', _('haute fréquence (--hfreq)') if self.ef_hfreq.get() else _('standard')),
            "",
            _("Commande exécutée :"),
            execution.texte_commande(args),
        ])
        if question(self.racine, _("Confirmer l'effacement"), recap, oui=_("Effacer"), danger=True,
                    case=_("Oui, je veux effacer définitivement cette disquette.")):
            self.executer(args, _("Effacement de la disquette"))

    def nettoyer_tetes(self):
        if not self._gw_pret():
            return
        try:
            args = commandes.nettoyer(self.prefixe, self.t_drive.get(), self.var_device.get(),
                                      self.nt_passes.get())
        except commandes.ErreurParametre as err:
            return info(self.racine, _("Réglage à corriger"), str(err))
        recap = "\n".join([
            _f('Nettoyage des têtes du lecteur {0} : {1} passage(s).', self.t_drive.get(), self.nt_passes.get()),
            "",
            _("Vérifiez qu'une disquette de NETTOYAGE est insérée, et non une disquette de données."),
            "",
            _("Commande exécutée :"),
            execution.texte_commande(args),
        ])
        if question(self.racine, _("Nettoyer les têtes ?"), recap, oui=_("Nettoyer"),
                    case=_("Une disquette de nettoyage est bien insérée.")):
            lecteur = self.t_drive.get()
            self.executer(args, _("Nettoyage des têtes"),
                          apres=lambda code, _s, l=lecteur: self._nettoyage_fini(l, code))

    def _nettoyage_fini(self, lecteur, code):
        from .. import inventaire
        if code == 0 and inventaire.noter_nettoyage(self.config, lecteur):
            execution.enregistrer_config(self.config)
            self.journaliser(_f("Têtes du lecteur {0} nettoyées : le compteur de lectures repart de zéro.", lecteur), "ok")

    def _choisir_upd(self):
        f = filedialog.askopenfilename(parent=self.racine, title=_("Choisir le fichier de firmware"),
                                       filetypes=[(_("Firmware Greaseweazle"), "*.upd"), (_("Tous les fichiers"), "*")])
        if f:
            self.m_fichier.set(f)

    def detecter(self):
        if not self._gw_pret():
            return
        try:
            args = commandes.info(self.prefixe, self.var_device.get())
        except commandes.ErreurParametre as err:
            return info(self.racine, _("Réglage à corriger"), str(err))
        self.executer(args, _("Détection de l'appareil"), apres=self._afficher_info)

    def _afficher_info(self, code, sortie, sans_dialogue=False):
        self.tableau_info.delete(*self.tableau_info.get_children())
        lignes, absent = analyse.analyser_info(sortie)
        for lib, val in lignes:
            self.tableau_info.insert("", "end", text=lib, values=(val,))
        d = dict(lignes)
        self.appareil_txt = (_f('{0}, firmware {1}', d[_('Modèle')], d.get('Firmware', '?'))
                             if not absent and _("Modèle") in d else "")
        if not absent and _("Modèle") in d:
            self.journaliser(_f('Appareil détecté : {0}, firmware {1}, port {2}.', d[_('Modèle')], d.get('Firmware', '?'), d.get('Port', '?')), "ok")
        if absent:
            self.tableau_info.insert("", "end", text=_("Appareil"), values=(_("non trouvé"),))
            if not sans_dialogue:
                fiche = analyse.diagnostiquer(_("Cannot find the Greaseweazle device"))[0]
                info(self.racine, _("Appareil non trouvé"), analyse.texte_fiche(fiche))
        self.config["device"] = self.var_device.get().strip()

    def mesurer_rpm(self):
        if not self._gw_pret():
            return
        try:
            args = commandes.rpm(self.prefixe, self.t_drive.get(), 3, self.var_device.get())
        except commandes.ErreurParametre as err:
            return info(self.racine, _("Réglage à corriger"), str(err))
        self.executer(args, _("Mesure de la vitesse de rotation"))

    def tester_double_vitesse(self, lecteur=None, suite=None):
        """Vitesse avec la broche 2 haute puis basse (gw pin set), puis gw reset pour tout remettre.
        suite : appelée à la fin (sans fenêtre de résultat ni question de départ), pour reprendre une écriture."""
        if not self._gw_pret():
            return
        lecteur, device = lecteur or self.t_drive.get(), self.var_device.get()
        try:
            etapes = [(commandes.regler_broche(self.prefixe, 2, "H", device), _("Broche 2 haute (H)")),
                      (commandes.rpm(self.prefixe, lecteur, 3, device), _("Vitesse avec la broche 2 haute")),
                      (commandes.regler_broche(self.prefixe, 2, "L", device), _("Broche 2 basse (L)")),
                      (commandes.rpm(self.prefixe, lecteur, 3, device), _("Vitesse avec la broche 2 basse"))]
            remise = commandes.reset(self.prefixe, device)
        except commandes.ErreurParametre as err:
            return info(self.racine, _("Réglage à corriger"), str(err))
        if suite is None and not question(self.racine, _("Double vitesse ?"),
                        _f("Ce test mesure la vitesse du lecteur {0} deux fois : avec la broche 2 (signal de "
                           "densité) haute, puis basse. Rien n'est écrit sur la disquette.\n\n"
                           "À quoi ça sert : un lecteur 5¼\" haute densité tourne normalement à 300 tours/min "
                           "pour les disquettes double densité et à 360 pour les 1,2 Mo, selon ce signal. "
                           "Certains exemplaires sont réglés en vitesse fixe. Le test dit lequel, et quel "
                           "réglage « Broche 2 » choisir pour lire vos disquettes.\n\n"
                           "Insérez une disquette (n'importe laquelle), puis continuez. À la fin, "
                           "l'appareil est réinitialisé (gw reset) pour retrouver son état normal.", lecteur)):
            return
        mesures = []

        def fin(texte_erreur=None):
            def apres(code, sortie):
                if texte_erreur:
                    return Dialogue(self.racine, _("Double vitesse ?"), texte_erreur)
                niveau, texte = analyse.verdict_double_vitesse(*mesures)
                self._memoriser_double_vitesse(lecteur, *mesures)
                self.journaliser(_("Double vitesse : ") + texte.replace("\n\n", " "), niveau)
                if suite is not None:
                    return suite()
                Dialogue(self.racine, _("Double vitesse ? — résultat"), texte)
            self.executer(remise, _("Réinitialisation de l'appareil"), apres=apres)

        def suivante(i):
            args, titre = etapes[i]

            def apres(code, sortie):
                if self._dernier_arret:
                    if args[len(self.prefixe)] == "rpm":        # l'arrêt d'une mesure remet déjà l'appareil au repos
                        return Dialogue(self.racine, _("Double vitesse ?"),
                                        _("Test arrêté. L'appareil a été réinitialisé."))
                    return fin(_("Test arrêté. L'appareil a été réinitialisé."))
                if code != 0 or "Command Failed" in (sortie or ""):
                    return fin(_("Greaseweazle a refusé une étape du test (voir le journal). Un firmware "
                                 "ancien ne permet pas toujours de régler la broche 2 : une mise à jour peut "
                                 "aider."))
                if args[len(self.prefixe)] == "rpm":
                    mesures.append(analyse.vitesse_mediane(sortie or ""))
                if i + 1 < len(etapes):
                    suivante(i + 1)
                else:
                    fin()
            self.executer(args, titre, apres=apres)
        suivante(0)

    def _memoriser_double_vitesse(self, code, rpm_h, rpm_l):
        """Retenu pour ce lecteur (et ce nom) : Lire et Écrire règlent ensuite seuls la broche 2."""
        tous = self.config.setdefault("double_vitesse", {})
        fixes = self.config.setdefault("vitesse_fixe", {})
        nom = str(self.config.get("nom_lecteur", {}).get(code) or "")
        date = datetime.date.today().strftime("%d/%m/%Y")
        niveaux = analyse.niveaux_double_vitesse(rpm_h, rpm_l)
        tous.pop(code, None)
        fixes.pop(code, None)
        if niveaux:
            tous[code] = dict(niveaux, nom=nom, rpm=[round(rpm_h, 1), round(rpm_l, 1)], date=date)
        elif rpm_h and rpm_l and all(abs(r - 360) <= 11 for r in (rpm_h, rpm_l)):
            # 5¼" HD en 360 fixe : retenu pour prévenir avant d'y écrire une disquette double densité
            fixes[code] = {"rpm": 360, "nom": nom, "date": date}
        execution.enregistrer_config(self.config)
        self._afficher_lecteurs()

    def tete_zero(self):
        if not self._gw_pret():
            return
        try:
            args = commandes.seek(self.prefixe, self.t_drive.get(), 0, self.var_device.get())
        except commandes.ErreurParametre as err:
            return info(self.racine, _("Réglage à corriger"), str(err))
        self.executer(args, _("Retour de la tête au cylindre 0"))

    def reinitialiser(self):
        if not self._gw_pret():
            return
        try:
            args = commandes.reset(self.prefixe, self.var_device.get())
        except commandes.ErreurParametre as err:
            return info(self.racine, _("Réglage à corriger"), str(err))
        self.executer(args, _("Réinitialisation de l'appareil"))

    def mettre_a_jour(self, apres=None):
        if not self._gw_pret():
            return
        try:
            args = commandes.mise_a_jour(self.prefixe, self.var_device.get(), self.m_fichier.get(),
                                         self.m_tag.get(), self.m_force.get(), self.m_boot.get())
        except commandes.ErreurParametre as err:
            return info(self.racine, _("Réglage à corriger"), str(err))
        source = (self.m_fichier.get().strip() or
                  (_f('version {0} téléchargée depuis GitHub', self.m_tag.get().strip()) if self.m_tag.get().strip()
                   else _("dernière version, téléchargée depuis GitHub")))
        recap = "\n".join([
            _("Vous allez METTRE À JOUR le firmware de l'appareil Greaseweazle."),
            "",
            _f('Source du firmware : {0}', source),
            _f("Chargeur d'amorçage : {0}", _('OUI — opération à risque élevé') if self.m_boot.get() else _('non')),
            "",
            _("CONSÉQUENCES ET RISQUES :"),
            _("• Le programme interne de l'appareil sera remplacé."),
            _("• Ne débranchez pas l'appareil et ne fermez pas GreasED pendant l'opération "
            "(généralement moins d'une minute)."),
            _("• En cas d'échec, l'appareil peut rester en mode mise à jour : relancez simplement la mise à jour."),
            "",
            _("Commande exécutée :"),
            execution.texte_commande(args),
        ])
        if question(self.racine, _("Confirmer la mise à jour du firmware"), recap, oui=_("Mettre à jour"),
                    danger=True, case=_("Oui, je veux mettre à jour le firmware maintenant.")):
            self.executer(args, _("Mise à jour du firmware"), apres=apres)

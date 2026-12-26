"""Page « Journal et aide » : journal, signalement, dépannage."""

from ..langue import _, _f
import datetime
import os
import tkinter as tk
from tkinter import filedialog, ttk
from .. import VERSION, BUILD, langue, analyse, commandes, geometrie, profils_perso, execution, machines
from ..composants import ACCENT, CARTE, Bouton, CONSOLE, COULEURS, Dialogue, GLOSSAIRE, GLOSSAIRE_8_POUCES, GLOSSAIRE_INCOMPATIBLES, GLOSSAIRE_PROTECTION, explication, info, ouvrir_dossier


class JournalMixin:
    """Page « Journal et aide » : journal, signalement, dépannage."""

    # -- Onglet Journal et aide --------------------------------------------------------------
    def _onglet_journal(self):
        cadre = ttk.Frame(self.onglets, padding=(22, 14, 22, 16))
        self.onglets.add(cadre, text=_("Journal et aide"))
        ttk.Label(cadre, text=_("Journal et aide"), style="Page.TLabel").pack(anchor="w")
        explication(cadre, _("Déroulement des opérations, détails techniques à copier en cas de problème, "
                    "pistes de dépannage et explication des termes.")).pack(fill="x", pady=(2, 14))
        # « Signaler un résultat » et « Quoi de neuf ? » concernent tout GreasED, pas seulement le journal :
        # au-dessus des onglets. La barre du journal ne garde que ce qui agit sur le journal ; à sept boutons,
        # elle était coupée à 1240 px (24/12/2026).
        general = ttk.Frame(cadre)
        general.pack(fill="x", pady=(0, 10))
        Bouton(general, text=_("✉  Signaler un résultat…"), style="Primaire.TButton",
               command=self.signaler_resultat).pack(side="left")
        Bouton(general, icone="info", text=_("Quoi de neuf ?"), command=self._revoir_quoi_de_neuf).pack(
            side="left", padx=(8, 0))
        sous = ttk.Notebook(cadre)
        sous.pack(fill="both", expand=True)

        j = ttk.Frame(sous, padding=6)
        sous.add(j, text=_("Journal"))
        barre = ttk.Frame(j)
        barre.pack(fill="x", pady=(0, 6))
        Bouton(barre, icone="copier", text=_("Copier le journal"), command=self.copier_journal).pack(side="left")
        Bouton(barre, icone="copier", text=_("Copier la dernière erreur"),
                   command=self.copier_erreur).pack(side="left", padx=6)
        Bouton(barre, icone="exporter", text=_("Enregistrer…"), command=self.enregistrer_journal).pack(side="left")
        Bouton(barre, icone="supprimer", text=_("Vider"), command=self.effacer_journal).pack(side="right")
        Bouton(barre, icone="dossier", text=_("Dossier des journaux"), command=self._ouvrir_dossier_journaux).pack(
            side="right", padx=(0, 6))
        panneau = ttk.PanedWindow(j, orient="vertical")
        panneau.pack(fill="both", expand=True)
        f1 = ttk.LabelFrame(panneau, text=_("  Déroulement (en français)  "), padding=6, style="Carte.TLabelframe")
        f2 = ttk.LabelFrame(panneau, text=_("  Détails techniques : commandes exécutées et sortie brute "
                            "de Greaseweazle (non traduite)  "), padding=6, style="Carte.TLabelframe")
        panneau.add(f1, weight=3)
        panneau.add(f2, weight=2)
        self.journal = self._zone_texte(f1)
        self.brut = self._zone_texte(f2)

        d = ttk.Frame(sous, padding=6)
        sous.add(d, text=_("Dépannage"))
        explication(d, _("Après un échec, les pistes correspondant aux messages rencontrés apparaissent en "
                    "premier. Ce sont des causes possibles, pas un diagnostic certain.")).pack(fill="x", pady=(0, 6))
        self.depannage = self._zone_texte(d)
        self._afficher_depannage([])

        self._onglet_quel_outil(sous)

        g = ttk.Frame(sous, padding=6)
        sous.add(g, text=_("Comprendre les termes"))
        zone = self._zone_texte(g)
        zone.configure(state="normal")
        zone.insert("end", GLOSSAIRE + "\n" + GLOSSAIRE_PROTECTION + "\n" + GLOSSAIRE_INCOMPATIBLES
                    + "\n" + GLOSSAIRE_8_POUCES)
        zone.configure(state="disabled")

    def _onglet_quel_outil(self, sous):
        """Catalogue des outils (0.25) : par problème, ce qu'il faut lancer, où, et avec quoi."""
        from .. import outils
        from ..composants import CadreDefilant
        q = ttk.Frame(sous, padding=6)
        sous.add(q, text=_("Quel outil ?"))
        explication(q, _("Tous les outils de GreasED, rangés par problème. Cliquez sur un nom pour aller à sa "
                         "page. Aucun n'écrit sur une disquette sans vous demander de confirmer.")).pack(
            fill="x", pady=(0, 6))
        cadre = CadreDefilant(q)
        cadre.pack(fill="both", expand=True)
        z = cadre.interieur
        pages = {outils.LIRE: _("Lire une disquette"), outils.ECRIRE: _("Écrire une disquette"),
                 outils.CONVERTIR: _("Convertir une image"), outils.APPAREIL: "Greaseweazle",
                 outils.VERIFICATION: _("Vérifier l'installation"), outils.LECTEURS: _("Lecteurs")}
        ligne = 0
        for cat in outils.categories():
            liste = [o for o in outils.catalogue() if o["categorie"] == cat]
            if not liste:
                continue
            tk.Label(z, text=cat, font=("TkDefaultFont", 10, "bold"), fg=ACCENT, bg=CARTE, anchor="w").grid(
                row=ligne, column=0, columnspan=2, sticky="w", pady=(10 if ligne else 0, 2))
            ligne += 1
            for o in liste:
                lien = ttk.Label(z, text=o["nom"], style="Lien.TLabel", cursor="hand2")
                lien.grid(row=ligne, column=0, sticky="nw", padx=(12, 14), pady=2)
                lien.bind("<Button-1>", lambda e, p=o["page"]: self._choisir_page(p))
                texte = o["quand"] + "\n" + _f("Où : {0} · {1}", pages.get(o["page"], ""), outils.besoin(o))
                ttk.Label(z, text=texte, style="Aide.TLabel", justify="left", wraplength=640).grid(
                    row=ligne, column=1, sticky="w", pady=2)
                ligne += 1
        z.columnconfigure(1, weight=1)

    def _zone_texte(self, parent):
        f = ttk.Frame(parent)
        f.pack(fill="both", expand=True)
        t = tk.Text(f, wrap="word", state="disabled", font="TkFixedFont", height=8, background=CONSOLE,
                    foreground=COULEURS["info"], relief="flat", padx=12, pady=8, borderwidth=0,
                    highlightthickness=0, insertbackground="white")
        s = ttk.Scrollbar(f, command=t.yview)
        t.configure(yscrollcommand=s.set)
        t.pack(side="left", fill="both", expand=True)
        s.pack(side="right", fill="y")
        for niveau, couleur in COULEURS.items():
            t.tag_configure(niveau, foreground=couleur)
        t.tag_configure("titre", font=(self.police, 11, "bold"))
        return t

    def _ecrire(self, zone, texte, niveau="info", defiler=True):
        zone.configure(state="normal")
        zone.insert("end", texte + "\n", niveau)
        if defiler:
            zone.see("end")
        zone.configure(state="disabled")

    def journaliser(self, texte, niveau="info"):
        if getattr(self, "_muet", False):
            return
        if niveau == "erreur" and (getattr(self, "_adresses_essayees", False)):
            niveau = "info"   # recherche de lecteurs : une adresse vide qui échoue est normale
        self._ecrire(self.journal, texte, niveau)
        self._ecrire(self.mini_journal, texte, niveau)
        self._fichier_journal(texte)

    def _ouvrir_journal_fichier(self):
        """Une séance = un en-tête dans le fichier du jour (journaux/journal-AAAA-MM-JJ.txt)."""
        self._chemin_journal = None
        d = execution.dossier_journaux()
        if not d:
            return
        self._chemin_journal = os.path.join(d, f"journal-{datetime.date.today().isoformat()}.txt")
        self._fichier_journal("\n" + "=" * 70 + _f('\nSéance du {0:%d/%m/%Y à %H:%M:%S} — GreasED {1}\n', datetime.datetime.now(), VERSION + (f" ({BUILD})" if BUILD else "")) + "=" * 70)

    def _fichier_journal(self, texte):
        chemin = getattr(self, "_chemin_journal", None)
        if not chemin:
            return
        try:
            with open(chemin, "a", encoding="utf-8") as f:
                f.write(texte + "\n")
        except OSError:
            self._chemin_journal = None

    def _afficher_depannage(self, fiches):
        if getattr(self, "_sonde", False) or getattr(self, "_recherche_active", False):
            return
        z = self.depannage
        z.configure(state="normal")
        z.delete("1.0", "end")
        if fiches:
            z.insert("end", _("Pistes pour la dernière erreur\n\n"), "titre")
            for f in fiches:
                z.insert("end", analyse.texte_fiche(f) + "\n\n")
            z.insert("end", _("Autres problèmes courants\n\n"), "titre")
        for f in analyse.DEPANNAGE:
            if f not in fiches:
                z.insert("end", analyse.texte_fiche(f) + "\n\n")
        z.configure(state="disabled")

    def _texte(self, zone):
        return zone.get("1.0", "end").strip()

    def _copier(self, texte):
        self.racine.clipboard_clear()
        self.racine.clipboard_append(texte)
        self.var_statut.set(_("Copié dans le presse-papiers."))

    def copier_journal(self):
        self._copier(self._texte(self.journal) + _("\n\n--- Détails techniques ---\n") + self._texte(self.brut))

    def _taille_carte(self, selecteur, profil):
        self.carte.definir_taille(machines.taille_disquette(selecteur._fid(), selecteur._entree_courante(profil)))

    def _alertes_lecteur(self, code, profil, pas, entree=None, ecriture=False):
        """Points à vérifier d'après ce que GreasED sait du lecteur (mesuré lors de la vérification ou
        d'une lecture). Ce sont des indices, jamais un blocage : la mesure date peut-être un peu."""
        l = self.lecteurs.get(code) or {}
        alertes = self._alertes_profil_perso(profil, l.get("taille"))
        if l.get("etat") not in ("disquette", "vide"):
            return alertes
        rpm = l.get("rpm") or 0
        cyls = geometrie.GEOMETRIE_V123.get(profil, (0,))[0] if profil else 0
        if cyls and cyls <= 42 and pas != "2" and 350 <= rpm <= 370:
            alertes.append(_f("Le lecteur {0} tourne à environ 360 tours/min : c'est sans doute un lecteur "
                              "5¼\" 1,2 Mo (80 pistes). Ce format n'a que {1} pistes : réglez « Pas de tête » sur 2 "
                              "dans les options avancées, sinon la plupart des secteurs seront illisibles.", code, cyls))
        if cyls and cyls <= 42 and ecriture and 350 <= rpm <= 370:
            alertes.append(_("Écrire un format 40 pistes avec un lecteur 1,2 Mo : sa tête trace une piste plus "
                             "étroite que celle d'un lecteur 360 Ko. Pour qu'un vrai lecteur 360 Ko relise bien "
                             "la disquette, prenez une disquette neuve ou effacée en profondeur (effaceur ou "
                             "aimant puissant) : sur une disquette déjà écrite par un lecteur 360 Ko, les bords "
                             "de l'ancienne piste restent et gênent la lecture."))
        taille = l.get("taille")
        badge = (entree[3] if entree and len(entree) > 3 else "") or ""
        if taille in ("3½", "5¼") and not l.get("probable"):
            autre = "5¼" if taille == "3½" else "3½"
            if autre in badge and taille not in badge:
                alertes.append(_f("Ce format concerne des disquettes {0}\", mais le lecteur {1} a été mesuré comme "
                                  "un lecteur {2}\" ({3}). Vérifiez que vous avez choisi le bon lecteur.",
                                  _(autre), code, _(taille), l.get("date", "")))
        return alertes

    def _alertes_profil_perso(self, profil, taille):
        """Un profil écrit à la main peut demander plus que ce qu'une piste contient, ou un format
        double densité qui échoue sur une disquette HD : on le dit avant d'écrire."""
        if not profils_perso.est_perso(profil) or profils_perso.est_communaute(profil) \
                or not commandes.FICHIER_PROFILS_PERSO:
            return []
        p = profils_perso.parametres(commandes.FICHIER_PROFILS_PERSO, profils_perso.nom_gw(profil))
        alertes = []
        part = profils_perso.remplissage(p)
        if part is not None and part > 100:
            alertes.append(_f("Le profil personnel « {0} » demande {1} % de la longueur d'une piste : les "
                              "secteurs ne peuvent pas tous tenir. Vérifiez secs, bps et rate (250 pour la "
                              "double densité, 500 pour la haute densité).", profils_perso.nom_gw(profil), part))
        elif part is not None and part >= 97:
            alertes.append(_f("Le profil personnel « {0} » remplit {1} % de la piste : il reste très peu de "
                              "place entre les secteurs, et la vérification peut échouer sur un lecteur qui "
                              "tourne un peu vite.", profils_perso.nom_gw(profil), part))
        if p and p.get("rate") and p["rate"] <= 300 and taille in ("3½", None):
            alertes.append(_("Ce profil est en double densité. Dans un lecteur 3½\" 1,44 Mo, utilisez une "
                             "disquette DD (720 Ko) ou masquez le trou HD avec un adhésif : écrit sur une "
                             "disquette HD, ce format échoue souvent à la vérification."))
        return alertes

    # -- Signaler un résultat (Issue GitHub préremplie, relue par l'utilisateur) ---------------
    URL_ISSUES = "https://github.com/depecheminds/GreasED/issues/new"

    def _anonymiser(self, texte):
        """Retire le nom d'utilisateur Windows des chemins (C:\\Users\\nom → ~)."""
        import re as _re
        maison = os.path.expanduser("~")
        if maison and maison != "~":
            texte = texte.replace(maison, "~").replace(maison.replace("\\", "/"), "~")
        texte = _re.sub(r"(?i)([A-Z]:[\\/]+(?:Users|Utilisateurs|Documents and Settings)[\\/]+)[^\\/\s]+", r"\1…", texte)
        return texte

    def _texte_signalement(self):
        import platform
        op = getattr(self, "_derniere_operation", None)
        lignes = [
            _("**Machine ou instrument d'origine :** (à compléter)"),
            _("**Résultat sur la vraie machine (si testé) :** (à compléter)"),
            _("**Commentaire :** (à compléter)"),
            "",
            "---",
            f"- GreasED {VERSION} · Greaseweazle {self.version_gw or '?'} · Windows {platform.release()} · {langue.LANGUE}",
        ]
        if op:
            lignes += [
                _f("- Opération : {0} — {1}", op["titre"], _("réussie") if op["ok"] else _f("échec (code {0})", op["code"])),
                _f("- Profil : {0}", op.get("profil") or _("aucun")),
            ]
            l = self.lecteurs.get(op.get("lecteur") or "", {})
            if l:
                lignes.append(_f("- Lecteur {0} : {1}", op.get("lecteur"), self._description_lecteur(l)))
            sortie = op["sortie"].strip().splitlines()
            if len(sortie) > 60:
                sortie = sortie[:20] + ["[…]"] + sortie[-40:]
            lignes += ["", _("Commande :"), "```", op["commande"], "```", _("Sortie de Greaseweazle :"), "```"] \
                + sortie + ["```"]
        else:
            lignes.append(_("- Aucune opération pendant cette session."))
        return self._anonymiser("\n".join(lignes))

    def signaler_resultat(self):
        import urllib.parse
        import webbrowser
        op = getattr(self, "_derniere_operation", None)
        texte = self._texte_signalement()
        titre = (_f("[Retour] {0} — {1}", op.get("profil") or op["titre"], _("OK") if op["ok"] else _("échec"))
                 if op else _("[Retour] "))
        choix = Dialogue(self.racine, _("Signaler un résultat"),
                         _("Votre retour aide à améliorer GreasED, surtout pour les formats encore peu testés "
                           "(instruments de musique, machines rares).\n\n"
                           "GreasED a préparé un message avec la dernière opération : version, profil, lecteur et "
                           "sortie de Greaseweazle. Votre nom d'utilisateur est retiré des chemins. Rien n'est "
                           "envoyé automatiquement :\n"
                           "• « Ouvrir sur GitHub » ouvre une page préremplie que vous relisez, complétez et "
                           "validez vous-même (un compte GitHub gratuit est nécessaire) ;\n"
                           "• « Copier le texte » le place dans le presse-papiers pour un e-mail ou un message.\n\n"
                           "Pensez à compléter la machine d'origine et le résultat sur la vraie machine."),
                         boutons=((_("Annuler"), None), (_("Copier le texte"), "copier"),
                                  (_("Ouvrir sur GitHub"), "github"))).resultat
        if choix == "copier":
            self._copier(texte)
        elif choix == "github":
            corps = texte
            while len(urllib.parse.quote(corps)) > 6000 and "\n" in corps:
                corps = corps[:int(len(corps) * 0.8)]
            if corps != texte:
                corps += "\n[…]\n```\n" + _("(sortie raccourcie : collez le reste avec « Copier le texte » si besoin)")
            url = self.URL_ISSUES + "?" + urllib.parse.urlencode({"title": titre, "body": corps})
            webbrowser.open(url)
            self.journaliser(_("Page de signalement ouverte dans le navigateur : relisez-la avant de valider."), "info")

    def copier_erreur(self):
        if not self.derniere_erreur:
            return info(self.racine, _("Aucune erreur"), _("Aucune erreur n'a été enregistrée pendant cette session."))
        self._copier(self.derniere_erreur)

    def enregistrer_journal(self):
        f = filedialog.asksaveasfilename(parent=self.racine, title=_("Enregistrer le journal"),
                                         defaultextension=".txt", initialfile="journal-greased.txt",
                                         filetypes=[(_("Fichier texte"), "*.txt")])
        if f:
            try:
                with open(f, "w", encoding="utf-8") as h:
                    h.write(self._texte(self.journal) + _("\n\n--- Détails techniques ---\n") + self._texte(self.brut))
            except OSError as err:
                info(self.racine, _("Enregistrement impossible"), str(err))

    def _ouvrir_dossier_journaux(self):
        d = execution.dossier_journaux()
        if d:
            ouvrir_dossier(d)
        else:
            info(self.racine, _("Journaux indisponibles"), _("Aucun dossier accessible en écriture pour les journaux."))

    def effacer_journal(self):
        for z in (self.journal, self.brut, self.mini_journal):
            z.configure(state="normal")
            z.delete("1.0", "end")
            z.configure(state="disabled")

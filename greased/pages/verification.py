"""Page « Vérifier l'installation » : vérification guidée, sondes, solutions."""

from ..langue import _, _f
import os
import re
import tkinter as tk
from tkinter import ttk
from .. import inventaire, langue, analyse, commandes, execution, lecture_ciblee, schemas
from .. import theme as T
from ..composants import Bouton, ACCENT, CARTE, Dialogue, ENCRE, GRIS, aide_repliable, etape, explication, info, question, replier_auto, schema_repliable


class VerificationMixin:
    """Page « Vérifier l'installation » : vérification guidée, sondes, solutions."""

    # -- Onglet Vérifier l'installation ------------------------------------------------
    ETAPES_VERIF = [
        ("gw", _("Outils Greaseweazle (gw)"), _("Le programme gw est trouvé et répond.")),
        ("appareil", _("Appareil Greaseweazle branché"), _("L'appareil répond par USB.")),
        ("firmware", _("Firmware de l'appareil"), _("Une mise à jour est-elle signalée ?")),
        ("rotation", _("Lecteur : rotation du disque"), _("Le moteur tourne et la vitesse est correcte.")),
        ("tete", _("Lecteur : déplacement de la tête"), _("La tête revient sur la piste 0.")),
        ("lecture", _("Lecture d'une piste"), _("Une piste est lue (rien n'est écrit sur la disquette).")),
    ]
    ICONES_VERIF = {"attente": ("○", "#94a3b8"), "cours": ("◔", ACCENT), "ok": ("✔", "#16a34a"),
                    "alerte": ("!", "#d97706"), "erreur": ("✖", "#dc2626"), "saute": ("–", "#94a3b8")}

    def _onglet_verification(self):
        p = self._page(_("Vérifier l'installation"),
                       _("Contrôle, étape par étape, que tout est prêt : outils, appareil, lecteur et "
                       "disquette. Rien n'est écrit sur la disquette."))
        c = etape(p, 1, _("Préparer le test"))
        self.v_drive = tk.StringVar()
        self._selecteur_lecteur(c, 0, self.v_drive)
        self.v_disque = tk.BooleanVar(value=True)
        ttk.Checkbutton(c, text=_("Une disquette est insérée dans ce lecteur (n'importe laquelle)"),
                        variable=self.v_disque).grid(row=1, column=0, columnspan=2, sticky="w", pady=(8, 0))
        aide_repliable(c, _("Pourquoi une disquette ?"),
                       _("Sans disquette, le lecteur ne tourne pas : seuls les outils et l'appareil peuvent "
                       "être vérifiés. Avec une disquette, GreasED mesure aussi la vitesse de rotation, "
                       "teste le déplacement de la tête et lit une seule piste dans un fichier temporaire, "
                       "aussitôt supprimé. La disquette n'est jamais modifiée : vous pouvez utiliser "
                       "n'importe laquelle, même sans valeur.")).grid(row=2, column=0, columnspan=2,
                                                                      sticky="we", pady=(4, 0))
        schema_repliable(c, _("Comment brancher le lecteur ? (schéma)")).grid(
            row=3, column=0, columnspan=2, sticky="we", pady=(4, 0))
        c = etape(p, 2, _("Contrôles"))
        self.verif_lignes = {}
        for n, (cle, titre, aide) in enumerate(self.ETAPES_VERIF):
            icone = tk.Label(c, text="○", font=(self.police, 14, "bold"), fg="#94a3b8", bg=CARTE, width=2)
            icone.grid(row=n * 2, column=0, rowspan=2, sticky="n", padx=(0, 8), pady=(6, 0))
            ttk.Label(c, text=titre, font=(self.police, 10, "bold")).grid(row=n * 2, column=1, sticky="w",
                                                                            pady=(6, 0))
            detail = explication(c, aide)
            detail.grid(row=n * 2 + 1, column=1, sticky="we")
            self.verif_lignes[cle] = (icone, detail, aide)
        c.columnconfigure(1, weight=1)
        self.verif_page = p
        self.verif_solutions = None
        boutons, self.verif_bilan = self._cd_courant.pied()
        self.verif_bilan.configure(text=_("Branchez l'appareil, insérez une disquette, puis lancez la vérification."),
                                   font=(self.police, 10, "bold"))
        b = Bouton(boutons, icone="verifier", text=_("Lancer la vérification  →"), style="Primaire.TButton",
                       command=self.lancer_verification)
        b.pack(side="right")
        self.boutons_action.append(b)

    SOLUTIONS = {
        "appareil": (_("L'appareil Greaseweazle ne répond pas"), [
            _("Utilisez un câble USB qui transporte les données : certains câbles ne servent qu'à la charge."),
            _("Branchez l'appareil directement sur l'ordinateur, sans concentrateur USB, et essayez un autre port."),
            _("Windows : ouvrez le Gestionnaire de périphériques ; l'appareil doit apparaître dans « Ports (COM et LPT) »."),
            _("Fermez tout autre logiciel qui pourrait utiliser le port (autre fenêtre de GreasED, terminal série…)."),
            _("Linux : installez la règle udev indiquée dans le wiki Greaseweazle."),
        ], False),
        "rotation": (_("Le disque ne tourne pas, ou aucun signal d'index"), [
            _("La disquette est-elle bien enfoncée ? En 5¼\", le levier est-il fermé ?"),
            _("Le lecteur est-il alimenté ? Un lecteur 3½\" a besoin du 5 V, un 5¼\" du 5 V et du 12 V "
            "(connecteur Molex ou petit connecteur Berg)."),
            _("Le lecteur est-il sur le bon connecteur ? Avec une nappe à torsade : A en bout de nappe, après la "
            "torsade ; B au connecteur du milieu (voir le schéma)."),
            _("La nappe est-elle dans le bon sens ? Le fil rouge (broche 1) doit être du même côté que la broche 1 "
            "sur le Greaseweazle et sur le lecteur."),
            _("Lecteur ancien avec cavaliers DS0-DS3 : sur une nappe PC à torsade, il doit être réglé sur DS1."),
            _("Lecteur Amiga, Mac, ou nappe sans torsade : choisissez « 0 » ou « 1 » au lieu de A / B."),
        ], True),
        # la tête obéit : l'alimentation, le câble et l'adresse ne sont pas les premiers suspects (YD-380B, 18/12/2026)
        "index": (_("La tête répond, mais aucun trou d'index n'est détecté"), [
            _("Une disquette est-elle dans le lecteur ? Sans disquette, il n'y a pas d'index : c'est normal."),
            _("Est-elle bien enfoncée, étiquette vers le haut ? En 5¼\", le levier est-il fermé ?"),
            _("Sinon, il faut savoir si le disque tourne : cliquez sur le bouton ci-dessous et regardez le lecteur."),
        ], False),
        "tete": (_("La tête ne revient pas sur la piste 0"), [
            _("D'abord, le plus simple : débranchez le câble USB du Greaseweazle et l'alimentation du lecteur, "
            "attendez cinq secondes, rebranchez (alimentation puis USB) et relancez la vérification. Après des "
            "manipulations ou un changement de lecteur, cela suffit souvent."),
            _("Vérifiez le connecteur, le sens de la nappe (fil rouge = broche 1) et l'alimentation du lecteur. "
            "Un seul lecteur sur la nappe pendant les tests."),
            _("Écoutez (ou regardez, sans disquette) pendant la vérification : la tête doit bouger avec de "
            "petits « tic-tic ». Si elle ne bouge pas, la mécanique est sans doute grippée : lecteur "
            "débranché, faites-la glisser doucement à la main, nettoyez le rail et la vis à l'alcool "
            "isopropylique puis remettez une trace de graisse légère (pas de WD-40)."),
            _("Si la tête bouge mais que l'erreur persiste, c'est le capteur de piste 0 qui ne répond pas : "
            "dépoussiérez la petite fourche optique située côté piste 0 (soufflette, coton-tige sec)."),
            _("Vérifiez l'alimentation : un bloc trop faible peut faire tourner le disque mais pas déplacer la "
            "tête. Utilisez une alimentation d'au moins 1 A."),
            _("Si rien n'y fait, essayez les boutons ci-dessous : exercer la tête (dix essais lents), puis "
            "ralentir son déplacement."),
        ], True),
        "lecture": (_("La piste n'a pas pu être lue"), [
            _("Essayez une autre disquette, en bon état."),
            _("Nettoyez les têtes du lecteur (page Lecteurs → Nettoyer les têtes)."),
            _("Vérifiez que le lecteur correspond au type de disquette (3½\" ou 5¼\")."),
        ], False),
    }

    def _afficher_support_verif(self, sup):
        c = ttk.LabelFrame(self.verif_page, text=_("  ·  Disquette insérée  "), padding=(14, 8, 14, 10),
                           style="Carte.TLabelframe")
        c.pack(fill="x", pady=(0, 10))
        self.verif_support_carte = c
        schemas.BadgeDisquette(c, sup["taille"], sup["densite"], fond=CARTE, cote=64).pack(side="left", padx=(0, 14))
        col = ttk.Frame(c)
        col.pack(side="left", fill="x", expand=True)
        ttk.Label(col, text=(lambda t: t[:1].upper() + t[1:])(analyse.texte_support(sup)), font=(self.police, 11, "bold")).pack(anchor="w")
        d = explication(col, _f('Mesuré sur la piste 0 : {0} transitions magnétiques par milliseconde (environ 200 pour une double densité, 400 pour une haute densité). Taille : {1}.', round(sup['flux_ms']), sup['raison']))
        d.pack(fill="x", anchor="w")

    def _afficher_solutions(self):
        if getattr(self, "verif_support_carte", None) is not None:
            self.verif_support_carte.destroy()
            self.verif_support_carte = None
        if self.verif_solutions is not None:
            self.verif_solutions.destroy()
            self.verif_solutions = None
        problemes = [k for k in ("appareil", "rotation", "tete", "lecture")
                     if self._verif_etats.get(k) == "erreur"]
        autre = getattr(self, "_verif_autre_lecteur", None)
        firmware = getattr(self, "_verif_firmware_dispo", None)
        sup = getattr(self, "_verif_support", None)
        if sup:
            self._afficher_support_verif(sup)
        if not problemes and not autre and not firmware:
            return
        titre = _("Mise à jour disponible") if firmware and not problemes and not autre else _("Solutions à vérifier")
        c = ttk.LabelFrame(self.verif_page, text=f"  3  ·  {titre}  ", padding=(14, 8, 14, 10),
                           style="Carte.TLabelframe")
        c.pack(fill="x", pady=(0, 10))
        self.verif_solutions = c
        if autre:
            boite = tk.Frame(c, background=T.ENCART, highlightthickness=1, highlightbackground=T.ENCART_BORD)
            boite.pack(fill="x", pady=(0, 10))
            tk.Label(boite, text=_f('✔ Votre lecteur répond en « {0} », pas en « {1} ».', autre, self._verif_lecteur_demande),
                     bg=T.ENCART, fg=T.ACCENT, font=(self.police, 10, "bold"), anchor="w").pack(
                fill="x", padx=12, pady=(10, 2))
            explication_txt = (_("Il est branché sur l'autre connecteur de la nappe. Deux solutions : déplacez-le "
                               "sur le connecteur ") + (_("en bout de nappe, après la torsade") if autre == "B" else
                                                       _("du milieu")) + _f(', ou choisissez simplement le lecteur « {0} » dans GreasED.', autre))
            tk.Label(boite, text=explication_txt, bg=T.ENCART, fg=ENCRE, anchor="w", justify="left",
                     wraplength=700).pack(fill="x", padx=12)
            ttk.Button(boite, text=_f('Utiliser le lecteur {0} dans toutes les pages', autre),
                       style="Primaire.TButton",
                       command=lambda: (self.utiliser_lecteur(autre), self.lancer_verification())).pack(
                anchor="w", padx=12, pady=(8, 12))
        if firmware:
            boite = tk.Frame(c, background="#fffbeb", highlightthickness=1, highlightbackground="#fde68a")
            boite.pack(fill="x", pady=(0, 10))
            tk.Label(boite, text=_f('Nouveau firmware disponible : version {0}', firmware), bg="#fffbeb", fg="#92400e",
                     font=(self.police, 10, "bold"), anchor="w").pack(fill="x", padx=12, pady=(10, 2))
            tk.Label(boite, text=_("Facultatif : l'appareil fonctionne avec son firmware actuel. La mise à jour "
                     "apporte des corrections et améliorations. Elle prend moins d'une minute ; ne débranchez "
                     "pas l'appareil pendant l'opération. Une connexion Internet est nécessaire (téléchargement "
                     "depuis GitHub)."), bg="#fffbeb", fg=ENCRE, anchor="w", justify="left",
                     wraplength=700).pack(fill="x", padx=12)
            ttk.Button(boite, text=_f('Mettre à jour le firmware vers la version {0}…', firmware),
                       style="Danger.TButton", command=self._verif_mise_a_jour).pack(
                anchor="w", padx=12, pady=(8, 12))
        schema = False
        if "rotation" in problemes and self._verif_etats.get("tete") in ("ok", "alerte") and self._verif_rpm is None:
            problemes[problemes.index("rotation")] = "index"
        for cle in problemes:
            titre, conseils, avec_schema = self.SOLUTIONS[cle]
            ttk.Label(c, text=titre, font=(self.police, 10, "bold"), foreground="#b91c1c").pack(
                anchor="w", pady=(4, 2))
            for n, conseil in enumerate(conseils, 1):
                l = ttk.Label(c, text=f"  {n}.  {conseil}", justify="left", foreground=ENCRE)
                l.pack(fill="x", anchor="w")
                replier_auto(l)
            schema = schema or avec_schema
            if cle == "index":
                Bouton(c, icone="verifier", text=_("Le disque tourne-t-il ?"), command=self.tester_rotation).pack(
                    anchor="w", pady=(6, 2))
            if cle == "tete":
                b = ttk.Frame(c)
                b.pack(anchor="w", pady=(6, 2))
                Bouton(b, text=_("↺  Réinitialiser l'appareil et revérifier"),
                           command=self._verif_reset).pack(side="left")
                Bouton(b, text=_("🐢  Ralentir la tête (20 ms par pas) et revérifier"),
                           command=self._verif_ralentir).pack(side="left", padx=(6, 0))
                b2 = ttk.Frame(c)
                b2.pack(anchor="w", pady=(0, 2))
                Bouton(b2, text=_("⟳  Exercer la tête (10 essais lents)"),
                           command=self.exercer_tete).pack(side="left")
                explication(c, _("Le ralentissement est gardé par l'appareil jusqu'à sa réinitialisation ou "
                            "son débranchement (commande gw delays --step 20000).")).pack(fill="x", anchor="w")
        if schema or autre:
            ttk.Label(c, text=_("Schéma de branchement"), font=(self.police, 10, "bold")).pack(anchor="w", pady=(10, 4))
            schemas.SchemaNappe(c, lecteur_actif=autre or self._verif_lecteur_demande).pack(anchor="w")
        Bouton(c, icone="verifier", text=_("Relancer la vérification"), command=self.lancer_verification).pack(anchor="w", pady=(10, 0))
        self.racine.after(200, self._defiler_vers_solutions)
        self.racine.after(600, self._defiler_vers_solutions)

    def tester_rotation(self):
        """Pas d'index alors que la tête répond : on fait tourner le moteur et l'utilisateur dit ce qu'il voit."""
        if not self._gw_pret():
            return
        code = getattr(self, "_verif_lecteur", None) or self.v_drive.get()
        if not question(self.racine, _("Le disque tourne-t-il ?"), _f(
                "GreasED va faire tourner le moteur du lecteur {0} quelques secondes.\n\n"
                "Laissez la disquette dans le lecteur, levier fermé, et regardez le moyeu au centre du disque (ou "
                "la poulie, si le capot est ouvert). Ne touchez à rien pendant que ça tourne.", code),
                oui=_("Faire tourner")):
            return
        self._silencieux = True
        self.executer(commandes.rpm(self.prefixe, code, 3, self.var_device.get()),
                      _("Le disque tourne-t-il ?"), apres=self._tester_rotation_suite)

    def _tester_rotation_suite(self, code, sortie):
        self._silencieux = False
        if self._dernier_arret:
            return
        if analyse.vitesse_mediane(sortie) is not None:
            self.journaliser(_("Cette fois, l'index est détecté. S'il disparaît encore sans que vous touchiez à "
                               "rien, pensez à un faux contact ou à un capteur d'index fatigué."), "alerte")
            return self.racine.after(300, self._relancer_verification_quand_libre)
        rep = Dialogue(self.racine, _("Le disque tourne-t-il ?"),
                       _("Toujours aucun trou d'index. Avez-vous vu le disque tourner ?"),
                       boutons=((_("Je ne sais pas"), "?"), (_("Non"), "non"), (_("Oui, il tournait"), "oui"))).resultat
        if not rep:
            return
        texte = analyse.conseil_sans_index(rep)
        self.journaliser({"oui": _("Pas d'index : le disque tourne."), "non": _("Pas d'index : le disque ne tourne pas.")}
                         .get(rep, _("Pas d'index : rotation non observée.")), "alerte")
        info(self.racine, _("Pas d'index : où chercher"), texte)

    def exercer_tete(self, lecteur=None):
        """Dix demandes lentes de retour en piste 0, pour dégripper la tête et observer le lecteur."""
        if not self._gw_pret():
            return
        lecteur = lecteur or getattr(self, "_verif_lecteur", None) or self.v_drive.get()
        if not question(self.racine, _("Exercer la tête"),
                        _f("GreasED va demander dix fois au lecteur {0} de ramener sa tête en piste 0, lentement (30 ms par pas). Chaque demande envoie jusqu'à plusieurs dizaines d'impulsions au moteur de la tête.\n\nSans danger pour le lecteur et sans disquette. Si le capot est ouvert, regardez le chariot de la tête et écoutez : un « tic-tic » ou un léger mouvement montre que le moteur reçoit bien les ordres.\n\nLancer les dix essais ?", lecteur)):
            return
        self._exo = {"lecteur": lecteur, "n": 0, "total": 10, "pas_avant": getattr(self, "_pas_us", 3000)}
        self._silencieux = self._sonde = True
        self._afficher_details(True)
        self.carte.mode_test(79, (0,), _("Exercice de la tête"))
        self.journaliser(_f('Exercice de la tête du lecteur {0} : 10 essais lents.', lecteur), "titre")
        self.executer(commandes.delais(self.prefixe, 30000, self.var_device.get()),
                      _("Ralentissement du déplacement de la tête"), apres=lambda c, s: self._exo_suivant())

    def _exo_suivant(self):
        e = self._exo
        if self._dernier_arret or e["n"] >= e["total"]:
            return self._exo_fin(False)
        e["n"] += 1
        if self.carte.test is not None:
            # Position de départ inconnue : on la dessine à mi-course, puis la demande de retour en 0.
            self.carte.test["piste"] = 40.0
            self._aller_tete(0)
        self.executer(commandes.seek(self.prefixe, e["lecteur"], 0, self.var_device.get()),
                      _f('Exercice de la tête : essai {0}/{1}', e['n'], e['total']), apres=self._exo_resultat)

    def _exo_resultat(self, code, sortie):
        ok = code == 0 and not analyse.echec_detecte(sortie)
        self.carte.resultat_tete(ok)
        if ok:
            return self._exo_fin(True)
        self.racine.after(400, self._exo_suivant)

    def _exo_fin(self, reussi):
        self._silencieux = self._sonde = False
        self.carte.fin_test()
        e = self._exo
        if reussi:
            self.journaliser(_f("✔ La tête a retrouvé la piste 0 à l'essai {0}.", e['n']), "ok")
            texte = (_f("La tête du lecteur {0} a retrouvé la piste 0 à l'essai {1}. Relancez la vérification : si elle passe, faites encore quelques lectures pour confirmer que le défaut ne revient pas.", e['lecteur'], e['n']))
        else:
            self.journaliser(_f('✖ Aucun retour en piste 0 après {0} essai(s).', e['n']), "erreur")
            texte = (_("Aucun des essais n'a ramené la tête en piste 0.\n\n"
                     "• Vous avez vu ou entendu la tête bouger : le moteur fonctionne. Le capteur de piste 0 "
                     "ne détecte pas la tête (à dépoussiérer, ou mal positionné), ou la tête bute avant "
                     "d'arriver jusqu'à lui.\n\n"
                     "• Rien n'a bougé, aucun bruit : les impulsions n'atteignent pas le moteur. Vérifiez la "
                     "petite nappe ou le connecteur qui relie le moteur de la tête à la carte du lecteur. "
                     "S'il est bien en place, l'électronique du lecteur est probablement en cause.\n\n"
                     "Le ralentissement reste actif jusqu'à « Réinitialiser » ou au débranchement de "
                     "l'appareil."))
        if reussi and e["pas_avant"] != 30000:
            # la tête répond : on rend à l'appareil sa vitesse de pas d'avant, sinon toutes les
            # opérations suivantes resteraient dix fois plus lentes jusqu'au débranchement
            return self.executer(commandes.delais(self.prefixe, e["pas_avant"], self.var_device.get()),
                                 _("Retour à la vitesse normale de la tête"),
                                 apres=lambda c, s_: Dialogue(self.racine, _("Exercice de la tête — résultat"),
                                                              texte, hauteur=14))
        Dialogue(self.racine, _("Exercice de la tête — résultat"), texte, hauteur=14)

    def _verif_reset(self):
        if not self._gw_pret():
            return
        self.executer(commandes.reset(self.prefixe, self.var_device.get()), _("Réinitialisation de l'appareil"),
                      apres=lambda c, s: self.racine.after(300, self.lancer_verification))

    def _verif_ralentir(self):
        if not self._gw_pret():
            return
        self.executer(commandes.delais(self.prefixe, 20000, self.var_device.get()),
                      _("Ralentissement du déplacement de la tête"),
                      apres=lambda c, s: self.racine.after(300, self.lancer_verification))

    def _defiler_vers_solutions(self):
        self.racine.update_idletasks()
        canvas = self.verif_page.master
        canvas.configure(scrollregion=canvas.bbox("all"))
        hauteur = max(self.verif_page.winfo_reqheight(), 1)
        if self.verif_solutions is None:
            return canvas.yview_moveto(1.0)
        canvas.yview_moveto(max(self.verif_solutions.winfo_y() - 20, 0) / hauteur)

    def _verif_mise_a_jour(self):
        """Mise à jour depuis la page de vérification, puis nouvelle vérification."""
        def apres(code, sortie):
            if not self._dernier_echec:
                self.journaliser(_("Firmware mis à jour : nouvelle vérification."), "ok")
                self.racine.after(1500, self.lancer_verification)
        self.mettre_a_jour(apres=apres)

    def _verif(self, cle, etat, texte=None):
        icone, detail, aide = self.verif_lignes[cle]
        sym, coul = self.ICONES_VERIF[etat]
        icone.configure(text=sym, fg=coul)
        detail.configure(text=texte if texte is not None else aide,
                         foreground={"erreur": "#b91c1c", "alerte": "#9a3412"}.get(etat, GRIS))
        self._verif_etats[cle] = etat

    def lancer_verification(self):
        if self.execution is not None:
            return info(self.racine, _("Opération en cours"), _("Attendez la fin de l'opération en cours."))
        self._verif_etats = {}
        self._verif_autre_lecteur = None
        self._verif_bascule = None
        self._verif_firmware_dispo = None
        self._verif_lent = None
        self._verif_tete_reset = False
        self._verif_support = None
        self._verif_rpm = None
        self._verif_index_double = False
        self._verif_lecteur_demande = self.v_drive.get()
        self._sondes_reessayees = set()
        self._verif_lecteur = self.v_drive.get()
        # vitesses d'avant, pour remarquer qu'un autre lecteur a pris la place (Tandon à la place du Toshiba).
        # Pas à la nouvelle vérification automatique : la première venait de mesurer le nouveau lecteur, et la
        # question « Est-ce toujours le … ? » ne venait jamais (Toshiba en 0 resté « Texas Peripherals », 13/12/2026).
        if not getattr(self, "_reverification", False) or not getattr(self, "_verif_rpm_avant", None):
            self._verif_rpm_avant = {c: l.get("rpm") for c, l in self.lecteurs.items() if l.get("rpm")}
        if self.verif_solutions is not None:
            self.verif_solutions.destroy()
            self.verif_solutions = None
        for cle, _ign, _ign in self.ETAPES_VERIF:
            self._verif(cle, "attente")
        self.verif_bilan.configure(text=_("Vérification en cours…"), fg=ACCENT)
        self._silencieux = True
        if self.prefixe is None:
            self._verif("gw", "erreur", _("Greaseweazle (gw) est introuvable. ") +
                        _("Utilisez « Choisir gw… » en haut à droite ; voir aussi la page Appareil Greaseweazle."))
            return self._fin_verif()
        self._verif("gw", "ok", _f('Greaseweazle {0} trouvé et opérationnel.', self.version_gw or '?'))
        self._verif("appareil", "cours", _("Interrogation de l'appareil…"))
        try:
            args = commandes.info(self.prefixe, self.var_device.get())
        except commandes.ErreurParametre as err:
            self._verif("appareil", "erreur", str(err))
            return self._fin_verif()
        self.executer(args, _("Vérification : appareil"), apres=self._verif_apres_info)

    def _verif_apres_info(self, code, sortie):
        lignes, absent = analyse.analyser_info(sortie)
        d = dict(lignes)
        self._afficher_info(code, sortie, sans_dialogue=True)
        if absent or _("Modèle") not in d:
            self._verif("appareil", "erreur", _("Appareil non trouvé. Voir « 3 · Solutions à vérifier »."))
            for cle in ("firmware", "rotation", "tete", "lecture"):
                self._verif(cle, "saute", _("Non testé : l'appareil ne répond pas."))
            return self._fin_verif()
        self._verif("appareil", "ok", _f('{0} — port {1}, firmware {2}.', d[_('Modèle')], d.get('Port', '?'), d.get('Firmware', '?')))
        m = re.search(r"New firmware version ([\d.]+) is available", sortie)
        self._verif_firmware_dispo = m.group(1) if m else None
        if m:
            self._verif("firmware", "alerte", _f('La version {0} est disponible (installée : {1}). Bouton de mise à jour en section 3, plus bas.', m.group(1), d.get('Firmware', '?')))
        else:
            self._verif("firmware", "ok", _f('Firmware {0} : aucune mise à jour signalée (la vérification en ligne peut être bloquée par un pare-feu).', d.get('Firmware', '?')))
        if not self.v_disque.get():
            for cle in ("rotation", "tete", "lecture"):
                self._verif(cle, "saute", _("Non testé : aucune disquette indiquée comme insérée."))
            return self._fin_verif()
        self._verif("rotation", "cours", _("Mesure de la vitesse (3 tours)…"))
        try:
            args = commandes.rpm(self.prefixe, self._verif_lecteur, 3, self.var_device.get())
        except commandes.ErreurParametre as err:
            self._verif("rotation", "erreur", str(err))
            return self._fin_verif()
        self.executer(args, _("Vérification : rotation"), apres=self._verif_apres_rpm)

    # « 0 » muet : le plus souvent, un lecteur PC a pris sa place (12/12/2026, Toshiba en 0 remplacé par un TEAC) ;
    # sur une nappe droite il répond en B comme en 1 : B d'abord, pour garder ses réglages de « Mes lecteurs ».
    AUTRE_LECTEUR = {"A": "B", "B": "A", "0": "B", "1": "0"}

    def _verif_apres_rpm(self, code, sortie):
        rpm = analyse.vitesse_mediane(sortie)
        autre = self.AUTRE_LECTEUR.get(self._verif_lecteur)
        if rpm is None and autre and self._verif_lecteur == self._verif_lecteur_demande:
            self._verif("rotation", "cours", _f("Pas de réponse en « {0} » : essai du lecteur « {1} », au cas où il serait branché sur l'autre connecteur…", self._verif_lecteur, autre))
            try:
                args = commandes.rpm(self.prefixe, autre, 3, self.var_device.get())
            except commandes.ErreurParametre:
                args = None
            if args:
                self._verif_essai = autre
                return self.executer(args, _f('Vérification : essai du lecteur {0}', autre),
                                     apres=self._verif_apres_rpm_autre)
        self._verif_apres_rpm_final(rpm, sortie)

    def _verif_apres_rpm_autre(self, code, sortie):
        rpm = analyse.vitesse_mediane(sortie)
        if rpm is not None:
            self._verif_rpm = rpm
            # l'adresse demandée n'a rien donné, disquette pourtant insérée : la noter vide, pour que GreasED
            # passe tout seul au lecteur trouvé (sinon il restait réglé sur « 0 », 12/12/2026)
            self._noter_lecteur(self._verif_lecteur_demande, "absent")
            self._verif_autre_lecteur = self._verif_essai
            self._verif_lecteur = self._verif_essai
            niveau, texte = analyse.verdict_vitesse(rpm)
            self._verif("rotation", "alerte",
                        _f('Le lecteur ne répond pas en « {0} » mais répond en « {1} » : {2} Voir « 3 · Solutions à vérifier ».', self._verif_lecteur_demande, self._verif_essai, texte))
            self._rotation_ok = True
            return self._verif_suite_tete()
        self._verif_apres_rpm_final(None, sortie)

    def _verif_apres_rpm_final(self, rpm, sortie):
        if rpm is None:
            fiches = analyse.diagnostiquer(sortie)
            cause = fiches[0]["titre"] if fiches else _("aucune mesure obtenue")
            essai = self.AUTRE_LECTEUR.get(self._verif_lecteur_demande)
            self._verif("rotation", "erreur", _f('Échec : {0}.', cause) +
                        (_f(' Le lecteur « {0} » a aussi été essayé, sans réponse.', essai) if essai else "") +
                        _(" Voir « 3 · Solutions à vérifier »."))
            self._rotation_ok = False
        elif not analyse.vitesse_plausible(rpm):
            self._verif("rotation", "erreur", analyse.texte_index_parasite(rpm))
            self._rotation_ok = False
            self._verif_rpm = rpm           # noté comme « index anormal » par _noter_lecteur
        elif analyse.index_double_probable(sortie):
            self._verif("rotation", "erreur", analyse.texte_index_double(rpm))
            self._verif_index_double = True
            self._rotation_ok = False
            self._verif_rpm = rpm           # noté comme « index anormal » par _noter_lecteur
        else:
            niveau, texte = analyse.verdict_vitesse(rpm)
            self._verif("rotation", niveau, texte)
            self._rotation_ok = True
            self._verif_rpm = rpm
        self._verif_suite_tete()

    def _verif_suite_tete(self):
        self._verif("tete", "cours", _("Retour de la tête sur la piste 0…"))
        try:
            args = commandes.seek(self.prefixe, self._verif_lecteur, 0, self.var_device.get())
        except commandes.ErreurParametre as err:
            self._verif("tete", "erreur", str(err))
            return self._fin_verif()
        self.executer(args, _("Vérification : tête de lecture"), apres=self._verif_apres_seek)

    def _verif_apres_seek(self, code, sortie):
        lent = getattr(self, "_verif_lent", None)
        if code == 0 and not analyse.echec_detecte(sortie) and lent:
            self._verif("tete", "alerte", _f("La tête revient en piste 0 seulement en la ralentissant ({0} ms par pas). Ce réglage reste actif jusqu'au débranchement du Greaseweazle ; si l'échec revient, débranchez et rebranchez d'abord la carte.", lent // 1000))
            self.journaliser(_f("La tête fonctionne à {0} ms par pas (réglage conservé jusqu'au débranchement).", lent // 1000), "alerte")
            self._verif_lent = None
            return self._verif_apres_seek_suite()
        if (code != 0 or analyse.echec_detecte(sortie)) and re.search(r"Track ?0", sortie):
            if not self._verif_tete_reset and not lent:
                # Lecteur éteint, rallumé ou échangé : la carte garde l'ancienne position de la tête. Une
                # réinitialisation suffit souvent ; ralentir d'abord faisait perdre du temps (18/12/2026).
                self._verif_tete_reset = True
                self._verif("tete", "cours", _("Pas de retour en piste 0 : réinitialisation de la carte, puis nouvel essai…"))
                return self.executer(commandes.reset(self.prefixe, self.var_device.get()),
                                     _("Vérification : réinitialisation avant un nouvel essai"),
                                     apres=lambda c, s: self.executer(
                                         commandes.seek(self.prefixe, self._verif_lecteur, 0, self.var_device.get()),
                                         _("Vérification : tête de lecture (après réinitialisation)"),
                                         apres=self._verif_apres_seek))
            suivants = [v for v in (12000, 20000) if not lent or v > lent]
            if suivants:
                v = suivants[0]
                self._verif_lent = v
                self._verif("tete", "cours", _f('Pas de retour en piste 0 : nouvel essai en ralentissant la tête ({0} ms par pas)…', v // 1000))
                return self.executer(commandes.delais(self.prefixe, v, self.var_device.get()),
                                     _f('Vérification : ralentissement de la tête ({0} ms)', v // 1000),
                                     apres=lambda c, s: self.executer(
                                         commandes.seek(self.prefixe, self._verif_lecteur, 0, self.var_device.get()),
                                         _("Vérification : tête de lecture (plus lente)"), apres=self._verif_apres_seek))
        if lent:
            self._verif_lent = None
            self.executer(commandes.reset(self.prefixe, self.var_device.get()),
                          _("Vérification : retour aux réglages d'origine"),
                          apres=lambda c, s, so=sortie: self._verif_apres_seek_echec(so, ralenti=True))
            return
        if code != 0 or analyse.echec_detecte(sortie):
            return self._verif_apres_seek_echec(sortie)
        self._verif("tete", "ok", _("La tête se déplace et le capteur de piste 0 répond."))
        self._verif_apres_seek_suite()

    def _verif_apres_seek_echec(self, sortie, ralenti=False):
        fiches = analyse.diagnostiquer(sortie)
        self._verif("tete", "erreur", _("Échec : ") + (fiches[0]["titre"] if fiches else _("la tête ne répond pas")) +
                    (_(", même en ralentissant la tête") if ralenti else "") +
                    _(". Voir « 3 · Solutions à vérifier » : commencez par débrancher et rebrancher le Greaseweazle."))
        self._verif_apres_seek_suite()

    def _verif_apres_seek_suite(self):
        if self._verif_etats.get("tete") == "erreur":
            self._verif("lecture", "saute", _("Non testé : sans retour en piste 0, aucune lecture n'est possible."))
            return self._fin_verif()
        if not getattr(self, "_rotation_ok", False):
            self._verif("lecture", "saute", _("Non testé : aucun trou d'index détecté (disquette insérée, levier fermé ?)."))
            return self._fin_verif()
        import tempfile
        self._verif_temp = tempfile.mkdtemp(prefix="greased-test-")
        fichier = os.path.join(self._verif_temp, "test.scp")
        self._verif("lecture", "cours", _("Lecture de la piste 0, face 0…"))
        try:
            args = lecture_ciblee.commande(self.prefixe, self._verif_lecteur, fichier, [0], faces="0", revs="1",
                                           device=self.var_device.get())
        except commandes.ErreurParametre as err:
            self._verif("lecture", "erreur", str(err))
            return self._fin_verif()
        self.executer(args, _("Vérification : lecture d'une piste"), apres=self._verif_apres_lecture)

    def _verif_apres_lecture(self, code, sortie):
        import shutil
        piste = None
        for ligne in sortie.splitlines():
            piste = analyse.etat_piste(ligne) or piste
        flux = analyse.flux_minimum(sortie)
        if flux is not None and flux < 1000 and code == 0:
            # La commande réussit mais la tête ne rapporte rien : « tout est prêt » était faux (Shugart SA400L,
            # « 0 flux in 0.00ms », 12/12/2026).
            self._verif("lecture", "erreur", _f(
                "La tête ne lit aucun signal ({0} transition(s) sur la piste 0). Causes possibles : tête qui ne "
                "se charge pas (sur les lecteurs anciens, cavalier ou position « HL », électroaimant de "
                "chargement), disquette vierge ou à l'envers, câble de la tête débranché.", flux))
            shutil.rmtree(getattr(self, "_verif_temp", ""), ignore_errors=True)
            return self._fin_verif()
        if piste and code == 0 and not analyse.echec_detecte(sortie):
            self._verif_support = analyse.support(sortie, rpm=getattr(self, "_verif_rpm", None))
            texte = _("Le signal magnétique de la piste 0 a été lu correctement.")
            if self._verif_support:
                texte += _(" Disquette insérée : ") + analyse.texte_support(self._verif_support) + "."
            self._verif("lecture", "ok", texte)
        else:
            fiches = analyse.diagnostiquer(sortie)
            self._verif("lecture", "erreur", _("Échec de la lecture") +
                        (f" : {fiches[0]['titre']}" if fiches else "") + _(". Voir Journal et aide."))
        shutil.rmtree(getattr(self, "_verif_temp", ""), ignore_errors=True)
        self._fin_verif()

    def _fin_verif(self):
        """Note le lecteur testé, puis cherche les autres lecteurs du même câble."""
        e = self._verif_etats
        if e.get("appareil") != "ok":
            return self._fin_verif_affichage()
        lecteur = self._verif_lecteur
        if getattr(self, "_verif_index_double", False) or \
                (self._verif_rpm is not None and not analyse.vitesse_plausible(self._verif_rpm)):
            self._noter_lecteur(lecteur, "index", rpm=self._verif_rpm)
        elif e.get("tete") == "erreur" and getattr(self, "_rotation_ok", False):
            self._noter_lecteur(lecteur, "defaut", rpm=self._verif_rpm)
        elif e.get("rotation") in ("ok", "alerte") and getattr(self, "_rotation_ok", False):
            self._noter_lecteur(lecteur, "disquette", rpm=self._verif_rpm, sup=self._verif_support)
            self._controler_modele(lecteur, self._verif_rpm)
        elif e.get("tete") == "ok":
            self._noter_lecteur(lecteur, "vide")
        elif e.get("tete") == "erreur":
            self._noter_lecteur(lecteur, "absent")
        a_tester = [lecteur] if e.get("tete") not in ("ok", "erreur") else []
        bus = ["A", "B"] if lecteur in ("A", "B") else ["0", "1", "2"]
        autre_bus = ["0", "1", "2"] if lecteur in ("A", "B") else ["A", "B"]
        self._sondes_repli = []
        if self.lecteurs.get(lecteur, {}).get("etat") == "absent":
            # Rien à l'adresse choisie : le lecteur a peut-être été changé. Cas réel (12/12/2026) : Toshiba en
            # « 0 » remplacé par un TEAC réglé PC ; seuls 1 et 2 étaient essayés, jamais A ni B.
            if lecteur in ("A", "B"):
                a_tester += [c for c in bus if c != lecteur]
                self._sondes_repli = autre_bus          # adressage « à l'ancienne », si rien en A ni en B
            else:
                # un lecteur PC sur une nappe droite répond aussi en « 1 » : A et B d'abord, pour garder ses
                # réglages (Mes lecteurs) ; 1 et 2 seulement si rien n'y répond
                a_tester += autre_bus
                self._sondes_repli = [c for c in bus if c != lecteur]
        else:
            a_tester += [c for c in bus if c != lecteur]
            # Adresse Shugart qui répond sans faire tourner la disquette (« 2 » : le lecteur A d'une nappe PC,
            # vu sans son ordre moteur, 13/12/2026) : essayer aussi A et B, sinon GreasED y restait coincé.
            pc_aussi = lecteur not in ("A", "B") and self.lecteurs.get(lecteur, {}).get("etat") != "disquette"
            if pc_aussi:
                a_tester += autre_bus
            for c in list(self.lecteurs):
                if c not in bus and c != self._verif_lecteur_demande and not pc_aussi:
                    del self.lecteurs[c]       # autre type de câble : anciennes mesures sans objet
        self._sondes = a_tester
        self._adresses_essayees = bool(a_tester)
        if a_tester:
            self.journaliser(_("Recherche d'autres lecteurs sur le même câble…"), "info")
        if self.lecteurs.get(lecteur, {}).get("etat") == "disquette":
            return self._verifier_protection(lecteur, self._sonde_suivante)
        self._sonde_suivante()

    def _sonde_suivante(self):
        if not self._sondes and getattr(self, "_sondes_repli", None) and not self._dernier_arret:
            trouves = [c for c in self.lecteurs if c != self._verif_lecteur
                       and self.lecteurs[c].get("etat") not in (None, "absent")]
            repli, self._sondes_repli = self._sondes_repli, []
            if not trouves:
                self._sondes = repli
        if not self._sondes:
            self._sonde = False
            return self._fin_verif_affichage()
        self._sonde = True
        code = self._sondes.pop(0)
        self.verif_bilan.configure(text=_f('Recherche des lecteurs : lecteur {0}…', code), fg=ACCENT)
        try:
            args = commandes.seek(self.prefixe, code, 0, self.var_device.get())
        except commandes.ErreurParametre:
            return self._sonde_suivante()
        self.executer(args, _f('Détection du lecteur {0}', code), apres=lambda c, s, d=code: self._sonde_seek(d, c, s))

    def _sonde_reessai(self, code):
        try:
            args = commandes.seek(self.prefixe, code, 0, self.var_device.get())
        except commandes.ErreurParametre:
            return self._sonde_suivante()
        self.executer(args, _f('Détection du lecteur {0}', code), apres=lambda c, s, d=code: self._sonde_seek(d, c, s))

    def _sonde_seek(self, code, retour, sortie):
        if self._dernier_arret:
            self._sondes = []
            return self._sonde_suivante()
        if retour != 0 or analyse.echec_detecte(sortie):
            # Après un échange de lecteur, le Greaseweazle garde l'ancienne position de tête et le retour en
            # piste 0 peut échouer jusqu'à « gw reset » (TEAC non vu en B, puis vu au second essai, 13/12/2026) :
            # une réinitialisation et un second essai avant de conclure « aucun lecteur ».
            if code not in getattr(self, "_sondes_reessayees", set()):
                self._sondes_reessayees = getattr(self, "_sondes_reessayees", set()) | {code}
                return self.executer(commandes.reset(self.prefixe, self.var_device.get()),
                                     _f("Détection du lecteur {0} : réinitialisation", code),
                                     apres=lambda c, s, d=code: self._sonde_reessai(d))
            self._noter_lecteur(code, "absent")
            self.journaliser(_f("Lecteur {0} : aucun lecteur branché à cette adresse (normal s'il n'y a qu'un lecteur).", code), "info")
            return self._sonde_suivante()
        args = commandes.rpm(self.prefixe, code, 2, self.var_device.get())
        self.executer(args, _f('Détection du lecteur {0} : disquette ?', code),
                      apres=lambda c, s, d=code: self._sonde_rpm(d, s))

    def _sonde_rpm(self, code, sortie):
        rpm = analyse.vitesse_mediane(sortie)
        if rpm is not None and not self._dernier_arret and (not analyse.vitesse_plausible(rpm)
                                                           or analyse.index_double_probable(sortie)):
            self._noter_lecteur(code, "index", rpm=rpm)
            texte = (analyse.texte_index_parasite(rpm) if not analyse.vitesse_plausible(rpm)
                     else analyse.texte_index_double(rpm))
            self.journaliser(_f("Lecteur {0} : ", code) + texte, "alerte")
            return self._sonde_suivante()
        if rpm is None or self._dernier_arret:
            self._noter_lecteur(code, "vide")
            self.journaliser(_f('Lecteur {0} : branché, sans disquette lisible.', code), "ok")
            return self._sonde_suivante()
        if self._doublon_connu(code, rpm):
            # déjà répondu « un seul lecteur » : ne pas le faire réapparaître, même un instant
            self.lecteurs.pop(code, None)
            self.journaliser(_f("Adresse {0} : c'est le même lecteur qu'en {1}, il répond aux deux (réglage du "
                                "lecteur, pas une panne).", code, "B" if code == "A" else "A"), "info")
            return self._sonde_suivante()
        import tempfile
        dossier = tempfile.mkdtemp(prefix="greased-test-")
        args = lecture_ciblee.commande(self.prefixe, code, os.path.join(dossier, "test.scp"), [0], faces="0",
                                       revs="1", device=self.var_device.get())
        self.executer(args, _f('Détection du lecteur {0} : type de disquette', code),
                      apres=lambda c, s, d=code: self._sonde_lecture(d, rpm, dossier, c, s))

    def _sonde_lecture(self, code, rpm, dossier, retour, sortie):
        import shutil
        shutil.rmtree(dossier, ignore_errors=True)
        sup = analyse.support(sortie, rpm=rpm) if retour == 0 and not analyse.echec_detecte(sortie) else None
        self._noter_lecteur(code, "disquette", rpm=rpm, sup=sup)
        self._controler_modele(code, rpm)
        self.journaliser(_f('Lecteur {0} : branché — ', code) + self._description_lecteur(self.lecteurs[code]) + ".", "ok")
        self._verifier_protection(code, self._sonde_suivante)

    def _relancer_verification_quand_libre(self, essais=50):
        """La dernière commande de recherche n'est pas toujours tout à fait finie quand la vérification conclut :
        la relancer tout de suite affichait « Attendez la fin de l'opération en cours » (12/12/2026, sur le vrai
        appareil ; la simulation, instantanée, ne le montrait pas). On attend que l'appareil soit libre."""
        if self.execution is not None and essais > 0:
            return self.racine.after(200, lambda: self._relancer_verification_quand_libre(essais - 1))
        if self.execution is None:
            self.lancer_verification()
        else:
            self._reverification = False

    CLES_LECTEUR = ("nom_lecteur", "format_lecteur", "pistes_lecteur", "faces_lecteur")

    def _reglages_lecteur(self, code):
        return {k: self.config.get(k, {}).get(code) for k in self.CLES_LECTEUR
                if self.config.get(k, {}).get(code) not in (None, "")}

    def _proposer_deplacement_reglages(self, ancien, nouveau):
        """Le Toshiba, cavalier passé de D1 à D2 (12/12/2026), est passé de « 0 » à « B » : GreasED lui a
        appliqué ce que vous aviez noté pour B (TEAC FD-55GFR, tolérance ±1,5 %…). Un lecteur trouvé à une
        nouvelle adresse peut être le même déplacé, ou un autre lecteur : seul l'utilisateur le sait."""
        avant = self._reglages_lecteur(ancien)
        if not avant or avant == self._reglages_lecteur(nouveau):
            return
        nom_avant = str(avant.get("nom_lecteur") or _f("lecteur {0}", ancien))
        # « Est-ce le même lecteur ? » appelait « oui » (c'était bien le même lecteur physique) alors que le
        # modèle noté était faux : le Toshiba s'est retrouvé étiqueté TEAC (12/12/2026). On demande donc si le
        # lecteur est bien le MODÈLE noté, et le bouton le nomme.
        mesure = self.lecteurs.get(nouveau)
        vu = (" (" + self._description_lecteur(mesure) + ")") if mesure and mesure.get("etat") not in (None, "absent") else ""
        texte = _f("Plus rien ne répond en {0}, et un lecteur répond en {1}{2}.", ancien, nouveau, vu)
        modele = str(avant.get("nom_lecteur") or "")
        if modele:
            texte += "\n\n" + _f("Pour {0}, vous aviez noté : {1}.\n\nLe lecteur qui répond en {2} est-il ce {1} ?\n"
                                 "• Oui : GreasED déplace ce que vous avez noté (modèle, disquettes, pistes, faces) "
                                 "de {0} vers {2}.\n• Non (autre lecteur, ou modèle mal noté) : rien n'est déplacé ; "
                                 "indiquez le bon modèle dans « Mes lecteurs ».", ancien, modele, nouveau)
            court = modele if len(modele) <= 28 else modele[:27] + "…"
            titre, oui, non = (_f("Est-ce le {0} ?", court), _f("Oui, c'est le {0}", court), _("Non"))
        else:
            texte += "\n\n" + _f("Est-ce le même lecteur, dont vous avez changé le cavalier ou la place sur la "
                                 "nappe ? Si oui, GreasED déplace ce que vous avez noté pour lui (disquettes, "
                                 "pistes, faces) de {0} vers {1}.", ancien, nouveau)
            titre, oui, non = (_("Le même lecteur, à une autre adresse ?"), _f("Oui, déplacer vers {0}", nouveau),
                               _("Non, c'est un autre lecteur"))
        nom_apres = str(self.config.get("nom_lecteur", {}).get(nouveau) or "")
        if nom_apres:
            texte += _f("\n\nCe qui était noté pour {0} ({1}) sera remplacé.", nouveau, nom_apres)
        if not question(self.racine, titre, texte, oui=oui, non=non):
            if not nom_apres:
                self.journaliser(_f("Indiquez le modèle du lecteur {0} dans « Mes lecteurs » (colonne de gauche, "
                                    "« ＋ Indiquer le modèle »).", nouveau), "info")
            return
        for k in self.CLES_LECTEUR:
            table = self.config.setdefault(k, {})
            if ancien in table:
                table[nouveau] = table.pop(ancien)
            else:
                table.pop(nouveau, None)
        execution.enregistrer_config(self.config)
        # le dernier bilan suit aussi le lecteur (il restait sur l'ancienne adresse, Toshiba de 0 à B, 13/12/2026)
        bilan = self.lecteurs.get(ancien, {}).pop("bilan", None)
        if bilan is not None and nouveau in self.lecteurs:
            self.lecteurs[nouveau]["bilan"] = bilan
            self.config["lecteurs"] = self.lecteurs
            execution.enregistrer_config(self.config)
        # la vitesse de référence suit le lecteur déplacé : si ce n'était pas le bon modèle, « Est-ce toujours… ? »
        # le remarquera à la fin de la vérification
        avant_rpm = getattr(self, "_verif_rpm_avant", None)
        if avant_rpm is not None:
            if ancien in avant_rpm:
                avant_rpm[nouveau] = avant_rpm[ancien]
            else:
                avant_rpm.pop(nouveau, None)
        self.journaliser(_f("Réglages de « {0} » déplacés de {1} vers {2}.", nom_avant, ancien, nouveau), "ok")
        self._afficher_lecteurs()

    def _fusionner_adresses_multiples(self):
        """Tandon du TRS-80 Model 4P, seul sur la nappe (12/12/2026) : la vérification affichait trois lecteurs,
        0, 1 et 2, à 298 tr/min. Comme pour « Lecteur pas trouvé ? » : les trois numéros ne répondent jamais
        ensemble avec des lecteurs normaux ; à la même vitesse, c'est un seul lecteur dont toutes les sélections
        sont fermées. On n'en garde qu'un, celui qui est choisi."""
        numeros = {c: self.lecteurs[c].get("rpm") for c in ("0", "1", "2")
                   if self.lecteurs.get(c, {}).get("etat") not in (None, "absent")}
        if len(numeros) < 3 or not all(numeros.values()):
            return
        ref = numeros.get(self.config.get("drive")) or numeros["0"]
        if not all(abs(v - ref) <= 0.02 * ref for v in numeros.values()):
            return
        garde = self.config.get("drive") if self.config.get("drive") in numeros else "0"
        for c in numeros:
            if c != garde:
                self.lecteurs.pop(c, None)
        self.config["lecteurs"] = self.lecteurs
        execution.enregistrer_config(self.config)
        self.journaliser(_f("Les adresses 0, 1 et 2 répondent toutes, à la même vitesse ({0} tours/min) : c'est un "
                            "seul lecteur dont toutes les sélections sont fermées (cavaliers DS0 à DS3, courant "
                            "sur les lecteurs récupérés dans un TRS-80 ou une machine ancienne). GreasED le garde "
                            "en {1}. Seul sur la nappe, il fonctionne ainsi ; pour le brancher avec un autre "
                            "lecteur, ne laissez fermée qu'une seule sélection.", langue.nombre(ref, 0), garde),
                         "alerte")
        self._afficher_lecteurs()

    # -- Le lecteur branché est-il bien celui de « Mes lecteurs » ? ----------------------
    def _controler_modele(self, code, rpm):
        """Vitesse au repos comparée à celle déjà vue pour le même modèle à cette adresse, et à sa fiche. Les
        réglages (40/80 pistes, double vitesse) restent attachés à l'adresse : un Tandon 40 pistes branché en B
        à la place du TEAC 80 pistes en héritait (21/12/2026). Un écart de vitesse trahit l'échange."""
        from .. import base_lecteurs
        nom = str(self.config.get("nom_lecteur", {}).get(code) or "").strip()
        douteux = self.__dict__.setdefault("_modele_douteux", {})
        douteux.pop(code, None)
        if not nom or not rpm or not analyse.vitesse_plausible(rpm):
            return
        classe = "360" if rpm >= 330 else "300"
        repos = self.config.setdefault("vitesse_repos", {})
        vu = repos.get(code) or {}
        raison = None
        if vu.get("nom") == nom and vu.get("classe") in ("300", "360") and vu["classe"] != classe:
            raison = _f("le {0} tournait à {1} tours/min au repos, le lecteur branché tourne à {2}", nom,
                        vu["classe"], langue.nombre(rpm, 0))
        else:
            fiche = base_lecteurs.chercher(nom, self.config.get("modeles_perso"))
            attendu = str((fiche or {}).get("rpm") or "").strip()
            if attendu in ("300", "360") and attendu != classe:
                raison = _f("un {0} tourne à {1} tours/min, le lecteur branché tourne à {2}", fiche["modele"],
                            attendu, langue.nombre(rpm, 0))
        if not raison:
            repos[code] = {"nom": nom, "classe": classe}
            execution.enregistrer_config(self.config)
            return
        douteux[code] = raison
        self.journaliser(_f("Lecteur {0} : ce n'est peut-être plus le {1} noté dans « Mes lecteurs » ({2}). Si vous "
                            "avez changé de lecteur, indiquez le nouveau dans « Mes lecteurs ». En attendant, GreasED "
                            "redemande « 40 ou 80 pistes ? » et ne règle plus la broche 2 à sa place.", code, nom,
                            raison), "alerte")

    # -- Un seul lecteur qui répond en A et en B ---------------------------------------
    # Tandon TM50-1 du TRS-80 Model 4P, seul sur la nappe (18/12/2026) : affiché deux fois, « 2 lecteur(s)
    # détecté(s) ». La vitesse ne prouve rien (un Sony et un Panasonic tournent pareil) : on demande, une seule
    # fois, et la réponse est gardée tant que le modèle et la vitesse ne changent pas.
    def _noms_a_b(self):
        noms = self.config.get("nom_lecteur", {})
        return {c: str(noms.get(c) or "").strip() for c in ("A", "B")}

    def _doublon_connu(self, code, rpm):
        """Vrai si l'utilisateur a déjà dit que « code » (A ou B) est le même lecteur que l'autre lettre."""
        m = self.config.get("meme_lecteur_ab") or {}
        garde = m.get("garde")
        if m.get("reponse") != "un" or code not in ("A", "B") or garde not in ("A", "B") or code == garde:
            return False
        noms, vu = self._noms_a_b(), self.lecteurs.get(garde, {}).get("rpm")
        return bool(not noms[code] and noms[garde] == m.get("nom", "") and rpm and vu
                    and analyse.meme_vitesse(rpm, vu) and abs(vu - m.get("rpm", 0)) <= 0.01 * vu)

    def _un_seul_lecteur_a_b(self, a, b):
        """a, b : vitesses mesurées en A et en B. Renvoie la lettre à garder si c'est un seul lecteur, ou None."""
        if not a or not b or not analyse.meme_vitesse(a, b):
            return None
        noms, m = self._noms_a_b(), self.config.get("meme_lecteur_ab") or {}
        if self._doublon_connu("A", a) or self._doublon_connu("B", b):
            return m["garde"]
        if m.get("reponse") == "deux" and m.get("noms") == noms and abs(b - m.get("rpm", 0)) <= 0.01 * b:
            return None
        rep = Dialogue(self.racine, _("Combien de lecteurs sont branchés ?"), _f(
            "A et B répondent tous les deux, à la même vitesse ({0} tours/min).\n\n"
            "Combien de lecteurs sont branchés sur la nappe en ce moment ?\n\n"
            "• Un seul : il répond aux deux adresses (ses cavaliers de sélection, ou son « shunt », en ferment "
            "plusieurs). GreasED ne l'affichera plus qu'une fois.\n"
            "• Deux : ils tournent simplement à la même vitesse. Rien ne change.", langue.nombre(b, 0)),
            boutons=((_("Deux lecteurs"), "deux"), (_("Un seul lecteur"), "un"))).resultat
        if rep == "deux":
            self.config["meme_lecteur_ab"] = {"reponse": "deux", "noms": noms, "rpm": b}
            execution.enregistrer_config(self.config)
        if rep != "un":
            return None
        garde = self.config.get("drive") if self.config.get("drive") in ("A", "B") else "B"
        autre = "A" if garde == "B" else "B"
        reprendre = bool(noms[autre]) and not noms[garde]
        if noms["A"] and noms["B"] and noms["A"].lower() != noms["B"].lower():
            # B gardait le nom du YD-380B (80 pistes) alors que c'était le Tandon (40 pistes), 18/12/2026
            modele = Dialogue(self.racine, _("Quel est ce lecteur ?"), _f(
                "Deux modèles sont notés pour ce même lecteur : {0} (en A) et {1} (en B).\n\nLequel est branché ? "
                "GreasED oublie l'autre à cette adresse ; il reste dans « Tous mes lecteurs ».",
                noms["A"], noms["B"]), boutons=((noms["A"], "A"), (noms["B"], "B"))).resultat
            if modele not in ("A", "B"):
                return None
            reprendre = modele == autre
        for k in self.CLES_LECTEUR:
            table = self.config.setdefault(k, {})
            valeur = table.pop(autre, None)
            if reprendre:
                table.pop(garde, None)
                if valeur not in (None, ""):
                    table[garde] = valeur
        if reprendre:
            self.lecteurs.get(garde, {}).pop("bilan", None)      # bilan de l'autre modèle
        self.config["meme_lecteur_ab"] = {"reponse": "un", "garde": garde, "nom": self._noms_a_b()[garde],
                                          "rpm": a if garde == "A" else b}
        execution.enregistrer_config(self.config)
        return garde

    def _garder_un_seul(self, garde):
        """Retire l'autre lettre de l'affichage et utilise celle qui est gardée."""
        autre = "A" if garde == "B" else "B"
        self.lecteurs.pop(autre, None)
        self.config["lecteurs"] = self.lecteurs
        execution.enregistrer_config(self.config)
        self.journaliser(_f("Un seul lecteur, qui répond en A et en B : GreasED l'utilise en {0}. Ce n'est pas une "
                            "panne : certains lecteurs (Tandon TM50, lecteurs d'ordinateurs anciens) sont réglés "
                            "ainsi d'usine. Lecture et écriture fonctionnent normalement ; laissez-le seul sur la "
                            "nappe, sinon il répondrait en même temps que l'autre lecteur.", garde), "info")
        if self.config.get("drive") != garde:
            self.utiliser_lecteur(garde)
        else:
            self._afficher_lecteurs()

    def _fusionner_a_et_b(self):
        vu = {c: self.lecteurs.get(c, {}).get("rpm") for c in ("A", "B")
              if self.lecteurs.get(c, {}).get("etat") not in (None, "absent")}
        garde = self._un_seul_lecteur_a_b(vu.get("A"), vu.get("B"))
        if garde:
            self._garder_un_seul(garde)

    def _doublon_affiche(self, code):
        """Lettre où ce lecteur répond aussi (mention sur sa carte), sinon None."""
        m = self.config.get("meme_lecteur_ab") or {}
        if m.get("reponse") != "un" or m.get("garde") != code or self._noms_a_b().get(code) != m.get("nom", ""):
            return None
        rpm = self.lecteurs.get(code, {}).get("rpm")
        if rpm and abs(rpm - m.get("rpm", 0)) > 0.01 * rpm:
            return None
        return "A" if code == "B" else "B"

    def _corriger_doublon(self, code):
        autre = "A" if code == "B" else "B"
        if not question(self.racine, _("Un autre lecteur est branché ?"), _f(
                "Vous aviez indiqué qu'un seul lecteur répond en A et en B.\n\nSi un deuxième lecteur est "
                "maintenant branché en {0}, GreasED oublie cette réponse et refait la vérification.", autre),
                oui=_("Oui, vérifier à nouveau"), non=_("Non, un seul lecteur")):
            return
        self.config.pop("meme_lecteur_ab", None)
        execution.enregistrer_config(self.config)
        self._afficher_lecteurs()
        self.lancer_verification()

    def _verifier_meme_lecteur(self):
        """Le Tandon a pris l'adresse 0 du Toshiba : même adresse, donc aucune question, et la colonne de gauche
        gardait « Toshiba FDD 5623A0K » et sa santé (12/12/2026). Un lecteur sain tourne à vitesse très
        constante d'une fois sur l'autre (Toshiba : 293,3 tr/min à chaque mesure) ; plus de 1 % d'écart sur un
        lecteur dont on a noté le modèle, c'est sans doute un autre lecteur : on demande."""
        code = self.config.get("drive")
        avant = (getattr(self, "_verif_rpm_avant", None) or {}).get(code)
        l = self.lecteurs.get(code, {})
        nom = str(self.config.get("nom_lecteur", {}).get(code) or "")
        if not (l.get("rpm") and nom) or getattr(self, "_reverification", False):
            return
        suite = _f("\n\nPour {0}, vous aviez noté : {1}.\n\n"
                   "• Oui : rien ne change.\n• Non : GreasED oublie ce qui était noté pour {0} (modèle, "
                   "disquettes, pistes, faces, dernier bilan) ; indiquez ensuite le bon modèle dans « Mes lecteurs ».",
                   code, nom)
        if avant:
            if abs(l["rpm"] - avant) <= 0.01 * avant:
                return
            texte = _f("Le lecteur {0} tourne maintenant à {1} tours/min ; la dernière fois, il tournait à {2}. Un "
                       "lecteur en bon état garde presque exactement la même vitesse : c'est peut-être un autre "
                       "lecteur, branché à la même adresse.", code, langue.nombre(l["rpm"], 1),
                       langue.nombre(avant, 1)) + suite
        else:
            # pas de mesure précédente à cette adresse (lecteur absent entre-temps) : on compare à la fiche du
            # modèle noté. TEAC à 360 tr/min en B, resté « Toshiba FDD 5623A0K » (300 tr/min), 13/12/2026.
            from .. import base_lecteurs
            fiche = base_lecteurs.chercher(nom, self.config.get("modeles_perso"))
            prevues = [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:[.,]\d+)?", str((fiche or {}).get("rpm") or ""))
                       if 100 <= float(x.replace(",", ".")) <= 1000] if fiche else []
            if not prevues or any(abs(l["rpm"] - v) <= 0.05 * v for v in prevues):
                return
            texte = _f("Le lecteur {0} tourne à {1} tours/min, alors que la fiche du {2} prévoit {3} tours/min : "
                       "c'est sans doute un autre lecteur, branché à la même adresse.", code,
                       langue.nombre(l["rpm"], 1), nom, " ou ".join(langue.nombre(v, 0) for v in prevues)) + suite
        court = nom if len(nom) <= 28 else nom[:27] + "…"
        if question(self.racine, _f("Est-ce toujours le {0} ?", court), texte,
                    oui=_f("Oui, c'est le {0}", court), non=_("Non, c'est un autre lecteur")):
            return
        for k in self.CLES_LECTEUR:
            self.config.setdefault(k, {}).pop(code, None)
        l.pop("bilan", None)
        self.config["lecteurs"] = self.lecteurs
        execution.enregistrer_config(self.config)
        self.journaliser(_f("Lecteur {0} : « {1} » oublié. Indiquez le modèle de ce lecteur dans « Mes lecteurs » "
                            "(colonne de gauche, « ＋ Indiquer le modèle »).", code, nom), "info")
        self._afficher_lecteurs()

    def _fin_verif_affichage(self):
        self._silencieux = False
        self._sonde = False
        self._adresses_essayees = False
        choisi = self.config.get("drive") or self.l_drive.get()
        autre = self._lecteur_unique_ailleurs(choisi)
        pc = self._lecteur_pc_plutot(choisi) if not autre else None
        if pc:
            self.journaliser(_f("Le lecteur {0} répond mais ne fait pas tourner la disquette, alors qu'un lecteur "
                                "tourne normalement en {1} : avec une nappe de PC, les lecteurs s'utilisent en A "
                                "et B. GreasED utilise désormais {1}.", choisi, pc), "alerte")
            self.utiliser_lecteur(pc)
            if "erreur" in self._verif_etats.values() and not getattr(self, "_reverification", False):
                self._reverification = True
                self.journaliser(_f("Nouvelle vérification, cette fois sur le lecteur {0}…", pc), "info")
                self.var_statut.set(_f("Nouvelle vérification sur le lecteur {0}…", pc))
                return self.racine.after(300, self._relancer_verification_quand_libre)
        if autre:
            self.journaliser(_f("Aucun lecteur en {0}, un seul lecteur trouvé, en {1} : GreasED l'utilise "
                                "désormais dans toutes les pages.", choisi, autre), "alerte")
            if not getattr(self, "_reverification", False):
                self._proposer_deplacement_reglages(choisi, autre)
            self.utiliser_lecteur(autre)
            if getattr(self, "_verif_autre_lecteur", None) == autre:
                self._verif_autre_lecteur = None      # c'est réglé : ni carte « Utiliser… », ni bandeau orange
                self._verif_bascule = autre
                # la ligne « rotation » restait orange avec « Voir 3 · Solutions à vérifier » sous un bandeau vert
                # (TEAC trouvé en B alors que GreasED était réglé sur 0, 12/12/2026)
                if self._verif_rpm is not None and self._verif_etats.get("rotation") == "alerte":
                    _niv, texte = analyse.verdict_vitesse(self._verif_rpm)
                    self._verif("rotation", "ok", _f("Lecteur {0} : {1}", autre, texte))
            elif "erreur" in self._verif_etats.values() and not getattr(self, "_reverification", False):
                # Les étapes en rouge concernaient l'ancienne adresse (« No Index », « Track 0 » en B), pas ce
                # lecteur-ci : bandeau rouge et solutions de dépannage alors que tout allait bien (Toshiba en 0,
                # 12/12/2026). On refait la vérification sur le lecteur trouvé, une seule fois.
                self._reverification = True
                self.journaliser(_f("Nouvelle vérification, cette fois sur le lecteur {0}…", autre), "info")
                self.var_statut.set(_f("Nouvelle vérification sur le lecteur {0}…", autre))
                return self.racine.after(300, self._relancer_verification_quand_libre)
        self._reverification = False
        self._fusionner_adresses_multiples()
        self._fusionner_a_et_b()
        self._verifier_meme_lecteur()
        n = sum(1 for l in self.lecteurs.values() if l["etat"] != "absent")
        self.var_statut.set(_f('Vérification terminée — {0} lecteur(s) détecté(s).', n) if n else _("Vérification terminée."))
        self._afficher_solutions()
        cliquable = self.verif_solutions is not None
        self.verif_bilan.configure(cursor="hand2" if cliquable else "")
        self.verif_bilan.bind("<Button-1>", (lambda e: self._defiler_vers_solutions()) if cliquable
                              else (lambda e: None))
        etats = self._verif_etats.values()
        if "erreur" in etats and n == 0 and self.prefixe is not None:
            # Rien en A ni en B : souvent un lecteur réglé sur une autre adresse (cavalier D1/DS0), qui tourne
            # sans répondre (Toshiba FDD 5623A0K, 12/12/2026 : trouvé en 0 par « Lecteur pas trouvé ? »).
            self.verif_bilan.configure(text=_("✖  Aucun lecteur ne répond en A ni en B. Cliquez ici : GreasED essaie "
                                              "les autres adresses (0 à 3)."), fg="#b91c1c", cursor="hand2")
            self.verif_bilan.bind("<Button-1>", lambda e: self.racine.after_idle(self.trouver_lecteur))
            self.journaliser(_("Vérification : aucun lecteur ne répond en A ni en B. S'il tourne ou si son voyant "
                               "s'allume quand même, il est sans doute réglé sur une autre adresse : le bouton "
                               "« Lecteur pas trouvé ? » essaie aussi 0, 1, 2 et 3."), "erreur")
            self._etat_gw(_f('Greaseweazle {0} — aucun lecteur en A ni en B', self.version_gw or ''), "attente")
        elif "erreur" in etats:
            self.verif_bilan.configure(text=_("✖  Un problème empêche le bon fonctionnement. Cliquez ici pour voir "
                                       "les solutions."), fg="#b91c1c")
            self.journaliser(_("Vérification : problème détecté."), "erreur")
            if self.prefixe is not None:
                self._etat_gw(_f('Greaseweazle {0} — problème détecté', self.version_gw or ''), "attente")
        elif getattr(self, "_verif_bascule", None):
            self.verif_bilan.configure(text=_f("✔  Tout fonctionne : GreasED utilise le lecteur {0}, le seul "
                                               "branché.", self._verif_bascule), fg="#15803d")
        elif getattr(self, "_verif_autre_lecteur", None):
            self.verif_bilan.configure(text=_f('!  Tout fonctionne, mais votre lecteur répond en « {0} ». Cliquez ici pour voir les solutions.', self._verif_autre_lecteur),
                                       fg="#b45309")
        elif getattr(self, "_verif_firmware_dispo", None) and list(etats).count("alerte") == 1:
            self.verif_bilan.configure(text=_f('✔  Tout fonctionne. Un nouveau firmware ({0}) est disponible : cliquez ici pour le mettre à jour.', self._verif_firmware_dispo), fg="#15803d")
        elif "alerte" in etats:
            self.verif_bilan.configure(text=_("!  Tout fonctionne, avec un point à surveiller (en orange)."),
                                       fg="#b45309")
            self.journaliser(_("Vérification : terminée avec un avertissement."), "alerte")
        elif "saute" in etats:
            self.verif_bilan.configure(text=_("✔  Outils et appareil prêts. Insérez une disquette pour tester "
                                       "aussi le lecteur."), fg="#15803d")
            self.journaliser(_("Vérification : outils et appareil prêts."), "ok")
        else:
            self.verif_bilan.configure(text=_("✔  Tout est prêt : vous pouvez lire et écrire des disquettes."),
                                       fg="#15803d")
            self.journaliser(_("Vérification : tout est prêt."), "ok")
            self.config["verification_reussie"] = True
            execution.enregistrer_config(self.config)
        if "erreur" not in etats and self.prefixe is not None:
            code = self.config.get("drive")
            if code and inventaire.depuis_adresse(self.config, code, self.lecteurs.get(code)):
                execution.enregistrer_config(self.config)
            # L'afficheur gardait « aucun lecteur en A ni en B » d'une vérification précédente alors que le
            # lecteur venait d'être trouvé en B (12/12/2026) : seule la fin sans erreur l'effaçait.
            self._etat_gw(_f('Greaseweazle {0} prêt — appareil vérifié', self.version_gw or ''), "ok")

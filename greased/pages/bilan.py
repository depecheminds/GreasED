"""Bilan de santé du lecteur et recherche d'un lecteur mal adressé."""

from ..langue import _, _f
import re
import tkinter as tk
from .. import bilan_lecteur, inventaire, langue, analyse, commandes, execution
from ..composants import Dialogue, FenetreBilan


class BilanMixin:
    """Bilan de santé du lecteur et recherche d'un lecteur mal adressé."""

    # -- Bilan complet du lecteur ------------------------------------------------------------
    def bilan_lecteur(self):
        """Toutes les vérifications sans écriture, à la suite, puis un compte rendu en couleurs."""
        if not self._gw_pret():
            return
        from .. import bilan_visuel
        # Fenêtre de départ : le lecteur à tester se choisit ici, en gros (remarque du 11/12/2026), avec le
        # type de disquette de ce lecteur (non mesurable : un 5¼" DD tourne comme un 3½").
        presents = [c for c in self.ORDRE_LECTEURS if self.lecteurs.get(c, {}).get("etat") not in (None, "absent")]
        courant = self.t_drive.get()
        codes = presents or ["A", "B"]
        if courant and courant not in codes:
            codes.append(courant)
        lignes = []
        for c in codes:
            l = self.lecteurs.get(c)
            if l:
                lignes.append((c, self._description_lecteur(l, c), l.get("densite"), self._taille_lecteur(c, l)))
            else:
                lignes.append((c, _("pas encore détecté"), None, None))

        def devine(code):
            taille = self._taille_lecteur(code, self.lecteurs.get(code, {}))
            if taille:
                return {"5¼": "5", "3½": "35", "3": "3"}[taille]
            memo = str(self.config.get("pistes_lecteur", {}).get(code) or "")
            return bilan_visuel.format_probable(self.lecteurs.get(code), memo)
        depart = bilan_visuel.FenetreDepartBilan(self.racine, lignes, courant,
                                                 dict(self.config.get("format_lecteur", {})), devine)
        self.racine.wait_window(depart)
        if not depart.resultat:
            return
        lecteur, fmt, niveau = depart.resultat
        formats = self.config.setdefault("format_lecteur", {})
        if formats.get(lecteur, "").rstrip("r") != fmt:
            formats[lecteur] = fmt
            execution.enregistrer_config(self.config)
        choix = formats[lecteur]
        self.t_drive.set(lecteur)
        if not self._verifier_adresse(self.t_drive):
            return
        lecteur = self.t_drive.get()
        choix = str(formats.get(lecteur) or choix)
        self._caler_pistes_outils(lecteur)
        fin = int(self.d_cylmax.get())
        self._bilan = {"lecteur": lecteur, "fin": fin, "points": [], "complet": niveau == "complet"}
        memo = str(self.config.get("pistes_lecteur", {}).get(lecteur) or "")

        def memoriser(fmt, retournable):
            self.config.setdefault("format_lecteur", {})[lecteur] = fmt + ("r" if retournable else "")
            execution.enregistrer_config(self.config)
        self._bilan_vue = bilan_visuel.FenetreBilanDirect(
            self.racine, lecteur, bilan_visuel.format_probable(self.lecteurs.get(lecteur), memo, choix.rstrip("r")),
            memoriser=memoriser, retournable=choix.endswith("r"), deja_choisi=bool(choix))
        self._bilan_vue.debut("reponse")
        self._silencieux = self._recherche_active = True
        self._afficher_details(True)
        self.carte.definir_taille({"5": "5¼", "35": "3½", "3": "3"}.get(choix.rstrip("r"), "3½"))
        self.carte.mode_test(fin, (0,), _("Bilan de santé"))
        self.journaliser(_f("Bilan de santé complet du lecteur {0}.", lecteur) if niveau == "complet"
                         else _f("Bilan de santé du lecteur {0}.", lecteur), "titre")
        self._bilan_vue.dessin.synchro = self.carte.etat_tete
        self.carte.test["piste"] = 10.0
        self._aller_tete(0)
        self.executer(commandes.seek(self.prefixe, lecteur, 0, self.var_device.get()),
                      _("Bilan 1/5 : le lecteur répond-il ?"), apres=self._bilan_reponse)

    def _vue_bilan(self):
        """Fenêtre du bilan en direct, si elle est encore ouverte."""
        v = getattr(self, "_bilan_vue", None)
        try:
            return v if v is not None and v.winfo_exists() else None
        except tk.TclError:
            return None

    def _bilan_ajouter(self, p):
        self._bilan["points"].append(p)
        if self._vue_bilan():
            self._bilan_vue.resultat(p)
        self.journaliser(f"{p['titre']} : {p['resume']}",
                         {"ok": "ok", "alerte": "alerte", "erreur": "erreur"}.get(p["niveau"], "info"))

    def _bilan_reponse(self, code, sortie):
        if self._dernier_arret:
            return self._bilan_fin(arrete=True)
        ok = code == 0 and not analyse.echec_detecte(sortie)
        self.carte.resultat_tete(ok)
        self._bilan_ajouter(bilan_lecteur.point_reponse(ok, sortie))
        if not ok:
            for cle, titre in (("vitesse", _("Vitesse de rotation")), ("course", _("Déplacement de la tête")),
                               ("tetes", _("Têtes de lecture")), ("protection", _("Protection de la disquette"))):
                self._bilan["points"].append(bilan_lecteur.non_teste(cle, titre, _("Non testé : le lecteur ne répond pas.")))
                if self._vue_bilan():
                    self._bilan_vue.resultat(self._bilan["points"][-1])
            return self._bilan_fin()
        b = self._bilan
        if self._vue_bilan():
            self._bilan_vue.debut("vitesse")
        mesure = commandes.rpm(self.prefixe, b["lecteur"], 20 if b.get("complet") else 10, self.var_device.get())
        dv = self.double_vitesse(b["lecteur"])
        if not dv and self._double_vitesse_a_verifier(b["lecteur"]):
            return self._bilan_double_vitesse()
        if not dv:
            return self.executer(mesure, _("Bilan 2/5 : vitesse de rotation"), apres=self._bilan_vitesse)
        # double vitesse connue : on mesure à la vitesse des disquettes double densité (« 359 » au repos
        # déroutait, 17/12/2026), puis gw reset remet la broche 2 comme avant
        def apres_mesure(code, sortie):
            if self._dernier_arret:
                return self._bilan_vitesse(code, sortie)
            self.executer(commandes.reset(self.prefixe, self.var_device.get()), _("Bilan 2/5 : broche 2 remise"),
                          apres=lambda c, s_: self._bilan_vitesse(code, sortie))
        self.executer(commandes.regler_broche(self.prefixe, 2, dv["300"], self.var_device.get()),
                      _("Bilan 2/5 : vitesse des disquettes double densité"),
                      apres=lambda c, s_: (self._bilan_vitesse(c, s_) if self._dernier_arret or c != 0 else
                                           self.executer(mesure, _("Bilan 2/5 : vitesse de rotation"),
                                                         apres=apres_mesure)))

    def _double_vitesse_a_verifier(self, code):
        """5¼" haute densité (fiche « 300 ou 360 », ou 5¼" mesuré à 360) dont la double vitesse n'est pas
        encore connue : le bilan la vérifie lui-même (un débutant ne pensera pas au bouton, 17/12/2026)."""
        fiche = self._fiche_lecteur(code) or {}
        if {"300", "360"} <= set(re.findall(r"\b(300|360)\b", str(fiche.get("rpm") or ""))):
            return True
        l = self.lecteurs.get(code, {})
        return self._taille_lecteur(code, l) == "5¼" and (l.get("rpm") or 0) >= 330

    def _bilan_double_vitesse(self):
        """Vitesse broche 2 haute puis basse, gw reset, puis le point « vitesse » sur la mesure qui compte."""
        b, device = self._bilan, self.var_device.get()
        n = 10 if b.get("complet") else 5
        self.journaliser(_("Lecteur 5¼\" haute densité : le bilan vérifie aussi la double vitesse (300 tours/min "
                           "pour les disquettes double densité, 360 pour les 1,2 Mo), sans rien écrire."), "info")
        etapes = [(commandes.regler_broche(self.prefixe, 2, "H", device), _("Bilan 2/5 : broche 2 haute")),
                  (commandes.rpm(self.prefixe, b["lecteur"], n, device), _("Bilan 2/5 : vitesse, broche 2 haute")),
                  (commandes.regler_broche(self.prefixe, 2, "L", device), _("Bilan 2/5 : broche 2 basse")),
                  (commandes.rpm(self.prefixe, b["lecteur"], n, device), _("Bilan 2/5 : vitesse, broche 2 basse"))]
        sorties = []

        def conclure():
            h, l = (sorties + ["", ""])[:2]
            rpm_h, rpm_l = analyse.vitesse_mediane(h), analyse.vitesse_mediane(l)
            if rpm_h and rpm_l:
                self._memoriser_double_vitesse(b["lecteur"], rpm_h, rpm_l)
            dv = self.double_vitesse(b["lecteur"])
            # la mesure qui compte : celle des disquettes double densité si le lecteur change de vitesse
            sortie = (h if dv and dv["300"] == "H" else l) if dv else (h or l)
            self.executer(commandes.reset(self.prefixe, device), _("Bilan 2/5 : broche 2 remise"),
                          apres=lambda c, s_: self._bilan_vitesse(0, sortie, fixe=None if dv else (rpm_h, rpm_l)))

        legendes = {1: _("Mesure 1 sur 2 : signal de densité haut."),
                    3: _("Mesure 2 sur 2 : signal de densité bas. S'il a deux vitesses, le lecteur change ici.")}

        def suivante(i):
            args, titre = etapes[i]
            if self.carte.test is not None and i in legendes:
                # deux mesures à la suite : le grand chiffre passait de 359 à 299 sans explication (17/12/2026)
                self.carte.test["mesures"] = []
                self.carte.test["legende"] = legendes[i]

            def apres(code, sortie):
                if self.carte.test is not None and i == 3:
                    self.carte.test["legende"] = None
                if self._dernier_arret:
                    return self._bilan_vitesse(code, sortie)
                if code != 0 or "Command Failed" in (sortie or ""):
                    # firmware sans « pin set » : on garde une mesure simple, comme avant
                    return self.executer(commandes.rpm(self.prefixe, b["lecteur"], n, device),
                                         _("Bilan 2/5 : vitesse de rotation"), apres=self._bilan_vitesse)
                if args[len(self.prefixe)] == "rpm":
                    sorties.append(sortie or "")
                if i + 1 < len(etapes):
                    suivante(i + 1)
                else:
                    conclure()
            self.executer(args, titre, apres=apres)
        suivante(0)

    def _bilan_vitesse(self, code, sortie, fixe=None):
        if self._dernier_arret:
            return self._bilan_fin(arrete=True)
        p = bilan_lecteur.point_vitesse(sortie, self._fiche_lecteur(self._bilan["lecteur"]),
                                       self.double_vitesse(self._bilan["lecteur"]), fixe)
        self._bilan_ajouter(p)
        self._bilan["tourne"] = p["niveau"] != "erreur"
        b = self._bilan
        if self._vue_bilan():
            self._bilan_vue.vitesse(analyse.vitesse_mediane(sortie) if b["tourne"] else None)
            self._bilan_vue.debut("course")
            self._bilan_vue.tete(1)
        self._aller_tete(b["fin"])
        self.executer(commandes.seek(self.prefixe, b["lecteur"], b["fin"], self.var_device.get()),
                      _("Bilan 3/5 : déplacement de la tête (aller)"), apres=self._bilan_aller)

    def _bilan_aller(self, code, sortie):
        if self._dernier_arret:
            return self._bilan_fin(arrete=True)
        b = self._bilan
        b["aller"] = code == 0 and not analyse.echec_detecte(sortie)
        self._aller_tete(0)
        if self._vue_bilan():
            self._bilan_vue.tete(0)
        self.executer(commandes.seek(self.prefixe, b["lecteur"], 0, self.var_device.get()),
                      _("Bilan 3/5 : déplacement de la tête (retour)"), apres=self._bilan_retour)

    def _bilan_retour(self, code, sortie):
        if self._dernier_arret:
            return self._bilan_fin(arrete=True)
        b = self._bilan
        ok = b["aller"] and code == 0 and not analyse.echec_detecte(sortie)
        if ok and b.get("complet") and b.get("passes", 1) < 3:
            # bilan complet : trois allers-retours, un point dur ou une vis encrassée se révèle à la répétition
            b["passes"] = b.get("passes", 1) + 1
            self.carte.resultat_tete(True)
            if self._vue_bilan():
                self._bilan_vue.tete(1)
            self._aller_tete(b["fin"])
            return self.executer(commandes.seek(self.prefixe, b["lecteur"], b["fin"], self.var_device.get()),
                                 _f("Bilan 3/5 : déplacement de la tête (aller-retour {0} sur 3)", b["passes"]),
                                 apres=self._bilan_aller)
        self.carte.resultat_tete(ok)
        self._bilan_ajouter(bilan_lecteur.point_course(ok))
        if not b.get("tourne"):
            self._bilan["points"].append(bilan_lecteur.non_teste(
                "tetes", _("Têtes de lecture"), _("Non testé : aucun trou d'index détecté (disquette insérée, levier fermé ?).")))
            if self._vue_bilan():
                self._bilan_vue.resultat(self._bilan["points"][-1])
            return self._bilan_protection()
        if self._vue_bilan():
            self._bilan_vue.debut("tetes")
        self._dernier_signal = ({}, {})
        self._lire_surface(_("Bilan 4/5 : têtes de lecture"), self._bilan_tetes, points=5 if b.get("complet") else 3)

    def _bilan_tetes(self, sortie):
        b = self._bilan
        simple = self._simple_face(b["lecteur"])
        fiche = self._fiche_lecteur(b["lecteur"])
        double_connu = bool(fiche and fiche.get("faces") == 2) and not simple
        p = bilan_lecteur.point_tetes(sortie, simple)
        regs, histos = getattr(self, "_dernier_signal", ({}, {}))
        haut_muet = regs.get(1, 1) < analyse.SEUIL_BRUIT and regs.get(0, 0) >= analyse.SEUIL_BRUIT
        if double_connu and haut_muet and p["niveau"] != "ok":
            # Le modèle a deux têtes (fiche technique) : « lecteur simple face » n'est pas une explication possible.
            p["conseil"] = _f("Votre {0} a deux têtes (fiche technique) : ce n'est donc pas un lecteur simple "
                              "face. Soit la disquette n'est écrite que d'un côté (Apple II, Commodore…) : refaites "
                              "le test avec une disquette PC double face bien remplie ; soit la tête du haut est "
                              "sale ou abîmée : nettoyez-la (coton-tige et alcool isopropylique).", fiche["modele"])
        self._bilan_ajouter(p)
        if self._vue_bilan():
            if simple:
                regs, histos = {h: v for h, v in regs.items() if h == 0}, {h: v for h, v in histos.items() if h == 0}
            self._bilan_vue.montrer_signal(histos, regs)
            # tête du haut = bruit, tête du bas lisible : lecteur simple face ? (Tandon TM100-1, 11/12/2026)
            # Pas de bouton quand la fiche du modèle dit « deux têtes ».
            if not simple and not double_connu and haut_muet:
                self._bilan_vue.proposer_simple_face(lambda: self._bilan_simple_face(sortie, histos, regs))
        self._bilan_protection()

    def _fiche_lecteur(self, code):
        """Fiche technique du modèle indiqué pour ce lecteur dans « Mes lecteurs » (base ou fiche perso)."""
        nom = str(self.config.get("nom_lecteur", {}).get(code) or "")
        if not nom:
            return None
        from .. import base_lecteurs
        return base_lecteurs.chercher(nom, self.config.get("modeles_perso"))

    def _simple_face(self, code):
        """Lecteur déclaré simple face (une seule tête) par l'utilisateur, pendant un bilan."""
        v = self.config.get("faces_lecteur", {}).get(code)
        if v is None:
            # pas de réponse explicite : le modèle indiqué dans « Mes lecteurs » le dit (fiche technique)
            fiche = self._fiche_lecteur(code)
            return bool(fiche and fiche.get("faces") == 1)
        if v == 1:
            return True                     # noté sans vitesse
        oui, _sep, classe_memo = str(v or "").partition("@")
        if oui != "1":
            return False
        # Un autre lecteur a pu prendre cette adresse (Teac 360 tr/min à la place du Tandon simple face,
        # 11/12/2026) : la réponse ne vaut que pour la vitesse à laquelle elle a été donnée.
        classe = self._classe_vitesse(code)
        return not (classe and classe_memo and classe != classe_memo)

    def _bilan_simple_face(self, sortie, histos, regs):
        """L'utilisateur indique que le lecteur n'a qu'une tête : retenu, et l'étape 4 est rejugée."""
        b = self._bilan
        classe = self._classe_vitesse(b["lecteur"])
        self.config.setdefault("faces_lecteur", {})[b["lecteur"]] = "1" + ("@" + classe if classe else "")
        execution.enregistrer_config(self.config)
        p = bilan_lecteur.point_tetes(sortie, True)
        b["points"] = [p if q.get("cle") == "tetes" else q for q in b["points"]]
        self.journaliser(_f("Lecteur {0} : simple face (retenu). Têtes de lecture : {1}", b["lecteur"], p["resume"]),
                         "info")
        if self._vue_bilan():
            self._bilan_vue.resultat(p)
            self._bilan_vue.montrer_signal({h: v for h, v in histos.items() if h == 0},
                                           {h: v for h, v in regs.items() if h == 0})
        if b.get("fini"):
            self._bilan_fin()

    def _bilan_protection(self):
        b = self._bilan
        if self._vue_bilan():
            self._bilan_vue.debut("protection")
        self.executer(commandes.broche(self.prefixe, b["lecteur"], 28, self.var_device.get()),
                      _("Bilan 5/5 : protection de la disquette"),
                      apres=self._bilan_protection_lue)

    def _bilan_protection_lue(self, code, sortie):
        self._bilan_ajouter(bilan_lecteur.point_protection(sortie))
        haut = analyse.niveau_broche(sortie)
        l = self.lecteurs.get(self._bilan["lecteur"])
        if l is not None and haut is not None:
            l["protegee"] = not haut          # le cadenas de la colonne de gauche suit le bilan
        if self._vue_bilan() and haut is not None:
            self._bilan_vue.protection(not haut)
        self._bilan_fin()

    def _bilan_fin(self, arrete=False):
        import datetime
        self.carte.fin_test()
        self._silencieux = self._recherche_active = False
        if arrete:
            self.journaliser(_("Bilan de santé interrompu."), "alerte")
            if self._vue_bilan():
                self._bilan_vue.interrompu()
            return
        b = self._bilan
        b["fini"] = True
        if not any(p.get("cle") == "modele" for p in b["points"]):
            # ce que GreasED savait du lecteur pendant ce bilan : sans cette ligne, un compte rendu « tête du haut »
            # d'un simple face ne disait pas si « simple face » avait été pris en compte (Tandon, 12/12/2026)
            fiche = self._fiche_lecteur(b["lecteur"])
            nom = str(self.config.get("nom_lecteur", {}).get(b["lecteur"]) or "")
            v_faces = str(self.config.get("faces_lecteur", {}).get(b["lecteur"]) or "")
            if self._simple_face(b["lecteur"]):
                faces = _("simple face")
            elif v_faces.startswith("2") or (fiche and fiche.get("faces") == 2):
                faces = _("double face")
            else:
                faces = _("double face (ou non indiqué)")
            # le nom donné par l'utilisateur (« Sony MPF920 (2008) »), et la fiche utilisée s'il diffère :
            # n'afficher que la fiche faisait disparaître « (2008) » (12/12/2026)
            texte = ((_f("{0}, {1}.", nom or fiche["modele"], faces) if nom in ("", fiche["modele"]) else
                      _f("{0} (fiche {1}), {2}.", nom, fiche["modele"], faces)) if fiche else
                     _f("{0} (pas de fiche dans la base), {1}.", nom, faces) if nom else
                     _f("aucun modèle indiqué dans « Mes lecteurs », {0}.", faces))
            b["points"].append(bilan_lecteur.point("modele", _("Lecteur indiqué"), bilan_lecteur.INFO, texte))
        date = langue.date_lisible(datetime.date.today().isoformat())
        niveau, phrase = bilan_lecteur.synthese(b["points"])
        self.var_statut.set(_("Bilan de santé : ") + phrase)
        self.journaliser(_("Bilan de santé : ") + phrase, {"ok": "ok", "alerte": "alerte"}.get(niveau, "erreur"))
        l = self.lecteurs.get(b["lecteur"])
        if l is not None:
            l["bilan"] = {"niveau": niveau, "date": datetime.date.today().isoformat()}
            self.config["lecteurs"] = self.lecteurs
            inventaire.depuis_adresse(self.config, b["lecteur"], l)
            execution.enregistrer_config(self.config)
            self._afficher_lecteurs()
        if self._vue_bilan():
            # le dessin reste à l'écran ; le compte rendu détaillé (copiable) s'ouvre d'un clic
            self._bilan_vue.rapport = lambda: FenetreBilan(self.racine, b["lecteur"], date, b["points"])
            self._bilan_vue.fin(niveau, phrase)
        else:
            FenetreBilan(self.racine, b["lecteur"], date, b["points"])

    # -- Trouver mon lecteur ---------------------------------------------------------------
    ADRESSES = ["A", "B", "0", "1", "2", "3"]

    def trouver_lecteur(self):
        """Pour chaque adresse : retour en piste 0 (la tête répond ?) puis vitesse (le disque tourne ?)."""
        if not self._gw_pret():
            return
        self._recherche = {"reste": list(self.ADRESSES), "resultats": {}}
        self._adresses_essayees = True
        # les adresses vides échouent normalement : ni fenêtre d'échec ni fiche de dépannage
        self._silencieux = self._recherche_active = True
        self._afficher_details(True)
        self.journaliser(_("Recherche du lecteur : essai de chaque adresse."), "titre")
        self._recherche_suivante()

    def _recherche_suivante(self):
        r = self._recherche
        if (self._dernier_arret and r["resultats"]) or not r["reste"]:
            self.carte.fin_test()
            self._silencieux = self._recherche_active = self._adresses_essayees = False
            return None if self._dernier_arret else self._bilan_recherche()
        code = r["reste"].pop(0)
        r["code"] = code
        self.carte.mode_test(int(self.d_cylmax.get()), (0,), _f("Recherche du lecteur : adresse {0}", code))
        self.carte.test["piste"] = 10.0     # la tête part de plus loin : le retour en 0 se voit
        self._aller_tete(0)
        self.executer(commandes.seek(self.prefixe, code, 0, self.var_device.get()),
                      _f("Recherche du lecteur : adresse {0}, la tête répond-elle ?", code),
                      apres=lambda c, s: self._recherche_seek(code, c, s))

    def _recherche_seek(self, code, retour, sortie):
        r = self._recherche
        if self._dernier_arret:
            return self._recherche_suivante()
        if re.search(r"Invalid unit number", sortie):
            # l'appareil ne gère pas cette adresse (ex. : 3 sur certaines cartes) : rien à tester
            r["resultats"][code] = "indisponible"
            self.carte.resultat_tete(None)
            return self.racine.after(200, self._recherche_suivante)
        if retour != 0 or analyse.echec_detecte(sortie):
            self.carte.resultat_tete(False)
            r["resultats"][code] = None
            return self.racine.after(500, self._recherche_suivante)
        self.carte.resultat_tete(True)
        self.executer(commandes.rpm(self.prefixe, code, 3, self.var_device.get()),
                      _f("Recherche du lecteur : adresse {0}, le disque tourne-t-il ?", code),
                      apres=lambda c, s: self._recherche_rpm(code, s))

    def _recherche_rpm(self, code, sortie):
        rpm = None if self._dernier_arret else analyse.vitesse_mediane(sortie)
        self._recherche["resultats"][code] = rpm or 0
        self.racine.after(500, self._recherche_suivante)

    def _bilan_recherche(self):
        """Résultat pour un débutant : d'abord la réponse (où est le lecteur, que faire), le détail
        des essais ensuite."""
        res = self._recherche["resultats"]
        indispo = [c for c in self.ADRESSES if res.get(c) == "indisponible"]
        repondent = [c for c in self.ADRESSES if res.get(c) is not None and c not in indispo]
        tournent = [c for c in repondent if res.get(c)]
        immobiles = [c for c in repondent if not res.get(c)]
        absents = [c for c in self.ADRESSES if res.get(c) is None]
        liste = ", ".join

        def meme_vitesse(a, b):
            return abs(res[a] - res[b]) <= 0.02 * res[b]
        # Lecteurs « réels » : les lettres qui font tourner un disque ; un numéro qui tourne à la même
        # vitesse qu'une lettre est le même lecteur vu par un autre fil (ex. : 1 = B sur une nappe de PC).
        lettres = [c for c in tournent if c in ("A", "B")]
        # les trois numéros 0, 1, 2 ne répondent pas toujours (Tandon, 18/12/2026 : A et B, mais pas 0)
        seul_ab = None
        if len(lettres) == 2 and not all(res.get(c) is not None for c in ("0", "1", "2")):
            seul_ab = self._un_seul_lecteur_a_b(res["A"], res["B"])
        if seul_ab:
            lettres = [seul_ab]
        lecteurs = list(lettres) or [c for c in tournent]
        alias = {}
        for c in tournent:
            if c in lecteurs:
                continue
            pareil = [l for l in lecteurs if meme_vitesse(c, l)]
            if pareil:
                alias[c] = pareil[0]
            else:
                lecteurs.append(c)
        # Un seul lecteur dont toutes les sélections sont fermées (cavaliers DS0 à DS3, ou « shunt » des
        # lecteurs anciens) répond à toutes les adresses : A, B et les numéros 0, 1, 2. Deux lecteurs de PC
        # normaux ne font jamais répondre les trois numéros (cas réel : Tandon du TRS-80 Model 4P, 6/12/2026).
        numeros = [c for c in repondent if c in ("0", "1", "2")]
        # A, sur le Tandon, ne répond pas toujours (constaté : B, 0, 1, 2 seulement lors d'un 2e essai) : on se
        # fonde donc sur les trois numéros, qui ne répondent jamais ensemble avec des lecteurs de PC normaux.
        partout = (bool(lettres) and len(numeros) == 3
                   and all(meme_vitesse(c, lettres[0]) for c in lettres + numeros if res.get(c)))

        def decrire(c):
            v = langue.nombre(res[c], 0)
            if 350 <= res[c] <= 370:
                return _f("{0} : disque à {1} tours/min, sans doute un lecteur 5¼\" haute densité (1,2 Mo)", c, v)
            return _f("{0} : disque à {1} tours/min", c, v)
        if partout:
            courant = self.config.get("drive")
            garde = courant if courant in lettres else lettres[0]
            verdict = _f("Un seul lecteur semble répondre à toutes les adresses ({0}).", liste(repondent))
            conseil = _f("Le disque y tourne à {0} tours par minute. Ses réglages de sélection (cavaliers DS0 à DS3, "
                         "ou « shunt » sur les lecteurs anciens) sont sans doute tous fermés : c'est normal pour un "
                         "lecteur récupéré dans un ordinateur qui le voulait ainsi.\n\n"
                         "  • Seul sur la nappe, il fonctionne : utilisez {1}.\n"
                         "  • Pour le brancher avec un autre lecteur, il ne faut laisser fermée qu'une seule "
                         "sélection (en général DS1 sur une nappe de PC torsadée), sinon les deux lecteurs "
                         "répondraient en même temps.", langue.nombre(res[garde], 0), garde)
            lecteurs, alias, immobiles = [garde], {}, []
            for c in list(self.lecteurs):
                if c != garde:
                    del self.lecteurs[c]      # même lecteur vu à une autre adresse : ne pas l'afficher deux fois
            self.config["lecteurs"] = self.lecteurs
            execution.enregistrer_config(self.config)
            self._afficher_lecteurs()
        elif not repondent:
            verdict = _("Aucun lecteur trouvé.")
            conseil = _("Vérifiez dans cet ordre :\n"
                        "  1. le lecteur est-il alimenté ? (son voyant s'allume-t-il un instant ?)\n"
                        "  2. la nappe est-elle dans le bon sens ? Le fil rouge va du côté de la broche 1, "
                        "sur la carte comme sur le lecteur ;\n"
                        "  3. la nappe elle-même : essayez-en une autre si vous pouvez.")
        elif len(lecteurs) == 1:
            c = lecteurs[0]
            verdict = _f("Votre lecteur est en {0}.", c)
            conseil = _f("Le disque y tourne normalement ({0} tours par minute).", langue.nombre(res[c], 0))
            if c not in ("A", "B"):
                conseil += " " + _("Ce lecteur est réglé « à l'ancienne » (on dit adressage Shugart), comme "
                                  "sur Amiga, Atari ou PC-98 : cela fonctionne très bien, il suffit d'utiliser "
                                  "ce numéro.")
        elif lecteurs:
            verdict = _f("{0} lecteurs trouvés : {1}.", len(lecteurs), liste(lecteurs))
            conseil = "\n".join("  • " + decrire(c) for c in lecteurs)
        else:
            verdict = _f("Un lecteur répond en {0}, mais aucun trou d'index n'est détecté.", liste(immobiles))
            conseil = _("Le plus souvent, il n'y a simplement pas de disquette, ou le levier du lecteur 5¼\" est "
                        "ouvert : insérez une disquette, fermez le levier et relancez le test. Si la disquette "
                        "était bien en place, regardez si le disque tourne : sinon, sur un 5¼\", vérifiez "
                        "l'alimentation 12 V et la courroie.")
        autres = list(alias) + ([c for c in immobiles] if tournent else [])
        if autres:
            conseil += "\n\n" + _f("Les adresses {0} répondent aussi : ce sont les mêmes lecteurs, joints par "
                                    "d'autres chemins du câble. Rien à faire, utilisez les lettres ci-dessus.",
                                    liste(autres))
        detail = [_("Détail des essais :")]
        for c in tournent:
            detail.append(_f("  {0} : le lecteur répond et le disque tourne", c))
        for c in immobiles:
            detail.append(_f("  {0} : le lecteur répond, aucun trou d'index détecté (pas de disquette ?)", c))
        if absents:
            detail.append(_f("  {0} : pas de lecteur à cette adresse (normal)", liste(absents)))
        if indispo:
            detail.append(_f("  {0} : adresse non gérée par votre appareil (normal)", liste(indispo)))
        # La vitesse mesurée ici remplace celle d'avant : sinon le bandeau, la colonne de gauche et la mémoire
        # « 40 ou 80 pistes » gardaient l'ancien lecteur (cas réel, 6/12/2026 : Tandon à 298 tr/min branché en B
        # à la place du Teac, encore affiché à 360 tr/min, et lu avec un pas de tête de 2).
        for c in lecteurs:
            if res.get(c):
                self._noter_vitesse_mesuree(c, res[c])
        if alias:
            # « 1 » qui tourne comme « B » : le même TEAC vu par un autre fil de la nappe. Ne pas l'afficher comme
            # un second lecteur dans la colonne de gauche (constaté le 12/12/2026).
            for c in alias:
                self.lecteurs.pop(c, None)
            self.config["lecteurs"] = self.lecteurs
            execution.enregistrer_config(self.config)
            self._afficher_lecteurs()
        if seul_ab:
            self._garder_un_seul(seul_ab)
        meilleur = lecteurs[0] if lecteurs else (repondent[0] if repondent else None)
        texte = verdict + "\n\n" + conseil + "\n\n" + "\n".join(detail)
        self.var_statut.set(verdict)
        self.journaliser(_("Lecteur pas trouvé ? : ") + verdict, "ok" if tournent else "alerte" if repondent else "erreur")
        for ligne in detail[1:]:
            self.journaliser(ligne.strip(), "info")
        titre = _("Lecteur pas trouvé ? — résultat")
        if meilleur:
            choix_possibles = lecteurs[:3] if lecteurs else [meilleur]
            question_txt = (_f("Utiliser {0} dans toutes les pages de GreasED ?", meilleur) if len(choix_possibles) == 1
                            else _("Quel lecteur utiliser dans toutes les pages de GreasED ? (vous pourrez changer "
                                   "à tout moment en cliquant sur un lecteur, colonne de gauche)"))
            boutons = ((_("Non merci"), False),) + tuple((_f("Utiliser {0}", c), c) for c in choix_possibles)
            choix = Dialogue(self.racine, titre, texte + "\n\n" + question_txt, boutons=boutons, hauteur=20).resultat
            if choix:
                self.utiliser_lecteur(choix)
        else:
            Dialogue(self.racine, titre, texte, hauteur=16)

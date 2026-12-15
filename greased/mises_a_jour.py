"""Recherche des nouvelles versions de GreasED et des outils Greaseweazle (gw).

GreasED ne télécharge et n'installe rien tout seul : il interroge GitHub (au plus une fois par jour,
si l'utilisateur ne l'a pas désactivé) et, si une version plus récente existe, propose d'ouvrir la
page de téléchargement dans le navigateur. Sans Internet, la recherche échoue en silence.
"""
import json
import re
import time
import urllib.request

URL_GREASED = "https://api.github.com/repos/depecheminds/GreasED/releases/latest"
URL_GW = "https://api.github.com/repos/keirf/greaseweazle/releases/latest"
PAGE_GREASED = "https://github.com/depecheminds/GreasED/releases/latest"
PAGE_GW = "https://github.com/keirf/greaseweazle/releases/latest"
INTERVALLE = 24 * 3600          # une recherche automatique par jour au plus
DELAI_RESEAU = 6                # secondes


def numeros(version):
    """« v0.22.0 », « 1.23+dirty », « 1.23b » → (0, 22, 0), (1, 23)… ; None si illisible."""
    if not version:
        return None
    m = re.match(r"\s*v?(\d+(?:\.\d+)*)", str(version))
    if not m:
        return None
    t = [int(x) for x in m.group(1).split(".")]
    while len(t) > 1 and t[-1] == 0:      # 1.23.0 == 1.23
        t.pop()
    return tuple(t)


def plus_recente(disponible, installee):
    """Vrai si « disponible » est strictement plus récente que « installee » (False si l'une est illisible)."""
    a, b = numeros(disponible), numeros(installee)
    return bool(a and b and a > b)


def lire_release(donnees):
    """Réponse JSON de l'API GitHub (« releases/latest ») → dict(version, page, notes) ou None."""
    if not isinstance(donnees, dict) or donnees.get("draft") or donnees.get("prerelease"):
        return None
    tag = donnees.get("tag_name") or ""
    if not numeros(tag):
        return None
    return {"version": tag.lstrip("vV"), "page": donnees.get("html_url") or "",
            "notes": (donnees.get("body") or "").strip()}


def telecharger(url, delai=DELAI_RESEAU):
    """Interroge l'API GitHub. Lève une exception en cas de problème réseau (à attraper par l'appelant)."""
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json",
                                               "User-Agent": "GreasED"})
    with urllib.request.urlopen(req, timeout=delai) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def derniere_version(url, lecteur=telecharger):
    """Dernière version publiée, ou None (pas de réseau, réponse inattendue…)."""
    try:
        return lire_release(lecteur(url))
    except Exception:
        return None


def recherche_due(config, maintenant=None):
    """Recherche automatique : activée (par défaut) et pas déjà faite dans les dernières 24 h."""
    if not config.get("maj_auto", True):
        return False
    maintenant = time.time() if maintenant is None else maintenant
    try:
        derniere = float(config.get("maj_derniere", 0))
    except (TypeError, ValueError):
        derniere = 0
    return maintenant - derniere >= INTERVALLE or derniere > maintenant


def a_signaler(release, installee, ignoree=None):
    """La version trouvée mérite-t-elle un message ? (plus récente, et pas « ignorée » par l'utilisateur)."""
    if not release or not plus_recente(release["version"], installee):
        return False
    return not (ignoree and numeros(ignoree) == numeros(release["version"]))


def resume_notes(notes, limite=700):
    """Début lisible des notes de version (Markdown simplifié, sans images ni balises)."""
    lignes = []
    for l in (notes or "").splitlines():
        l = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", l)            # images
        l = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", l)        # liens → texte
        l = re.sub(r"<[^>]+>", "", l)
        l = re.sub(r"^#+\s*", "", l).replace("**", "").replace("`", "").rstrip()
        if l.strip() or (lignes and lignes[-1]):
            lignes.append(l)
    texte = "\n".join(lignes).strip()
    return texte if len(texte) <= limite else texte[:limite].rsplit(" ", 1)[0] + "…"


# -- Dans l'interface ------------------------------------------------------------------------------

class MiseAJourMixin:
    """Bandeau « nouvelle version disponible » et recherche manuelle (voir interface.Application)."""

    def _zone_maj(self, avant):
        """Emplacement des bandeaux, sous l'en-tête ; rien n'est affiché tant qu'il n'y a rien à dire."""
        import tkinter as tk
        from . import theme as T
        self._cadre_maj = tk.Frame(self.racine, background=T.COQUE_SOMBRE)
        self._avant_maj = avant
        self._bandeaux_maj = {}

    def _recherche_maj_auto(self):
        if recherche_due(self.config):
            self.rechercher_maj(manuelle=False)

    def rechercher_maj(self, manuelle=True):
        import threading
        from .langue import _
        if getattr(self, "_maj_en_cours", False):
            return
        self._maj_en_cours = True
        if manuelle:
            self.journaliser(_("Recherche de nouvelles versions sur GitHub…"), "info")

        def chercher():
            r = (derniere_version(URL_GREASED), derniere_version(URL_GW))
            self.racine.after(0, lambda: self._maj_trouvee(*r, manuelle=manuelle))
        threading.Thread(target=chercher, daemon=True).start()

    def _maj_trouvee(self, greased, gw, manuelle=False):
        from . import VERSION, VERSION_GW_REFERENCE, execution
        from .langue import _, _f
        self._maj_en_cours = False
        if greased is None and gw is None:
            if manuelle:
                from .composants import info
                info(self.racine, _("Mises à jour"),
                     _("Impossible de joindre GitHub pour le moment (pas de connexion Internet, pare-feu ou "
                       "service indisponible). Rien n'a changé : réessayez plus tard, ou consultez la page "
                       "des versions dans votre navigateur."))
            return
        self.config["maj_derniere"] = time.time()
        execution.enregistrer_config(self.config)
        installee_gw = (self.version_gw or "").split("+")[0] or None
        messages = []
        if greased and a_signaler(greased, VERSION, None if manuelle else self.config.get("maj_ignoree_greased")):
            self._bandeau_maj("greased", _f("GreasED {0} est disponible (vous avez la {1}).", greased["version"], VERSION),
                              greased, PAGE_GREASED)
            messages.append(_f("GreasED {0} est disponible.", greased["version"]))
        if gw and installee_gw and a_signaler(gw, installee_gw, None if manuelle else self.config.get("maj_ignoree_gw")):
            texte = _f("Outils Greaseweazle {0} disponibles (vous avez la {1}).", gw["version"], installee_gw)
            if plus_recente(gw["version"], VERSION_GW_REFERENCE):
                texte += " " + _f("GreasED est préparé pour la {0} : en cas de doute, attendez la prochaine "
                                  "version de GreasED.", VERSION_GW_REFERENCE)
            self._bandeau_maj("gw", texte, gw, PAGE_GW)
            messages.append(_f("Greaseweazle {0} est disponible.", gw["version"]))
        for m in messages:
            self.journaliser(m, "info")
        if manuelle and not messages:
            from .composants import info
            lignes = [_f("GreasED {0} : c'est la dernière version.", VERSION)]
            if gw and installee_gw:
                lignes.append(_f("Outils Greaseweazle {0} : c'est la dernière version.", installee_gw))
            elif gw:
                lignes.append(_f("Dernière version des outils Greaseweazle : {0}.", gw["version"]))
            info(self.racine, _("Mises à jour"), "\n".join(lignes))

    def _bandeau_maj(self, cle, texte, release, page):
        import tkinter as tk
        import webbrowser
        from . import theme as T
        from .langue import _
        ancien = self._bandeaux_maj.pop(cle, None)
        if ancien:
            ancien.destroy()
        b = tk.Frame(self._cadre_maj, background=T.ENCART, highlightthickness=1, highlightbackground=T.ORANGE,
                     padx=10, pady=3)
        b.pack(fill="x", padx=10, pady=(4, 0))
        self._bandeaux_maj[cle] = b
        tk.Label(b, text="⬆", font=(self.police, 12, "bold"), fg=T.ACCENT, bg=T.ENCART).pack(side="left", padx=(0, 10))
        lab = tk.Label(b, text=texte, font=(self.police, 10), fg=T.ENCRE, bg=T.ENCART, justify="left", anchor="w")
        lab.pack(side="left", fill="x", expand=True)
        from .composants import replier_auto
        replier_auto(lab)

        def fermer(ignorer=False):
            if ignorer:
                self.config["maj_ignoree_" + cle] = release["version"]
                from . import execution
                execution.enregistrer_config(self.config)
            self._bandeaux_maj.pop(cle, None)
            b.destroy()
            if not self._bandeaux_maj:
                self._cadre_maj.pack_forget()

        def ouvrir():
            webbrowser.open(release.get("page") or page)
            self.journaliser(_("Page de téléchargement ouverte dans le navigateur. Une fois le zip téléchargé, "
                               "décompressez-le dans un nouveau dossier ; vos réglages sont conservés."), "info")

        from .composants import Bouton
        for texte_b, cmd, style, ic in ((_("Télécharger…"), ouvrir, "PetitPrimaire.TButton", "importer"),
                                        (_("Nouveautés"), lambda: self._notes_maj(release), "Petit.TButton", "info"),
                                        (_("Plus tard"), fermer, "Petit.TButton", None),
                                        (_("Ignorer cette version"), lambda: fermer(True), "Petit.TButton", None)):
            Bouton(b, text=texte_b, command=cmd, style=style, icone=ic).pack(side="right", padx=(6, 0))
        if not self._cadre_maj.winfo_ismapped():
            self._cadre_maj.pack(fill="x", before=self._avant_maj)

    def _notes_maj(self, release):
        from .composants import info
        from .langue import _, _f
        notes = resume_notes(release.get("notes"))
        info(self.racine, _f("Nouveautés de la version {0}", release["version"]),
             (notes or _("Pas de description pour cette version.")) + "\n\n"
             + _("La liste complète est sur la page de téléchargement (bouton « Télécharger… »)."))

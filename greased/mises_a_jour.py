"""Recherche des nouvelles versions de GreasED et des outils Greaseweazle (gw).

GreasED interroge (au plus une fois par jour, si l'utilisateur ne l'a pas désactivé) :
  * UpdatED, le dépôt public des versions de depecheminds (manifeste signé en Ed25519, voir updated.py) ;
    s'il ne répond pas, la page des versions (Releases) de GreasED sur GitHub ;
  * la page des versions des outils Greaseweazle (keirf/greaseweazle).
Si une version plus récente existe, un bandeau la propose. Rien n'est installé sans un clic de
l'utilisateur. Avec GreasED.exe (Windows), « Installer » télécharge la version signée d'UpdatED, vérifie
signature, taille et SHA-256, la déballe à part (.maj), puis GreasED se ferme : un petit script remplace
ses fichiers (l'ancienne version est gardée dans .ancienne-version) et le relance. Depuis les sources, ou
pour les outils gw, « Télécharger… » ouvre la page dans le navigateur. Sans Internet, tout échoue en silence.
"""
import json
import os
import re
import shutil
import subprocess
import sys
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


# -- UpdatED : versions signées et installation d'un clic ------------------------------------------

APP_UPDATED = "greased"
DOSSIER_MAJ = ".maj"                 # déballage de la nouvelle version, script et compte rendu
DOSSIER_ANCIENNE = ".ancienne-version"


def dossier_application():
    """Le dossier de GreasED : celui de GreasED.exe, ou celui de lancer_greased.pyw depuis les sources."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def outil_updated(dossier=None):
    from . import CLE_UPDATED, VERSION, updated
    return updated.UpdatED(APP_UPDATED, VERSION, CLE_UPDATED, dossier or dossier_application())


def release_updated(manifeste, langue="fr"):
    """Manifeste UpdatED (déjà vérifié) → même forme que lire_release, avec le manifeste pour l'installer."""
    notes = manifeste.get("notes") or {}
    if isinstance(notes, dict):
        notes = notes.get(langue) or notes.get("fr") or notes.get("en") or ""
    return {"version": str(manifeste["version"]).lstrip("vV"), "page": PAGE_GREASED,
            "notes": str(notes).strip(), "manifeste": manifeste, "taille": manifeste.get("taille")}


def derniere_version_updated(outil=outil_updated):
    """Dernière version signée de GreasED dans UpdatED ; None si UpdatED ne répond pas ou refuse le manifeste.

    Si GreasED est à jour, rend la version installée (sans manifeste) : la recherche a bien abouti."""
    from . import VERSION
    from .langue import LANGUE
    try:
        m = outil().verifier()
    except Exception:
        return None
    if m is None:
        return {"version": VERSION, "page": PAGE_GREASED, "notes": "", "manifeste": None}
    return release_updated(m, LANGUE)


def derniere_version_greased(outil=outil_updated, lecteur=telecharger):
    """UpdatED d'abord ; s'il ne répond pas (pas encore de version publiée, réseau filtré…), la page
    Releases de GreasED sur GitHub, qui ne sert qu'à ouvrir la page de téléchargement."""
    return derniere_version_updated(outil) or derniere_version(URL_GREASED, lecteur)


def installation_possible(dossier=None, gele=None, plateforme=None):
    """(True, "") si « Installer » peut remplacer GreasED sur place, sinon (False, raison)."""
    from .langue import _
    gele = getattr(sys, "frozen", False) if gele is None else gele
    plateforme = sys.platform if plateforme is None else plateforme
    dossier = dossier or dossier_application()
    if not gele or not plateforme.startswith("win"):
        return False, _("GreasED est lancé depuis ses sources : téléchargez la nouvelle version, ou mettez-la à "
                        "jour avec git.")
    if os.path.isdir(os.path.join(dossier, ".git")):
        return False, _("Version de développement (dossier git) : mettez-la à jour avec git.")
    if not os.access(dossier, os.W_OK):
        return False, _("Le dossier de GreasED est protégé en écriture (par exemple dans « Program Files ») : "
                        "téléchargez la nouvelle version et décompressez-la dans un dossier à vous.")
    return True, ""


def preparer_installation(release, dossier=None, progression=None, outil=outil_updated, exe=None):
    """Télécharge et vérifie la version signée, la déballe dans .maj/neuf et écrit le script d'installation.

    Rend le chemin du script. Lève updated.ErreurMaj (ou OSError) si quelque chose ne va pas : rien n'est
    alors changé dans le dossier de GreasED."""
    from . import updated
    from .langue import _f
    dossier = dossier or dossier_application()
    exe = exe or os.path.basename(sys.executable)
    maj = os.path.join(dossier, DOSSIER_MAJ)
    shutil.rmtree(maj, ignore_errors=True)
    neuf = os.path.join(maj, "neuf")
    os.makedirs(neuf)
    # Fichier vide à la place de l'exécutable : updated.py met de côté chaque fichier qu'il remplace (dans
    # .ancienne-version, qu'il crée à ce moment-là) et échoue si ce dossier n'existe pas ; le zip doit le remplacer.
    temoin = os.path.join(neuf, exe)
    open(temoin, "wb").close()
    try:
        try:
            outil(neuf).installer(release["manifeste"], progression)
        except OSError:
            if os.path.getsize(temoin) == 0:
                raise updated.ErreurMaj(_f("La version téléchargée ne contient pas {0} : mise à jour annulée.", exe))
            raise
        if os.path.getsize(temoin) == 0:
            raise updated.ErreurMaj(_f("La version téléchargée ne contient pas {0} : mise à jour annulée.", exe))
        shutil.rmtree(os.path.join(neuf, DOSSIER_ANCIENNE), ignore_errors=True)    # le témoin, mis de côté
    except BaseException:
        shutil.rmtree(maj, ignore_errors=True)          # rien n'a changé dans le dossier de GreasED
        raise
    script = os.path.join(maj, "installer.cmd")
    with open(script, "w", encoding="ascii", newline="\r\n") as f:
        f.write(SCRIPT_INSTALLATION)
    return script


def lancer_installation(script, version_neuve, dossier=None, exe=None):
    """Lance le script (invisible), qui attend la fermeture de GreasED. L'appelant ferme ensuite GreasED."""
    from . import VERSION
    dossier = dossier or dossier_application()
    env = dict(os.environ, GREASED_PID=str(os.getpid()), GREASED_APP=dossier,
               GREASED_MAJ=os.path.join(dossier, DOSSIER_MAJ), GREASED_EXE=exe or os.path.basename(sys.executable),
               GREASED_VERSION=VERSION, GREASED_NOUVELLE=str(version_neuve))
    systeme = os.environ.get("SystemRoot", r"C:\Windows")
    subprocess.Popen([os.path.join(systeme, "System32", "cmd.exe"), "/d", "/c", script], env=env,
                     cwd=os.path.dirname(script), close_fds=True,
                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
                     | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))


def bilan_installation(dossier=None):
    """Après une installation : (« ok » | « echec_… », détail) lu dans .maj/resultat.txt, ou None.
    Le dossier .maj est ensuite effacé."""
    dossier = dossier or dossier_application()
    maj = os.path.join(dossier, DOSSIER_MAJ)
    if not os.path.isdir(maj):
        return None
    resultat = None
    try:
        with open(os.path.join(maj, "resultat.txt"), encoding="ascii", errors="replace") as f:
            mots = f.read().split()
        if mots:
            resultat = (mots[0], " ".join(mots[1:]))
    except OSError:
        pass
    shutil.rmtree(maj, ignore_errors=True)
    return resultat


# Script Windows qui remplace les fichiers une fois GreasED fermé (un exécutable en marche ne peut pas
# être remplacé). Les chemins arrivent par l'environnement : le fichier reste en ASCII, quels que soient
# les accents du dossier. Pas de bloc ( ) contenant un chemin : un « ) » dans le chemin les casserait.
SCRIPT_INSTALLATION = r"""@echo off
rem GreasED : installation d'une mise a jour UpdatED. Ecrit par GreasED, efface au demarrage suivant.
setlocal EnableExtensions
set "S=%SystemRoot%\System32"
set "N=%GREASED_MAJ%\neuf"
set "A=%GREASED_APP%\.ancienne-version"
set "L=%GREASED_MAJ%\installation.txt"
set "R=%GREASED_MAJ%\resultat.txt"
set "ECHEC="
set /a ATTENTE=0
>"%L%" echo GreasED %GREASED_VERSION% vers %GREASED_NOUVELLE%

:attente
"%S%\tasklist.exe" /FI "PID eq %GREASED_PID%" /NH 2>nul | "%S%\find.exe" " %GREASED_PID% " >nul
if errorlevel 1 goto ferme
set /a ATTENTE+=1
if %ATTENTE% GEQ 90 goto toujours_ouvert
"%S%\ping.exe" -n 2 127.0.0.1 >nul
goto attente

:toujours_ouvert
>"%R%" echo echec_fermeture
goto fin

:ferme
"%S%\ping.exe" -n 2 127.0.0.1 >nul
if exist "%A%" rd /s /q "%A%"
mkdir "%A%"
if errorlevel 1 goto echec_sauvegarde
for /d %%D in ("%N%\*") do call :sauver_dossier "%%~nxD"
for %%F in ("%N%\*") do call :sauver_fichier "%%~nxF"
if defined ECHEC goto echec_sauvegarde
>"%A%\VERSION.txt" echo GreasED %GREASED_VERSION%

"%S%\robocopy.exe" "%N%" "%GREASED_APP%" /E /R:10 /W:1 /NP /NFL /NDL >>"%L%"
if errorlevel 8 goto restaurer
>"%R%" echo ok %GREASED_NOUVELLE%
rd /s /q "%N%"
goto relancer

:restaurer
"%S%\robocopy.exe" "%A%" "%GREASED_APP%" /E /R:10 /W:1 /NP /NFL /NDL /XF VERSION.txt >>"%L%"
>"%R%" echo echec_copie
goto relancer

:echec_sauvegarde
>"%R%" echo echec_sauvegarde
goto relancer

:sauver_dossier
if not exist "%GREASED_APP%\%~1\" goto :eof
"%S%\robocopy.exe" "%GREASED_APP%\%~1" "%A%\%~1" /E /R:2 /W:1 /NP /NFL /NDL >>"%L%"
if errorlevel 8 set "ECHEC=1"
goto :eof

:sauver_fichier
if not exist "%GREASED_APP%\%~1" goto :eof
copy /y "%GREASED_APP%\%~1" "%A%\" >>"%L%"
if errorlevel 1 set "ECHEC=1"
goto :eof

:relancer
start "" "%GREASED_APP%\%GREASED_EXE%"

:fin
endlocal
"""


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
            r = (derniere_version_greased(), derniere_version(URL_GW))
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
        principal = (_("Télécharger…"), ouvrir, "PetitPrimaire.TButton", "importer")
        if cle == "greased" and release.get("manifeste") and installation_possible()[0]:
            principal = (_("Installer"), lambda: self._installer_maj(release, b, lab), "PetitPrimaire.TButton",
                         "mise_a_jour")
        for texte_b, cmd, style, ic in (principal,
                                        (_("Nouveautés"), lambda: self._notes_maj(release), "Petit.TButton", "info"),
                                        (_("Plus tard"), fermer, "Petit.TButton", None),
                                        (_("Ignorer cette version"), lambda: fermer(True), "Petit.TButton", None)):
            Bouton(b, text=texte_b, command=cmd, style=style, icone=ic).pack(side="right", padx=(6, 0))
        if not self._cadre_maj.winfo_ismapped():
            self._cadre_maj.pack(fill="x", before=self._avant_maj)

    def _installer_maj(self, release, bandeau, etiquette):
        """« Installer » : télécharge et vérifie la version signée, puis GreasED se ferme et se relance."""
        import threading
        from . import execution
        from .composants import info, question
        from .langue import _, _f, nombre
        if getattr(self, "_installation_en_cours", False):
            return
        if self.execution is not None:
            return info(self.racine, _("Opération en cours"),
                        _("Une opération est déjà en cours. Attendez qu'elle se termine ou cliquez sur « Arrêter »."))
        taille = release.get("taille") or 0
        texte = _f("GreasED va télécharger la version {0} ({1} Mo), vérifier qu'elle est intacte et bien signée, "
                   "puis se fermer, remplacer ses fichiers et redémarrer.", release["version"],
                   nombre(taille / 1e6, 0) if taille else "?")
        texte += "\n\n" + _("Vos réglages, vos journaux et vos disquettes ne sont pas touchés. L'ancienne version "
                             "est gardée dans le dossier « .ancienne-version » de GreasED.")
        if not question(self.racine, _f("Installer GreasED {0} ?", release["version"]), texte,
                        oui=_("Installer"), non=_("Annuler")):
            return
        self._installation_en_cours = True
        for w in bandeau.winfo_children():
            try:
                w.state(["disabled"])
            except Exception:          # les étiquettes n'ont pas d'état
                pass
        etiquette.configure(text=_f("Téléchargement et vérification de GreasED {0}…", release["version"]))
        self.journaliser(etiquette.cget("text"), "info")

        def travail():
            try:
                resultat = ("ok", preparer_installation(release))
            except Exception as e:          # ErreurMaj (signature, empreinte, réseau…) ou OSError (disque)
                resultat = ("erreur", str(e))
            self.racine.after(0, lambda: fin(*resultat))

        def fin(etat, detail):
            from . import VERSION
            self._installation_en_cours = False
            if etat != "ok":
                for w in bandeau.winfo_children():
                    try:
                        w.state(["!disabled"])
                    except Exception:
                        pass
                etiquette.configure(text=_f("GreasED {0} est disponible (vous avez la {1}).", release["version"],
                                            VERSION))
                self.journaliser(_f("Mise à jour non installée : {0}", detail), "erreur")
                return info(self.racine, _("Mise à jour non installée"),
                            _f("Rien n'a été changé. {0}", detail) + "\n\n"
                            + _("Vous pouvez réessayer plus tard, ou télécharger la nouvelle version depuis la page "
                                "des versions (bouton « Nouveautés » puis la page de téléchargement)."))
            try:
                lancer_installation(detail, release["version"])
            except OSError as e:
                bilan_installation()
                return info(self.racine, _("Mise à jour non installée"), _f("Rien n'a été changé. {0}", e))
            self.journaliser(_("GreasED se ferme pour installer la mise à jour, puis redémarre."), "info")
            execution.enregistrer_config(self.config)
            self.racine.destroy()
        threading.Thread(target=travail, daemon=True, name="maj").start()

    def _bilan_maj_installee(self):
        """Au démarrage qui suit une installation : compte rendu du script, puis ménage du dossier .maj."""
        from .composants import info
        from .langue import _, _f
        bilan = bilan_installation() if getattr(sys, "frozen", False) else None
        if not bilan:
            return
        etat, detail = bilan
        if etat == "ok":
            self.journaliser(_f("Mise à jour installée : GreasED {0}. L'ancienne version est gardée dans le "
                                "dossier « .ancienne-version ».", detail), "ok")
            return
        raisons = {"echec_fermeture": _("GreasED ne s'est pas fermé à temps."),
                   "echec_sauvegarde": _("L'ancienne version n'a pas pu être mise de côté."),
                   "echec_copie": _("Des fichiers n'ont pas pu être remplacés ; l'ancienne version a été remise.")}
        texte = raisons.get(etat, etat)
        self.journaliser(_f("Mise à jour non installée : {0}", texte), "erreur")
        info(self.racine, _("Mise à jour non installée"),
             texte + "\n\n" + _("GreasED fonctionne comme avant. Fermez les autres fenêtres de GreasED et "
                                  "réessayez, ou téléchargez la nouvelle version depuis la page des versions."))

    def _notes_maj(self, release):
        from .composants import info
        from .langue import _, _f
        notes = resume_notes(release.get("notes"))
        info(self.racine, _f("Nouveautés de la version {0}", release["version"]),
             (notes or _("Pas de description pour cette version.")) + "\n\n"
             + _("La liste complète est sur la page de téléchargement (bouton « Télécharger… »)."))

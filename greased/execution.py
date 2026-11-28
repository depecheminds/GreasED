"""Recherche de l'outil « gw » et exécution des commandes en arrière-plan."""

from .langue import _, _f
import importlib.util
import json
import os
import queue
import re
import shutil
import signal
import subprocess
import sys
import threading

EST_WINDOWS = sys.platform.startswith("win")


# --- Configuration -------------------------------------------------------------

def _fichier_config():
    base = os.environ.get("APPDATA") if EST_WINDOWS else None
    base = base or os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "GreasED", "reglages.json")


def charger_config():
    try:
        with open(_fichier_config(), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def enregistrer_config(config):
    chemin = _fichier_config()
    try:
        os.makedirs(os.path.dirname(chemin), exist_ok=True)
        with open(chemin, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
    except OSError:
        pass


# --- Localisation de gw ---------------------------------------------------------

def _dossier_application():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def dossier_journaux():
    """Dossier des journaux : « journaux » à côté de GreasED si possible, sinon dans le
    dossier des réglages. Créé au besoin ; None si aucun n'est accessible en écriture."""
    candidats = [os.path.join(_dossier_application(), "journaux"),
                 os.path.join(os.path.dirname(_fichier_config()), "journaux")]
    for d in candidats:
        try:
            os.makedirs(d, exist_ok=True)
            essai = os.path.join(d, ".essai")
            with open(essai, "w", encoding="utf-8") as f:
                f.write("")
            os.remove(essai)
            return d
        except OSError:
            continue
    return None


def gw_exe_incomplet(chemin):
    """Sous Windows, gw.exe (application « gelée ») ne marche qu'avec la DLL Python
    et le dossier lib livrés à côté de lui dans l'archive officielle."""
    if not (EST_WINDOWS or chemin.lower().endswith(".exe")):
        return False
    dossier = os.path.dirname(os.path.abspath(chemin))
    try:
        dll = any(re.match(r"python3\d*\.dll$", f, re.I) for f in os.listdir(dossier))
    except OSError:
        return True
    return not (dll and os.path.isdir(os.path.join(dossier, "lib")))


MESSAGE_INCOMPLET = (_("Ce gw.exe a été copié seul, sans les fichiers qui l'accompagnent dans "
                     "l'archive Greaseweazle (python311.dll, dossier lib…). Il ne peut pas "
                     "fonctionner. Sélectionnez le gw.exe qui se trouve dans le dossier "
                     "décompressé complet (par exemple greaseweazle-1.23)."))


def _candidats_voisins():
    """gw.exe dans les dossiers « greaseweazle-* » voisins de GreasED."""
    app = _dossier_application()
    trouves = []
    for base in (app, os.path.dirname(app)):
        try:
            noms = sorted(os.listdir(base), reverse=True)
        except OSError:
            continue
        for n in noms:
            if n.lower().startswith("greaseweazle"):
                for exe in ("gw.exe", "gw"):
                    c = os.path.join(base, n, exe)
                    if os.path.isfile(c):
                        trouves.append(c)
    return trouves


def trouver_gw(chemin_config=""):
    """Renvoie (préfixe de commande, description) ou (None, explication)."""
    if chemin_config:
        if not os.path.isfile(chemin_config):
            return None, (_f("L'exécutable choisi dans les réglages (« {0} ») n'existe plus. Sélectionnez-le de nouveau.", chemin_config))
        if EST_WINDOWS and gw_exe_incomplet(chemin_config):
            return None, MESSAGE_INCOMPLET + _f('\n\nFichier en cause : {0}', chemin_config)
        return [os.path.abspath(chemin_config)], _f('exécutable choisi : {0}', chemin_config)
    ignores = []
    candidats = [os.path.join(_dossier_application(), n)
                 for n in (("gw.exe", "gw") if EST_WINDOWS else ("gw",))]
    candidats += _candidats_voisins()
    for c in candidats:
        if os.path.isfile(c):
            if EST_WINDOWS and gw_exe_incomplet(c):
                ignores.append(c)
                continue
            return [c], _f('exécutable trouvé automatiquement : {0}', c)
    trouve = shutil.which("gw")
    if trouve and not (EST_WINDOWS and gw_exe_incomplet(trouve)):
        return [trouve], _f('exécutable trouvé dans le PATH : {0}', trouve)
    if ignores:
        return None, MESSAGE_INCOMPLET + _("\n\nFichier(s) ignoré(s) : ") + ", ".join(ignores)
    if not getattr(sys, "frozen", False) and importlib.util.find_spec("greaseweazle") is not None:
        return ([sys.executable, "-c",
                 _("import sys; from greaseweazle.cli import main; sys.exit(main())")],
                _("module Python « greaseweazle » de l'interpréteur courant"))
    return None, AIDE_INSTALLATION


AIDE_INSTALLATION = _("""Greaseweazle (l'outil « gw ») est introuvable.

Pour l'installer :
• Windows : téléchargez l'archive Windows des outils depuis
  https://github.com/keirf/Greaseweazle/releases et décompressez-la EN ENTIER.
  gw.exe ne fonctionne pas seul : il a besoin des fichiers qui l'accompagnent
  (python3xx.dll, dossier lib…). Laissez-le dans son dossier, puis cliquez sur
  « Choisir gw… » et sélectionnez ce gw.exe.
• Linux / macOS : installez les outils avec pip, par exemple
  « pipx install git+https://github.com/keirf/greaseweazle@latest »,
  puis vérifiez que la commande gw fonctionne dans un terminal.
  Sous Linux, installez aussi la règle udev indiquée dans le wiki
  pour pouvoir accéder à l'appareil sans être administrateur.""")


def lire_version(prefixe, delai=20):
    """Lance « gw info » et lit sa sortie jusqu'à la ligne « Host Tools: ».

    Renvoie (version ou None, sortie, code de retour ou None). On n'attend pas la fin de
    « gw info » : quand un appareil est branché, il interroge ensuite GitHub, ce qui
    peut être lent ou bloqué par un pare-feu."""
    import time
    ex = Execution(list(prefixe) + ["info"])
    ex.demarrer()
    lignes, code, version = [], None, None
    fin = time.monotonic() + delai
    while time.monotonic() < fin:
        try:
            genre, val = ex.file.get(timeout=max(fin - time.monotonic(), 0.1))
        except queue.Empty:
            break
        if genre == "ligne":
            lignes.append(val)
            m = re.search(r"Host Tools:\s*(\S+)", val)
            if m:
                version = m.group(1)
                ex.arreter_net()
                break
        elif genre == "erreur_lancement":
            lignes.append(val)
        elif genre == "fin":
            code = val
            break
    else:
        ex.arreter_net()
    if version is None and code is None:
        ex.arreter_net()
        lignes.append(_f('(aucune réponse complète après {0} secondes)', delai))
    return version, "\n".join(lignes), code


def lister_profils(prefixe, delai=30):
    """Relit la liste des profils dans « gw read --help ». Liste vide si échec."""
    try:
        r = subprocess.run(list(prefixe) + ["read", "--help"], stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                           timeout=delai, env=_env(), **_options_processus())
    except (OSError, subprocess.TimeoutExpired):
        return []
    return extraire_profils(r.stdout.decode("utf-8", "replace"))


def extraire_profils(texte_aide):
    if "FORMAT options:" not in texte_aide:
        return []
    bloc = texte_aide.split("FORMAT options:", 1)[1]
    noms = []
    for ligne in bloc.splitlines():
        for mot in ligne.split():
            if re.match(r"^[a-z0-9_][\w.,-]*$", mot, re.I):
                noms.append(mot)
    return sorted(set(noms))


# --- Exécution -------------------------------------------------------------------

def _env():
    env = dict(os.environ)
    env["PYTHONUNBUFFERED"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def _sans_boite_erreur_windows():
    """Empêche Windows d'afficher ses propres fenêtres d'erreur (DLL introuvable…) pour
    les processus lancés : l'erreur est alors signalée dans GreasED, en français."""
    if EST_WINDOWS:
        try:
            import ctypes
            ctypes.windll.kernel32.SetErrorMode(0x0001 | 0x0002 | 0x8000)
        except Exception:
            pass


_sans_boite_erreur_windows()

# Codes de sortie Windows courants quand un programme ne peut pas démarrer
CODES_WINDOWS = {
    0xC0000135: _("un fichier DLL nécessaire est introuvable (gw.exe séparé de ses fichiers ?)"),
    0xC000007B: _("programme incompatible avec ce Windows (32/64 bits)"),
    0xC0000142: _("le programme n'a pas pu s'initialiser"),
}


def expliquer_code(code):
    if code is None:
        return None
    return CODES_WINDOWS.get(code & 0xFFFFFFFF)


def _options_processus():
    if EST_WINDOWS:
        return {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)}
    return {"start_new_session": True}


def texte_commande(args):
    """Représentation lisible (et copiable) de la commande, pour le journal."""
    if EST_WINDOWS:
        return subprocess.list2cmdline(args)
    import shlex
    return " ".join(shlex.quote(a) for a in args)


class Execution:
    """Lance une commande et transmet chaque ligne produite via une file."""

    def __init__(self, args):
        self.args = list(args)
        self.file = queue.Queue()
        self.processus = None
        self.arret_demande = False
        self._fil = threading.Thread(target=self._executer, daemon=True)

    def demarrer(self):
        self._fil.start()

    def _executer(self):
        try:
            self.processus = subprocess.Popen(
                self.args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL, env=_env(), bufsize=0, **_options_processus())
        except OSError as err:
            self.file.put(("erreur_lancement", str(err)))
            self.file.put(("fin", -1))
            return
        tampon = b""
        while True:
            bloc = self.processus.stdout.read(256)
            if not bloc:
                break
            tampon += bloc
            morceaux = re.split(rb"\r\n|\n|\r", tampon)
            tampon = morceaux.pop()
            for m in morceaux:
                self.file.put(("ligne", m.decode("utf-8", "replace")))
        if tampon:
            self.file.put(("ligne", tampon.decode("utf-8", "replace")))
        self.processus.stdout.close()
        code = self.processus.wait()
        self.file.put(("fin", code))

    def arreter(self):
        """Demande l'arrêt. Sous Linux/macOS, Ctrl+C est simulé pour que gw
        désélectionne proprement le lecteur ; sous Windows le processus est tué."""
        p = self.processus
        if not p or p.poll() is not None:
            return
        self.arret_demande = True
        try:
            if EST_WINDOWS:
                p.terminate()
            else:
                os.killpg(p.pid, signal.SIGINT)
                threading.Timer(5.0, self._tuer_si_besoin).start()
        except OSError:
            pass

    def arreter_net(self):
        """Arrêt immédiat, sans simulation de Ctrl+C (utilisé pour les vérifications)."""
        p = self.processus
        if p and p.poll() is None:
            try:
                p.kill()
            except OSError:
                pass

    def _tuer_si_besoin(self):
        p = self.processus
        if p and p.poll() is None:
            try:
                p.kill()
            except OSError:
                pass

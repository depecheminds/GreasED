"""Ranger une disquette lue dans la collection (par exemple sur un NAS).

Rangement : <racine>\\<plateforme>\\<sous-dossier>\\<titre>\\, par exemple
\\\\SKYLINER\\Retro\\10_Plateforme\\Apple-II-Commun\\Image\\Originaux\\AppleWorks\\.

Règles : la plateforme est choisie parmi les dossiers qui existent déjà ; chaque copie est vérifiée
par empreinte SHA-256 ; rien n'est jamais écrasé (un fichier déjà présent et identique est ignoré, un
fichier différent du même nom bloque ce fichier) ; les originaux ne sont supprimés que sur demande et
seulement après une copie vérifiée.

Module sans interface graphique : testable seul."""

import hashlib
import ntpath
import os
import re
import shutil
import unicodedata

SOUS_DOSSIER = os.path.join("Image", "Originaux")

# Résultats possibles pour chaque fichier
COPIE, DEJA, CONFLIT, ERREUR = "copie", "deja", "conflit", "erreur"


def nettoyer_titre(titre):
    """Titre utilisable comme nom de dossier et de fichier sous Windows."""
    t = re.sub(r'[\\/:*?"<>|\x00-\x1f]', " ", titre or "")
    t = re.sub(r"\s+", " ", t).strip().rstrip(". ")
    if t.upper() in ("CON", "PRN", "AUX", "NUL") or re.fullmatch(r"(COM|LPT)\d", t.upper()):
        t = "_" + t
    return t[:120]


def _mots(texte):
    t = unicodedata.normalize("NFKD", texte or "").encode("ascii", "ignore").decode().lower()
    return [m for m in re.split(r"[^a-z0-9]+", t) if m]


def dossiers(racine):
    """Sous-dossiers de la racine (les plateformes), triés ; ceux qui commencent par « . » ou « _ » sont
    ignorés, comme les dossiers système des NAS (« #recycle », « @eaDir » sur Synology, proposés comme
    plateforme le 13/12/2026). Lève OSError si la racine est inaccessible (NAS éteint, partage déconnecté…)."""
    with os.scandir(racine) as it:
        noms = [e.name for e in it if e.is_dir() and not e.name.startswith((".", "_", "#", "@", "$"))]
    return sorted(noms, key=str.lower)


# Codes Windows des erreurs d'accès à un partage réseau
_IDENTIFIANTS = (1326, 1311, 1219, 86, 5)      # mot de passe refusé, pas de serveur d'ouverture de session…
_INTROUVABLE = (53, 67, 64, 1222, 3, 2)          # chemin réseau introuvable, partage absent, réseau absent…


def partage(chemin):
    """« \\\\serveur\\partage » d'un chemin UNC (en minuscules), sinon None."""
    p = chemin.replace("/", "\\")
    if not p.startswith("\\\\"):
        return None
    morceaux = [m for m in p[2:].split("\\") if m]
    if len(morceaux) < 2:
        return None
    return ("\\\\" + morceaux[0] + "\\" + morceaux[1]).lower()


def lettres_reliees(connexions, chemin):
    """Lettres de lecteur déjà reliées au même partage que « chemin » : connexions = {"R:": "\\\\NAS\\Retro"}."""
    cible = partage(chemin)
    if not cible:
        return []
    return sorted(l for l, unc in connexions.items() if partage(unc) == cible)


def connexions_windows():
    """{lettre: chemin UNC} des lecteurs réseau reliés (Windows seulement, sinon {})."""
    if os.name != "nt":
        return {}
    import ctypes
    from ctypes import wintypes
    resultat = {}
    try:
        fonction = ctypes.windll.mpr.WNetGetConnectionW
    except (AttributeError, OSError):
        return {}
    for code in range(ord("C"), ord("Z") + 1):
        lettre = chr(code) + ":"
        tampon = ctypes.create_unicode_buffer(1024)
        taille = wintypes.DWORD(1024)
        if fonction(lettre, tampon, ctypes.byref(taille)) == 0:
            resultat[lettre] = tampon.value
    return resultat


def conseil_acces(err, racine, connexions=None):
    """Explication en clair d'une erreur d'accès à la collection, avec la solution la plus probable.
    Cas réel (6/12/2026) : sur un PC du domaine de l'université, l'identifiant « \\admin » du NAS était
    cherché dans l'annuaire du domaine et refusé, alors que la lettre R: était déjà reliée au partage."""
    from .langue import _, _f
    code = getattr(err, "winerror", None)
    if code is None and isinstance(err, PermissionError):
        code = 5
    lettres = lettres_reliees(connexions_windows() if connexions is None else connexions, racine)
    lignes = []
    if code in _IDENTIFIANTS:
        lignes.append(_("Windows n'a pas accepté vos identifiants pour ce partage (ou n'en a pas encore)."))
        lignes.append(_("Sur un PC relié à un domaine d'entreprise ou d'université, un nom seul ou "
                        "« \\compte » est cherché dans l'annuaire du domaine, pas sur le NAS : tapez le nom du "
                        "NAS devant, par exemple « NOMDUNAS\\compte »."))
    elif code in _INTROUVABLE:
        lignes.append(_("Le dossier réseau est introuvable : NAS éteint ou en veille, nom mal écrit, ou réseau "
                        "absent."))
    if lettres:
        lignes.append(_f("Ce partage est déjà relié à la lettre {0} sur ce PC : choisissez plutôt le dossier par "
                         "cette lettre (« Choisir un autre dossier… »), Windows utilisera la connexion déjà "
                         "ouverte.", " / ".join(lettres)))
    return "\n".join(lignes)


# Dossier qui ne contient que des dossiers de plateforme (« 10_Plateforme », « Plateformes », « Systems »…) :
# si la collection est choisie un niveau trop haut (\\NAS\Retro au lieu de \\NAS\Retro\10_Plateforme), la
# plateforme est le dossier suivant, pas ce conteneur (constaté le 10/12/2026 : tout affiché « 10_Plateforme »).
RE_CONTENEUR = re.compile(r"^(\d+[ _.-]*)?(plate-?formes?|platforms?|syst[eè]mes?|systems?|machines?|"
                          r"ordinateurs?|computers?|consoles?)$", re.I)


def est_conteneur(nom):
    return bool(RE_CONTENEUR.match(nom.strip()))


def racine_plateformes(racine, sous_dossiers=None):
    """Dossier qui contient vraiment les plateformes : la racine choisie, ou son unique sous-dossier
    « conteneur » (10_Plateforme…) s'il y en a un."""
    if sous_dossiers is None:
        try:
            sous_dossiers = dossiers(racine)
        except OSError:
            return racine
    conteneurs = [d for d in sous_dossiers if est_conteneur(d)]
    if len(conteneurs) > 1:
        # \\SKYLINER\Retro contient « 10_Plateforme » ET « 20_Machine » (documentation des machines) : la liste
        # des plateformes restait vide (13/12/2026). Les noms en « plateforme / platform » l'emportent.
        prioritaires = [d for d in conteneurs if re.search(r"plate-?forme|platform", d, re.I)]
        conteneurs = prioritaires
    return os.path.join(racine, conteneurs[0]) if len(conteneurs) == 1 else racine


NOMS_TROP_BAS = ("image", "images", "originaux", "originals")


def racine_trop_basse(racine, sous_dossiers=None):
    """Le dossier choisi comme collection ressemble-t-il à un dossier de plateforme ou plus bas ? Renvoie le
    dossier parent conseillé, sinon None. (« Image » ou « Originaux » choisis par erreur : GreasED aurait rangé
    dans …\\Originaux\\<plateforme>\\Image\\Originaux.)"""
    nom = ntpath.basename(racine.rstrip("\\/")).lower()
    if nom in NOMS_TROP_BAS:
        parent = ntpath.dirname(racine.rstrip("\\/"))
        while ntpath.basename(parent).lower() in NOMS_TROP_BAS:
            parent = ntpath.dirname(parent)
        return ntpath.dirname(parent) or None      # au-dessus du dossier de plateforme
    if sous_dossiers and any(d.lower() in NOMS_TROP_BAS for d in sous_dossiers):
        return ntpath.dirname(racine.rstrip("\\/")) or None   # un dossier de plateforme : sa racine est au-dessus
    return None


MARQUES = {"apple", "commodore", "atari", "amstrad", "thomson", "sinclair", "acorn", "ibm", "tandy", "radio",
           "shack", "texas", "instruments", "nec", "sharp", "msx", "dragon", "oric", "exelvision", "matra",
           "hp", "dec", "sony", "philips", "sega", "nintendo"}
MOTS_VIDES = {"commun", "common", "divers", "misc"}
# abréviations courantes dans les noms de dossiers (« Apple-Mac-68k-Commun » pour la machine « Apple Macintosh » :
# les disquettes Mac 400/800 Ko de GreasED sont celles des Mac 68k, avant les PowerPC)
SYNONYMES = {"macintosh": ("mac", "68k"), "mac": ("macintosh",), "commodore": ("cbm",), "atarist": ("st",),
             "trs": ("trs80",), "trs80": ("trs",)}


def proposer(plateformes, *noms):
    """Dossier de plateforme le plus proche de la machine (ex. « Apple II » → « Apple-II-Commun » plutôt
    que « Apple-IIGS »). Compare les mots ; renvoie None si aucun mot en commun."""
    cherches = set()
    for n in noms:
        cherches.update(_mots(n))
    for m in list(cherches):
        cherches.update(SYNONYMES.get(m, ()))
    meilleur, score = None, 0
    for p in plateformes:
        mots = _mots(p)
        communs = cherches & set(mots)
        # la marque seule ne suffit pas : « Apple Macintosh » ne doit pas tomber dans « Apple-IIGS » (13/12/2026),
        # sauf si le dossier ne porte que la marque (« Amstrad »)
        if communs and communs <= MARQUES and set(mots) - MARQUES - MOTS_VIDES:
            continue
        commun = len(communs)
        # à égalité, le moins spécialisé l'emporte : d'abord un dossier « Commun », puis le nom le plus court
        # (« Apple-Mac-68k-Commun » plutôt que « Apple-Mac-Intel », 13/12/2026)
        if commun > score or (commun == score and commun and _generalite(mots) < _generalite(_mots(meilleur))):
            meilleur, score = p, commun
    return meilleur


def _generalite(mots):
    return (0 if set(mots) & MOTS_VIDES else 1, len(mots))


def style_titre(titre, racine=None, plateformes=(), machine=""):
    """Si les noms de la collection n'ont pas d'espaces (« DOS-3.3-System-Master », « Apple-II-Commun »),
    le titre proposé suit la même règle : « AppleWorks Amorcage » → « AppleWorks-Amorcage »."""
    noms = list(plateformes)
    if not noms or " " not in titre:
        return titre
    if all(" " not in n for n in noms):
        return re.sub(r"\s+", "-", titre.strip())
    return titre


def destination(racine, plateforme, titre, sous_dossier=SOUS_DOSSIER):
    return os.path.join(racine, plateforme, sous_dossier, nettoyer_titre(titre))


def plan(fichiers, base, titre, dossier):
    """[(source, cible)] : chaque fichier garde ce qui suit le nom de base (extension, « _rapport.txt »…)
    et prend le titre comme début de nom. Ex. « disquette (5).do » → « AppleWorks.do »."""
    t = nettoyer_titre(titre)
    res = []
    for f in fichiers:
        nom = os.path.basename(f)
        fin = nom[len(base):] if base and nom.startswith(base) else os.path.splitext(nom)[1]
        res.append((f, os.path.join(dossier, t + fin)))
    return res


def empreinte(chemin, bloc=1 << 20):
    h = hashlib.sha256()
    with open(chemin, "rb") as f:
        for morceau in iter(lambda: f.read(bloc), b""):
            h.update(morceau)
    return h.hexdigest()


def ranger(etapes, deplacer=False, signaler=None):
    """Copie vérifiée de chaque (source, cible). signaler(i, total, nom) est appelé avant chaque fichier.
    Renvoie [(source, cible, résultat, détail)] ; détail : « supprime » si l'original a été supprimé, sinon le
    message d'erreur éventuel (« SHA-256 » : la copie ne correspond pas à l'original, elle est retirée)."""
    resultats = []
    for i, (src, dst) in enumerate(etapes):
        if signaler:
            signaler(i, len(etapes), os.path.basename(src))
        try:
            h1 = empreinte(src)
        except OSError as err:
            resultats.append((src, dst, ERREUR, str(err)))
            continue
        if os.path.exists(dst):
            try:
                identique = empreinte(dst) == h1
            except OSError as err:
                resultats.append((src, dst, ERREUR, str(err)))
                continue
            if not identique:
                resultats.append((src, dst, CONFLIT, ""))
                continue
            etat = DEJA
        else:
            partiel = dst + ".partiel"
            try:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copyfile(src, partiel)
                if empreinte(partiel) != h1:
                    os.remove(partiel)
                    resultats.append((src, dst, ERREUR, "SHA-256"))
                    continue
                if os.path.exists(dst):      # apparu pendant la copie : ne rien écraser
                    os.remove(partiel)
                    resultats.append((src, dst, CONFLIT, ""))
                    continue
                os.rename(partiel, dst)
            except OSError as err:
                try:
                    if os.path.exists(partiel):
                        os.remove(partiel)
                except OSError:
                    pass
                resultats.append((src, dst, ERREUR, str(err)))
                continue
            try:
                shutil.copystat(src, dst)     # date d'origine ; facultatif (certains NAS refusent)
            except OSError:
                pass
            etat = COPIE
        detail = ""
        if deplacer:
            try:
                os.remove(src)
                detail = "supprime"
            except OSError as err:
                detail = str(err)
        resultats.append((src, dst, etat, detail))
    return resultats


# -- Interface ---------------------------------------------------------------------------------
def _en_fond(racine_tk, travail, ensuite, intervalle=150):
    """Exécute travail() dans un fil séparé (un NAS éteint peut bloquer plusieurs secondes), puis
    ensuite(résultat, erreur) dans l'interface."""
    import threading
    boite = {}

    def fil():
        try:
            boite["r"] = travail()
        except Exception as err:          # remonté à l'interface, qui l'explique
            boite["e"] = err
        boite["fini"] = True
    threading.Thread(target=fil, daemon=True).start()

    def attendre():
        if boite.get("fini"):
            ensuite(boite.get("r"), boite.get("e"))
        else:
            racine_tk.after(intervalle, attendre)
    racine_tk.after(intervalle, attendre)


class RangementMixin:
    """« Ranger dans ma collection » après une lecture (voir interface.Application)."""

    def _fichiers_a_ranger(self):
        ctx = getattr(self, "_ctx_suite", None) or {}
        fichiers = [f for f in (ctx.get("image"), ctx.get("scp"), ctx.get("rapport")) if f and os.path.isfile(f)]
        base = os.path.splitext(os.path.basename(ctx.get("scp") or ctx.get("image") or ""))[0]
        return fichiers, base

    def ranger_disquette(self):
        from .composants import info
        from .langue import _
        fichiers, base = self._fichiers_a_ranger()
        if not fichiers:
            return info(self.racine, _("Ranger cette disquette"),
                        _("Les fichiers de cette lecture n'existent plus à leur emplacement d'origine (déjà rangés "
                          "ou déplacés ?)."))
        racine = self.config.get("collection_racine")
        if not racine:
            return self._choisir_racine_collection(lambda: self.ranger_disquette())
        self.var_statut.set(_("Lecture de la liste des plateformes de votre collection…"))

        def lister():
            base_plat = racine_plateformes(racine)
            return base_plat, dossiers(base_plat)
        _en_fond(self.racine, lister,
                 lambda res, err: self._fenetre_rangement(res[0] if res else racine, res[1] if res else None,
                                                          err, fichiers, base))

    def _choisir_racine_collection(self, ensuite):
        from tkinter import filedialog
        from .composants import Dialogue
        from .langue import _, _f
        if Dialogue(self.racine, _("Dossier de votre collection"), _(
                "Choisissez le dossier qui contient un sous-dossier par plateforme (Apple II, Amiga, "
                "Amstrad CPC…), par exemple sur votre NAS.\n\n"
                "GreasED rangera chaque disquette lue dans :\n"
                "    <ce dossier>\\<plateforme>\\Image\\Originaux\\<titre>\n\n"
                "Il ne renomme, ne déplace ni n'écrase jamais les fichiers déjà présents. Ce choix est "
                "mémorisé ; vous pourrez le changer à chaque rangement."),
                boutons=((_("Annuler"), False), (_("Choisir le dossier…"), True))).resultat:
            d = filedialog.askdirectory(parent=self.racine, title=_("Dossier de votre collection"),
                                        initialdir=self.config.get("collection_racine") or os.path.expanduser("~"))
            if d:
                try:
                    sous = dossiers(d)
                except OSError:
                    sous = []
                parent = racine_trop_basse(d, sous)
                if parent and Dialogue(self.racine, _("Dossier de votre collection"), _f(
                        "Le dossier choisi ressemble à un dossier de plateforme, ou à l'un de ses sous-dossiers :\n"
                        "    {0}\n\nLe dossier de la collection est celui qui contient un dossier par plateforme. "
                        "Sinon, GreasED rangerait dans …\\{1}\\<plateforme>\\Image\\Originaux.\n\n"
                        "Utiliser plutôt :\n    {2}", d, os.path.basename(d.rstrip("\\/")), parent),
                        boutons=((_("Garder ce dossier"), False), (_("Utiliser le dossier proposé"), True))).resultat:
                    d = parent
                self.config["collection_racine"] = os.path.normpath(d)
                from . import execution
                execution.enregistrer_config(self.config)
                ensuite()

    def _fenetre_rangement(self, racine, liste, err, fichiers, base):
        import tkinter as tk
        from tkinter import ttk
        from .composants import Bouton, Dialogue, CARTE
        from .langue import _, _f
        self.var_statut.set("")
        if err is not None:
            choix = Dialogue(self.racine, _("Collection inaccessible"), _f(
                "Impossible d'ouvrir le dossier de la collection :\n{0}\n\n({1})\n\nLe NAS est-il allumé et le "
                "partage accessible depuis l'Explorateur Windows ?", racine, err)
                + (("\n\n" + conseil) if (conseil := conseil_acces(err, racine)) else ""),
                boutons=((_("Annuler"), None), (_("Choisir un autre dossier…"), "autre"),
                         (_("Réessayer"), "encore"))).resultat
            if choix == "encore":
                self.ranger_disquette()
            elif choix == "autre":
                self._choisir_racine_collection(lambda: self.ranger_disquette())
            return
        if not liste:
            choix = Dialogue(self.racine, _("Aucune plateforme"), _f(
                "Le dossier de la collection ne contient aucun sous-dossier :\n{0}\n\nGreasED range les "
                "disquettes dans des dossiers de plateforme existants (il n'en crée pas). Créez-en un, ou "
                "choisissez un autre dossier.", racine),
                boutons=((_("Annuler"), None), (_("Choisir un autre dossier…"), "autre"))).resultat
            if choix == "autre":
                self._choisir_racine_collection(lambda: self.ranger_disquette())
            return

        fen = tk.Toplevel(self.racine, background=CARTE)
        fen.title(_("Ranger cette disquette dans ma collection"))
        fen.transient(self.racine)
        c = ttk.Frame(fen, padding=16)
        c.pack(fill="both", expand=True)
        c.columnconfigure(1, weight=1)
        ttk.Label(c, text=_("Les fichiers de cette lecture sont copiés dans votre collection, puis vérifiés "
                            "(empreinte SHA-256). Rien n'est jamais écrasé."), wraplength=620,
                  justify="left").grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 12))

        ttk.Label(c, text=_("Collection :")).grid(row=1, column=0, sticky="w", padx=(0, 8))
        ttk.Label(c, text=racine).grid(row=1, column=1, sticky="w")
        Bouton(c, icone="dossier", text=_("Changer…"), command=lambda: (fen.destroy(), self._choisir_racine_collection(
            lambda: self.ranger_disquette()))).grid(row=1, column=2, sticky="e")

        ttk.Label(c, text=_("Plateforme :")).grid(row=2, column=0, sticky="w", padx=(0, 8), pady=(8, 0))
        machine = ""
        if hasattr(self, "l_profil_cb"):
            machine = self.l_profil_cb.cb_famille.get() or ""
        propose = proposer(liste, machine)
        v_plat = tk.StringVar(value=propose or "")
        cb = ttk.Combobox(c, textvariable=v_plat, values=liste, state="readonly", width=40)
        cb.grid(row=2, column=1, sticky="w", pady=(8, 0))
        aide = (_f("Proposé d'après la machine choisie ({0}) : vérifiez avant de ranger.", machine) if propose
                else _("Choisissez le dossier de la machine d'origine dans la liste."))
        ttk.Label(c, text=aide, foreground="#64748b", wraplength=620, justify="left").grid(
            row=3, column=1, columnspan=2, sticky="w")

        ttk.Label(c, text=_("Sous-dossier :")).grid(row=4, column=0, sticky="w", padx=(0, 8), pady=(8, 0))
        v_sous = tk.StringVar(value=self.config.get("collection_sous_dossier") or SOUS_DOSSIER)
        ttk.Entry(c, textvariable=v_sous, width=30).grid(row=4, column=1, sticky="w", pady=(8, 0))
        ttk.Label(c, text=_("Sépare vos lectures d'originaux des images téléchargées."), foreground="#64748b").grid(
            row=5, column=1, columnspan=2, sticky="w")

        ttk.Label(c, text=_("Titre :")).grid(row=6, column=0, sticky="w", padx=(0, 8), pady=(8, 0))
        # Titre : celui du rangement précédent de cette même lecture, sinon le nom du fichier (constaté le
        # 6/12/2026 : sans cela, un second rangement repartait du nom du fichier et créait un 2e dossier).
        ctx = getattr(self, "_ctx_suite", None) or {}
        v_titre = tk.StringVar(value=ctx.get("titre_range") or style_titre(base, racine, liste, machine))
        e = ttk.Entry(c, textvariable=v_titre, width=50)
        e.grid(row=6, column=1, columnspan=2, sticky="we", pady=(8, 0))
        ttk.Label(c, text=_("Nom du dossier de la disquette, et des fichiers (ex. « AppleWorks - Amorçage »)."),
                  foreground="#64748b").grid(row=7, column=1, columnspan=2, sticky="w")

        v_dep = tk.BooleanVar(value=bool(self.config.get("collection_deplacer")))
        ttk.Checkbutton(c, text=_("Déplacer : supprimer les fichiers de cet ordinateur une fois la copie vérifiée"),
                        variable=v_dep).grid(row=8, column=0, columnspan=3, sticky="w", pady=(10, 0))

        # retour à la ligne : un chemin long était coupé à droite (constaté le 13/12/2026)
        apercu = tk.Text(c, height=6, width=90, wrap="char", relief="flat", background="#f8fafc",
                         font=(getattr(self, "police_mono", "TkFixedFont"), 9))
        apercu.grid(row=9, column=0, columnspan=3, sticky="we", pady=(10, 0))

        def etapes():
            t = nettoyer_titre(v_titre.get())
            if not v_plat.get() or not t:
                return None, None
            dest = destination(racine, v_plat.get(), t, v_sous.get().strip().strip("\\/") or SOUS_DOSSIER)
            return dest, plan(fichiers, base, t, dest)

        def maj(*_a):
            dest, et = etapes()
            apercu.configure(state="normal")
            apercu.delete("1.0", "end")
            if not dest:
                apercu.insert("1.0", _("Choisissez une plateforme et un titre."))
            else:
                lignes = [_f("Dossier : {0}", dest)] + [f"  {os.path.basename(s)}  →  {os.path.basename(d)}"
                                                        for s, d in et]
                apercu.insert("1.0", "\n".join(lignes))
            # hauteur ajustée au texte replié (entre 3 et 12 lignes), pour tout voir sans défiler
            try:
                apercu.update_idletasks()
                n = apercu.count("1.0", "end", "displaylines")
                n = n[0] if isinstance(n, tuple) else n
                apercu.configure(height=max(3, min(12, int(n or 6))))
            except tk.TclError:
                pass
            apercu.configure(state="disabled")
            b_ok.state(["!disabled"] if dest else ["disabled"])

        barre = ttk.Frame(c)
        barre.grid(row=10, column=0, columnspan=3, sticky="e", pady=(12, 0))

        def lancer():
            dest, et = etapes()
            if not dest:
                return
            self.config.update(collection_sous_dossier=v_sous.get().strip(), collection_deplacer=v_dep.get())
            ctx["titre_range"] = v_titre.get()
            fen.destroy()
            self._executer_rangement(dest, et, v_dep.get())
        b_ok = Bouton(barre, icone="collection", text=_("Ranger"), style="Primaire.TButton", command=lancer)
        b_ok.pack(side="right")
        ttk.Button(barre, text=_("Annuler"), command=fen.destroy).pack(side="right", padx=(0, 6))
        for v in (v_plat, v_sous, v_titre):
            v.trace_add("write", maj)
        maj()
        fen.bind("<Escape>", lambda ev: fen.destroy())
        fen.update_idletasks()
        x = self.racine.winfo_rootx() + max((self.racine.winfo_width() - fen.winfo_width()) // 2, 0)
        y = self.racine.winfo_rooty() + max((self.racine.winfo_height() - fen.winfo_height()) // 3, 0)
        fen.geometry(f"+{x}+{y}")
        fen.grab_set()
        e.focus_set()
        e.select_range(0, "end")

    def _executer_rangement(self, dest, etapes, deplacer):
        from .langue import _, _f
        self.journaliser(_f("Rangement dans {0}", dest), "titre")
        self.var_statut.set(_("Rangement : copie et vérification en cours…"))
        etat = {"i": 0, "n": len(etapes), "nom": ""}

        def signaler(i, n, nom):
            etat.update(i=i, n=n, nom=nom)

        def suivre():
            if etat.get("fini"):
                return
            self.var_statut.set(_f("Rangement : fichier {0} sur {1} ({2})…", etat["i"] + 1, etat["n"], etat["nom"]))
            self.racine.after(300, suivre)
        self.racine.after(300, suivre)

        def fin(resultats, err):
            etat["fini"] = True
            self._fin_rangement(dest, resultats or [], err, deplacer)
        _en_fond(self.racine, lambda: ranger(etapes, deplacer, signaler), fin)

    def _fin_rangement(self, dest, resultats, err, deplacer):
        from .composants import Dialogue, ouvrir_dossier
        from .langue import _, _f
        if err is not None:
            self.var_statut.set(_("Rangement : échec."))
            self.journaliser(_f("Rangement impossible : {0}", err), "erreur")
            return Dialogue(self.racine, _("Rangement impossible"), str(err))
        lignes, ok = [], True
        for src, dst, res, detail in resultats:
            nom = os.path.basename(dst)
            if res == COPIE:
                t, niv = _f("Copié et vérifié : {0}", nom), "ok"
            elif res == DEJA:
                t, niv = _f("Déjà présent et identique : {0}", nom), "ok"
            elif res == CONFLIT:
                t, niv, ok = _f("Non copié : un fichier DIFFÉRENT nommé {0} existe déjà (rien n'est écrasé).", nom), "erreur", False
            else:
                t, niv, ok = (_f("Échec pour {0} : la copie ne correspond pas à l'original, elle a été retirée.", nom)
                              if detail == "SHA-256" else _f("Échec pour {0} : {1}", nom, detail)), "erreur", False
            if res in (COPIE, DEJA) and deplacer:
                t += "  " + (_("— original supprimé") if detail == "supprime" else _f("— original conservé ({0})", detail))
            lignes.append(t)
            self.journaliser(t, niv)
        tous_ranges = all(r[2] in (COPIE, DEJA) for r in resultats)
        if tous_ranges and deplacer:
            # les fichiers sont désormais dans la collection : « Ouvrir le dossier », « Convertir »… les y suivent
            nouveaux = {s: d for s, d, _r, _x in resultats}
            ctx = getattr(self, "_ctx_suite", {}) or {}
            for k in ("image", "scp", "rapport"):
                if ctx.get(k) in nouveaux:
                    ctx[k] = nouveaux[ctx[k]]
            if getattr(self, "_fichier_lu", "") in nouveaux:
                self._fichier_lu = nouveaux[self._fichier_lu]
        self.var_statut.set(_("Rangement terminé.") if ok else _("Rangement terminé avec des problèmes : voir le journal."))
        titre = _("Disquette rangée") if ok else _("Rangement incomplet")
        if Dialogue(self.racine, titre, _f("Dossier : {0}\n\n", dest) + "\n".join(lignes),
                    boutons=((_("Fermer"), False), (_("Ouvrir le dossier"), True))).resultat:
            ouvrir_dossier(dest)

"""« Ma collection » : toutes les images de disquettes du dossier de collection (un sous-dossier par
plateforme), qu'elles viennent de vos lectures ou d'ailleurs.

- Un index est enregistré sur l'ordinateur (SQLite, bibliothèque standard) : parcourir un NAS de
  65 000 fichiers prend plusieurs minutes, chercher dans l'index est instantané.
- Sont indexés : les images que GreasED sait écrire ou convertir ; les .zip (leur sommaire est lu
  ensuite, en arrière-plan) ; et, en grisé, les formats de disquette que Greaseweazle ne gère pas
  (avec la raison). Cartouches, cassettes, documents et photos sont ignorés.
- GreasED ne renomme, ne déplace ni ne modifie jamais un fichier de la collection.

La partie logique (parcours, index, recherche) est sans interface graphique : testable seule."""

import os
import re
import sqlite3
import time
import unicodedata
import zipfile

from . import formats, langue, machine as mach
from .langue import _, _f

# Formats de disquette que Greaseweazle 1.23 ne sait pas écrire : montrés en grisé, avec la raison.
GRISES = {
    ".atr": _("Atari 8 bits : format non géré par Greaseweazle"),
    ".xfd": _("Atari 8 bits : format non géré par Greaseweazle"),
    ".nib": _("Apple II (.nib) : Greaseweazle ne sait pas l'écrire"),
    ".woz": _("Apple II (.woz) : Greaseweazle ne sait pas l'écrire"),
    ".shk": _("Archive ShrinkIt (Apple II) : à décompresser d'abord"),
    ".sdk": _("Archive ShrinkIt (Apple II) : à décompresser d'abord"),
    ".bxy": _("Archive ShrinkIt (Apple II) : à décompresser d'abord"),
    ".dsk.gz": _("Image compressée (.gz) : à décompresser d'abord"),
}
OK, GRIS, ZIP = "ok", "gris", "zip"
INCONNUE = "\0inconnue"           # filtre « machine inconnue »


def normaliser(texte):
    t = unicodedata.normalize("NFKD", texte or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def _extension(nom):
    bas = nom.lower()
    if bas.endswith(".dsk.gz"):
        return ".dsk.gz"
    return os.path.splitext(bas)[1]


def classer(nom, plateforme=""):
    """(état, raison) d'un fichier d'après son nom (et sa plateforme), ou None s'il n'est pas une disquette."""
    ext = _extension(nom)
    if ext == ".dsk" and re.search(r"trs.?80", plateforme, re.I):
        # TRS-80 : les .dsk sont des JV1 / JV3 (en-tête propre), que Greaseweazle n'écrit pas
        return GRIS, _("TRS-80 (.dsk JV1 / JV3) : à convertir en .dmk")
    if ext in formats.EXTENSIONS or ext == ".2mg":      # .2mg : converti en .po / .do à l'écriture (deux_img)
        return OK, ""
    if ext == ".zip":
        return ZIP, ""
    if ext in GRISES:
        return GRIS, GRISES[ext]
    return None


def classer_zip(noms):
    """(état, raison, contenu) d'un .zip d'après la liste des fichiers qu'il contient."""
    utiles = [n for n in noms if not n.endswith("/") and "__MACOSX/" not in n
              and (_extension(n) in formats.EXTENSIONS or _extension(n) == ".2mg")]
    if utiles:
        return OK, "", ", ".join(os.path.basename(n) for n in utiles[:20])
    autres = sorted({_extension(n) for n in noms if _extension(n) in GRISES})
    if autres:
        return GRIS, _f("Zip contenant {0} : format non géré par Greaseweazle", ", ".join(autres)), ""
    return GRIS, _("Zip sans image de disquette"), ""


def machine_zip(z):
    """(machine, certain) d'un .zip ouvert, d'après sa première image (taille, et début du fichier si besoin)."""
    for info in z.infolist():
        if info.is_dir() or "__MACOSX/" in info.filename:
            continue
        nom = os.path.basename(info.filename)
        m, c = mach.deviner(nom, info.file_size)
        if m is None and mach.besoin_entete(nom, info.file_size):
            with z.open(info) as f:
                m, c = mach.deviner(nom, info.file_size, f.read(mach.OCTETS_ENTETE))
        if m:
            return m, c
    return None, False


def existe_vite(chemin, delai=4.0):
    """os.path.exists sans figer l'interface : sur un NAS injoignable, Windows peut bloquer l'appel 20 à 60 s
    (fenêtre figée, impossible à fermer — constaté le 11/12/2026). Renvoie True, False, ou None si le
    chemin n'a pas répondu à temps."""
    import threading
    resultat = []
    fil = threading.Thread(target=lambda: resultat.append(os.path.exists(chemin)), daemon=True)
    fil.start()
    fil.join(delai)
    return resultat[0] if resultat else None


class Index:
    """Index des images de la collection, enregistré dans un fichier SQLite."""

    def __init__(self, chemin):
        self.chemin = chemin
        os.makedirs(os.path.dirname(chemin) or ".", exist_ok=True)
        self.con = sqlite3.connect(chemin, check_same_thread=False)
        self.con.execute("""CREATE TABLE IF NOT EXISTS fichiers (
            chemin TEXT PRIMARY KEY, plateforme TEXT, nom TEXT, texte TEXT, ext TEXT,
            taille INTEGER, mtime REAL, etat TEXT, raison TEXT, contenu TEXT, zip_vu INTEGER DEFAULT 0)""")
        self.con.execute("CREATE TABLE IF NOT EXISTS meta (cle TEXT PRIMARY KEY, valeur TEXT)")
        # machines corrigées à la main : table à part, gardée quand l'index est reconstruit
        self.con.execute("CREATE TABLE IF NOT EXISTS corrections (chemin TEXT PRIMARY KEY, machine TEXT)")
        colonnes = {r[1] for r in self.con.execute("PRAGMA table_info(fichiers)")}
        if "machine" not in colonnes:            # index créé par un essai précédent de la 0.23
            # NULL = pas encore examiné : les .zip déjà lus par un essai précédent seront relus une fois
            self.con.execute("ALTER TABLE fichiers ADD COLUMN machine TEXT")
            self.con.execute("ALTER TABLE fichiers ADD COLUMN machine_sure INTEGER DEFAULT 0")
        self.con.commit()

    def fermer(self):
        self.con.close()

    def meta(self, cle, defaut=None):
        r = self.con.execute("SELECT valeur FROM meta WHERE cle=?", (cle,)).fetchone()
        return r[0] if r else defaut

    def _ecrire_meta(self, cle, valeur):
        self.con.execute("INSERT OR REPLACE INTO meta VALUES (?, ?)", (cle, str(valeur)))

    # -- Parcours ---------------------------------------------------------------------------
    def parcourir(self, racine, signaler=None, arret=lambda: False):
        """Parcourt tout le dossier de collection et remplace l'index. signaler(infos) est appelé de temps en
        temps avec un dict : vus (fichiers vus), trouves (images indexées), plateforme, rang, nb (plateformes). Le sommaire déjà lu des .zip inchangés (même taille, même date)
        est conservé. Renvoie le nombre d'entrées indexées, ou None si interrompu."""
        anciens = {c: (t, m, e, r, ct, z, ma, ms) for c, t, m, e, r, ct, z, ma, ms in self.con.execute(
            "SELECT chemin, taille, mtime, etat, raison, contenu, zip_vu, machine, machine_sure FROM fichiers "
            "WHERE ext='.zip'")}
        lignes, vus = [], 0
        from .rangement import est_conteneur

        def sous_dossiers(d):
            with os.scandir(d) as it:
                return sorted((e.name for e in it if e.is_dir() and not e.name.startswith((".", "_", "#", "@", "$"))),
                              key=str.lower)
        # (nom de plateforme, dossier) : un dossier « conteneur » (10_Plateforme…) est remplacé par ses
        # sous-dossiers, qui sont les vraies plateformes (collection choisie un niveau trop haut)
        plateformes = []
        for nom in sous_dossiers(racine):
            chemin = os.path.join(racine, nom)
            if est_conteneur(nom):
                try:
                    plateformes += [(n, os.path.join(chemin, n)) for n in sous_dossiers(chemin)]
                    continue
                except OSError:
                    pass
            plateformes.append((nom, chemin))
        for rang, (plat, dossier_plat) in enumerate(plateformes, 1):
            pile = [dossier_plat]
            if signaler:
                signaler({"vus": vus, "trouves": len(lignes), "plateforme": plat, "rang": rang,
                          "nb": len(plateformes)})
            while pile:
                if arret():
                    return None
                dossier = pile.pop()
                try:
                    with os.scandir(dossier) as it:
                        entrees = list(it)
                except OSError:
                    continue
                for e in entrees:
                    try:
                        if e.is_dir(follow_symlinks=False):
                            pile.append(e.path)
                            continue
                    except OSError:
                        continue
                    vus += 1
                    if signaler and vus % 250 == 0:
                        signaler({"vus": vus, "trouves": len(lignes), "plateforme": plat, "rang": rang,
                                  "nb": len(plateformes)})
                    c = classer(e.name, plat)
                    if c is None:
                        continue
                    try:
                        st = e.stat()
                    except OSError:
                        continue
                    etat, raison = c
                    contenu, zip_vu = "", 0
                    machine, sure = None, False
                    ancien = anciens.get(e.path)
                    if (etat == ZIP and ancien and ancien[0] == st.st_size and ancien[1] == st.st_mtime and ancien[5]
                            and ancien[6] is not None):
                        etat, raison, contenu, zip_vu, machine, sure = (ancien[2], ancien[3], ancien[4], 1,
                                                                        ancien[6], bool(ancien[7]))
                    elif etat != ZIP:
                        # la machine d'après le fichier lui-même (le plus souvent sans l'ouvrir)
                        tete = mach.lire_entete(e.path) if mach.besoin_entete(e.name, st.st_size) else b""
                        machine, sure = mach.deviner(e.name, st.st_size, tete)
                    rel = os.path.relpath(e.path, dossier_plat)
                    lignes.append((e.path, plat, e.name, normaliser(" ".join((plat, rel, machine or ""))),
                                   _extension(e.name), st.st_size, st.st_mtime, etat, raison, contenu, zip_vu,
                                   machine or "", int(bool(sure))))
        with self.con:
            self.con.execute("DELETE FROM fichiers")
            self.con.executemany(
                "INSERT OR REPLACE INTO fichiers (chemin, plateforme, nom, texte, ext, taille, mtime, etat, raison, "
                "contenu, zip_vu, machine, machine_sure) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", lignes)
            self._ecrire_meta("racine", racine)
            self._ecrire_meta("date", time.time())
            self._ecrire_meta("vus", vus)
        if signaler:
            signaler({"vus": vus, "trouves": len(lignes), "plateforme": "", "rang": len(plateformes),
                      "nb": len(plateformes)})
        return len(lignes)

    def zips_a_examiner(self):
        return self.con.execute("SELECT COUNT(*) FROM fichiers WHERE etat=? AND zip_vu=0", (ZIP,)).fetchone()[0]

    def examiner_zips(self, signaler=None, arret=lambda: False, lot=100):
        """Lit le sommaire des .zip pas encore examinés (seulement la fin du fichier : rapide, même sur un
        NAS). Reprend là où il s'était arrêté. Renvoie le nombre de zips examinés."""
        a_faire = [r[0] for r in self.con.execute(
            "SELECT chemin FROM fichiers WHERE etat=? AND zip_vu=0 ORDER BY chemin", (ZIP,))]
        fait = 0
        maj = []
        for chemin in a_faire:
            if arret():
                break
            machine, sure = None, False
            try:
                with zipfile.ZipFile(chemin) as z:
                    etat, raison, contenu = classer_zip(z.namelist())
                    machine, sure = machine_zip(z)
            except (OSError, zipfile.BadZipFile, ValueError, RuntimeError) as err:
                etat, raison, contenu = GRIS, _f("Zip illisible : {0}", err), ""
            maj.append((etat, raison, contenu, machine or "", int(bool(sure)), machine or "", chemin))
            fait += 1
            if len(maj) >= lot:
                self._maj_zips(maj)
                maj = []
            if signaler and fait % 25 == 0:
                signaler(fait, len(a_faire))
        self._maj_zips(maj)
        if signaler:
            signaler(fait, len(a_faire))
        return fait

    def _maj_zips(self, maj):
        if maj:
            with self.con:
                self.con.executemany("UPDATE fichiers SET etat=?, raison=?, contenu=?, machine=?, machine_sure=?, "
                                     "texte = texte || ' ' || ?, zip_vu=1 WHERE chemin=?",
                                     [(e, r, c, m, s, normaliser(t), ch) for e, r, c, m, s, t, ch in maj])

    # -- Consultation -----------------------------------------------------------------------
    def plateformes(self):
        return [r[0] for r in self.con.execute(
            "SELECT plateforme FROM fichiers GROUP BY plateforme ORDER BY plateforme COLLATE NOCASE")]

    def corriger(self, chemins, machine):
        """Machine choisie par l'utilisateur pour ces fichiers ; machine=None revient à la machine devinée."""
        with self.con:
            if machine:
                self.con.executemany("INSERT OR REPLACE INTO corrections VALUES (?, ?)",
                                     [(c, machine) for c in chemins])
            else:
                self.con.executemany("DELETE FROM corrections WHERE chemin=?", [(c,) for c in chemins])

    def chemins_du_dossier(self, dossier):
        """Images indexées directement dans ce dossier (pas dans ses sous-dossiers)."""
        sep = "\\" if "\\" in dossier else "/"
        prefixe = dossier.rstrip("\\/") + sep
        return [c for (c,) in self.con.execute("SELECT chemin FROM fichiers WHERE chemin LIKE ? ESCAPE '!'",
                                                (prefixe.replace("!", "!!").replace("%", "!%").replace("_", "!_") + "%",))
                if sep not in c[len(prefixe):]]

    def machines(self):
        """Machines présentes dans l'index (devinées ou corrigées), triées."""
        return [r[0] for r in self.con.execute(
            "SELECT DISTINCT COALESCE(c.machine, f.machine) AS m FROM fichiers f LEFT JOIN corrections c "
            "ON c.chemin = f.chemin WHERE m IS NOT NULL AND m <> '' ORDER BY m COLLATE NOCASE")]

    def compter(self):
        """{état: nombre} pour toute la collection."""
        return dict(self.con.execute("SELECT etat, COUNT(*) FROM fichiers GROUP BY etat"))

    def chercher(self, texte="", plateforme="", utilisables=False, limite=500, machine=""):
        """(lignes, total) : lignes = dicts triés par plateforme puis nom, au plus « limite ». machine_sure vaut
        2 quand la machine a été corrigée à la main."""
        cond, args = [], []
        for mot in normaliser(texte).split():
            cond.append("(f.texte LIKE ? OR LOWER(COALESCE(c.machine, '')) LIKE ?)")
            args += [f"%{mot}%", f"%{mot}%"]
        if plateforme:
            cond.append("f.plateforme = ?")
            args.append(plateforme)
        if utilisables:
            cond.append("f.etat = ?")
            args.append(OK)
        if machine == INCONNUE:
            cond.append("COALESCE(c.machine, f.machine, '') = ''")
        elif machine:
            cond.append("COALESCE(c.machine, f.machine) = ?")
            args.append(machine)
        where = (" WHERE " + " AND ".join(cond)) if cond else ""
        source = " FROM fichiers f LEFT JOIN corrections c ON c.chemin = f.chemin"
        total = self.con.execute("SELECT COUNT(*)" + source + where, args).fetchone()[0]
        cur = self.con.execute(
            "SELECT f.chemin, f.plateforme, f.nom, f.ext, f.taille, f.mtime, f.etat, f.raison, f.contenu, "
            "COALESCE(c.machine, f.machine), CASE WHEN c.machine IS NOT NULL THEN 2 ELSE f.machine_sure END" +
            source + where +
            " ORDER BY f.plateforme COLLATE NOCASE, f.nom COLLATE NOCASE LIMIT ?",
            args + [-1 if limite is None else limite])          # None : tout (export du catalogue)
        cles = ("chemin", "plateforme", "nom", "ext", "taille", "mtime", "etat", "raison", "contenu", "machine",
                "machine_sure")
        return [dict(zip(cles, r)) for r in cur], total


def _colonnes_export(l):
    """Une ligne du catalogue exporté : ce qu'on voit dans la liste, plus l'état."""
    return [l["nom"], l["plateforme"] or "", mach.libelle(l.get("machine"), l.get("machine_sure")),
            (l["ext"] or "").lstrip(".").upper(), taille_lisible(l["taille"] or 0),
            _("utilisable") if l["etat"] == OK else (l.get("raison") or _("non utilisable")),
            os.path.dirname(l["chemin"])]


def entetes_export():
    return [_("Nom"), _("Plateforme"), _("Machine"), _("Type"), _("Taille"), _("État"), _("Dossier")]


def exporter_csv(lignes, chemin):
    """Catalogue en CSV (point-virgule, UTF-8 avec BOM : Excel l'ouvre directement avec les accents)."""
    import csv
    with open(chemin, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(entetes_export())
        for l in lignes:
            w.writerow(_colonnes_export(l))
    return len(lignes)


def exporter_html(lignes, chemin, titre):
    """Catalogue en page HTML autonome, lisible et imprimable sans connexion."""
    import html
    e = html.escape
    corps = "\n".join("<tr>" + "".join(f"<td>{e(str(v))}</td>" for v in _colonnes_export(l)) + "</tr>"
                       for l in lignes)
    page = f"""<!DOCTYPE html>
<html lang="{'en' if langue.LANGUE == 'en' else 'fr'}"><head><meta charset="utf-8"><title>{e(titre)}</title>
<style>
body {{ font-family: system-ui, sans-serif; margin: 24px; color: #22252b; }}
h1 {{ font-size: 20px; margin: 0 0 4px; }} p {{ color: #6b7280; margin: 0 0 14px; }}
table {{ border-collapse: collapse; width: 100%; font-size: 13px; }}
th, td {{ text-align: left; padding: 5px 8px; border-bottom: 1px solid #e5e0d6; vertical-align: top; }}
th {{ background: #f3efe6; position: sticky; top: 0; }}
td:last-child {{ color: #6b7280; word-break: break-all; }}
@media print {{ th {{ position: static; }} }}
</style></head><body>
<h1>{e(titre)}</h1>
<p>{e(_f("{0} image(s) — exporté par GreasED le {1}", len(lignes), time.strftime("%d/%m/%Y")))}</p>
<table><thead><tr>{"".join(f"<th>{e(t)}</th>" for t in entetes_export())}</tr></thead>
<tbody>
{corps}
</tbody></table></body></html>
"""
    with open(chemin, "w", encoding="utf-8") as f:
        f.write(page)
    return len(lignes)


def taille_lisible(n):
    for unite, d in (("Mo", 1 << 20), ("Ko", 1 << 10)):
        if n >= d:
            from .langue import nombre
            return f"{nombre(n / d, 1)} {unite}"
    return f"{n} o"


def langue_nombre(n):
    return f"{int(n):,}".replace(",", "\u00a0")    # 65 163 : espace insécable entre les milliers


def duree(secondes):
    s = int(round(secondes))
    if s < 60:
        return _f("{0} s", s)
    if s < 3600:
        return _f("{0} min {1:02d} s", s // 60, s % 60)
    return _f("{0} h {1:02d} min", s // 3600, s % 3600 // 60)


def chemin_index():
    from . import execution
    return os.path.join(os.path.dirname(execution._fichier_config()), "collection.sqlite")


# -- Interface ---------------------------------------------------------------------------------
class CollectionMixin:
    """Page « Ma collection » (voir interface.Application)."""

    def _onglet_collection(self):
        import tkinter as tk
        from tkinter import ttk
        from .composants import Bouton
        from .composants import explication
        p = ttk.Frame(self.onglets, padding=(26, 20, 26, 12))
        self.onglets.add(p, text=_("Ma collection"))
        ttk.Label(p, text=_("Ma collection"), style="Page.TLabel").pack(anchor="w")
        explication(p, _("Toutes les images de disquettes de votre collection, rangées par plateforme : cherchez, "
                         "puis écrivez ou convertissez. GreasED ne renomme, ne déplace ni ne modifie aucun "
                         "fichier de la collection.")).pack(fill="x", pady=(0, 10))

        haut = ttk.Frame(p)
        haut.pack(fill="x")
        self.col_racine = ttk.Label(haut, text="")
        self.col_racine.pack(side="left")
        Bouton(haut, icone="dossier", text=_("Changer…"), command=self._col_changer_racine).pack(side="left", padx=(8, 0))
        self.col_bouton_maj = Bouton(haut, icone="actualiser", text=_("Mettre à jour l'index"), style="Primaire.TButton",
                                         command=self.col_mettre_a_jour)
        self.col_bouton_maj.pack(side="right")
        self.col_etat = ttk.Label(p, text="", style="Aide.TLabel", justify="left")
        self.col_etat.pack(fill="x", pady=(6, 0))
        from .composants import replier_auto
        replier_auto(self.col_etat)          # message long coupé à 1240 px sinon (24/12/2026)
        self.col_barre = ttk.Progressbar(p, mode="determinate", maximum=100)

        filtres = ttk.Frame(p)
        filtres.pack(fill="x", pady=(10, 6))
        ttk.Label(filtres, text=_("Chercher :")).pack(side="left")
        self.col_texte = tk.StringVar()
        e = ttk.Entry(filtres, textvariable=self.col_texte, width=28)
        e.pack(side="left", padx=(6, 14))
        ttk.Label(filtres, text=_("Plateforme :")).pack(side="left")
        self.col_plat = tk.StringVar(value=_("Toutes"))
        self.col_plat_cb = ttk.Combobox(filtres, textvariable=self.col_plat, state="readonly", width=22)
        self.col_plat_cb.pack(side="left", padx=(6, 14))
        ttk.Label(filtres, text=_("Machine :")).pack(side="left")
        self.col_mach = tk.StringVar(value=_("Toutes"))
        self.col_mach_cb = ttk.Combobox(filtres, textvariable=self.col_mach, state="readonly", width=22)
        self.col_mach_cb.pack(side="left", padx=(6, 14))
        self.col_mach_cb.bind("<<ComboboxSelected>>", lambda ev: self._col_chercher())
        self.col_utiles = tk.BooleanVar(value=True)
        filtres2 = ttk.Frame(p)                  # deuxième ligne : la première déborde sur un écran étroit
        filtres2.pack(fill="x", pady=(0, 6))
        ttk.Checkbutton(filtres2, text=_("Seulement ce que GreasED peut écrire"), variable=self.col_utiles,
                        command=self._col_chercher).pack(side="left")
        ttk.Label(filtres2, text=_("Clic droit sur une image : corriger sa machine."),
                  style="Aide.TLabel").pack(side="left", padx=(18, 0))
        Bouton(filtres2, icone="exporter", text=_("Exporter la liste…"), command=self._col_exporter).pack(
            side="right", padx=(12, 0))
        self.col_nombre = ttk.Label(filtres2, text="", style="Aide.TLabel")
        self.col_nombre.pack(side="right")

        zone = ttk.Frame(p)
        zone.pack(fill="both", expand=True)
        colonnes = ("plateforme", "machine", "type", "taille", "dossier")
        self.col_arbre = ttk.Treeview(zone, columns=colonnes, selectmode="browse", height=8)
        self.col_arbre.heading("#0", text=_("Nom"), anchor="w")
        for c, t, l in (("plateforme", _("Plateforme"), 150), ("machine", _("Machine"), 220),
                        ("type", _("Type"), 70),
                        ("taille", _("Taille"), 80), ("dossier", _("Dossier"), 320)):
            self.col_arbre.heading(c, text=t, anchor="w")
            self.col_arbre.column(c, width=l, stretch=c == "dossier", anchor="w")
        self.col_arbre.column("#0", width=300, stretch=True)
        self.col_arbre.tag_configure("gris", foreground="#a8a196")
        self.col_arbre.tag_configure("ailleurs", foreground="#c2540a")
        barre = ttk.Scrollbar(zone, orient="vertical", command=self.col_arbre.yview)
        self.col_arbre.configure(yscrollcommand=barre.set)
        self.col_arbre.pack(side="left", fill="both", expand=True)
        barre.pack(side="right", fill="y")
        self.col_arbre.bind("<<TreeviewSelect>>", lambda ev: self._col_fiche())
        self.col_arbre.bind("<Double-1>", lambda ev: self._col_ecrire())
        # clic droit (et Ctrl+clic sur Mac) : corriger la machine
        self.col_arbre.bind("<Button-3>", self._col_menu_machine)
        self.col_arbre.bind("<Control-Button-1>", self._col_menu_machine)

        # La fiche et ses boutons sont placés AVANT la liste (côté bas) : si la fenêtre manque de hauteur,
        # c'est la liste qui raccourcit, pas les boutons (coupés en trois rectangles vides le 11/12/2026).
        fiche = ttk.Frame(p)
        fiche.pack(side="bottom", fill="x", pady=(8, 0), before=zone)
        self.col_detail = ttk.Label(fiche, text=_("Choisissez une image dans la liste."), justify="left",
                                    wraplength=900)
        self.col_detail.pack(fill="x")
        boutons = ttk.Frame(fiche)
        boutons.pack(fill="x", pady=(6, 0))
        self.col_b_ecrire = Bouton(boutons, icone="ecrire", text=_("Écrire sur une disquette…"), style="Primaire.TButton",
                                       command=self._col_ecrire)
        self.col_b_ecrire.pack(side="left")
        self.col_b_conv = Bouton(boutons, text=_("⇄  Convertir…"), command=self._col_convertir)
        self.col_b_conv.pack(side="left", padx=6)
        self.col_b_dossier = Bouton(boutons, text=_("↗  Ouvrir le dossier"), command=self._col_ouvrir)
        self.col_b_dossier.pack(side="left")
        for b in (self.col_b_ecrire, self.col_b_conv, self.col_b_dossier):
            b.state(["disabled"])

        self._col_lignes = {}
        self._col_minuterie = None
        self.col_texte.trace_add("write", lambda *a: self._col_chercher_bientot())
        self.col_plat_cb.bind("<<ComboboxSelected>>", lambda ev: self._col_chercher())
        self._col_index = None
        self.racine.after(500, self._col_ouvrir_index)

    # -- Index -----------------------------------------------------------------------------
    def _col_ouvrir_index(self):
        try:
            self._col_index = Index(chemin_index())
        except sqlite3.Error as err:
            self.col_etat.configure(text=_f("Index illisible : {0}", err))
            return
        self._col_maj_etat()
        self._col_chercher()

    def _col_maj_etat(self):
        racine = self.config.get("collection_racine") or ""
        self.col_racine.configure(text=_f("Collection : {0}", racine) if racine else
                                  _("Collection : aucun dossier choisi"))
        ix = self._col_index
        if ix is None:
            return
        date = ix.meta("date")
        if not date:
            self.col_etat.configure(text=_("Pas encore d'index : cliquez sur « Mettre à jour l'index ». Le premier "
                                           "parcours peut prendre plusieurs minutes sur un NAS ; vous pouvez "
                                           "continuer à utiliser GreasED pendant ce temps."))
        else:
            n = ix.compter()
            reste = ix.zips_a_examiner()
            texte = _f("Index du {0} : {1} images utilisables, {2} non gérées par Greaseweazle (en gris).",
                       time.strftime("%d/%m/%Y %H:%M", time.localtime(float(date))),
                       n.get(OK, 0), n.get(GRIS, 0))
            if reste:
                texte += " " + _f("{0} .zip restent à examiner.", reste)
            if ix.meta("racine") and os.path.normcase(ix.meta("racine")) != os.path.normcase(racine):
                texte += " " + _f("⚠ Cet index concerne {0} : mettez-le à jour.", ix.meta("racine"))
            self.col_etat.configure(text=texte)
        plats = ix.plateformes()
        self.col_plat_cb.configure(values=[_("Toutes")] + plats)
        self._col_maj_machines()

    def _col_maj_machines(self):
        if self._col_index is not None:
            self.col_mach_cb.configure(values=[_("Toutes"), _("(inconnue)")] + self._col_index.machines())

    def _col_changer_racine(self):
        self._choisir_racine_collection(lambda: (self._col_maj_etat(), self.col_mettre_a_jour()))

    def col_mettre_a_jour(self):
        racine = self.config.get("collection_racine")
        if not racine:
            return self._col_changer_racine()
        if getattr(self, "_col_travail", None):
            self._col_travail["arret"] = True       # deuxième clic : arrêter
            return
        prec = int(self._col_index.meta("vus", 0) or 0) if self._col_index else 0
        from .composants import Dialogue
        if not prec and not Dialogue(self.racine, _("Créer l'index de la collection"), _f(
                "GreasED va parcourir tout le dossier :\n{0}\n\n"
                "Étape 1 — parcours des dossiers : chaque fichier est listé (sans être ouvert) pour repérer les "
                "images de disquettes.\n"
                "Étape 2 — sommaire des .zip : GreasED lit la liste des fichiers de chaque .zip (seulement la fin "
                "du fichier) pour savoir s'il contient une image de disquette.\n\n"
                "Durée : selon la taille de la collection et la vitesse du réseau, cela peut prendre plusieurs "
                "minutes, voire davantage (repère : environ 8 minutes pour 65 000 fichiers sur un NAS en Wi-Fi ou "
                "en réseau domestique). La progression s'affiche en continu, avec une estimation du temps restant "
                "dès que possible.\n\n"
                "C'est fait une seule fois : ensuite, la recherche est instantanée. Les mises à jour suivantes "
                "reparcourent les dossiers mais ne relisent pas les .zip déjà examinés.\n\n"
                "Pendant ce temps, vous pouvez continuer à utiliser GreasED (lire, écrire une disquette…). Vous "
                "pouvez aussi arrêter à tout moment avec le même bouton : les .zip déjà examinés restent acquis ; "
                "un parcours arrêté à l'étape 1 est à recommencer.\n\n"
                "Rien n'est modifié dans votre collection.", racine),
                boutons=((_("Annuler"), False), (_("Commencer"), True))).resultat:
            return
        travail = self._col_travail = {"arret": False, "infos": {}, "phase": "parcours", "zips": (0, 0),
                                       "fini": False, "erreur": None, "debut": time.monotonic(),
                                       "debut_zips": None, "racine": racine}
        self.col_bouton_maj.configure(text=_("■  Arrêter"))
        self.col_barre.pack(fill="x", pady=(6, 0), after=self.col_etat)
        self.col_barre.configure(mode="determinate" if prec else "indeterminate", value=0)
        if not prec:
            self.col_barre.start(15)

        def fil():
            ix = None
            try:
                ix = Index(chemin_index())       # connexion propre au fil
                arret = lambda: travail["arret"]
                r = ix.parcourir(racine, lambda infos: travail.update(infos=infos), arret)
                if r is not None and not arret():
                    travail.update(phase="zips", debut_zips=time.monotonic())
                    ix.examiner_zips(lambda f, t: travail.update(zips=(f, t)), arret)
            except Exception as err:          # NAS absent, droits… : expliqué dans l'interface
                travail["erreur"] = err
            finally:
                if ix:
                    ix.fermer()
                travail["fini"] = True
        import threading
        threading.Thread(target=fil, daemon=True).start()
        self._col_suivre(prec)

    def _col_suivre(self, prec):
        t = self._col_travail
        ecoule = time.monotonic() - t["debut"]
        if t["phase"] == "parcours":
            i = t["infos"]
            vus = i.get("vus", 0)
            texte = _f("Étape 1 sur 2 — parcours des dossiers : {0} fichiers vus, {1} images trouvées",
                       langue_nombre(vus), langue_nombre(i.get("trouves", 0)))
            if i.get("plateforme"):
                texte += "\n" + _f("Plateforme {0} sur {1} : {2}", i["rang"], i["nb"], i["plateforme"])
            texte += "\n" + _f("Temps écoulé : {0}", duree(ecoule))
            if prec and vus > 500:
                self.col_barre.configure(value=min(99, vus * 100 / prec))
                texte += " · " + _f("reste environ {0}", duree(max(0, (prec - vus) * ecoule / vus)))
            elif not prec:
                texte += " · " + _("estimation du temps restant au prochain parcours (nombre total de fichiers "
                                   "encore inconnu)")
        else:
            if not t.get("liste_rechargee"):
                # l'étape 1 est enregistrée : la recherche marche déjà pendant la lecture des .zip
                # (constaté le 6/12/2026 : liste vide pendant les longues minutes de l'étape 2)
                t["liste_rechargee"] = True
                if self._col_index:
                    self._col_index.fermer()
                self._col_index = None
                try:
                    self._col_index = Index(chemin_index())
                    self._col_chercher()
                    plats = self._col_index.plateformes()
                    self.col_plat_cb.configure(values=[_("Toutes")] + plats)
                    self._col_maj_machines()
                except sqlite3.Error:
                    pass
            f, n = t["zips"]
            self.col_barre.stop()
            self.col_barre.configure(mode="determinate", value=f * 100 / n if n else 100)
            texte = _f("Étape 2 sur 2 — sommaire des .zip : {0} sur {1}", langue_nombre(f), langue_nombre(n))
            dz = time.monotonic() - (t["debut_zips"] or time.monotonic())
            texte += "\n" + _f("Temps écoulé : {0}", duree(ecoule))
            if f >= 25 and n:
                texte += " · " + _f("reste environ {0}", duree((n - f) * dz / f))
        texte += "\n" + (_("Vous pouvez continuer à utiliser GreasED. « Arrêter » ici : l'index précédent est gardé, le parcours "
                     "sera à refaire.") if t["phase"] == "parcours" else
                   _("Vous pouvez continuer à utiliser GreasED. « Arrêter » ici : l'index est enregistré, les .zip "
                     "restants seront examinés à la prochaine mise à jour."))
        self.col_etat.configure(text=texte)
        if not t["fini"]:
            self.racine.after(300, lambda: self._col_suivre(prec))
            return
        self._col_travail = None
        self.col_barre.stop()
        self.col_barre.pack_forget()
        self.col_bouton_maj.configure(text=_("Mettre à jour l'index"))
        if t["erreur"] is not None:
            self.journaliser(_f("Ma collection : parcours impossible ({0}).", t["erreur"]), "erreur")
            from .rangement import conseil_acces
            conseil = conseil_acces(t["erreur"], t["racine"]) or _(
                "Le dossier de la collection est-il accessible (NAS allumé, lecteur réseau connecté) ?")
            # message clair (l'erreur brute, avec ses « \\\\SKYLINER\\Retro », reste dans le journal)
            self.col_etat.configure(text=_f("Mise à jour impossible : {0}\nLa liste ci-dessous est celle de "
                                            "l'index précédent : rien n'a été effacé.", conseil.replace("\n", " ")))
            return
        if self._col_index:
            self._col_index.fermer()
        self._col_ouvrir_index()
        fin = _f("Durée : {0}.", duree(time.monotonic() - t["debut"]))
        if t["arret"]:
            fin = _("(mise à jour interrompue)") + " " + fin
        self.col_etat.configure(text=self.col_etat.cget("text") + " " + fin)
        self.journaliser(_("Ma collection : ") + self.col_etat.cget("text"), "ok")

    # -- Recherche et fiche ----------------------------------------------------------------
    def _col_chercher_bientot(self):
        if self._col_minuterie:
            self.racine.after_cancel(self._col_minuterie)
        self._col_minuterie = self.racine.after(250, self._col_chercher)

    def _col_chercher(self):
        self._col_minuterie = None
        if self._col_index is None:
            return
        plat = self.col_plat.get()
        m = self.col_mach.get()
        lignes, total = self._col_index.chercher(self.col_texte.get(), "" if plat == _("Toutes") else plat,
                                                 self.col_utiles.get(),
                                                 machine={_("Toutes"): "", _("(inconnue)"): INCONNUE}.get(m, m))
        a = self.col_arbre
        a.delete(*a.get_children())
        self._col_lignes = {}
        for l in lignes:
            dossier = os.path.dirname(l["chemin"])
            ailleurs = mach.mal_rangee(l.get("machine"), l["plateforme"])
            etiquette = mach.libelle(l.get("machine"), l.get("machine_sure"))
            iid = a.insert("", "end", text=l["nom"],
                           tags=(("gris",) if l["etat"] != OK else ()) + (("ailleurs",) if ailleurs else ()),
                           values=(l["plateforme"], ("⚠ " + etiquette) if ailleurs else etiquette,
                                   l["ext"].lstrip(".").upper(), taille_lisible(l["taille"]), dossier))
            self._col_lignes[iid] = l
        self.col_nombre.configure(text=_f("{0} image(s)", total) if total <= len(lignes) else
                                  _f("{0} images — {1} affichées : précisez la recherche", total, len(lignes)))
        self._col_fiche()

    def _col_exporter(self):
        """La liste affichée (mêmes filtres), en entier, vers un tableur (CSV) ou une page (HTML)."""
        from tkinter import filedialog
        from .composants import info
        if self._col_index is None:
            return info(self.racine, _("Ma collection"), _("L'index n'est pas encore prêt : mettez-le à jour d'abord."))
        plat, m = self.col_plat.get(), self.col_mach.get()
        lignes, _total = self._col_index.chercher(self.col_texte.get(), "" if plat == _("Toutes") else plat,
                                                  self.col_utiles.get(), limite=None,
                                                  machine={_("Toutes"): "", _("(inconnue)"): INCONNUE}.get(m, m))
        if not lignes:
            return info(self.racine, _("Ma collection"), _("Aucune image ne correspond aux filtres : rien à exporter."))
        chemin = filedialog.asksaveasfilename(
            parent=self.racine, title=_("Exporter la liste"), initialfile=_("ma-collection") + ".html",
            defaultextension=".html", filetypes=[(_("Page web (à lire ou imprimer)"), "*.html"),
                                                 (_("Tableur (CSV)"), "*.csv")])
        if not chemin:
            return
        try:
            if chemin.lower().endswith(".csv"):
                n = exporter_csv(lignes, chemin)
            else:
                n = exporter_html(lignes, chemin, _("Ma collection de disquettes"))
        except OSError as err:
            return info(self.racine, _("Ma collection"), _f("Impossible d'enregistrer le fichier : {0}", err))
        self.journaliser(_f("Liste de la collection exportée : {0} image(s) dans {1}", n, chemin), "ok")
        info(self.racine, _("Ma collection"), _f("{0} image(s) exportée(s) dans :\n{1}\n\nCe sont les images de la "
                                               "liste, avec les filtres choisis. Le fichier ne contient que des noms "
                                               "et des dossiers : aucune image n'est copiée.", n, chemin))

    def _col_choisie(self):
        sel = self.col_arbre.selection()
        return self._col_lignes.get(sel[0]) if sel else None

    def _col_fiche(self):
        l = self._col_choisie()
        if not l:
            self.col_detail.configure(text=_("Choisissez une image dans la liste."))
            for b in (self.col_b_ecrire, self.col_b_conv, self.col_b_dossier):
                b.state(["disabled"])
            return
        lignes = [l["chemin"], _f("{0} — {1}", taille_lisible(l["taille"]),
                                  time.strftime("%d/%m/%Y", time.localtime(l["mtime"] or 0)))]
        if l["etat"] != OK:
            lignes.append("⚠ " + (l["raison"] or _("Zip pas encore examiné : son contenu sera vérifié à l'ouverture.")))
        if l["contenu"]:
            lignes.append(_f("Contenu du zip : {0}", l["contenu"]))
        rapport = os.path.splitext(l["chemin"])[0] + "_rapport.txt"
        if os.path.isfile(rapport):
            lignes.append(_f("Rapport de lecture : {0}", os.path.basename(rapport)))
        self.col_detail.configure(text="\n".join(lignes))
        utilisable = l["etat"] in (OK, ZIP)
        for b in (self.col_b_ecrire, self.col_b_conv):
            b.state(["!disabled"] if utilisable else ["disabled"])
        self.col_b_dossier.state(["!disabled"])

    def _col_joignable(self, l):
        """Le fichier choisi est-il là ? Sinon, dire pourquoi : NAS qui ne répond pas (le plus fréquent)
        ou fichier déplacé. Jamais plus de quelques secondes d'attente."""
        if not l:
            return False
        from .composants import info
        ok = existe_vite(l["chemin"])
        if ok:
            return True
        racine = self.config.get("collection_racine") or ""
        if ok is None or (racine and not existe_vite(racine, 2.0)):
            info(self.racine, _("Collection inaccessible"), _f(
                "Le dossier de la collection « {0} » ne répond pas : NAS éteint ou en veille, ou réseau "
                "absent.\n\nOuvrez-le dans l'Explorateur Windows pour le réveiller, puis réessayez. "
                "Inutile de mettre l'index à jour : il est toujours bon.", racine or os.path.dirname(l["chemin"])))
        else:
            info(self.racine, _("Fichier introuvable"), _f("{0}\n\nLe fichier n'est plus à cet endroit (déplacé "
                                                           "ou renommé). Mettez l'index à jour.", l["chemin"]))
        return False

    def _col_image(self):
        """Chemin de l'image choisie, extraite d'abord si c'est un .zip (None si annulé)."""
        l = self._col_choisie()
        if not l or l["etat"] not in (OK, ZIP):
            return None
        if not self._col_joignable(l):
            return None
        return self._depuis_archive(l["chemin"])

    def _col_menu_machine(self, ev):
        """Menu « Corriger la machine » : pour cette image, ou pour toutes les images du même dossier."""
        import tkinter as tk
        iid = self.col_arbre.identify_row(ev.y)
        if not iid or self._col_index is None:
            return
        self.col_arbre.selection_set(iid)
        l = self._col_lignes.get(iid)
        if not l:
            return
        dossier = os.path.dirname(l["chemin"])
        voisins = self._col_index.chemins_du_dossier(dossier)
        menu = tk.Menu(self.col_arbre, tearoff=False)
        un = tk.Menu(menu, tearoff=False)
        tous = tk.Menu(menu, tearoff=False)
        for nom in mach.LISTE:
            libelle = _(nom) if nom == "Instrument de musique" else nom
            un.add_command(label=libelle, command=lambda n=libelle: self._col_corriger([l["chemin"]], n))
            tous.add_command(label=libelle, command=lambda n=libelle: self._col_corriger(voisins, n))
        menu.add_cascade(label=_f("Machine de « {0} »", l["nom"]), menu=un)
        if len(voisins) > 1:
            menu.add_cascade(label=_f("Machine de tout ce dossier ({0} images)", len(voisins)), menu=tous)
        if l.get("machine_sure") == 2:
            menu.add_separator()
            menu.add_command(label=_("Revenir à la machine devinée"),
                             command=lambda: self._col_corriger([l["chemin"]], None))
        try:
            menu.tk_popup(ev.x_root, ev.y_root)
        finally:
            menu.grab_release()

    def _col_corriger(self, chemins, machine):
        self._col_index.corriger(chemins, machine)
        self.journaliser(_f("Ma collection : machine « {0} » pour {1} image(s).", machine, len(chemins)) if machine
                         else _("Ma collection : retour à la machine devinée."), "info")
        self._col_maj_machines()
        self._col_chercher()

    def _col_ecrire(self):
        """Le plus court chemin vers une disquette qui démarre : image choisie → page Écrire préremplie
        (format deviné, lecteur actuel) → récapitulatif tout de suite, il ne reste qu'à confirmer."""
        l = self._col_choisie()
        if l and not self._col_joignable(l):
            return
        choix = self._col_serie_zip(l) if l and l["etat"] in (OK, ZIP) and l["ext"] == ".zip" else None
        if choix is False:
            return
        serie = choix[1] if choix and choix[0] == "serie" else None
        if choix and choix[0] == "une":
            self._annuler_serie()
            self.e_fichier.set(choix[1])
        elif serie:
            # jeu en plusieurs disquettes : la série de la page Écrire (une disquette après l'autre)
            from . import serie as serie_ecr
            self.serie = serie_ecr.SerieEcriture(serie)
            self.e_fichier.set(self.serie.courant())
            self._maj_cadre_serie()
            self.journaliser(_f("Série de {0} disquettes préparée depuis l'archive « {1} ».", len(serie),
                                os.path.basename(l["chemin"])), "info")
        else:
            f = self._col_image()
            if not f:
                return
            self._annuler_serie()
            self.e_fichier.set(f)
        self.onglets.select(1)   # PAGE_ECRIRE (module sans tkinter : pas d'import de composants)
        if self.e_profil_cb.get() is not None:
            # La page Écrire lit d'abord l'onglet de protection de la disquette (commande gw) : attendre la fin
            # de cette lecture, sinon « Une opération est déjà en cours » (constaté le 6/12/2026).
            def lancer(essais=40):
                if self.execution is None:
                    self.lancer_ecriture()
                elif essais:
                    self.racine.after(250, lambda: lancer(essais - 1))
            self.racine.after(600, lancer)

    def _col_convertir(self):
        f = self._col_image()
        if f:
            self.c_entree.set(f)
            self.c_dossier.set(os.path.dirname(f) if not f.startswith(self.config.get("collection_racine") or "\0")
                               else os.path.expanduser("~"))
            self.c_nom.set(os.path.splitext(os.path.basename(f))[0])
            self._maj_conversion()
            self.onglets.select(2)   # PAGE_CONVERTIR

    def _col_serie_zip(self, l):
        """Zip contenant plusieurs disquettes : liste à choisir, avec « Écrire les N disquettes à la suite ».
        Renvoie ("serie", [images extraites]), ("une", image extraite), None (zip à une seule image : chemin
        habituel) ou False (annulé)."""
        from . import archives
        from .composants import ChoixDansListe, info
        try:
            noms = archives.images(l["chemin"])
        except (OSError, zipfile.BadZipFile):
            return None
        if len(noms) < 2:
            return None
        choix = ChoixDansListe(self.racine, _("Plusieurs disquettes dans l'archive"), _f(
            "L'archive « {0} » contient {1} images. Choisissez celle à écrire, ou écrivez-les toutes à la "
            "suite : GreasED demandera de changer de disquette entre chacune.", os.path.basename(l["chemin"]),
            len(noms)), noms, en_plus=(_f("Écrire les {0} disquettes à la suite", len(noms)), "__toutes__")).resultat
        if not choix:
            return False
        try:
            if choix == "__toutes__":
                return "serie", [archives.extraire(l["chemin"], n) for n in noms]
            return "une", archives.extraire(l["chemin"], choix)
        except (OSError, zipfile.BadZipFile) as err:
            info(self.racine, _("Archive illisible"), _f("Impossible d'extraire l'image :\n{0}", err))
            return False

    def _col_ouvrir(self):
        from .composants import ouvrir_dossier
        l = self._col_choisie()
        if l and self._col_joignable(l):
            ouvrir_dossier(os.path.dirname(l["chemin"]))

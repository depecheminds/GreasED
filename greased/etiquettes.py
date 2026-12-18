"""Étiquettes des lecteurs, à coller sur le boîtier : de quoi choisir le bon lecteur sans ouvrir GreasED.

Demande du 12/12/2026 (DYMO LabelWriter 550, étiquettes 99012 de 36 × 89 mm). GreasED n'imprime pas
lui-même : il prépare une page que le navigateur imprime (Ctrl+P). Rien à installer, n'importe quelle
imprimante d'étiquettes dont le pilote propose ce format convient.

Règle de la base de lecteurs : rien d'inventé. « Bon pour » ne dit que ce qui découle sûrement de la fiche
ou de ce que l'utilisateur a indiqué (un lecteur double densité seule ne lit pas le 1,2 Mo ; un 80 pistes
lit les disquettes 40 pistes en sautant une piste sur deux). Ce qu'on ne sait pas, on ne l'écrit pas.
"""
import html
import os
import pathlib
import subprocess
import tempfile
import webbrowser

from . import base_lecteurs, langue
from .langue import _, _f

# Formats proposés. Largeur × hauteur de l'étiquette posée à plat, texte à l'endroit.
FORMATS = {"99012": (89, 36)}
FORMAT_DEFAUT = "99012"
# Logo GreasED en noir et blanc pur (assets/greased.png seuillé à 50 %), pour les imprimantes thermiques.
LOGO_NB = "iVBORw0KGgoAAAANSUhEUgAAAGAAAABgAQAAAADK40qVAAAA0ElEQVR42s2UwQ2DMAxFX1IkOFVsAJuU0RgtbMKhA3BMJRr3AAlGLRJFompOPPnb/iFOjLAsyxaQZEbEClQiIl4mWQ2Q0eocp6HXMER4FOBTZIQxggeCzpGVnVaD09BrGDT47c39GAoN+Xi0GmH5zP9mcwnKeFb7jL7LKplWi50nDGjOcN3Zrk7g4K5lz1VO+7HAJZjBqUiRIgHoI4gl+9abCSwTEu9alHnVR0pUH5ot10b3uc6DdJv/tTs6SH269QTyqVggz+Bhzhkxs+/hegGVKEz1kddj5wAAAABJRU5ErkJggg=="
TAILLES = {"5": "5¼\"", "35": "3½\"", "3": "3\"", "8": "8\""}


def _densites(texte):
    t = str(texte or "").upper()
    return {d for d in ("SD", "DD", "HD", "ED") if d in t}


def bon_pour(fmt, pistes, faces, densites):
    """([bons], [pas pour]) : phrases courtes, seulement ce qui découle sûrement des caractéristiques."""
    bons, non = [], []
    dens = _densites(densites)
    if fmt == "5":
        if "HD" in dens:
            bons.append(_("1,2 Mo PC (haute densité)"))
        if pistes == 80 and "DD" in dens:
            bons.append(_("80 pistes double densité (720 Ko 5¼\")"))
        if pistes == 80:
            bons.append(_("40 pistes en double pas (PC 360 Ko, Apple II…)"))
        elif pistes == 40:
            bons.append(_("40 pistes (PC 360 Ko, Apple II…)"))
            non.append(_("disquettes 80 pistes"))
        if dens and "HD" not in dens:
            non.append(_("1,2 Mo (pas de haute densité)"))
    elif fmt == "35":
        if "HD" in dens:
            bons.append(_("1,44 Mo") + (" " + _("et 720 Ko") if "DD" in dens else ""))
        elif "DD" in dens:
            bons.append(_("720 Ko"))
        if "ED" in dens:
            bons.append(_("2,88 Mo"))
        if dens and "HD" not in dens:
            non.append(_("1,44 Mo (pas de haute densité)"))
    if faces == 1:
        non.append(_("la 2ᵉ face (une seule tête)"))
    return bons, non


def ecritures_testees(ecritures):
    """([réussis], [ratés]) : formats que GreasED a vu ce lecteur écrire et vérifier, ou échouer à le faire."""
    from . import inventaire
    oui, non = [], []
    for profil, r in sorted((ecritures or {}).items()):
        if isinstance(r, dict):
            (oui if r.get("ok") else non).append(inventaire.libelle_format(profil))
    return list(dict.fromkeys(oui)), [n for n in dict.fromkeys(non) if n not in oui]


def donnees(code, nom, fmt, pistes, faces, mesure=None, perso=None, ecritures=None, note=""):
    """Contenu d'une étiquette. nom/fmt/pistes/faces : ce que l'utilisateur a indiqué (chaînes, « » si rien) ;
    mesure : ce que GreasED a mesuré pour ce lecteur (dict de la colonne de gauche) ; perso : fiches perso."""
    fiche = base_lecteurs.chercher(nom, perso) if nom else None
    fiche = fiche or {}
    fmt = fmt or str(fiche.get("format") or "")
    pistes = int(pistes) if str(pistes or "").isdigit() else fiche.get("pistes")
    faces = int(faces) if str(faces or "").isdigit() else fiche.get("faces")
    densites = fiche.get("densites") or ""
    import re
    vitesses = re.findall(r"\b(300|360)\b", str(fiche.get("rpm") or ""))
    rpm = "/".join(dict.fromkeys(vitesses)) if vitesses else ""
    mesure = mesure or {}
    fixe = bool(mesure.get("vitesse_fixe"))
    if fixe:                     # vérifié par « Double vitesse ? » : la fiche dit 300/360, ce lecteur-ci reste à 360
        rpm = "360"
    caracteristiques = [m for m in (
        TAILLES.get(fmt, ""), str(densites).replace(" / ", "/"),
        _f("{0} pistes", pistes) if pistes else "",
        (_("2 faces") if faces == 2 else _("1 face")) if faces else "",
        (_f("{0} tr/min fixe", rpm) if fixe else _f("{0} tr/min", rpm)) if rpm else "") if m]
    bons, non = bon_pour(fmt, pistes, faces, densites)
    if fixe:
        non = non + [_("écrire les disquettes à 300 tr/min (PC 360 Ko, Apple II…) : vitesse fixe 360")]
    releve = [_f("Adresse {0}", code)]
    if mesure.get("vitesses"):
        releve.append(_f("mesuré {0} tr/min (double vitesse)", mesure["vitesses"]))
    elif mesure.get("rpm") and mesure.get("etat") not in (None, "absent"):
        releve.append(_f("mesuré {0} tr/min", langue.nombre(mesure["rpm"], 1)))
    b = mesure.get("bilan")
    if b:
        etat = {"ok": _("bon état"), "alerte": _("à surveiller")}.get(b.get("niveau"), _("problème"))
        releve.append(_f("santé : {0} ({1})", etat, langue.date_lisible(b.get("date", ""))))
    ecrit_oui, ecrit_non = ecritures_testees(ecritures)
    return {"code": code, "modele": nom or _f("Lecteur {0}", code), "vide": not (nom or fmt), "taille": TAILLES.get(fmt, ""),
            "caracteristiques": " · ".join(caracteristiques), "bons": bons, "non": non,
            "note": str(note or ""), "ecrit_oui": ecrit_oui, "ecrit_non": ecrit_non, "releve": " · ".join(releve)}


def _etiquette(d, i):
    e = html.escape
    lignes = [f'<div class="modele">{e(d["modele"])}</div>']
    if d["caracteristiques"]:
        lignes.append(f'<div class="carac">{e(d["caracteristiques"])}</div>')
    if d["bons"]:
        lignes.append(f'<div class="bon"><b>{e(_("Bon pour :"))}</b> {e(" ; ".join(d["bons"]))}</div>')
    if d["non"]:
        lignes.append(f'<div class="non"><b>{e(_("Pas pour :"))}</b> {e(" ; ".join(d["non"]))}</div>')
    if d.get("ecrit_oui"):
        lignes.append(f'<div class="bon"><b>{e(_("Écriture testée ✔ :"))}</b> {e(" ; ".join(d["ecrit_oui"]))}</div>')
    if d.get("ecrit_non"):
        lignes.append(f'<div class="non"><b>{e(_("Écriture testée ✘ :"))}</b> {e(" ; ".join(d["ecrit_non"]))}</div>')
    if d.get("note"):
        lignes.append(f'<div class="bon"><b>{e(_("Note :"))}</b> {e(d["note"])}</div>')
    lignes.append(f'<div class="releve">{e(d["releve"])}</div>')
    taille = (f'<div class="taille"><div>{e(d["taille"] or "?")}</div>'
              f'<img class="logo" alt="" src="data:image/png;base64,{LOGO_NB}"><div class="marque">GreasED</div></div>')
    coche = "" if d.get("vide") else " checked"
    exclue = " exclue" if d.get("vide") else ""
    return (f'<div class="bloc{exclue}" id="b{i}"><label class="choix"><input type="checkbox"{coche} '
            f'onchange="document.getElementById(\'b{i}\').classList.toggle(\'exclue\', !this.checked)"> '
            f'{e(_f("Imprimer l’étiquette du lecteur {0}", d["code"]))}</label>'
            f'<div class="feuille"><div class="etiquette"><div class="cadre">{taille}<div class="texte">'
            f'{"".join(lignes)}</div></div></div></div></div>')


def page(liste, fmt=FORMAT_DEFAUT):
    """Page HTML autonome : une étiquette par page imprimée, au format de l'étiquette."""
    l, h = FORMATS[fmt]
    e = html.escape
    aide = _f("Commencez par « Imprimer une étiquette d'essai » : une seule étiquette sort, avec un cadre fin "
              "le long de ses bords. Dans la fenêtre d'impression : imprimante DYMO LabelWriter, papier « {0} » "
              "({1} × {2} mm ; « 30321 Large Address » est le même), échelle 100 % (pas « Ajuster »), marges "
              "« Aucune », en-têtes et pieds de page décochés (Firefox : Format, Options) ; l'aperçu doit annoncer "
              "1 page par étiquette. Nom coupé en haut : « Descendre » ; bas coupé : « Monter » ; texte coupé à "
              "droite : « Vers la gauche » ; à gauche : « Vers la droite ». Refaites un essai ; le réglage est gardé "
              "pour la prochaine fois. Étiquette couchée : « Tourner ». Avec Firefox, l'étiquette peut sortir "
              "décalée de plusieurs millimètres : GreasED ouvre donc cette page dans Edge quand il est là.", fmt, h, l)
    corps = "".join(_etiquette(d, i) for i, d in enumerate(liste))
    return f"""<!DOCTYPE html>
<html lang="{e(langue.LANGUE)}"><head><meta charset="utf-8">
<title>{e(_("Étiquettes des lecteurs — GreasED"))}</title>
<style id="page">@page {{ size: {l}mm {h}mm; margin: 0; }}</style>
<style>
body {{ font-family: Arial, Helvetica, sans-serif; margin: 0; background: #e5e7eb; color: #000; }}
.barre {{ background: #1f2937; color: #fff; padding: 12px 18px; font-size: 14px; line-height: 1.45; }}
.barre button {{ font-size: 15px; padding: 6px 16px; margin: 8px 8px 0 0; cursor: pointer; }}
.liste {{ padding: 18px; }}
.bloc {{ margin-bottom: 16px; }}
.choix {{ font-size: 13px; display: block; margin-bottom: 4px; }}
.exclue .etiquette {{ opacity: .3; }}
.etiquette {{ width: {l}mm; height: {h}mm; box-sizing: border-box; padding: calc(3mm + max(var(--decalage, 0mm), 0mm)) calc(3mm + max(-1 * var(--decalage-x, 0mm), 0mm))
  calc(3mm + max(-1 * var(--decalage, 0mm), 0mm)) calc(3mm + max(var(--decalage-x, 0mm), 0mm)); background: #fff;
  position: relative; overflow: hidden; box-shadow: 0 1px 4px rgba(0,0,0,.25); }}
.cadre {{ display: flex; gap: 2.5mm; height: 100%; }}
body.essai .etiquette::after {{ content: ""; position: absolute; inset: 0.8mm; border: 0.3mm dashed #000;
  border-radius: 1.5mm; }}
.reglage {{ margin-left: 6px; }}
.logo {{ width: 6mm; height: 6mm; margin-top: 2mm; image-rendering: pixelated; }}
.marque {{ font-size: 5pt; font-weight: bold; margin-top: 0.4mm; }}
.taille {{ flex: 0 0 auto; align-self: stretch; display: flex; flex-direction: column; align-items: center;
  justify-content: center;
  min-width: 13mm; border: 0.5mm solid #000; border-radius: 1.5mm; font-size: 15pt; font-weight: bold; }}
.texte {{ flex: 1 1 auto; min-width: 0; display: flex; flex-direction: column; justify-content: center;
  gap: 0.9mm; }}
.texte > div {{ flex-shrink: 0; }}
.modele {{ font-size: calc(10pt * var(--echelle, 1)); font-weight: bold; line-height: 1.1; white-space: nowrap; overflow: hidden;
  text-overflow: ellipsis; }}
.carac {{ font-size: calc(7.3pt * var(--echelle, 1)); font-weight: bold; }}
.bon, .non {{ font-size: calc(6.3pt * var(--echelle, 1)); line-height: 1.12; }}
.releve {{ font-size: calc(5.9pt * var(--echelle, 1)); border-top: 0.3mm solid #000; padding-top: 0.6mm; }}
body.tourne .etiquette {{ transform: rotate(90deg) translateY(-{h}mm); transform-origin: top left; }}
body.tourne .feuille {{ width: {h}mm; height: {l}mm; overflow: hidden; }}
.feuille {{ width: {l}mm; height: {h}mm; overflow: hidden; }}
@media screen {{ .feuille {{ zoom: 1.6; }} }}
@media print {{
  body {{ background: #fff; }}
  .barre, .choix, .exclue, .cache {{ display: none !important; }}
  .liste {{ padding: 0; }}
  .bloc {{ margin: 0; page-break-after: always; break-after: page; }}
  .bloc:last-child {{ page-break-after: auto; break-after: auto; }}
  .etiquette {{ box-shadow: none; }}
}}
</style></head>
<body>
<div class="barre"><b>{e(_("Étiquettes des lecteurs"))}</b> — {e(aide)}<br>
<button onclick="essai()">{e(_("Imprimer une étiquette d'essai"))}</button>
<button onclick="window.print()">{e(_("Imprimer les étiquettes cochées"))}</button>
<button onclick="decaler(1)">{e(_("Descendre"))}</button>
<button onclick="decaler(-1)">{e(_("Monter"))}</button>
<button onclick="decaler_x(-1)">{e(_("Vers la gauche"))}</button>
<button onclick="decaler_x(1)">{e(_("Vers la droite"))}</button>
<button onclick="tourner()">{e(_("Tourner"))}</button>
<span class="reglage" id="sens"></span> <span class="reglage" id="reglage"></span></div>
<div class="liste">{corps}</div>
<script>
var decalage = 0, decalage_x = 0;
try {{ decalage = parseInt(localStorage.getItem('greased-etiquette-decalage') || '0', 10) || 0;
      decalage_x = parseInt(localStorage.getItem('greased-etiquette-decalage-x') || '0', 10) || 0; }} catch (x) {{}}
function montrer() {{
  document.body.style.setProperty('--decalage', decalage + 'mm');
  document.body.style.setProperty('--decalage-x', decalage_x + 'mm');
  var t = [];
  if (decalage) {{ t.push((decalage > 0 ? '{e(_("Décalage vers le bas :"))} ' + decalage : '{e(_("Décalage vers le haut :"))} ' + (-decalage)) + ' mm'); }}
  if (decalage_x) {{ t.push((decalage_x > 0 ? '{e(_("vers la droite :"))} ' + decalage_x : '{e(_("vers la gauche :"))} ' + (-decalage_x)) + ' mm'); }}
  document.getElementById('reglage').textContent = t.join(' · ');
  ajuster();
}}
function ajuster() {{
  // texte trop long pour la place qui reste (décalages compris) : on le réduit, jusqu'à 70 %, plutôt que de le couper
  document.querySelectorAll('.etiquette').forEach(function (et) {{
    var tx = et.querySelector('.texte'), k = 1;
    et.style.setProperty('--echelle', '1');
    while (k > 0.7 && tx.scrollHeight > tx.clientHeight + 1) {{
      k = Math.round((k - 0.05) * 100) / 100;
      et.style.setProperty('--echelle', String(k));
    }}
  }});
}}
function decaler(n) {{
  decalage = Math.max(-8, Math.min(8, decalage + n));
  try {{ localStorage.setItem('greased-etiquette-decalage', String(decalage)); }} catch (x) {{}}
  montrer();
}}
function decaler_x(n) {{
  decalage_x = Math.max(-8, Math.min(8, decalage_x + n));
  try {{ localStorage.setItem('greased-etiquette-decalage-x', String(decalage_x)); }} catch (x) {{}}
  montrer();
}}
function essai() {{
  var blocs = document.querySelectorAll('.bloc:not(.exclue)');
  if (!blocs.length) {{ return; }}
  document.body.classList.add('essai');
  blocs.forEach(function (b, i) {{ if (i > 0) {{ b.classList.add('cache'); }} }});
  window.print();
}}
window.addEventListener('afterprint', function () {{
  document.body.classList.remove('essai');
  document.querySelectorAll('.cache').forEach(function (b) {{ b.classList.remove('cache'); }});
}});
montrer();
var tourne = false;
try {{ tourne = localStorage.getItem('greased-etiquette-tourne') === '1'; }} catch (x) {{}}
function appliquer() {{
  document.body.classList.toggle('tourne', tourne);
  document.getElementById('page').textContent =
    '@page {{ size: ' + (tourne ? '{h}mm {l}mm' : '{l}mm {h}mm') + '; margin: 0; }}';
  document.getElementById('sens').textContent = tourne ? '{e(_("Sens : tourné (quart de tour)"))}' : '{e(_("Sens : normal"))}';
}}
function tourner() {{
  tourne = !tourne;
  try {{ localStorage.setItem('greased-etiquette-tourne', tourne ? '1' : '0'); }} catch (x) {{}}
  appliquer();
}}
appliquer();
</script>
</body></html>"""


def ouvrir(liste, fmt=FORMAT_DEFAUT):
    """Écrit la page dans un fichier temporaire et l'ouvre dans le navigateur. Renvoie le chemin."""
    dossier = tempfile.mkdtemp(prefix="greased-etiquettes-")
    chemin = os.path.join(dossier, "etiquettes.html")
    with open(chemin, "w", encoding="utf-8") as f:
        f.write(page(liste, fmt))
    url = pathlib.Path(chemin).as_uri()          # espaces et accents du dossier encodés
    if not ouvrir_dans_edge(url):
        webbrowser.open(url)
    return chemin


def ouvrir_dans_edge(url):
    """Sous Windows, ouvre la page dans Edge plutôt que dans le navigateur par défaut. Firefox décalait toute
    l'étiquette de 6 mm vers le haut sur une DYMO LabelWriter (marges non imprimables propres à Firefox) ; la même
    page imprimée depuis Edge sortait juste (Emmanuel, 17/12/2026). Renvoie False si Edge n'est pas disponible."""
    exe = chemin_edge()
    if not exe:
        return False
    # Le programme lui-même, pas « microsoft-edge:file:///… » : ce lien n'ouvre que des adresses web, et Edge
    # s'ouvrait sur sa page d'accueil au lieu des étiquettes (18/12/2026).
    try:
        subprocess.Popen([exe, url])
        return True
    except OSError:
        return False


def chemin_edge():
    """Chemin de msedge.exe (registre, puis dossiers d'installation habituels), ou None."""
    if os.name != "nt":
        return None
    candidats = []
    try:
        import winreg
        for racine in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            try:
                candidats.append(winreg.QueryValue(
                    racine, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\msedge.exe"))
            except OSError:
                pass
    except ImportError:
        pass
    for variable in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
        if os.environ.get(variable):
            candidats.append(os.path.join(os.environ[variable], "Microsoft", "Edge", "Application", "msedge.exe"))
    return next((c for c in (str(x or "").strip('"') for x in candidats) if os.path.isfile(c)), None)

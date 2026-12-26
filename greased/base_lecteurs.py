"""Base de lecteurs de disquettes : caractéristiques constructeur, avec leur source.

Règle : rien d'inventé. Chaque valeur vient de la fiche technique, du manuel ou d'une brochure du fabricant
(source indiquée) ; une valeur inconnue reste à None et s'affiche « non documenté ». Les remarques
« d'expérience » (retours de tests réels) sont signalées comme telles.

Champs : format « 5 » (5¼"), « 35 » (3½"), « 3 » (3") ; pistes par face ; faces ; densites ; rpm (texte, la
vitesse dépend parfois des cavaliers) ; pas_ms = temps piste à piste (track-to-track) du constructeur, utile
pour régler la vitesse de déplacement de la tête (gw delays --step) ; stabilisation_ms ; tpi.
"""
import re

from .langue import _, _f

BROCHURE_TEAC_FD55 = "https://minuszerodegrees.net/manuals/TEAC/TEAC%20FD-55%20Series.pdf"
SPEC_TEAC_FD55 = ("https://minuszerodegrees.net/manuals/TEAC/"
                  "TEAC%20FD-55A%20FD-55B%20FD-55E%20FD-55F%20FD-55G%20-%20Specification.pdf")
SPEC_TEAC_FD55GFR = ("https://deramp.com/downloads/mfe_archive/020-Disk%20Drives/TEAC/FD-55GFR%205%20inch%20Multispeed/"
                     "TEAC%20FD-55GFR.pdf")
DATASHEET_MITSUMI = ("https://www.rgbautomatyka.pl/de/p/file/fb14015689b0e402746d8cec99ee4713/"
                     "D353M3D++MITSUMI+MANUAL+DATASHEET.pdf")
CATALOGUE_ALPS_DF35 = "https://deramp.com/downloads/mfe_archive/020-Disk%20Drives/Alps/DF35/1826-DS.pdf"
SPEC_SAMSUNG_SFD321B = "https://cdn.hackaday.io/files/20185863595040/SAMSUNG-SFD321B-070103.pdf"
SPEC_SHUGART_SA400L = "https://www.retrocmp.de/fdd/shugart/400L/SA400L_OEM_Manual_Nov82_OCR.pdf"
SPEC_TANDON_TM50 = ("https://deramp.com/downloads/mfe_archive/020-Disk%20Drives/Tandon/TM-50%205%20inch%20half%20height/"
                    "TM50_OEM_Operating_and_Service_Manual_1983.pdf")
SPEC_TANDON_TM100 = ("https://minuszerodegrees.net/manuals/Tandon/Tandon%20TM100%20Series%20-%20Product%20"
                     "Specification%20-%20Manual%20part%20number%20179037-001%200682.pdf")


# Marque toujours en MAJUSCULES, pour tous les modèles (demande du 18/12/2026 : « TANDON TM50-1 » et
# « Tandon TM50-1 » faisaient deux lecteurs différents dans « Tous mes lecteurs »).
MARQUES = {m.upper(): m.upper() for m in (
    "ALPS", "Amstrad", "BASF", "Canon", "Chinon", "Citizen", "Commodore", "CDC", "DEC", "Digital", "Epson", "Fujitsu",
    "Hitachi", "IBM", "Matsushita", "Mitsubishi", "Mitsumi", "MPI", "NEC", "Newtronics", "Olivetti", "Panasonic", "Qume",
    "Samsung", "Sankyo", "Seagate", "Seiko", "Shugart", "Siemens", "Sony", "Tandon", "Tandy", "TEAC", "TEC",
    "Texas Peripherals", "Toshiba", "Y-E Data")}
MARQUES.update({"YE-DATA": "Y-E DATA", "YE DATA": "Y-E DATA"})
_MOTIF_MARQUE = re.compile(r"(" + "|".join(re.escape(m) for m in sorted(MARQUES, key=len, reverse=True)) + r")(?=\s|$)",
                           re.I)


def uniforme(nom):
    """« Tandon TM50-1 » → « TANDON TM50-1 » ; le reste du nom ne change pas, un nom libre non plus."""
    nom = " ".join(str(nom or "").split())
    m = _MOTIF_MARQUE.match(nom)
    return MARQUES[m.group(1).upper()] + nom[m.end():] if m else nom


def _fiche(modele, cles, fabricant, fmt, pistes, faces, densites, rpm, pas_ms, source, stabilisation_ms=None,
           tpi=None, notes=(), tolerance_pct=None, constructeur=True):
    return {"modele": uniforme(modele), "cles": cles, "fabricant": uniforme(fabricant), "format": fmt, "pistes": pistes,
            "faces": faces, "densites": densites, "rpm": rpm, "pas_ms": pas_ms,
            "stabilisation_ms": stabilisation_ms, "tpi": tpi, "notes": list(notes), "source": source,
            "tolerance_pct": tolerance_pct, "constructeur": constructeur}


def fiches():
    """Les fiches, traduites dans la langue en cours (les notes sont des phrases)."""
    return [
        _fiche("TEAC FD-55GFR", ["FD55GFR"], "TEAC", "5", 80, 2, "DD / HD", _("300 ou 360 (double vitesse)"), 3,
               SPEC_TEAC_FD55GFR, 15, 96, tolerance_pct=1.5, notes=[
                   _("Lecteur 1,2 Mo des PC AT. Double vitesse : 360 tr/min en haute densité, 300 en double "
                     "densité selon les cavaliers ; certains exemplaires sont réglés en 360 fixe."),
                   _("80 pistes : les disquettes 40 pistes se lisent en double pas (GreasED le règle seul)."),
                   _("D'expérience (banc GreasED, déc. 2026) : très bon en lecture et en écriture Apple II.")]),
        _fiche("TEAC FD-55GF", ["FD55GF"], "TEAC", "5", 80, 2, "DD / HD", _("300 ou 360 (double vitesse)"), 3,
               BROCHURE_TEAC_FD55, 15, 96),
        _fiche("TEAC FD-55G / GR", ["FD55GR", "FD55G"], "TEAC", "5", 77, 2, "HD", "360", 3, SPEC_TEAC_FD55, 15, 96,
               [_("Équivalent d'un lecteur 8\" : 77 pistes, 360 tr/min fixe, pas de double densité PC.")],
               tolerance_pct=1.5),
        _fiche("TEAC FD-55F / FR", ["FD55FR", "FD55F"], "TEAC", "5", 80, 2, "DD", "300", 3, SPEC_TEAC_FD55, 15,
               96, [_("720 Ko : 80 pistes en double densité.")], tolerance_pct=1.5),
        _fiche("TEAC FD-55E", ["FD55E"], "TEAC", "5", 80, 1, "DD", "300", 3, SPEC_TEAC_FD55, 15, 96,
               tolerance_pct=1.5),
        _fiche("TEAC FD-55B / BR", ["FD55BR", "FD55BV", "FD55B"], "TEAC", "5", 40, 2, "DD", "300", 6,
               SPEC_TEAC_FD55, 15, 48, [_("Lecteur 360 Ko des PC XT.")], tolerance_pct=1.5),
        _fiche("TEAC FD-55A", ["FD55A"], "TEAC", "5", 40, 1, "DD", "300", 6, SPEC_TEAC_FD55, 15, 48,
               tolerance_pct=1.5),
        _fiche("TEAC FD-235HF", ["FD235HF"], "TEAC", "35", 80, 2, "DD / HD", "300", None,
               "https://nfggames.com/X68000/Documentation/Floppy%20Drives/Teac/Teac%20FD-235HG%20Floppy%20spec.pdf",
               tpi=135),
        _fiche("TEAC FD-235HG", ["FD235HG"], "TEAC", "35", 80, 2, "DD / HD (+1,2 Mo)", _("300 ou 360 (mode 1,6 Mo)"),
               None, "https://nfggames.com/X68000/Documentation/Floppy%20Drives/Teac/Teac%20FD-235HG%20Floppy%20spec.pdf",
               tpi=135, notes=[_("Sait tourner à 360 tr/min pour les disquettes 1,2 Mo des machines japonaises.")]),
        _fiche("Sony MPF920", ["MPF920", "MFP920"], "Sony", "35", 80, 2, "DD / HD", "300", None,
               "https://www.manualsdir.com/manuals/442150/sony-mpf920-z.html", notes=[
                   _("Sélection fixe sur DRIVE SELECT 1 (broche 12) : sur une nappe PC à torsade, il devient A "
                     "après la torsade, B avant."),
                   _("Broche 34 = changement de disquette (DISK CHANGE)."),
                   _("La notice Sony citée ne donne ni le temps de pas ni la tolérance de vitesse ; 300 tr/min est "
                     "la vitesse standard des lecteurs 3½\" de PC."),
                   _("D'expérience (banc GreasED, déc. 2026) : un exemplaire de 2008 n'écrit pas correctement le format "
                     "Apple 3½\" 800 Ko (mac.800, Mac et Apple IIGS) : échecs vers les pistes intérieures. D'autres "
                     "utilisateurs y arrivent avec ce modèle : cela dépend de l'exemplaire.")]),
        _fiche("Mitsumi D359M3", ["D359M3", "D359T"], "Mitsumi", "35", 80, 2, "DD / HD", "300", 3,
               DATASHEET_MITSUMI, 15, 135, notes=[
                   _("D'expérience (banc GreasED, déc. 2026) : écrit le format Apple 3½\" 800 Ko (mac.800, Mac et "
                     "Apple IIGS) : 160 pistes écrites et vérifiées, là où deux autres lecteurs 3½\" échouaient."),
                   _("D'expérience (21/12/2026) : image .2mg 800 Ko d'Apple II DeskTop écrite par GreasED, démarrée "
                     "sur un Apple //c (ROM 4) avec lecteur 3½\" en SmartPort.")]),
        _fiche("Panasonic JU-256A", ["JU256A", "JU257A"], "Panasonic (Matsushita)", "35", 80, 2, "DD / HD", "300",
               3, "https://www.farnell.com/datasheets/24468.pdf", tpi=135, notes=[
                   _("Fiche Panasonic : JU-256A « 3 modes » (1,0 / 1,6 / 2,0 Mo non formatés), JU-257A 2 modes "
                     "(1,0 / 2,0 Mo) ; piste à piste 3 ms ; 135 tpi ; 5 V ±10 % ; moteur à entraînement direct. La "
                     "fiche ne donne ni la vitesse ni sa tolérance."),
                   _("Nombreuses versions selon le client (JU-256A198PC, -216P, -428P…) : même mécanique, réglages "
                     "de sélection éventuellement différents."),
                   _("D'expérience (banc GreasED, déc. 2026) : un JU-256A198PC écrit parfaitement en PC 720 Ko, mais "
                     "pas le format Apple 3½\" 800 Ko (mac.800) : échec dès la piste 0.")]),
        _fiche("ALPS DF354H", ["DF354H"], "ALPS Electric", "35", 80, 2, "DD / HD", "300", 3, CATALOGUE_ALPS_DF35,
               15, 135, notes=[
                   _("Lecteur 1,44 Mo de PC. Le catalogue ALPS compte 160 pistes en tout, soit 80 par face sur "
                     "2 faces ; la suite du nom (121F, 911C, 090F…) désigne la couleur et la façade."),
                   _("Le catalogue ne donne pas la tolérance de vitesse.")]),
        _fiche("ALPS DF354N", ["DF354N"], "ALPS Electric", "35", 80, 2, "DD / HD (+1,2 Mo)",
               _("300, ou 360 en mode 1,6 Mo"), 3, CATALOGUE_ALPS_DF35, 15, 135, notes=[
                   _("Version « 3 modes » du DF354H : lit aussi les disquettes 1,2 Mo des machines japonaises "
                     "en tournant à 360 tr/min."),
                   _("Le catalogue ne donne pas la tolérance de vitesse.")]),
        _fiche("Samsung SFD-321B", ["SFD321B"], "Samsung (SEMA)", "35", 80, 2, "DD / HD",
               _("300 (360 en mode 1,6 Mo, option 3 modes)"), 3, SPEC_SAMSUNG_SFD321B, 15, 135, tolerance_pct=1.5,
               notes=[_("Lecteur 1,44 Mo de PC très répandu (vendu aussi sans marque, « 1,44 Mo »)."),
                      _("Le mode 1,6 Mo à 360 tr/min n'existe que sur les exemplaires réglés en « 3 modes ».")]),
        _fiche("Mitsumi D353F3", ["D353F3"], "Mitsumi", "35", 80, 2, "DD / HD (+1,2 Mo)",
               _("300 (360 en mode 1,2 Mo)"), None,
               "https://auto.manualsonline.com/manuals/mfg/acer/505.html?p=23", notes=[
                   _("Fiche tirée du guide de maintenance d'un portable Acer (modèle D353F3X) : le temps piste à "
                     "piste et la tolérance de vitesse n'y figurent pas.")], constructeur=False),
        _fiche("NEC FD1231H", ["FD1231H", "FD1231T"], "NEC", "35", 80, 2, "DD / HD", "300", 3,
               "https://www.newegg.com/nec-model-fd1231h-302-1-44mb/p/N82E16821152005", notes=[
                   _("Fiche NEC introuvable : le temps piste à piste vient de la fiche revendeur (FD1231H-302)."),
                   _("80 pistes, 2 faces et 300 tr/min : ce sont les valeurs du format 1,44 Mo, que ce lecteur "
                     "lit et écrit.")], constructeur=False),
        _fiche("Toshiba ND-3561GR", ["ND3561"], "Toshiba", "35", 80, 2, "DD / HD", "300", None,
               "https://gesrepair.com/products/part_number_nd-3561gr_drives_repair_maintenance_and_troubleshooting_service_-__replacement_parts_sales-nd-3561gr/",
               notes=[_("Fiche Toshiba introuvable : on sait seulement que c'est un lecteur 1,44 Mo. 80 pistes, "
                        "2 faces et 300 tr/min sont les valeurs de ce format ; temps de pas non documenté.")], constructeur=False),
        _fiche("Toshiba ND-0801GR", ["ND0801"], "Toshiba", "5", 80, 2, "DD / HD", "360", None,
               "https://dreamhardware.com/product/toshiba-nd-0801gr-1-2mb-5-25-inch-hh-floppy-drive/",
               tpi=96, constructeur=False, notes=[
                   _("Fiche Toshiba introuvable : vendu comme lecteur 5¼\" 1,2 Mo demi-hauteur par des revendeurs "
                     "(dreamhardware.com, radwell.com). 80 pistes, 2 faces, 96 tpi et 360 tr/min sont les valeurs "
                     "du format 1,2 Mo ; temps de pas non documenté."),
                   _("Double vitesse (300 tr/min pour les disquettes double densité) non documentée : vérifiez-la "
                     "avec « Double vitesse ? » sur la page Lecteurs.")]),
        _fiche("Sony MP-F11W", ["MPF11W"], "Sony", "35", 80, 2, "DD", "300", None,
               "https://www.atari-forum.com/viewtopic.php?t=33305", notes=[
                   _("Lecteur d'origine de nombreux Atari ST / STE (720 Ko, double densité seulement). Fiche Sony "
                     "introuvable : 80 pistes, 2 faces et 300 tr/min sont les valeurs du format 720 Ko."),
                   _("Retour d'utilisateurs (forum Atari, exemplaire mesuré) : il atteint 82 pistes."),
                   _("Retour d'utilisateurs (forum AtariAge) : panne connue, la seconde tête cesse de "
                     "fonctionner ; les disquettes simple face passent, les double face non. Le bilan de santé "
                     "le voit (face 1 muette).")], constructeur=False),
        _fiche("NEC FD1157C", ["FD1157"], "NEC", "5", 80, 2, "DD / HD", _("300 ou 360 (double vitesse)"), 3,
               "https://ftp.mirrorservice.org/sites/www.bitsavers.org/pdf/nec/floppy/brochures/FD1157C.pdf", 15, 96,
               tolerance_pct=2, notes=[
                   _("Lecteur 1,2 Mo compatible PC AT : 360 tr/min en haute densité, 300 en densité normale."),
                   _("Tolérance constructeur ± 2 %, un peu plus large que celle des TEAC (± 1,5 %).")]),
        _fiche("NEC FD1055", ["FD1055"], "NEC", "5", 80, 2, "DD", "300", 3,
               "https://ftp.mirrorservice.org/sites/www.bitsavers.org/pdf/nec/floppy/brochures/FD1053_1055.pdf", 15, 96,
               notes=[_("80 pistes en double densité (720 Ko). La brochure NEC décrit le modèle standard : une version "
                        "japonaise pour PC-9801 peut avoir d'autres réglages."),
                      _("La brochure ne donne pas la tolérance de vitesse.")]),
        _fiche("NEC FD1053", ["FD1053"], "NEC", "5", 40, 2, "DD", "300", 6,
               "https://ftp.mirrorservice.org/sites/www.bitsavers.org/pdf/nec/floppy/brochures/FD1053_1055.pdf", 15, 48,
               notes=[_("Lecteur 40 pistes (360 Ko). La brochure ne donne pas la tolérance de vitesse.")]),
        _fiche("Mitsubishi MF504C", ["MF504C"], "Mitsubishi", "5", 80, 2, "DD / HD",
               _("300 ou 360 selon la broche 2, ou 360 fixe (cavalier)"), None,
               "https://ftp.mirrorservice.org/sites/www.bitsavers.org/pdf/mitsubishi/floppy/MF504/"
               "U871D083H02_MF501C_and_MF504C_Installation_Guide.pdf", notes=[
                   _("Lecteur 1,2 Mo pour PC AT. Selon le cavalier, la vitesse suit la broche 2 (360 tr/min si "
                     "haute, 300 si basse) ou reste à 360 tr/min. Réglé en 360 fixe, il lit mal les disquettes "
                     "double densité à 300 tr/min."),
                   _("Seul le guide d'installation Mitsubishi a été trouvé : temps de pas et tolérance non "
                     "documentés ; 80 pistes et 2 faces sont les valeurs du format 1,2 Mo.")]),
        _fiche("Canon MD5501", ["MD5501", "CANON5501"], "Canon", "5", 80, 2, "DD / HD", "360", None,
               "https://specpicks.com/product/EBAY_117161090771", constructeur=False, notes=[
                   _("Lecteur 1,2 Mo extra-plat (Compaq Portable II, IBM 1619656). Fiche Canon introuvable : 80 "
                     "pistes, 2 faces et 360 tr/min sont les valeurs du format 1,2 Mo ; on ignore s'il passe à "
                     "300 tr/min en double densité.")]),
        _fiche("DEC RX50", ["RX50"], "Digital (DEC)", "5", 80, 1, "DD", "300", 6, "https://gunkies.org/wiki/RX50",
               tpi=96, constructeur=False, notes=[
                   _("Double lecteur : deux fentes dans un même boîtier, une seule tête par disquette. Format "
                     "RX50 : 80 pistes en 96 tpi, simple face, 10 secteurs de 512 octets (400 Ko)."),
                   _("Le temps de 6 ms vient d'une encyclopédie DEC en ligne, pas d'un document Digital ; "
                     "vitesse non tolérancée."),
                   _("Le branchement direct sur Greaseweazle n'est pas vérifié. Pour lire des disquettes RX50, un "
                     "lecteur 5¼\" 80 pistes de PC (TEAC FD-55GFR…) en simple face convient.")]),
        _fiche("Toshiba FDD 5623A0K", ["FDD5623", "5623A0K"], "Toshiba", "5", 80, 2, "DD", "300",
               None, "", tpi=96, constructeur=False, notes=[
                   _("Fiche Toshiba introuvable : valeurs mesurées sur un exemplaire avec GreasED (déc. 2026). 80 "
                     "pistes : une disquette 360 Ko écrite par lui pas à pas n'est relue par un TEAC FD-55GFR (80 "
                     "pistes, double pas) qu'en piste 0. 2 faces : écriture et relecture réussies des deux côtés."),
                   _("300 tr/min d'après le stroboscope du plateau (anneaux 50 et 60 Hz) ; l'exemplaire mesuré "
                     "tournait à 293,4 tr/min, très régulier."),
                   _("Carte FD5015, cavalier de sélection : sur D1, l'exemplaire mesuré répond à l'adresse « 0 » "
                     "(adressage à l'ancienne), pas en A ni en B ; sur D2, sans toucher à la nappe, il répond en "
                     "B, plus en 0 ni en A. Les positions D3 et D4 n'ont pas été essayées."),
                   _("Pour lire une disquette 360 Ko (40 pistes), GreasED le fait avancer de deux pistes à la fois.")]),
        _fiche("Tandon TM100-1", ["TM1001"], "Tandon", "5", 40, 1, "DD", "300", 5, SPEC_TANDON_TM100, 15, 48, tolerance_pct=1.5, notes=[
            _("Une seule tête : la face 1 ne se lit pas (ce n'est pas une panne)."),
            _("D'expérience (banc GreasED, déc. 2026) : avec un second lecteur sur la nappe, un exemplaire a "
              "faussé toutes les mesures de vitesse (signal d'index envoyé sans être sélectionné, très "
              "probablement) ; tout est rentré dans l'ordre sans lui. À utiliser seul sur la nappe.")]),
        _fiche("Tandon TM100-2", ["TM1002"], "Tandon", "5", 40, 2, "DD", "300", 5, SPEC_TANDON_TM100, 15, 48, tolerance_pct=1.5),
        _fiche("Tandon TM100-3", ["TM1003"], "Tandon", "5", 80, 1, "DD", "300", 3, SPEC_TANDON_TM100, 15, 96, tolerance_pct=1.5),
        _fiche("Tandon TM100-4", ["TM1004"], "Tandon", "5", 80, 2, "DD", "300", 3, SPEC_TANDON_TM100, 15, 96, tolerance_pct=1.5),
        _fiche("Shugart SA400L", ["SA400L"], "Shugart", "5", 40, 1, "SD / DD", "300", 20, SPEC_SHUGART_SA400L, 20,
               48, notes=[
                   _("Pleine hauteur, 48 tpi, une seule tête. Existe en version 35 pistes et 40 pistes : la "
                     "version se lit sur l'étiquette ou se vérifie avec un bilan."),
                   _("Temps piste à piste : 20 ms (le SA400 d'origine, 35 pistes : 40 ms). La notice ne donne "
                     "pas de tolérance de vitesse."),
                   _("Alimentation : +12 V (1,8 A au maximum) et +5 V (0,7 A au maximum), pas de −5 V."),
                   _("Adresse : « shunt » programmable en IC 20, positions DS1 à DS4 (on coupe celles qu'on ne "
                     "veut pas), HL pour le chargement de la tête, MX pour le multiplexage. Livré réglé pour un "
                     "seul lecteur.")]),
        _fiche("Citizen Z1DA-78A", ["Z1DA78", "Z1DA"], "Citizen", "35", 80, 2, "DD / HD", "300", 3,
               "https://theretroweb.com/storage/documentation/citizen-z1da78a-1-683b6ef7de89f619115753.pdf", 15, 135,
               notes=[_("Alimentation 5 V seule. Sélection DS0 ou DS1 par pont à souder.")]),
        _fiche("Citizen Z1DE (Z1D)", ["Z1DE", "Z1D"], "Citizen", "35", 80, 2, "DD / HD", "300", None,
               "https://theretroweb.com/floppydrives/1813", tpi=135, constructeur=False, notes=[
                   _("Version Compaq de la série Z1D (Z1DE-57A, -57B, -58A, -64A…). Pas de fiche du fabricant pour "
                     "le Z1DE : haute densité d'après The Retro Web ; 300 tr/min, 80 pistes et 135 tpi d'après la "
                     "fiche du Z1DA-78A, de la même famille (pas 3 ms pour celui-ci, non confirmé pour le Z1DE)."),
                   _("Le Z1DE-62A (pièce 3892B531-00) est vendu comme lecteur 1,44 Mo par des revendeurs de pièces "
                     "HP/Compaq (cpumedics.com, eBay) : sources de revendeurs, pas du fabricant."),
                   _("D'expérience (banc GreasED, déc. 2026, un Z1DE-62A) : écrit sans erreur les formats PC 720 Ko "
                     "et 1,44 Mo ; échoue dès la piste 0 au format Apple 3½\" 800 Ko (mac.800), alors que la même "
                     "disquette passe dans un Mitsumi D359M3.")]),
        _fiche("Tandon TM50-1", ["TM501"], "Tandon", "5", 40, 1, "DD", "300", 20,
               SPEC_TANDON_TM50, tpi=48, tolerance_pct=1.5,
               notes=[_("Monté notamment dans le TRS-80 Model 4P."),
                      _("Demi-hauteur, 48 tpi, une seule tête (un patin de feutre la remplace en face du haut)."),
                      _("Temps piste à piste : 20 ms ; 6 ms avec le moteur pas à pas rapide proposé en option "
                        "(carte moteur 210437-003)."),
                      _("Cartes d'origine : 210440-001 (lecture/écriture, 48 tpi) et 210437-002 ou -003 (moteur)."),
                      _("Adresse : cavaliers DS0 à DS3 sur le « shunt » programmable en U19 de la carte logique ; "
                        "cavalier MX pour les systèmes à un seul lecteur."),
                      _("D'expérience (banc GreasED, déc. 2026) : un exemplaire sorti d'un TRS-80 Model 4P, seul sur "
                        "la nappe, répond aux adresses 0, 1 et 2 à la fois, à 298 tr/min très régulier.")]),
        _fiche("Tandon TM50-2", ["TM502"], "Tandon", "5", 40, 2, "DD", "300", 20,
               SPEC_TANDON_TM50, tpi=48, tolerance_pct=1.5,
               notes=[_("Demi-hauteur, 48 tpi, deux têtes."),
                      _("Temps piste à piste : 20 ms ; 6 ms avec le moteur pas à pas rapide proposé en option "
                        "(carte moteur 210437-003)."),
                      _("Adresse : cavaliers DS0 à DS3 sur le « shunt » programmable en U19 de la carte logique ; "
                        "cavalier MX pour les systèmes à un seul lecteur.")]),
        _fiche("Y-E Data YD-380 / YD-380B", ["YD380"], "Y-E Data", "5", 80, 2, "DD / HD",
               _("360, ou 300/360 selon les cavaliers"), None,
               "https://www.mirrorservice.org/sites/www.bitsavers.org/pdf/yeData/FDL-523006_RevC_YD-380_Service_Manual_Feb1985.pdf",
               tpi=96, tolerance_pct=1.5, notes=[
                   _("Tolérance du manuel : un tour dure 166,7 ms ± 1,5 % à 360 tr/min. Temps de pas non "
                     "indiqué."),
                   _("Lecteur 1,2 Mo de l'IBM PC/AT. Selon les cavaliers : 360 tr/min fixe ou double vitesse ; "
                     "un exemplaire en 360 fixe ne lit pas les disquettes 360 Ko à 300 tr/min."),
                   _("Cavalier 2ST : double pas fait par le lecteur lui-même (à laisser ouvert avec GreasED).")]),
        _fiche("Panasonic JU-475", ["JU475"], "Panasonic (Matsushita)", "5", 80, 2, "DD / HD",
               _("300 ou 360 (double vitesse)"), 3,
               "https://www.mirrorservice.org/sites/www.bitsavers.org/pdf/panasonic/floppy/JU-4x5/"
               "MSD861002703_JU-475-2_Application_Manual.pdf", 15, 96,
               [_("Lecteur 5¼\" haute densité demi-hauteur, équivalent du TEAC FD-55GFR."),
                _("Valeurs du manuel du JU-475-2 ; la fiche du JU-475-5 donne les mêmes temps (3 ms, 15 ms). Les "
                  "versions (-2, -3, -4, -5…) diffèrent par leurs cavaliers : aucun document propre au -3 trouvé.")]),
        _fiche("Chinon FB-354 / FZ-354", ["FB354", "FZ354"], "Chinon", "35", 80, 2, "DD", "300", None,
               "https://static.elitesecurity.org/uploads/3/5/3547487/Amiga%20Drive%20Compatibility.pdf",
               notes=[_("Lecteur d'origine des Amiga 500 / 600 / 1200 (double densité seulement)."),
                      _("Temps de pas non documenté ici.")], constructeur=False),
        _fiche(_("Lecteur 3\" Amstrad (CPC 664 / 6128, DDI-1 / FD-1)").replace("Amstrad", "AMSTRAD"),
               ["AMSTRADFD1", "DDI1", "CPC6128", "CPC664", "EME150", "EME156", "EME157"], "Amstrad", "3", 40, 1,
               "DD", "300", None, "https://cpcwiki.eu/index.php/Amstrad_FDD_part", notes=[
                   _("Une seule tête : chaque côté de la disquette 3\" se lit séparément, en la retournant."),
                   _("Alimentation 5 V et 12 V (sauf EME-157 : 5 V seulement).")], constructeur=False),
        _fiche("Texas Peripherals 10-5355", ["105355"], "Texas Peripherals", "5", 40, 1, "DD", "300", None,
               "https://retrocmp.de/fdd/general/list-fdd.pdf", notes=[
                   _("Lecteur pleine hauteur des TRS-80 Model III et 4 : simple face, double densité, 180 Ko "
                     "formatés (liste de lecteurs retrocmp). Fiche du fabricant introuvable : temps de pas non "
                     "documenté."),
                   _("Conçu comme les Tandon de la même époque (Disk Service Manual III de Consumertronics). Le "
                     "potentiomètre de vitesse est sur la carte logique, à gauche vue de face."),
                   _("D'expérience (banc GreasED, déc. 2026) : un exemplaire répond aux adresses 0, 1 et 2 à la fois, "
                     "à 299 tr/min ; tête muette jusqu'au nettoyage. Si la tête ne quitte pas la piste 0 alors que "
                     "le moteur pas à pas tourne, vérifier l'accouplement du moteur pas à pas (vis desserrée).")],
               constructeur=False),
    ]


def _norme(texte):
    return re.sub(r"[^A-Z0-9]", "", (texte or "").upper())


def _contient(nom, cle):
    """La clé figure dans le nom, sans être le début d'un nombre plus long : « FD1 » ne doit pas reconnaître
    l'Amstrad FD-10 (un 5¼", pas le FD-1 3"), constaté le 12/12/2026. Un chiffre séparé par un tiret ou un
    espace ne compte pas : « JU-475-3BGM » est bien un JU-475."""
    segments = "|".join(re.findall(r"[A-Z0-9]+", (nom or "").upper()))
    motif = r"\|?".join(re.escape(c) for c in cle) + (r"(?!\d)" if cle[-1].isdigit() else "")
    return re.search(motif, segments) is not None


def chercher(nom, perso=None):
    """Fiche du modèle dont le nom contient une clé connue (la plus longue l'emporte), ou None.
    perso : {nom: fiche} des modèles décrits par l'utilisateur, consultés en premier."""
    n = _norme(nom)
    if len(n) < 3:
        return None
    perso = perso or {}
    meilleure, longueur = None, 0
    for f in fiches():
        for cle in f["cles"]:
            if _contient(nom, cle) and len(cle) > longueur:
                meilleure, longueur = f, len(cle)
    if meilleure and meilleure["modele"] in perso:
        # fiche de la base complétée ou corrigée par l'utilisateur : ses valeurs l'emportent
        return completer(meilleure, perso[meilleure["modele"]])
    # Fiche perso : elle l'emporte si c'est exactement le nom saisi, ou si la base ne connaît rien. Une fiche
    # « Tandon » créée un jour masquait sinon la fiche « Tandon TM50-1 » de la base, dont le nom la contient
    # (12/12/2026 : le bilan ignorait la simple face et la tolérance du TM50-1).
    trouves = sorted(((len(_norme(m)), m) for m in perso if _norme(m) and _norme(m) in n), reverse=True)
    for _l, modele in trouves:
        if meilleure and _norme(modele) != n:
            continue
        fiche = perso[modele]
        base = next((f for f in fiches() if f["modele"] == modele), None)
        return completer(base, fiche) if base else dict(fiche, modele=modele, perso=True)
    return meilleure


CHAMPS = ("fabricant", "format", "pistes", "faces", "densites", "rpm", "tolerance_pct", "tpi", "pas_ms",
          "stabilisation_ms", "notes", "source")


def completer(base, perso):
    """La fiche de la base, avec ce que l'utilisateur a ajouté ou corrigé par-dessus."""
    f = dict(base)
    for c in CHAMPS:
        if perso.get(c) not in (None, "", []):
            f[c] = perso[c]
    f["perso"] = True
    f["complete"] = True                # fiche constructeur complétée par l'utilisateur
    return f


def modeles(perso=None):
    """Tous les modèles proposables : ceux de la base, puis ceux décrits par l'utilisateur."""
    noms = [f["modele"] for f in fiches()]
    return sorted(set(noms) | set(perso or {}), key=cle_tri)


def cle_tri(nom):
    """Ordre alphabétique sans tenir compte des majuscules ni des accents : « ALPS », « Canon », « NEC »…
    (la liste suivait l'ordre de la base, déroutant à parcourir — remarque du 12/12/2026)."""
    return (_norme(nom), nom)


ETOILE = "★ "


def sans_etoile(texte):
    """« ★ TEAC FD-55GFR » (choisi parmi les préférés) → « TEAC FD-55GFR »."""
    texte = (texte or "").strip()
    return texte[len(ETOILE):].strip() if texte.startswith(ETOILE.strip()) else texte


def avec_favoris(noms, favoris):
    """Les modèles préférés d'abord, marqués d'une étoile, puis les autres dans l'ordre d'origine."""
    favoris = sorted((m for m in (favoris or []) if m in noms), key=cle_tri)
    return [ETOILE + m for m in favoris] + [m for m in noms if m not in favoris]


def suggestions(texte, perso=None):
    """Modèles qui correspondent à un début de saisie : par la référence (« 55G »), par la marque
    (« Sony », « teac ») ou par un morceau du nom. Pour taper « SONY » et voir tout de suite le MPF920."""
    n = _norme(sans_etoile(texte))
    if len(n) < 2:
        return []
    trouves = []
    for f in fiches():
        if n in _norme(f["modele"]) or _norme(f["fabricant"]).startswith(n) or any(n in c for c in f["cles"]):
            trouves.append(f["modele"])
    trouves += [m for m in (perso or {}) if n in _norme(m) and m not in trouves]
    return sorted(trouves, key=cle_tri)


def vitesse(rpm):
    """« 300 ou 360 (double vitesse) » → « 300 ou 360 tr/min (double vitesse) »."""
    rpm = str(rpm)
    debut, par, fin = rpm.partition(" (")
    return debut + " " + _("tr/min") + ((" (" + fin) if par else "")


def resume(f):
    """Une ligne lisible : « 5¼" · 80 pistes · double face · DD / HD · 300 ou 360 tr/min · pas 3 ms »."""
    taille = {"5": '5¼"', "35": '3½"', "3": '3"'}.get(f.get("format"), "?")
    morceaux = [taille]
    if f.get("pistes"):
        morceaux.append(_f("{0} pistes", f["pistes"]))
    if f.get("faces"):
        morceaux.append(_("double face") if f["faces"] == 2 else _("simple face"))
    if f.get("densites"):
        morceaux.append(f["densites"])
    if f.get("rpm"):
        morceaux.append(vitesse(f["rpm"]))
    morceaux.append(_f("pas de tête {0} ms", f["pas_ms"]) if f.get("pas_ms")
                    else _("pas de tête non documenté"))
    return " · ".join(morceaux)

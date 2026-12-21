"""Choix du profil par machine d'origine.

Chaque famille regroupe les profils Greaseweazle (définis dans diskdefs*.cfg de la
version 1.23) qui correspondent à un ordinateur ou à un appareil, avec des repères
en langage courant. Les profils non listés ici restent accessibles dans
« Liste complète des profils ».

Format d'une entrée : (profil, libellé, machines, disquette, repère, extension conseillée)
"""

import os
from .langue import _, _f


INCONNU = "inconnu"
TOUS = "tous"

_3 = '3½"'
_5 = '5¼"'

NOTE_APPLE2 = _("Lecteur : utilisez un lecteur 5¼\" de PC branché sur le Greaseweazle ; un lecteur Apple Disk II "
                "d'origine ne s'y branche pas directement. Disquette protégée : faites plutôt une copie flux .scp "
                "(« Je ne sais pas — copie universelle »).")

FAMILLES = [
    (INCONNU, _("Je ne sais pas — copie universelle (recommandé en cas de doute)"), [
        ("", _("Copie flux brute, sans profil"),
         _("toutes machines"),
         _("tout type de disquette"),
         _("Enregistre le signal magnétique tel quel. Rien n'est perdu : vous pourrez ensuite "
         "convertir le fichier .scp quand vous aurez identifié le format."),
         ".scp"),
        ("ibm.scan", _("Détection automatique (disquettes de type PC)"),
         _("PC et machines utilisant le même codage (MFM/FM standard)"),
         _("géométrie détectée piste par piste"),
         _("Greaseweazle examine chaque piste et retrouve seul le nombre et la taille des "
         "secteurs. Fonctionne en lecture seulement, vers une image .imd."),
         ".imd"),
    ]),
    ("pc", _("PC IBM et compatibles (MS-DOS, Windows)"), [
        ("ibm.1440", _f('{0} haute densité (HD) — 1,44 Mo', _3),
         _("PC à partir de la fin des années 1980, PS/2, Macintosh (disquettes HD)"),
         _f('{0} HD, double face', _3),
         _("Logo « HD » et deux trous carrés en bas de la disquette. Le format le plus courant."),
         ".img"),
        ("ibm.720", _f('{0} double densité (DD) — 720 Ko', _3),
         _("premiers PC à lecteur 3½\" (IBM PC Convertible, PS/2 modèle 30…)"),
         _f('{0} DD, double face', _3),
         _("Un seul trou carré en bas (celui de protection en écriture), souvent marqué « DD » ou « 2DD »."),
         ".img"),
        ("ibm.dmf", _f('{0} DMF — 1,68 Mo', _3),
         _("disquettes d'installation Microsoft (Windows 95, Office…)"),
         _f('{0} HD formatée avec 21 secteurs par piste', _3),
         _("Disquettes d'origine Microsoft qui contiennent plus que 1,44 Mo."),
         ".img"),
        ("ibm.2880", _f('{0} extra-haute densité (ED) — 2,88 Mo', _3),
         _("rares PC et stations équipés d'un lecteur ED"),
         f"{_3} ED",
         _("Marquage « ED » ; nécessite un lecteur ED."),
         ".img"),
        ("ibm.1200", _f('{0} haute densité — 1,2 Mo', _5),
         _("PC AT (286) et compatibles"),
         _f('{0} HD, double face', _5),
         _("Disquette souple 5¼\" sans anneau de renfort au centre, marquée « HD » ou « 1.2MB »."),
         ".img"),
        ("ibm.360", _f('{0} double densité — 360 Ko', _5),
         _("IBM PC, PC XT et compatibles"),
         _f('{0} DD, double face, 40 pistes', _5),
         _("Disquette souple 5¼\", souvent avec anneau de renfort au centre, marquée « DS/DD »."),
         ".img"),
        ("ibm.800", _f('{0} — 800 Ko (10 secteurs par piste)', _3),
         _("PC avec formatage étendu ; aussi utilisé par le SAM Coupé et l'interface +D (images .mgt)"),
         _f('{0} DD, double face', _3), _("Disquettes DD formatées avec 10 secteurs au lieu de 9."), ".img"),
        ("ibm.320", _f('{0} — 320 Ko (DOS 1.1)', _5), _("tout premiers PC (MS-DOS 1.x)"),
         _f('{0} double face, 8 secteurs par piste', _5), _("Disquettes du tout début des années 1980."), ".img"),
        ("ibm.180", _f('{0} simple face — 180 Ko', _5), _("premiers PC à lecteur simple face"),
         _f('{0} simple face, 9 secteurs', _5), _("Disquettes marquées « SS/DD »."), ".img"),
        ("ibm.160", _f('{0} simple face — 160 Ko (DOS 1.0)', _5), _("IBM PC d'origine (1981)"),
         _f('{0} simple face, 8 secteurs', _5), _("Les toutes premières disquettes PC."), ".img"),
    ]),
    ("amiga", _("Commodore Amiga"), [
        ("amiga.amigados", _("Double densité — 880 Ko"),
         _("tous les Amiga (A500, A600, A1200, A2000, A3000, A4000…)"),
         _f('{0} DD, double face', _3),
         _("Le format Amiga standard : presque toutes les disquettes de jeux et de logiciels."),
         ".adf"),
        ("amiga.amigados_hd", _("Haute densité — 1,76 Mo"),
         _("Amiga équipés d'un lecteur HD (A4000, A3000 récents, ou lecteur HD ajouté)"),
         _f('{0} HD, double face', _3),
         _("Disquette HD (deux trous) formatée sur un Amiga à lecteur HD."),
         ".adf"),
    ]),
    ("atarist", _("Atari ST, STE, Mega ST, Falcon"), [
        ("atarist.720", _("Double face — 720 Ko (1040 ST, STE, Mega ST, Falcon… le plus courant)"),
         _("520 STF/STFM à lecteur double face, 1040 ST, STE, Mega ST, Falcon"),
         _f('{0} DD, double face', _3),
         _("La majorité des disquettes Atari ST formatées sur un lecteur double face."),
         ".st"),
        ("atarist.360", _("Simple face — 360 Ko (premiers 520 ST / 520 STF, jeux compatibles)"),
         _("premiers 520 ST et 520 STF (lecteur simple face, SF354 externe…)"),
         _f('{0} DD, une seule face utilisée', _3),
         _("Beaucoup de jeux étaient livrés en simple face pour fonctionner sur tous les ST. "
         "Si une copie en 720 Ko signale une face vide, choisissez celui-ci."),
         ".st"),
        ("atarist.800", _("Double face, 10 secteurs — 800 Ko"),
         _("tous les ST (formatage étendu par un utilitaire)"),
         _f('{0} DD, double face, 10 secteurs par piste', _3),
         _("Disquettes formatées avec un utilitaire pour gagner de la place."),
         ".st"),
        ("atarist.400", _("Simple face, 10 secteurs — 400 Ko"), _("tous les ST (formatage étendu)"),
         _f('{0} DD, simple face, 10 secteurs', _3), _("Variante simple face du format 10 secteurs."), ".st"),
        ("atarist.880", _("Double face, 11 secteurs — 880 Ko"), _("tous les ST (formatage à haute capacité)"),
         _f('{0} DD, double face, 11 secteurs', _3), _("Format très compact, moins fiable sur certains lecteurs."), ".st"),
        ("atarist.440", _("Simple face, 11 secteurs — 440 Ko"), _("tous les ST (formatage à haute capacité)"),
         _f('{0} DD, simple face, 11 secteurs', _3), _("Variante simple face du format 11 secteurs."), ".st"),
    ]),
    ("atari8", _("Atari 8 bits (400, 800, XL, XE)"), [
        ("atari.90", _("Simple densité — 90 Ko"), _("lecteur Atari 810 (et compatibles)"),
         _f('{0} simple face, simple densité', _5), _("Le format d'origine des Atari 8 bits."), ".scp"),
        ("atari.130", _("Densité « enhanced » — 130 Ko"), _("lecteur Atari 1050"),
         _f('{0} simple face, densité intermédiaire', _5), _("Format propre au lecteur 1050."), ".scp"),
    ]),
    ("commodore", _("Commodore 64, 128 (lecteurs 1541, 1571, 1581)"), [
        ("commodore.1541", _f('{0} simple face — 170 Ko (lecteur 1541)', _5),
         _("Commodore 64, VIC-20, C128 avec lecteur 1541"),
         _f('{0} simple face, codage GCR Commodore', _5),
         _("La quasi-totalité des disquettes C64. Les disquettes standard utilisent 35 pistes "
         "(170 Ko) ; le profil lit jusqu'à 40 pistes pour les disquettes étendues."),
         ".d64"),
        ("commodore.1571", _f('{0} double face — 340 Ko (lecteur 1571)', _5),
         _("Commodore 128 avec lecteur 1571"),
         _f('{0} double face, codage GCR', _5), _("Disquettes formatées en double face sur un 1571."), ".d71"),
        ("commodore.1581", _f('{0} — 800 Ko (lecteur 1581)', _3), _("C64 / C128 avec lecteur 1581"),
         _f('{0} DD, double face', _3), _("Les disquettes 3½\" Commodore."), ".d81"),
        ("commodore.cmd.fd2000.dd", _f('CMD FD-2000, {0} DD — 800 Ko', _3), _("lecteur CMD FD-2000"),
         f"{_3} DD", _("Disquettes du lecteur CMD FD-2000 en double densité."), ".d1m"),
        ("commodore.cmd.fd2000.hd", _f('CMD FD-2000, {0} HD — 1,6 Mo', _3), _("lecteur CMD FD-2000"),
         f"{_3} HD", _("Disquettes du lecteur CMD FD-2000 en haute densité."), ".d2m"),
        ("commodore.cmd.fd4000.ed", _f('CMD FD-4000, {0} ED — 3,2 Mo', _3), _("lecteur CMD FD-4000"),
         f"{_3} ED", _("Nécessite un lecteur ED."), ".d4m"),
    ]),
    ("mac", _("Apple Macintosh"), [
        ("ibm.1440", _("Haute densité — 1,44 Mo (Mac à lecteur SuperDrive)"),
         _("Mac à lecteur SuperDrive : SE/30, Classic, LC, IIsi et suivants, PowerBook, iMac à lecteur externe"),
         _f('{0} HD, double face, codage MFM (le même que sur PC)', _3),
         _("Logo « HD » et deux trous en bas. Le profil est celui des PC : seul le système de "
         "fichiers (HFS) diffère, ce qui ne change rien pour la copie."),
         ".img"),
        ("mac.800", _("Double face — 800 Ko (Mac 512Ke, Plus, SE, II, Classic, LC…)"),
         _("Macintosh 512Ke, Plus, SE, II, et tous les Mac à lecteur SuperDrive (SE/30, Classic, "
         "LC, IIsi, premiers PowerBook…), qui lisent et écrivent aussi ce format"),
         _f('{0} DD, double face, codage GCR Apple', _3),
         _("Disquettes DD formatées sur Mac. Les disquettes HD 1,44 Mo du Mac se lisent avec le "
         "profil PC « 1,44 Mo »."), ".img"),
        ("mac.400", _("Simple face — 400 Ko (Macintosh 128K, 512K)"),
         _("Macintosh 128K et 512K ; ces disquettes restent lisibles par les lecteurs 800 Ko et SuperDrive"),
         _f('{0} DD, simple face, codage GCR Apple', _3), _("Les toutes premières disquettes Mac (1984-1986)."), ".img"),
    ]),
    ("apple2", _("Apple II, IIGS"), [
        ("apple2.appledos.140", _("DOS 3.3 — 140 Ko"), _("Apple II, II+, IIe, IIc"),
         _f('{0} simple face, 16 secteurs', _5), _("Disquettes Apple DOS 3.3 (la plupart des jeux).") + " " + NOTE_APPLE2, ".do"),
        ("apple2.prodos.140", _("ProDOS — 140 Ko"), _("Apple IIe, IIc, IIgs"),
         _f('{0} simple face, 16 secteurs', _5), _("Disquettes ProDOS.") + " " + NOTE_APPLE2, ".po"),
        ("apple2.nofs.140", _("Ordre physique des secteurs — 140 Ko"), _("Apple II (usage avancé)"),
         _f('{0} simple face', _5), _("Sans hypothèse sur le système de fichiers.") + " " + NOTE_APPLE2, ".scp"),
        # Même profil que le 800 Ko Mac : la disquette 3½" Apple est identique ; seul le contenu (ProDOS ou
        # GS/OS) diffère. Ajouté le 21/12/2026 (UniDisk 3.5 d'Emmanuel).
        ("mac.800", _("ProDOS 3½\" — 800 Ko (Apple IIGS, UniDisk 3.5)"),
         _("Apple IIGS, et Apple IIe ou IIc avec un lecteur UniDisk 3.5 ou Apple 3.5 Drive"),
         _f('{0} DD, double face, codage GCR Apple', _3),
         _("Disquettes 3½\" des Apple II : jeux et logiciels du IIGS (GS/OS, ProDOS 16), ProDOS 8 sur IIe/IIc. "
           "Images .po ou .2mg de 800 Ko. Utilisez des disquettes double densité (DD), pas HD, et un lecteur "
           "3½\" de PC qui écrit bien ce format (le Mitsumi D359M3 a réussi, un Citizen Z1DE a échoué)."),
         ".po"),
    ]),
    ("cpc", _("Amstrad CPC, PCW"), [
        ("", _("Pas de profil dédié — copie flux brute"),
         _("Amstrad CPC 464/664/6128, PCW"),
         _("3\" (ou 3½\" sur lecteur externe)"),
         _("Greaseweazle n'a pas de profil Amstrad. Faites une archive .scp ; elle pourra être "
         "convertie avec d'autres outils (par exemple vers .dsk). Les disquettes 3\" "
         "nécessitent un lecteur 3\" (connecteur Amstrad 26 broches : un adaptateur vers 34 "
         "broches est nécessaire). Une face par lecture : retournez la disquette pour la face B."),
         ".scp"),
    ]),
    ("msx", "MSX", [
        ("msx.2dd", _("Double face — 720 Ko (MSX2, MSX2+, turbo R)"), _("MSX2, MSX2+, MSX turbo R, et MSX1 à lecteur double face"),
         _f('{0} DD, double face', _3), _("Le format MSX le plus courant."), ".img"),
        ("msx.1dd", _("Simple face — 360 Ko (MSX1 à lecteur simple face)"), _("MSX1 à lecteur simple face"),
         _f('{0} DD, simple face', _3), _("Premiers lecteurs MSX simple face."), ".img"),
        ("msx.2d", _f('{0} double face — 320 Ko', _5), _("MSX à lecteur 5¼\" (rare)"), _f('{0} double face, 40 pistes', _5),
         _("Peu courant."), ".img"),
        ("msx.1d", _f('{0} simple face — 160 Ko', _5), _("MSX à lecteur 5¼\" (rare)"), _f('{0} simple face, 40 pistes', _5),
         _("Peu courant."), ".img"),
    ]),
    ("thomson", _("Thomson MO5, MO6, TO7, TO8, TO9"), [
        ("thomson.1s320", _f('{0} simple face — 320 Ko (le plus courant)', _3), _("Thomson à lecteur 3½\""),
         _f('{0} DD, simple face, 16 secteurs de 256 octets', _3), _("Format le plus répandu chez Thomson."), ".fd"),
        ("thomson.2s320", _f('{0} double face — 640 Ko', _3), _("Thomson à lecteur 3½\" double face"),
         _f('{0} DD, double face', _3), _("Les deux faces utilisées."), ".fd"),
        ("thomson.1s160", _f('{0} simple face — 160 Ko', _5), _("Thomson à lecteur 5¼\""),
         _f('{0} simple face, 40 pistes', _5), _("Disquettes 5¼\" double densité."), ".fd"),
        ("thomson.2s160", _f('{0} double face — 320 Ko', _5), _("Thomson à lecteur 5¼\" double face"),
         _f('{0} double face, 40 pistes', _5), _("Les deux faces utilisées."), ".fd"),
        ("thomson.1s80", _f('{0} simple densité — 80 Ko', _5), _("anciens contrôleurs Thomson simple densité"),
         _f('{0} simple face, simple densité (FM)', _5), _("Format ancien et rare."), ".fd"),
    ]),
    ("acorn", _("Acorn BBC Micro, Electron, Archimedes"), [
        ("acorn.dfs.ss", _("DFS simple face 40 pistes — 100 Ko"), _("BBC Micro (DFS)"), _f('{0} simple face, simple densité', _5),
         _("Le format BBC Micro le plus courant."), ".ssd"),
        ("acorn.dfs.ds", _("DFS double face 40 pistes — 200 Ko"), _("BBC Micro (DFS)"), _f('{0} double face', _5), "", ".dsd"),
        ("acorn.dfs.ss80", _("DFS simple face 80 pistes — 200 Ko"), _("BBC Micro (DFS)"), _f('{0} simple face, 80 pistes', _5),
         "", ".ssd"),
        ("acorn.dfs.ds80", _("DFS double face 80 pistes — 400 Ko"), _("BBC Micro (DFS)"), _f('{0} double face, 80 pistes', _5),
         "", ".dsd"),
        ("acorn.adfs.160", _("ADFS S — 160 Ko"), _("BBC Master, Electron (ADFS)"), _("simple face, 40 pistes"), "", ".ads"),
        ("acorn.adfs.320", _("ADFS M — 320 Ko"), _("BBC Master, Electron (ADFS)"), _("simple face, 80 pistes"), "", ".adm"),
        ("acorn.adfs.640", _("ADFS L — 640 Ko"), _("BBC Master, Archimedes (ADFS)"), _("double face, 80 pistes"), "", ".adl"),
        ("acorn.adfs.800", _("ADFS D/E — 800 Ko"), _("Archimedes, Risc PC"), f"{_3} DD", "", ".img"),
        ("acorn.adfs.1600", _("ADFS F — 1,6 Mo"), _("Archimedes et Risc PC à lecteur HD"), f"{_3} HD", "", ".img"),
    ]),
    ("zx", _("Sinclair ZX Spectrum (et interfaces disque)"), [
        ("zx.3dos.ss40", _("Spectrum +3, disquette 3\" — 180 Ko"), _("ZX Spectrum +3 (lecteur 3\" intégré)"),
         _("3\" simple face, 40 pistes"), _("Les disquettes 3\" nécessitent un lecteur 3\" adapté."), ".scp"),
        ("zx.3dos.ds80", _("Spectrum +3, lecteur externe double face — 720 Ko"), _("ZX Spectrum +3"),
         _f('{0} DD, double face', _3), "", ".scp"),
        ("zx.trdos.ds80", _("TR-DOS / Beta Disk — 640 Ko (Pentagon, Scorpion)"), _("Spectrum avec Beta Disk, Pentagon, Scorpion"),
         _("double face, 80 pistes"), "", ".img"),
        ("zx.plusd.ds80", _("DISCiPLE / +D — 780 Ko"), _("Spectrum avec interface DISCiPLE ou +D"),
         _("double face, 80 pistes"), "", ".mgt"),
        ("zx.opus.ds80", _("Opus Discovery — double face 80 pistes"), _("Spectrum avec Opus Discovery"), "", "", ".img"),
        ("zx.opus.ss40", _("Opus Discovery — simple face 40 pistes"), _("Spectrum avec Opus Discovery"), "", "", ".img"),
        ("zx.kempston.ds80", _("Kempston — double face 80 pistes"), _("Spectrum avec interface Kempston"), "", "", ".img"),
        ("zx.kempston.ss40", _("Kempston — simple face 40 pistes"), _("Spectrum avec interface Kempston"), "", "", ".img"),
        ("zx.watford.ds80", _("Watford — double face 80 pistes"), _("Spectrum avec interface Watford"), "", "", ".img"),
        ("zx.watford.ss40", _("Watford — simple face 40 pistes"), _("Spectrum avec interface Watford"), "", "", ".img"),
        ("zx.rocky.ds80", _("Rocky — double face 80 pistes"), _("Spectrum avec interface Rocky"), "", "", ".img"),
        ("zx.rocky.ss40", _("Rocky — simple face 40 pistes"), _("Spectrum avec interface Rocky"), "", "", ".img"),
        ("zx.turbodrive.ds80", _("Turbodrive — double face 80 pistes"), _("Spectrum avec Turbodrive"), "", "", ".img"),
        ("zx.turbodrive.ds40", _("Turbodrive — double face 40 pistes"), _("Spectrum avec Turbodrive"), "", "", ".img"),
        ("zx.fdd3000.ds80", _("FDD 3000 — double face 80 pistes"), _("Spectrum avec FDD 3000"), "", "", ".img"),
        ("zx.fdd3000.ss40", _("FDD 3000 — simple face 40 pistes"), _("Spectrum avec FDD 3000"), "", "", ".img"),
        ("zx.quorum.ds80", _("Quorum — double face 80 pistes"), _("Quorum (compatible Spectrum)"), "", "", ".img"),
        ("zx.d80.ds80", _("D80 — double face 80 pistes"), _("Spectrum avec interface D80"), "", "", ".img"),
    ]),
    ("coco", _("Tandy TRS-80 Color Computer (CoCo), Dragon"), [
        ("coco.decb", _("CoCo Disk BASIC — 35 pistes"), _("Tandy Color Computer 1, 2, 3"), _f('{0} simple face', _5),
         _("Le format standard du CoCo."), ".img"),
        ("coco.decb.40t", _("CoCo Disk BASIC — 40 pistes"), _("Tandy Color Computer"), _f('{0} simple face, 40 pistes', _5), "", ".img"),
        ("coco.os9.40ss", _("CoCo OS-9 — simple face 40 pistes"), _("Tandy Color Computer sous OS-9"), "", "", ".img"),
        ("coco.os9.40ds", _("CoCo OS-9 — double face 40 pistes"), _("Tandy Color Computer sous OS-9"), "", "", ".img"),
        ("coco.os9.80ss", _("CoCo OS-9 — simple face 80 pistes"), _("Tandy Color Computer sous OS-9"), "", "", ".img"),
        ("coco.os9.80ds", _("CoCo OS-9 — double face 80 pistes"), _("Tandy Color Computer sous OS-9"), "", "", ".img"),
        ("dragon.40ss", _("DragonDOS — simple face 40 pistes (le plus courant)"), _("Dragon 32 / 64 sous DragonDOS"), "", "", ".img"),
        ("dragon.40ds", _("DragonDOS — double face 40 pistes"), _("Dragon 32 / 64 sous DragonDOS"), "", "", ".img"),
        ("dragon.80ss", _("DragonDOS — simple face 80 pistes"), _("Dragon 32 / 64 sous DragonDOS"), "", "", ".img"),
        ("dragon.80ds", _("DragonDOS — double face 80 pistes"), _("Dragon 32 / 64 sous DragonDOS"), "", "", ".img"),
    ]),
    ("pc98", _("NEC PC-98 et machines japonaises"), [
        ("pc98.2hd", _("2HD — 1,2 Mo"), "NEC PC-9801 / PC-9821", _("haute densité, 77 cylindres"),
         _("Le format PC-98 le plus courant."), ".hdm"),
        ("pc98.2dd", _("2DD — 640 Ko"), "NEC PC-98", _("double densité, 77 cylindres"), "", ".img"),
        ("pc98.2d", _("2D — 320 Ko"), "NEC PC-98", _("double densité, 40 cylindres"), "", ".img"),
        ("pc98.2hs", "2HS", "NEC PC-98", _("haute densité"), "", ".img"),
        ("pc98.n88basic.hd", _("N88-BASIC, haute densité"), "NEC PC-88 / PC-98 (N88-BASIC)", "", "", ".img"),
        ("pc98.2hd", _("Sharp X68000 — 2HD, 1,2 Mo"), "Sharp X68000", _("haute densité, 77 cylindres"),
         _("Même format physique que le PC-98 2HD. Image habituelle : .xdf. Un lecteur 5¼\" 1,2 Mo convient "
           "(il tourne déjà à 360 tours/min). Une image .dim s'écrit directement : son format est détecté seul."),
         ".xdf"),
        ("sega.sf7000", _("Sega SF-7000"), _("Sega SC-3000 avec SF-7000"), "3\"", "", ".sf7"),
    ]),
    ("musique", _("Instruments de musique (échantillonneurs, synthétiseurs)"), [
        ("akai.800", _("Akai — double densité, 800 Ko"), _("échantillonneurs Akai à lecteur DD (S900, S950, S1000…)"), f"{_3} DD", "", ".img"),
        ("akai.1600", _("Akai — haute densité, 1,6 Mo"), _("échantillonneurs Akai à lecteur HD"), f"{_3} HD", "", ".img"),
        ("ensoniq.800", _("Ensoniq — double densité, 800 Ko"), _("Ensoniq à lecteur DD (EPS, EPS-16+…)"), f"{_3} DD", "", ".img"),
        ("ensoniq.1600", _("Ensoniq — haute densité, 1,6 Mo"), _("Ensoniq à lecteur HD (ASR-10…)"), f"{_3} HD", "", ".img"),
        ("ensoniq.mirage", _("Ensoniq Mirage"), _("Ensoniq Mirage"), _("simple face"), "", ".img"),
        ("ibm.800", _("Akai MPC60 / MPC60 II — 800 Ko"), _("Akai MPC60, MPC60 II"), f"{_3} DD",
         _("10 secteurs de 512 octets par piste, numérotés à partir de 1 : c'est le format ibm.800. "
           "En cas d'échec, essayez « PC — détection automatique » (ibm.scan) et signalez-le."), ".img"),
        ("gem.1600", _("General Music S2 / S3"), _("General Music S2, S3"), f"{_3} HD", "", ".img"),
        ("ibm.1440", _("Akai MPC2000 / 2000XL — format PC 1,44 Mo"), _("Akai MPC2000, MPC2000XL"), f"{_3} HD",
         _("Ces MPC utilisent des disquettes au format PC ; l'image .img s'ouvre aussi sur un ordinateur."), ".img"),
        ("raw.500", _("E-mu SP-1200 — image pour Gotek"), _("boîte à rythmes E-mu SP-1200"), _3,
         _("Format propre à E-mu, non décodé : le signal est capturé à 500 kbit/s et enregistré en .hfe, "
           "directement utilisable sur un émulateur Gotek. Non testé sur un vrai SP-1200 : vos retours sont bienvenus."),
         ".hfe"),
        ("sci.prophet", _("Sequential Prophet"), _("Sequential Circuits Prophet"), "", "", ".img"),
    ]),
    ("pro", _("Ordinateurs professionnels et CP/M"), [
        ("kaypro.ssdd.40", _("Kaypro — simple face, 200 Ko"), "Kaypro", _f('{0} simple face, 40 pistes', _5), "", ".img"),
        ("kaypro.dsdd.40", _("Kaypro — double face, 400 Ko"), "Kaypro", _f('{0} double face, 40 pistes', _5), "", ".img"),
        ("kaypro.dsdd.80", _("Kaypro — double face, 800 Ko"), "Kaypro", _f('{0} double face, 80 pistes', _5), "", ".img"),
        ("epson.qx10.396", _("Epson QX-10 — 396 Ko (le plus courant)"), _("Epson QX-10"), _f('{0} double face', _5), "", ".img"),
        ("epson.qx10.320", _("Epson QX-10 — 320 Ko (format d'origine)"), _("Epson QX-10"), _f('{0} double face', _5), "", ".img"),
        ("epson.qx10.400", _("Epson QX-10 — 400 Ko (CP/M Plus)"), _("Epson QX-10"), _f('{0} double face', _5), "", ".img"),
        ("epson.qx10.399", _("Epson QX-10 — 399 Ko"), _("Epson QX-10"), "", "", ".img"),
        ("epson.qx10.booter", _("Epson QX-10 — disquettes de jeux autoamorçables"), _("Epson QX-10"), "", "", ".img"),
        ("epson.qx10.logo", _("Epson QX-10 — Logo Professor"), _("Epson QX-10"), "", "", ".img"),
        ("ibm.scan", _("Epson PF-10 (PX-8, PX-4) — 3½\" 40 pistes"), _("lecteur portable Epson PF-10"),
         _f('{0} 40 pistes double face', _3),
         _("Le PF-10 utilise des disquettes 3½\" en 40 pistes. Avec un lecteur 3½\" ordinaire (80 pistes), "
           "GreasED lit les cylindres 0 à 39 en sautant une piste sur deux (step=2) et détecte la géométrie "
           "(ibm.scan) : réglage confirmé par un utilisateur. L'image .imd obtenue garde sa géométrie."), ".imd"),
        ("occ1.dd", _("Osborne 1 — double densité"), _("Osborne 1"), _f('{0} simple face', _5), "", ".img"),
        ("occ1.sd", _("Osborne 1 — simple densité"), _("Osborne 1"), _f('{0} simple face', _5), "", ".img"),
        ("tsc.flex.dsdd", _("FLEX — double face"), _("ordinateurs 6809 sous TSC FLEX (SWTPC…)"), "", "", ".img"),
        ("tsc.flex.ssdd", _("FLEX — simple face"), _("ordinateurs 6809 sous TSC FLEX (SWTPC…)"), "", "", ".img"),
        ("xerox.860.dssd", _("Xerox 860 — double face"), _("Xerox 860"), "", "", ".img"),
        ("xerox.860.ss", _("Xerox 860 — simple face"), _("Xerox 860"), "", "", ".img"),
        ("communaute:telcon.zorba", _("Telcon Zorba — 400 Ko (format de la communauté)"),
         _("Telcon Zorba (portable CP/M, Z80)"), _f('{0} double face, 40 pistes', _5),
         _("Format absent de Greaseweazle, fourni avec GreasED : 10 secteurs de 512 octets par face, numérotés "
           "1 à 10 sur la face 0 et 11 à 20 sur la face 1. Établi à partir de la disquette de démarrage d'un "
           "Zorba GC-200 restauré par David — merci à lui. Décodage vérifié sur sa "
           "vraie disquette de démarrage, lue sur son matériel (800 secteurs sur 800). Pas encore vérifiés : "
           "la lecture avec GreasED et l'écriture : l'archive .scp est cochée d'office. Avec un lecteur "
           "80 pistes, la lecture se fait en double pas (pas de tête 2)."), ".img"),
        ("olivetti.m20", _("Olivetti M20"), _("Olivetti M20"), f"{_5}", "", ".img"),
        ("dec.rx01", "DEC RX01", _("DEC PDP-11 / VAX avec lecteur RX01"), _("8\" simple face"), "", ".img"),
        ("dec.rx02", "DEC RX02", _("DEC PDP-11 / VAX avec lecteur RX02"), _("8\" simple face"), "", ".img"),
        ("eagle.ssqd.400", _("Eagle — simple face, 400 Ko"), _("Eagle Computer"), f"{_5}", "", ".img"),
        ("eagle.dsqd.800", _("Eagle — double face, 800 Ko"), _("Eagle Computer"), f"{_5}", "", ".img"),
        ("hp.mmfm.9885", "HP 9885 — 8\"", _("calculateurs et ordinateurs HP série 9800 avec lecteur HP 9885"),
         _("8\" simple face, codage M²FM propre à HP"), "", ".img"),
        ("hp.mmfm.9895", "HP 9895 / 7902 — 8\"", _("ordinateurs HP avec lecteur HP 9895 ou 7902"),
         _("8\" double face, codage M²FM propre à HP"), "", ".img"),
        ("datageneral.2f", _("Data General"), _("mini-ordinateurs Data General"), _("8\", 77 cylindres"), "", ".scp"),
        ("mm1.os9.80dshd_32", _("IMS MM/1 (OS-9/68K) — variante 32"), "IMS MM/1", f"{_3} HD", "", ".img"),
        ("mm1.os9.80dshd_33", _("IMS MM/1 (OS-9/68K) — variante 33"), "IMS MM/1", f"{_3} HD", "", ".img"),
        ("mm1.os9.80dshd_36", _("IMS MM/1 (OS-9/68K) — variante 36"), "IMS MM/1", f"{_3} HD", "", ".img"),
        ("mm1.os9.80dshd_37", _("IMS MM/1 (OS-9/68K) — variante 37"), "IMS MM/1", f"{_3} HD", "", ".img"),
    ]),
    ("s100", _("Systèmes S-100 à secteurs matériels (North Star, Micropolis)"), [
        ("northstar.fm.ss", _("North Star — simple densité, simple face"), _("North Star Horizon et systèmes S-100 North Star"),
         _f("{0} à 10 secteurs matériels (trous d'index)", _5), _("Disquettes « hard-sectored » : un trou par secteur."), ".scp"),
        ("northstar.fm.ds", _("North Star — simple densité, double face"), _("North Star Horizon et systèmes S-100"),
         _f('{0} à secteurs matériels', _5), "", ".scp"),
        ("northstar.mfm.ss", _("North Star — double densité, simple face"), _("North Star Horizon et systèmes S-100"),
         _f('{0} à secteurs matériels', _5), "", ".scp"),
        ("northstar.mfm.ds", _("North Star — double densité, double face"), _("North Star Horizon et systèmes S-100"),
         _f('{0} à secteurs matériels', _5), "", ".scp"),
        ("micropolis.48tpi.ss", _("Micropolis 48 tpi — simple face"), _("systèmes à lecteur Micropolis (Vector Graphic…)"),
         _f('{0} à 16 secteurs matériels, 48 pistes par pouce', _5), _("Disquettes « hard-sectored »."), ".scp"),
        ("micropolis.48tpi.ds", _("Micropolis 48 tpi — double face"), _("systèmes à lecteur Micropolis"), "", "", ".scp"),
        ("micropolis.100tpi.ss", _("Micropolis 100 tpi — simple face"), _("systèmes à lecteur Micropolis"),
         _f('{0} à secteurs matériels, 100 pistes par pouce', _5), "", ".scp"),
        ("micropolis.100tpi.ds", _("Micropolis 100 tpi — double face"), _("systèmes à lecteur Micropolis"), "", "", ".scp"),
        ("micropolis.48tpi.ss.275", _("Micropolis 48 tpi — simple face, variante 275"), _("systèmes à lecteur Micropolis"), "", "", ".scp"),
        ("micropolis.48tpi.ds.275", _("Micropolis 48 tpi — double face, variante 275"), _("systèmes à lecteur Micropolis"), "", "", ".scp"),
        ("micropolis.100tpi.ss.275", _("Micropolis 100 tpi — simple face, variante 275"), _("systèmes à lecteur Micropolis"), "", "", ".scp"),
        ("micropolis.100tpi.ds.275", _("Micropolis 100 tpi — double face, variante 275"), _("systèmes à lecteur Micropolis"), "", "", ".scp"),
    ]),
    ("luxor", _("Luxor ABC (ABC 80, 800, 802, 806…)"), [
        ("luxor.80", _("Luxor — 80 Ko, simple densité"), _("Luxor ABC"), _f('{0} simple face', _5), "", ".img"),
        ("luxor.160", _("Luxor — 160 Ko"), _("Luxor ABC"), _f('{0} simple face', _5), "", ".img"),
        ("luxor.320", _("Luxor — 320 Ko"), _("Luxor ABC"), _f('{0} double face', _5), "", ".img"),
        ("luxor.640", _("Luxor — 640 Ko"), _("Luxor ABC"), _("double face, 80 pistes"), "", ".img"),
        ("luxor.1000.data", _("Luxor 1000 — données"), _("Luxor ABC (système 1000)"), "", "", ".img"),
        ("luxor.1000.program", _("Luxor 1000 — programmes"), _("Luxor ABC (système 1000)"), "", "", ".img"),
        ("luxor.1000.abcnet", _("Luxor 1000 — ABCnet"), _("Luxor ABC (réseau ABCnet)"), "", "", ".img"),
    ]),
    ("brut", _("Flux brut à débit fixe (usage avancé)"), [
        ("raw.250", _("Débit 250 kbit/s (double densité)"), _("toutes machines DD"), "DD",
         _("Capture le flux en indiquant le débit de la double densité."), ".scp"),
        ("raw.500", _("Débit 500 kbit/s (haute densité)"), _("toutes machines HD"), "HD",
         _("Capture le flux en indiquant le débit de la haute densité."), ".scp"),
        ("raw.125", _("Débit 125 kbit/s (simple densité)"), _("machines en simple densité (FM)"), "SD", "", ".scp"),
    ]),
    (TOUS, _("Liste complète des profils (experts)"), []),
]

PAR_PROFIL = {}
for _fid, _fnom, _formats in FAMILLES:
    for _entree in _formats:
        PAR_PROFIL.setdefault(_entree[0], (_fid, _entree))  # 1re famille = famille principale
# Les profils génériques gardent leur famille d'origine, même s'ils servent aussi à une machine précise.
for _fid, _fnom, _formats in FAMILLES:
    if _fid in ("brut",):
        for _entree in _formats:
            PAR_PROFIL[_entree[0]] = (_fid, _entree)


def famille(fid):
    for f in FAMILLES:
        if f[0] == fid:
            return f
    return None


def famille_de(profil):
    """Famille qui présente ce profil (TOUS s'il n'est classé nulle part)."""
    if profil in PAR_PROFIL:
        return PAR_PROFIL[profil][0]
    return TOUS


def entree(profil):
    return PAR_PROFIL.get(profil, (None, None))[1]


def extension_conseillee(profil):
    e = entree(profil)
    return e[5] if e else (".scp" if not profil or profil.startswith("raw.") else ".img")


# -- Profils personnels (fichier diskdefs de l'utilisateur) ------------------------------------
PERSO = "perso"


def definir_profils_perso(noms, fichier=""):
    """Ajoute (ou retire, si noms est vide) la famille des profils personnels, avant la liste complète."""
    from . import profils_perso
    for i, f in enumerate(FAMILLES):
        if f[0] == PERSO:
            for e in f[2]:
                PAR_PROFIL.pop(e[0], None)
            del FAMILLES[i]
            break
    if not noms:
        return
    source = os.path.basename(fichier) if fichier else ""
    entrees = [(profils_perso.PREFIXE + n, n, _("profil personnel"), "",
                _f("Défini dans votre fichier de profils « {0} ».", source), ".img") for n in noms]
    position = [f[0] for f in FAMILLES].index(TOUS)
    FAMILLES.insert(position, (PERSO, _("Profils personnels (votre fichier de définitions)"), entrees))
    for e in entrees:
        PAR_PROFIL[e[0]] = (PERSO, e)


# Réglages de pistes proposés d'office pour certaines entrées : (famille, profil) →
# (cylindres, faces, pas de tête, message). Appliqués seulement si les champs sont vides.
PRESETS = {
    ("pro", "ibm.scan"): ("0-39", "0-1", "2",
                          _("Epson PF-10 : lecture des cylindres 0 à 39 avec un pas de tête de 2 (disquette "
                            "40 pistes dans un lecteur 80 pistes). Voir les options avancées pour modifier.")),
}

# Entrées encore peu testées ou au format incertain : le mode archivage (.scp en plus) est coché d'office.
ARCHIVAGE_CONSEILLE = {("musique", "raw.500"), ("musique", "ibm.800"), ("pro", "ibm.scan")}


def taille_disquette(fid, entree):
    """« 3½ », « 5¼ » ou « 3 » d'après la fiche choisie (pour le dessin de la carte) ; 3½ par défaut."""
    if fid == "cpc":
        return "3"
    badge = (entree[3] if entree and len(entree) > 3 else "") or ""
    if "5¼" in badge:
        return "5¼"
    if badge.startswith('3"'):
        return "3"
    return "3½"


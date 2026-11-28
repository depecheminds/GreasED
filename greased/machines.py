"""Choix du profil par machine d'origine.

Chaque famille regroupe les profils Greaseweazle (définis dans diskdefs*.cfg de la
version 1.23) qui correspondent à un ordinateur ou à un appareil, avec des repères
en langage courant. Les profils non listés ici restent accessibles dans
« Liste complète des profils ».

Format d'une entrée : (profil, libellé, machines, disquette, repère, extension conseillée)
"""

INCONNU = "inconnu"
TOUS = "tous"

_3 = '3½"'
_5 = '5¼"'

FAMILLES = [
    (INCONNU, "Je ne sais pas — copie universelle (recommandé en cas de doute)", [
        ("", "Copie flux brute, sans profil",
         "toutes machines",
         "tout type de disquette",
         "Enregistre le signal magnétique tel quel. Rien n'est perdu : vous pourrez ensuite "
         "convertir le fichier .scp quand vous aurez identifié le format.",
         ".scp"),
        ("ibm.scan", "Détection automatique (disquettes de type PC)",
         "PC et machines utilisant le même codage (MFM/FM standard)",
         "géométrie détectée piste par piste",
         "Greaseweazle examine chaque piste et retrouve seul le nombre et la taille des "
         "secteurs. Fonctionne en lecture seulement, vers une image .imd.",
         ".imd"),
    ]),
    ("pc", "PC IBM et compatibles (MS-DOS, Windows)", [
        ("ibm.1440", f"{_3} haute densité (HD) — 1,44 Mo",
         "PC à partir de la fin des années 1980, PS/2, Macintosh (disquettes HD)",
         f"{_3} HD, double face",
         "Logo « HD » et deux trous carrés en bas de la disquette. Le format le plus courant.",
         ".img"),
        ("ibm.720", f"{_3} double densité (DD) — 720 Ko",
         "premiers PC à lecteur 3½\" (IBM PC Convertible, PS/2 modèle 30…)",
         f"{_3} DD, double face",
         "Un seul trou carré en bas (celui de protection en écriture), souvent marqué « DD » ou « 2DD ».",
         ".img"),
        ("ibm.dmf", f"{_3} DMF — 1,68 Mo",
         "disquettes d'installation Microsoft (Windows 95, Office…)",
         f"{_3} HD formatée avec 21 secteurs par piste",
         "Disquettes d'origine Microsoft qui contiennent plus que 1,44 Mo.",
         ".img"),
        ("ibm.2880", f"{_3} extra-haute densité (ED) — 2,88 Mo",
         "rares PC et stations équipés d'un lecteur ED",
         f"{_3} ED",
         "Marquage « ED » ; nécessite un lecteur ED.",
         ".img"),
        ("ibm.1200", f"{_5} haute densité — 1,2 Mo",
         "PC AT (286) et compatibles",
         f"{_5} HD, double face",
         "Disquette souple 5¼\" sans anneau de renfort au centre, marquée « HD » ou « 1.2MB ».",
         ".img"),
        ("ibm.360", f"{_5} double densité — 360 Ko",
         "IBM PC, PC XT et compatibles",
         f"{_5} DD, double face, 40 pistes",
         "Disquette souple 5¼\", souvent avec anneau de renfort au centre, marquée « DS/DD ».",
         ".img"),
        ("ibm.800", f"{_3} — 800 Ko (10 secteurs par piste)",
         "PC avec formatage étendu ; aussi utilisé par le SAM Coupé et l'interface +D (images .mgt)",
         f"{_3} DD, double face", "Disquettes DD formatées avec 10 secteurs au lieu de 9.", ".img"),
        ("ibm.320", f"{_5} — 320 Ko (DOS 1.1)", "tout premiers PC (MS-DOS 1.x)",
         f"{_5} double face, 8 secteurs par piste", "Disquettes du tout début des années 1980.", ".img"),
        ("ibm.180", f"{_5} simple face — 180 Ko", "premiers PC à lecteur simple face",
         f"{_5} simple face, 9 secteurs", "Disquettes marquées « SS/DD ».", ".img"),
        ("ibm.160", f"{_5} simple face — 160 Ko (DOS 1.0)", "IBM PC d'origine (1981)",
         f"{_5} simple face, 8 secteurs", "Les toutes premières disquettes PC.", ".img"),
    ]),
    ("amiga", "Commodore Amiga", [
        ("amiga.amigados", "Double densité — 880 Ko",
         "tous les Amiga (A500, A600, A1200, A2000, A3000, A4000…)",
         f"{_3} DD, double face",
         "Le format Amiga standard : presque toutes les disquettes de jeux et de logiciels.",
         ".adf"),
        ("amiga.amigados_hd", "Haute densité — 1,76 Mo",
         "Amiga équipés d'un lecteur HD (A4000, A3000 récents, ou lecteur HD ajouté)",
         f"{_3} HD, double face",
         "Disquette HD (deux trous) formatée sur un Amiga à lecteur HD.",
         ".adf"),
    ]),
    ("atarist", "Atari ST, STE, Mega ST, Falcon", [
        ("atarist.720", "Double face — 720 Ko (1040 ST, STE, Mega ST, Falcon… le plus courant)",
         "520 STF/STFM à lecteur double face, 1040 ST, STE, Mega ST, Falcon",
         f"{_3} DD, double face",
         "La majorité des disquettes Atari ST formatées sur un lecteur double face.",
         ".st"),
        ("atarist.360", "Simple face — 360 Ko (premiers 520 ST / 520 STF, jeux compatibles)",
         "premiers 520 ST et 520 STF (lecteur simple face, SF354 externe…)",
         f"{_3} DD, une seule face utilisée",
         "Beaucoup de jeux étaient livrés en simple face pour fonctionner sur tous les ST. "
         "Si une copie en 720 Ko signale une face vide, choisissez celui-ci.",
         ".st"),
        ("atarist.800", "Double face, 10 secteurs — 800 Ko",
         "tous les ST (formatage étendu par un utilitaire)",
         f"{_3} DD, double face, 10 secteurs par piste",
         "Disquettes formatées avec un utilitaire pour gagner de la place.",
         ".st"),
        ("atarist.400", "Simple face, 10 secteurs — 400 Ko", "tous les ST (formatage étendu)",
         f"{_3} DD, simple face, 10 secteurs", "Variante simple face du format 10 secteurs.", ".st"),
        ("atarist.880", "Double face, 11 secteurs — 880 Ko", "tous les ST (formatage à haute capacité)",
         f"{_3} DD, double face, 11 secteurs", "Format très compact, moins fiable sur certains lecteurs.", ".st"),
        ("atarist.440", "Simple face, 11 secteurs — 440 Ko", "tous les ST (formatage à haute capacité)",
         f"{_3} DD, simple face, 11 secteurs", "Variante simple face du format 11 secteurs.", ".st"),
    ]),
    ("atari8", "Atari 8 bits (400, 800, XL, XE)", [
        ("atari.90", "Simple densité — 90 Ko", "lecteur Atari 810 (et compatibles)",
         f"{_5} simple face, simple densité", "Le format d'origine des Atari 8 bits.", ".scp"),
        ("atari.130", "Densité « enhanced » — 130 Ko", "lecteur Atari 1050",
         f"{_5} simple face, densité intermédiaire", "Format propre au lecteur 1050.", ".scp"),
    ]),
    ("commodore", "Commodore 64, 128 (lecteurs 1541, 1571, 1581)", [
        ("commodore.1541", f"{_5} simple face — 170 Ko (lecteur 1541)",
         "Commodore 64, VIC-20, C128 avec lecteur 1541",
         f"{_5} simple face, codage GCR Commodore",
         "La quasi-totalité des disquettes C64. Les disquettes standard utilisent 35 pistes "
         "(170 Ko) ; le profil lit jusqu'à 40 pistes pour les disquettes étendues.",
         ".d64"),
        ("commodore.1571", f"{_5} double face — 340 Ko (lecteur 1571)",
         "Commodore 128 avec lecteur 1571",
         f"{_5} double face, codage GCR", "Disquettes formatées en double face sur un 1571.", ".d71"),
        ("commodore.1581", f"{_3} — 800 Ko (lecteur 1581)", "C64 / C128 avec lecteur 1581",
         f"{_3} DD, double face", "Les disquettes 3½\" Commodore.", ".d81"),
        ("commodore.cmd.fd2000.dd", f"CMD FD-2000, {_3} DD — 800 Ko", "lecteur CMD FD-2000",
         f"{_3} DD", "Disquettes du lecteur CMD FD-2000 en double densité.", ".d1m"),
        ("commodore.cmd.fd2000.hd", f"CMD FD-2000, {_3} HD — 1,6 Mo", "lecteur CMD FD-2000",
         f"{_3} HD", "Disquettes du lecteur CMD FD-2000 en haute densité.", ".d2m"),
        ("commodore.cmd.fd4000.ed", f"CMD FD-4000, {_3} ED — 3,2 Mo", "lecteur CMD FD-4000",
         f"{_3} ED", "Nécessite un lecteur ED.", ".d4m"),
    ]),
    ("mac", "Apple Macintosh", [
        ("ibm.1440", "Haute densité — 1,44 Mo (Mac à lecteur SuperDrive)",
         "Mac à lecteur SuperDrive : SE/30, Classic, LC, IIsi et suivants, PowerBook, iMac à lecteur externe",
         f"{_3} HD, double face, codage MFM (le même que sur PC)",
         "Logo « HD » et deux trous en bas. Le profil est celui des PC : seul le système de "
         "fichiers (HFS) diffère, ce qui ne change rien pour la copie.",
         ".img"),
        ("mac.800", "Double face — 800 Ko (Mac 512Ke, Plus, SE, II, Classic, LC…)",
         "Macintosh 512Ke, Plus, SE, II, et tous les Mac à lecteur SuperDrive (SE/30, Classic, "
         "LC, IIsi, premiers PowerBook…), qui lisent et écrivent aussi ce format",
         f"{_3} DD, double face, codage GCR Apple",
         "Disquettes DD formatées sur Mac. Les disquettes HD 1,44 Mo du Mac se lisent avec le "
         "profil PC « 1,44 Mo ».", ".img"),
        ("mac.400", "Simple face — 400 Ko (Macintosh 128K, 512K)",
         "Macintosh 128K et 512K ; ces disquettes restent lisibles par les lecteurs 800 Ko et SuperDrive",
         f"{_3} DD, simple face, codage GCR Apple", "Les toutes premières disquettes Mac (1984-1986).", ".img"),
    ]),
    ("apple2", "Apple II", [
        ("apple2.appledos.140", "DOS 3.3 — 140 Ko", "Apple II, II+, IIe, IIc",
         f"{_5} simple face, 16 secteurs", "Disquettes Apple DOS 3.3 (la plupart des jeux).", ".do"),
        ("apple2.prodos.140", "ProDOS — 140 Ko", "Apple IIe, IIc, IIgs",
         f"{_5} simple face, 16 secteurs", "Disquettes ProDOS.", ".po"),
        ("apple2.nofs.140", "Ordre physique des secteurs — 140 Ko", "Apple II (usage avancé)",
         f"{_5} simple face", "Sans hypothèse sur le système de fichiers.", ".scp"),
    ]),
    ("cpc", "Amstrad CPC, PCW", [
        ("", "Pas de profil dédié — copie flux brute",
         "Amstrad CPC 464/664/6128, PCW",
         "3\" (ou 3½\" sur lecteur externe)",
         "Greaseweazle n'a pas de profil Amstrad. Faites une archive .scp ; elle pourra être "
         "convertie avec d'autres outils (par exemple vers .dsk). Les disquettes 3\" "
         "nécessitent un lecteur 3\" (connecteur Amstrad 26 broches : un adaptateur vers 34 "
         "broches est nécessaire). Une face par lecture : retournez la disquette pour la face B.",
         ".scp"),
    ]),
    ("msx", "MSX", [
        ("msx.2dd", "Double face — 720 Ko (MSX2, MSX2+, turbo R)", "MSX2, MSX2+, MSX turbo R, et MSX1 à lecteur double face",
         f"{_3} DD, double face", "Le format MSX le plus courant.", ".img"),
        ("msx.1dd", "Simple face — 360 Ko (MSX1 à lecteur simple face)", "MSX1 à lecteur simple face",
         f"{_3} DD, simple face", "Premiers lecteurs MSX simple face.", ".img"),
        ("msx.2d", f"{_5} double face — 320 Ko", "MSX à lecteur 5¼\" (rare)", f"{_5} double face, 40 pistes",
         "Peu courant.", ".img"),
        ("msx.1d", f"{_5} simple face — 160 Ko", "MSX à lecteur 5¼\" (rare)", f"{_5} simple face, 40 pistes",
         "Peu courant.", ".img"),
    ]),
    ("thomson", "Thomson MO5, MO6, TO7, TO8, TO9", [
        ("thomson.1s320", f"{_3} simple face — 320 Ko (le plus courant)", "Thomson à lecteur 3½\"",
         f"{_3} DD, simple face, 16 secteurs de 256 octets", "Format le plus répandu chez Thomson.", ".fd"),
        ("thomson.2s320", f"{_3} double face — 640 Ko", "Thomson à lecteur 3½\" double face",
         f"{_3} DD, double face", "Les deux faces utilisées.", ".fd"),
        ("thomson.1s160", f"{_5} simple face — 160 Ko", "Thomson à lecteur 5¼\"",
         f"{_5} simple face, 40 pistes", "Disquettes 5¼\" double densité.", ".fd"),
        ("thomson.2s160", f"{_5} double face — 320 Ko", "Thomson à lecteur 5¼\" double face",
         f"{_5} double face, 40 pistes", "Les deux faces utilisées.", ".fd"),
        ("thomson.1s80", f"{_5} simple densité — 80 Ko", "anciens contrôleurs Thomson simple densité",
         f"{_5} simple face, simple densité (FM)", "Format ancien et rare.", ".fd"),
    ]),
    ("acorn", "Acorn BBC Micro, Electron, Archimedes", [
        ("acorn.dfs.ss", "DFS simple face 40 pistes — 100 Ko", "BBC Micro (DFS)", f"{_5} simple face, simple densité",
         "Le format BBC Micro le plus courant.", ".ssd"),
        ("acorn.dfs.ds", "DFS double face 40 pistes — 200 Ko", "BBC Micro (DFS)", f"{_5} double face", "", ".dsd"),
        ("acorn.dfs.ss80", "DFS simple face 80 pistes — 200 Ko", "BBC Micro (DFS)", f"{_5} simple face, 80 pistes",
         "", ".ssd"),
        ("acorn.dfs.ds80", "DFS double face 80 pistes — 400 Ko", "BBC Micro (DFS)", f"{_5} double face, 80 pistes",
         "", ".dsd"),
        ("acorn.adfs.160", "ADFS S — 160 Ko", "BBC Master, Electron (ADFS)", "simple face, 40 pistes", "", ".ads"),
        ("acorn.adfs.320", "ADFS M — 320 Ko", "BBC Master, Electron (ADFS)", "simple face, 80 pistes", "", ".adm"),
        ("acorn.adfs.640", "ADFS L — 640 Ko", "BBC Master, Archimedes (ADFS)", "double face, 80 pistes", "", ".adl"),
        ("acorn.adfs.800", "ADFS D/E — 800 Ko", "Archimedes, Risc PC", f"{_3} DD", "", ".img"),
        ("acorn.adfs.1600", "ADFS F — 1,6 Mo", "Archimedes et Risc PC à lecteur HD", f"{_3} HD", "", ".img"),
    ]),
    ("zx", "Sinclair ZX Spectrum (et interfaces disque)", [
        ("zx.3dos.ss40", "Spectrum +3, disquette 3\" — 180 Ko", "ZX Spectrum +3 (lecteur 3\" intégré)",
         "3\" simple face, 40 pistes", "Les disquettes 3\" nécessitent un lecteur 3\" adapté.", ".scp"),
        ("zx.3dos.ds80", "Spectrum +3, lecteur externe double face — 720 Ko", "ZX Spectrum +3",
         f"{_3} DD, double face", "", ".scp"),
        ("zx.trdos.ds80", "TR-DOS / Beta Disk — 640 Ko (Pentagon, Scorpion)", "Spectrum avec Beta Disk, Pentagon, Scorpion",
         "double face, 80 pistes", "", ".img"),
        ("zx.plusd.ds80", "DISCiPLE / +D — 780 Ko", "Spectrum avec interface DISCiPLE ou +D",
         "double face, 80 pistes", "", ".mgt"),
        ("zx.opus.ds80", "Opus Discovery — double face 80 pistes", "Spectrum avec Opus Discovery", "", "", ".img"),
        ("zx.opus.ss40", "Opus Discovery — simple face 40 pistes", "Spectrum avec Opus Discovery", "", "", ".img"),
        ("zx.kempston.ds80", "Kempston — double face 80 pistes", "Spectrum avec interface Kempston", "", "", ".img"),
        ("zx.kempston.ss40", "Kempston — simple face 40 pistes", "Spectrum avec interface Kempston", "", "", ".img"),
        ("zx.watford.ds80", "Watford — double face 80 pistes", "Spectrum avec interface Watford", "", "", ".img"),
        ("zx.watford.ss40", "Watford — simple face 40 pistes", "Spectrum avec interface Watford", "", "", ".img"),
        ("zx.rocky.ds80", "Rocky — double face 80 pistes", "Spectrum avec interface Rocky", "", "", ".img"),
        ("zx.rocky.ss40", "Rocky — simple face 40 pistes", "Spectrum avec interface Rocky", "", "", ".img"),
        ("zx.turbodrive.ds80", "Turbodrive — double face 80 pistes", "Spectrum avec Turbodrive", "", "", ".img"),
        ("zx.turbodrive.ds40", "Turbodrive — double face 40 pistes", "Spectrum avec Turbodrive", "", "", ".img"),
        ("zx.fdd3000.ds80", "FDD 3000 — double face 80 pistes", "Spectrum avec FDD 3000", "", "", ".img"),
        ("zx.fdd3000.ss40", "FDD 3000 — simple face 40 pistes", "Spectrum avec FDD 3000", "", "", ".img"),
        ("zx.quorum.ds80", "Quorum — double face 80 pistes", "Quorum (compatible Spectrum)", "", "", ".img"),
        ("zx.d80.ds80", "D80 — double face 80 pistes", "Spectrum avec interface D80", "", "", ".img"),
    ]),
    ("coco", "Tandy TRS-80 Color Computer (CoCo), Dragon", [
        ("coco.decb", "CoCo Disk BASIC — 35 pistes", "Tandy Color Computer 1, 2, 3", f"{_5} simple face",
         "Le format standard du CoCo.", ".img"),
        ("coco.decb.40t", "CoCo Disk BASIC — 40 pistes", "Tandy Color Computer", f"{_5} simple face, 40 pistes", "", ".img"),
        ("coco.os9.40ss", "CoCo OS-9 — simple face 40 pistes", "Tandy Color Computer sous OS-9", "", "", ".img"),
        ("coco.os9.40ds", "CoCo OS-9 — double face 40 pistes", "Tandy Color Computer sous OS-9", "", "", ".img"),
        ("coco.os9.80ss", "CoCo OS-9 — simple face 80 pistes", "Tandy Color Computer sous OS-9", "", "", ".img"),
        ("coco.os9.80ds", "CoCo OS-9 — double face 80 pistes", "Tandy Color Computer sous OS-9", "", "", ".img"),
        ("dragon.40ss", "DragonDOS — simple face 40 pistes (le plus courant)", "Dragon 32 / 64 sous DragonDOS", "", "", ".img"),
        ("dragon.40ds", "DragonDOS — double face 40 pistes", "Dragon 32 / 64 sous DragonDOS", "", "", ".img"),
        ("dragon.80ss", "DragonDOS — simple face 80 pistes", "Dragon 32 / 64 sous DragonDOS", "", "", ".img"),
        ("dragon.80ds", "DragonDOS — double face 80 pistes", "Dragon 32 / 64 sous DragonDOS", "", "", ".img"),
    ]),
    ("pc98", "NEC PC-98 et machines japonaises", [
        ("pc98.2hd", "2HD — 1,2 Mo", "NEC PC-9801 / PC-9821", "haute densité, 77 cylindres",
         "Le format PC-98 le plus courant.", ".hdm"),
        ("pc98.2dd", "2DD — 640 Ko", "NEC PC-98", "double densité, 80 cylindres", "", ".img"),
        ("pc98.2d", "2D — 320 Ko", "NEC PC-98", "double densité, 40 cylindres", "", ".img"),
        ("pc98.2hs", "2HS", "NEC PC-98", "haute densité", "", ".img"),
        ("pc98.n88basic.hd", "N88-BASIC, haute densité", "NEC PC-88 / PC-98 (N88-BASIC)", "", "", ".img"),
        ("sega.sf7000", "Sega SF-7000", "Sega SC-3000 avec SF-7000", "3\"", "", ".sf7"),
    ]),
    ("musique", "Instruments de musique (échantillonneurs, synthétiseurs)", [
        ("akai.800", "Akai — double densité, 800 Ko", "échantillonneurs Akai à lecteur DD", f"{_3} DD", "", ".img"),
        ("akai.1600", "Akai — haute densité, 1,6 Mo", "échantillonneurs Akai à lecteur HD", f"{_3} HD", "", ".img"),
        ("ensoniq.800", "Ensoniq — double densité, 800 Ko", "Ensoniq à lecteur DD", f"{_3} DD", "", ".img"),
        ("ensoniq.1600", "Ensoniq — haute densité, 1,6 Mo", "Ensoniq à lecteur HD", f"{_3} HD", "", ".img"),
        ("ensoniq.mirage", "Ensoniq Mirage", "Ensoniq Mirage", "simple face", "", ".img"),
        ("gem.1600", "General Music S2 / S3", "General Music S2, S3", f"{_3} HD", "", ".img"),
        ("sci.prophet", "Sequential Prophet", "Sequential Circuits Prophet", "", "", ".img"),
    ]),
    ("pro", "Ordinateurs professionnels et CP/M", [
        ("kaypro.ssdd.40", "Kaypro — simple face, 200 Ko", "Kaypro", f"{_5} simple face, 40 pistes", "", ".img"),
        ("kaypro.dsdd.40", "Kaypro — double face, 400 Ko", "Kaypro", f"{_5} double face, 40 pistes", "", ".img"),
        ("kaypro.dsdd.80", "Kaypro — double face, 800 Ko", "Kaypro", f"{_5} double face, 80 pistes", "", ".img"),
        ("epson.qx10.396", "Epson QX-10 — 396 Ko (le plus courant)", "Epson QX-10", f"{_5} double face", "", ".img"),
        ("epson.qx10.320", "Epson QX-10 — 320 Ko (format d'origine)", "Epson QX-10", f"{_5} double face", "", ".img"),
        ("epson.qx10.400", "Epson QX-10 — 400 Ko (CP/M Plus)", "Epson QX-10", f"{_5} double face", "", ".img"),
        ("epson.qx10.399", "Epson QX-10 — 399 Ko", "Epson QX-10", "", "", ".img"),
        ("epson.qx10.booter", "Epson QX-10 — disquettes de jeux autoamorçables", "Epson QX-10", "", "", ".img"),
        ("epson.qx10.logo", "Epson QX-10 — Logo Professor", "Epson QX-10", "", "", ".img"),
        ("occ1.dd", "Osborne 1 — double densité", "Osborne 1", f"{_5} simple face", "", ".img"),
        ("occ1.sd", "Osborne 1 — simple densité", "Osborne 1", f"{_5} simple face", "", ".img"),
        ("tsc.flex.dsdd", "FLEX — double face", "ordinateurs 6809 sous TSC FLEX (SWTPC…)", "", "", ".img"),
        ("tsc.flex.ssdd", "FLEX — simple face", "ordinateurs 6809 sous TSC FLEX (SWTPC…)", "", "", ".img"),
        ("xerox.860.dssd", "Xerox 860 — double face", "Xerox 860", "", "", ".img"),
        ("xerox.860.ss", "Xerox 860 — simple face", "Xerox 860", "", "", ".img"),
        ("olivetti.m20", "Olivetti M20", "Olivetti M20", f"{_5}", "", ".img"),
        ("dec.rx01", "DEC RX01", "DEC PDP-11 / VAX avec lecteur RX01", "8\" simple face", "", ".img"),
        ("dec.rx02", "DEC RX02", "DEC PDP-11 / VAX avec lecteur RX02", "8\" simple face", "", ".img"),
        ("eagle.ssqd.400", "Eagle — simple face, 400 Ko", "Eagle Computer", f"{_5}", "", ".img"),
        ("eagle.dsqd.800", "Eagle — double face, 800 Ko", "Eagle Computer", f"{_5}", "", ".img"),
        ("hp.mmfm.9885", "HP 9885 — 8\"", "calculateurs et ordinateurs HP série 9800 avec lecteur HP 9885",
         "8\" simple face, codage M²FM propre à HP", "", ".img"),
        ("hp.mmfm.9895", "HP 9895 / 7902 — 8\"", "ordinateurs HP avec lecteur HP 9895 ou 7902",
         "8\" double face, codage M²FM propre à HP", "", ".img"),
        ("datageneral.2f", "Data General", "mini-ordinateurs Data General", "8\", 77 cylindres", "", ".scp"),
        ("mm1.os9.80dshd_32", "IMS MM/1 (OS-9/68K) — variante 32", "IMS MM/1", f"{_3} HD", "", ".img"),
        ("mm1.os9.80dshd_33", "IMS MM/1 (OS-9/68K) — variante 33", "IMS MM/1", f"{_3} HD", "", ".img"),
        ("mm1.os9.80dshd_36", "IMS MM/1 (OS-9/68K) — variante 36", "IMS MM/1", f"{_3} HD", "", ".img"),
        ("mm1.os9.80dshd_37", "IMS MM/1 (OS-9/68K) — variante 37", "IMS MM/1", f"{_3} HD", "", ".img"),
    ]),
    ("s100", "Systèmes S-100 à secteurs matériels (North Star, Micropolis)", [
        ("northstar.fm.ss", "North Star — simple densité, simple face", "North Star Horizon et systèmes S-100 North Star",
         f"{_5} à 10 secteurs matériels (trous d'index)", "Disquettes « hard-sectored » : un trou par secteur.", ".scp"),
        ("northstar.fm.ds", "North Star — simple densité, double face", "North Star Horizon et systèmes S-100",
         f"{_5} à secteurs matériels", "", ".scp"),
        ("northstar.mfm.ss", "North Star — double densité, simple face", "North Star Horizon et systèmes S-100",
         f"{_5} à secteurs matériels", "", ".scp"),
        ("northstar.mfm.ds", "North Star — double densité, double face", "North Star Horizon et systèmes S-100",
         f"{_5} à secteurs matériels", "", ".scp"),
        ("micropolis.48tpi.ss", "Micropolis 48 tpi — simple face", "systèmes à lecteur Micropolis (Vector Graphic…)",
         f"{_5} à 16 secteurs matériels, 48 pistes par pouce", "Disquettes « hard-sectored ».", ".scp"),
        ("micropolis.48tpi.ds", "Micropolis 48 tpi — double face", "systèmes à lecteur Micropolis", "", "", ".scp"),
        ("micropolis.100tpi.ss", "Micropolis 100 tpi — simple face", "systèmes à lecteur Micropolis",
         f"{_5} à secteurs matériels, 100 pistes par pouce", "", ".scp"),
        ("micropolis.100tpi.ds", "Micropolis 100 tpi — double face", "systèmes à lecteur Micropolis", "", "", ".scp"),
        ("micropolis.48tpi.ss.275", "Micropolis 48 tpi — simple face, variante 275", "systèmes à lecteur Micropolis", "", "", ".scp"),
        ("micropolis.48tpi.ds.275", "Micropolis 48 tpi — double face, variante 275", "systèmes à lecteur Micropolis", "", "", ".scp"),
        ("micropolis.100tpi.ss.275", "Micropolis 100 tpi — simple face, variante 275", "systèmes à lecteur Micropolis", "", "", ".scp"),
        ("micropolis.100tpi.ds.275", "Micropolis 100 tpi — double face, variante 275", "systèmes à lecteur Micropolis", "", "", ".scp"),
    ]),
    ("luxor", "Luxor ABC (ABC 80, 800, 802, 806…)", [
        ("luxor.80", "Luxor — 80 Ko, simple densité", "Luxor ABC", f"{_5} simple face", "", ".img"),
        ("luxor.160", "Luxor — 160 Ko", "Luxor ABC", f"{_5} simple face", "", ".img"),
        ("luxor.320", "Luxor — 320 Ko", "Luxor ABC", f"{_5} double face", "", ".img"),
        ("luxor.640", "Luxor — 640 Ko", "Luxor ABC", "double face, 80 pistes", "", ".img"),
        ("luxor.1000.data", "Luxor 1000 — données", "Luxor ABC (système 1000)", "", "", ".img"),
        ("luxor.1000.program", "Luxor 1000 — programmes", "Luxor ABC (système 1000)", "", "", ".img"),
        ("luxor.1000.abcnet", "Luxor 1000 — ABCnet", "Luxor ABC (réseau ABCnet)", "", "", ".img"),
    ]),
    ("brut", "Flux brut à débit fixe (usage avancé)", [
        ("raw.250", "Débit 250 kbit/s (double densité)", "toutes machines DD", "DD",
         "Capture le flux en indiquant le débit de la double densité.", ".scp"),
        ("raw.500", "Débit 500 kbit/s (haute densité)", "toutes machines HD", "HD",
         "Capture le flux en indiquant le débit de la haute densité.", ".scp"),
        ("raw.125", "Débit 125 kbit/s (simple densité)", "machines en simple densité (FM)", "SD", "", ".scp"),
    ]),
    (TOUS, "Liste complète des profils (experts)", []),
]

PAR_PROFIL = {}
for _fid, _fnom, _formats in FAMILLES:
    for _entree in _formats:
        PAR_PROFIL.setdefault(_entree[0], (_fid, _entree))  # 1re famille = famille principale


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

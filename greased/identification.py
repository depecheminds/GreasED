"""Identification du contenu d'une image de secteurs : système probable et liste des fichiers.

Il s'agit d'une estimation à partir d'indices (secteur de démarrage, système de fichiers,
noms de fichiers) : le résultat est toujours présenté comme « probable ».
Formats reconnus : FAT12 (PC, Atari ST) et AmigaDOS (Amiga).
"""

from .langue import _, _f
import os
import struct

EXT_ATARI = {"PRG", "TOS", "TTP", "ACC", "GTP", "APP", "PRX", "ACX", "INF"}
EXT_PC = {"EXE", "COM", "SYS", "BAT", "DLL", "INI", "CAB", "386", "DRV"}

PROFILS_ATARI = {368640: "atarist.360", 409600: "atarist.400", 450560: "atarist.440",
                 737280: "atarist.720", 819200: "atarist.800", 901120: "atarist.880"}
PROFILS_PC = {163840: "ibm.160", 184320: "ibm.180", 327680: "ibm.320", 368640: "ibm.360",
              737280: "ibm.720", 819200: "ibm.800", 1228800: "ibm.1200", 1474560: "ibm.1440",
              1720320: "ibm.dmf", 2949120: "ibm.2880"}


class Identification:
    def __init__(self, systeme, famille, profil, extension, indices, fichiers, volume=""):
        self.systeme = systeme          # « Atari ST », « PC (MS-DOS / Windows) », « Amiga »…
        self.famille = famille          # identifiant de famille dans machines.py
        self.profil = profil            # profil gw conseillé (ou None)
        self.extension = extension      # extension conseillée
        self.indices = indices          # liste de raisons, en français
        self.fichiers = fichiers        # [(nom, taille ou None pour un dossier)]
        self.volume = volume

    def resume(self):
        texte = _f('{0} probable', self.systeme)
        if self.indices:
            texte += " — " + ", ".join(self.indices[:3])
        return texte

    def liste_fichiers(self, maximum=12):
        noms = [(n + "/") if t is None else n for n, t in self.fichiers]
        if len(noms) > maximum:
            return ", ".join(noms[:maximum]) + _f('… ({0} éléments)', len(noms))
        return ", ".join(noms)


def _fat12(d):
    """Analyse un secteur de démarrage FAT ; renvoie (géométrie, racine) ou None."""
    if len(d) < 1024:
        return None
    bps, spc, res, nf, nroot, total, media, spf, spt, heads = struct.unpack("<HBHBHHBHHH", d[11:28])
    if bps not in (512, 1024) or not 1 <= spc <= 8 or not 1 <= nf <= 2 or not 16 <= nroot <= 512:
        return None
    if not 8 <= spt <= 21 or heads not in (1, 2) or not 1 <= spf <= 32 or res < 1:
        return None
    if total and abs(total * bps - len(d)) > 4 * spt * bps:
        return None
    racine = (res + nf * spf) * bps
    fichiers, volume = [], ""
    for i in range(nroot):
        e = d[racine + i * 32: racine + i * 32 + 32]
        if len(e) < 32 or e[0] == 0:
            break
        if e[0] == 0xE5 or e[11] == 0x0F:
            continue
        nom = e[0:8].decode("cp437", "replace").rstrip()
        ext = e[8:11].decode("cp437", "replace").rstrip()
        if e[11] & 0x08:
            volume = (nom + ext).strip()
            continue
        if nom in (".", ".."):
            continue
        complet = nom + ("." + ext if ext else "")
        fichiers.append((complet, None if e[11] & 0x10 else struct.unpack("<I", e[28:32])[0]))
    return (bps, spt, heads), fichiers, volume


def _amiga(d):
    """Analyse une image AmigaDOS ; renvoie (type, fichiers, volume) ou None."""
    if d[:3] != b"DOS" or len(d) not in (901120, 1802240):
        return None
    racine = (880 if len(d) == 901120 else 1760) * 512
    b = d[racine:racine + 512]
    if struct.unpack(">I", b[0:4])[0] != 2 or struct.unpack(">i", b[508:512])[0] != 1:
        return "Amiga", [], ""
    volume = b[433:433 + b[432]].decode("latin-1", "replace")
    fichiers = []
    for (ptr,) in struct.iter_unpack(">I", b[24:24 + 72 * 4]):
        vus = 0
        while ptr and vus < 50 and ptr * 512 + 512 <= len(d):
            e = d[ptr * 512: ptr * 512 + 512]
            nom = e[433:433 + min(e[432], 30)].decode("latin-1", "replace")
            sec = struct.unpack(">i", e[508:512])[0]
            fichiers.append((nom, None if sec == 2 else struct.unpack(">I", e[324:328])[0]))
            ptr = struct.unpack(">I", e[496:500])[0]
            vus += 1
    fichiers.sort(key=lambda f: (f[1] is not None, f[0].lower()))
    return "Amiga", fichiers, volume


def identifier(chemin):
    """Identification d'une image de secteurs, ou None si rien n'est reconnu."""
    try:
        if os.path.getsize(chemin) > 4 * 1024 * 1024:
            return None
        with open(chemin, "rb") as f:
            d = f.read()
    except OSError:
        return None

    am = _amiga(d)
    if am:
        _ign, fichiers, volume = am
        hd = len(d) == 1802240
        indices = [_f('secteur de démarrage AmigaDOS ({0:d} : {1})', d[:4][3], 'FFS' if d[3] & 1 else 'OFS')]
        if volume:
            indices.append(_f('volume « {0} »', volume))
        return Identification("Amiga", "amiga", "amiga.amigados_hd" if hd else "amiga.amigados", ".adf",
                              indices, fichiers, volume)

    fat = _fat12(d)
    if not fat:
        return None
    (bps, spt, heads), fichiers, volume = fat
    atari, pc, ia, ip = 0, 0, [], []
    if d[0] == 0x60:
        atari += 3
        ia.append(_("démarrage en code 68000 (Atari)"))
    if sum(struct.unpack(">256H", d[:512])) & 0xFFFF == 0x1234:
        atari += 3
        ia.append(_("secteur de démarrage exécutable Atari"))
    if d[0] in (0xEB, 0xE9):
        pc += 2
        ip.append(_("démarrage en code x86 (PC)"))
    oem = d[3:11]
    if all(32 <= c < 127 for c in oem) and any(m in oem for m in (b"MSDOS", b"MSWIN", b"IBM", b"FreeDOS")):
        pc += 2
        ip.append(_f('signature « {0} »', oem.decode('ascii').strip()))
    noms = {n.upper() for n, _ign in fichiers}
    exts = {n.rsplit(".", 1)[-1] for n in noms if "." in n}
    if exts & EXT_ATARI:
        atari += 2
        ia.append(_("fichiers ") + ", ".join("." + e for e in sorted(exts & EXT_ATARI)[:3]))
    if "AUTO" in noms and any(t is None for n, t in fichiers if n.upper() == "AUTO"):
        atari += 2
        ia.append(_("dossier AUTO"))
    if exts & EXT_PC:
        pc += 2
        ip.append(_("fichiers ") + ", ".join("." + e for e in sorted(exts & EXT_PC)[:3]))
    if {"COMMAND.COM", "IO.SYS", "MSDOS.SYS", "IBMBIO.COM"} & noms:
        pc += 2
        ip.append(_("fichiers système MS-DOS"))
    if atari >= 3 and atari > pc:
        return Identification(_("Atari ST"), "atarist", PROFILS_ATARI.get(len(d)), ".st", ia, fichiers, volume)
    if pc >= 2 and pc > atari:
        return Identification(_("PC (MS-DOS / Windows)"), "pc", PROFILS_PC.get(len(d)), ".img", ip, fichiers, volume)
    return Identification(_("Disquette FAT (PC ou Atari ST)"), None, PROFILS_PC.get(len(d)), ".img",
                          [_("système de fichiers FAT12")], fichiers, volume)

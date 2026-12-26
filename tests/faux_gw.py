#!/usr/bin/env python3
"""Faux outil « gw » pour tester GreasED sans matériel.

Il imite les messages de Greaseweazle v1.23. Le scénario se choisit avec la
variable d'environnement FAUX_GW_SCENARIO : « ok » (défaut), « noindex »,
« absent », « secteurs » (secteurs illisibles), « verify », « track0 » ou
« lecteur_b » (le lecteur ne répond qu'en B : branché sur le connecteur du milieu),
« firmware » (une nouvelle version du firmware est signalée), « pll » (archive où le réglage
--pll change le nombre de secteurs décodés : redécodage, 0.25).
"""
import os, re
import sys
import time

SCENARIO = os.environ.get("FAUX_GW_SCENARIO", "ok")
P = lambda *a: print(*a, file=sys.stderr, flush=True)  # gw écrit tout sur stderr
PAUSE = float(os.environ.get("FAUX_GW_PAUSE", "0.01"))
FICHIER_BROCHE2 = os.environ.get("FAUX_GW_BROCHE2", os.path.join(os.environ.get("TMPDIR", "/tmp"),
                                                                 "faux_gw_broche2"))


def _broche2():
    try:
        with open(FICHIER_BROCHE2) as f:
            return f.read().strip()
    except OSError:
        return ""


def fatal(msg):
    P("** FATAL ERROR:")
    P(msg)
    sys.exit(1)


def option(nom, defaut=None):
    if nom in sys.argv:
        return sys.argv[sys.argv.index(nom) + 1]
    return defaut


def grille(cyls, heads, n, manquants):
    """Grille secteur par secteur affichée par gw en fin de lecture (même mise en forme)."""
    P("Cyl-> " + "".join(str(c // 10) if c % 10 == 0 else " " for c in range(cyls)))
    P("H. S: " + "".join(str(c % 10) for c in range(cyls)))
    for h in range(heads):
        for sec in range(n):
            P("%d.%2d: " % (h, sec) + "".join("X" if (c, h, sec) in manquants else "." for c in range(cyls)))


def main():
    if len(sys.argv) < 2:
        P("Usage: gw [--time] [action] [-h] ...")
        return 1
    action = sys.argv[1]
    if "--help" in sys.argv:
        P(f"usage: gw {action} [options] file")
        if action == "read":
            sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            from greased.geometrie import GEOMETRIE_V123
            P("FORMAT options:")
            noms = sorted(GEOMETRIE_V123)
            for i in range(0, len(noms), 3):
                P("  " + "".join(f"{n:<28}" for n in noms[i:i + 3]))
        return 0
    if action == "info":
        P("Host Tools: 1.23")
        P("Device:")
        if SCENARIO == "absent":
            P("  Not found")
            return 0
        P("  Port:     /dev/ttyACM0")
        P("  Model:    Greaseweazle V4.1")
        P("  MCU:      AT32F403A, 216MHz, 224kB SRAM")
        P("  Firmware: 1.6")
        P("  Serial:   GW00A1B2C3D4E5F6")
        P("  USB:      Full Speed (12 Mbit/s), 128kB Buffer")
        if SCENARIO == "firmware":
            P("")
            P("*** New firmware version 1.7 is available")
        return 0
    if SCENARIO == "absent":
        fatal("Cannot find the Greaseweazle device")
    etat_pas = os.path.join(os.environ.get("TMPDIR", "/tmp"), "faux_gw_pas")
    if action == "delays":
        open(etat_pas, "w").write(option("--step", "0"))
    if action == "reset" and os.path.exists(etat_pas):
        os.remove(etat_pas)
    if action in ("seek", "read") and SCENARIO == "track0lent":
        pas = int(open(etat_pas).read()) if os.path.exists(etat_pas) else 0
        if pas < 12000:
            P("** FATAL ERROR:")
            P("Track0 signal absent after seek to cylinder 0")
            return 1
    if action in ("seek", "read") and SCENARIO == "track0b":
        P("** FATAL ERROR:")
        P("Track0 signal absent after seek to cylinder 0")
        P(' 1. Try "gw reset" to re-calibrate the drive-head position')
        P(" 2. If the error persists try slowing down seek operations")
        P('     eg. "gw delays --step 20000" for 20ms per step')
        return 1
    lecteurs = os.environ.get("FAUX_GW_LECTEURS", "A,B,0,1,2,3").split(",")
    # adresses que la carte ne gère pas (ex. : 3 sur une V4.1)
    if (option("--drive") or "A") in os.environ.get("FAUX_GW_INVALIDES", "").split(","):
        P("Command Failed: Motor: Invalid unit number")
        return 0
    if action in ("seek", "rpm", "read") and (option("--drive") or "A") not in lecteurs:
        P("Command Failed: Track 0 not found" if action == "seek" else "Command Failed: No Index")
        return 0
    if action == "read":
        fmt = option("--format")
        cyls, heads = (80, 2)
        P(f"Reading c=0-{cyls - 1}:h=0-{heads - 1} revs=2")
        if fmt:
            P("Format " + fmt)
        if SCENARIO == "noindex":
            P("Command Failed: No Index")
            return 0
        flux = "92519 flux in 400.12ms" if (fmt or "").endswith("720") else "165432 flux in 400.12ms"
        if SCENARIO == "vierge":            # disquette jamais formatée : presque aucun signal
            flux = "312 flux in 400.12ms"
        n = 9 if (fmt or "").endswith("720") else 18
        for c in range(cyls):
            for h in range(heads):
                time.sleep(PAUSE)
                if not fmt:
                    # « faible1 » : face 1 presque muette (surface usée ou tête sale)
                    P(f"T{c}.{h}: Raw Flux (" + ("9512 flux in 400.12ms" if SCENARIO == "faible1" and h == 1 else flux) + ")")
                elif SCENARIO == "secteurs" and c == 41:
                    P(f"T{c}.{h}: IBM MFM ({n-2}/{n} sectors) from Raw Flux ({flux})")
                    P(f"T{c}.{h}: Giving up: 2 sectors missing")
                else:
                    P(f"T{c}.{h}: IBM MFM ({n}/{n} sectors) from Raw Flux ({flux})")
        if fmt:
            manque = 4 if SCENARIO == "secteurs" else 0
            if SCENARIO == "bord":      # secteurs manquants regroupés au bord extérieur (pistes 0 à 3)
                manque = 5
                grille(cyls, heads, n, {(0, 1, 4), (1, 0, 4), (1, 1, 4), (2, 0, 4), (3, 0, 4)})
            else:
                grille(cyls, heads, n, {(41, 0, 3), (41, 0, 7), (41, 1, 3), (41, 1, 7)} if manque else set())
            P(f"Found {160 * n - manque} sectors of {160 * n} ({100 if not manque else 99}%)")
        source = os.environ.get("FAUX_GW_IMAGE")
        if SCENARIO == "doublepas" and not fmt:    # on note le pas utilisé, pour la conversion
            open(sys.argv[-1], "wb").write(b"PAS2" if "step=2" in (option("--tracks") or "") else b"PAS1")
            return 0
        open(sys.argv[-1], "wb").write(open(source, "rb").read() if source and fmt else b"\0" * 1024)
        return 0
    if action == "write" and SCENARIO == "protegee":
        P("Command Failed: Disk is Write Protected")
        return 0
    if action == "write":
        P("Writing c=0-79:h=0-1")
        for c in range(80):
            for h in range(2):
                time.sleep(PAUSE)
                P(f"T{c}.{h}: Writing Track (Flux: 200.0ms period, 200.1 ms total, Write all)")
                if SCENARIO == "verify" and c == 3:
                    for r in (1, 2, 3):
                        P(f"T{c}.{h}: Writing Track (Verify Failure: Retry #{r})")
                    fatal(f"Failed to verify Track {c}.{h}")
        # image de flux (.scp, .hfe…) : gw ne peut pas vérifier
        if sys.argv[-1].lower().endswith((".scp", ".hfe", ".raw")):
            P("No tracks verified (Reason: Verify unavailable)")
        else:
            P("All tracks verified")
        return 0
    if action == "convert":
        fmt = option("--format") or ""
        pistes = option("--tracks") or ""
        m = re.match(r"c=(\d+)-(\d+)", pistes)
        c0, c1 = (int(m.group(1)), int(m.group(2))) if m else (0, 39 if fmt == "ibm.360" else 79)
        # Formats « reconnus » par le faux gw : 9 secteurs par piste en MFM PC/Atari 720 Ko
        bon = fmt in ("", "ibm.720", "atarist.720")
        n = 9 if fmt.endswith("720") else 18
        P(f"Converting c={c0}-{c1}:h=0-1 -> c={c0}-{c1}:h=0-1")
        total_lus = total_att = 0
        grille_pll = {}
        pll = option("--pll") or ""
        for c in range(c0, c1 + 1):
            for h in range(2):
                lus = (n - 3 if SCENARIO == "secteurs" and (c, h) == (1, 1) else n) if bon else 0
                if SCENARIO in ("inconnu", "vierge"):     # aucun format ne décode
                    lus = 0
                if SCENARIO == "deuxfaces":             # face 0 Thomson 16×256, face 1 ancien contenu PC
                    if fmt in ("ibm.360", "ibm.720"):
                        n, lus = 9, (9 if h == 1 else 0)
                    elif fmt == "thomson.1s160":
                        if h == 1:
                            continue
                        n, lus = 16, 16
                    else:
                        lus = 0
                if SCENARIO == "uneface" and bon:       # face 0 muette (tête sale), face 1 parfaite
                    lus = n if h == 1 else 0
                if SCENARIO == "pc360":                 # PC 360 Ko : 40 pistes seulement
                    n = 9
                    lus = 9 if fmt in ("ibm.360", "ibm.720") and c < 40 else 0
                if SCENARIO == "moitie" and bon:        # un format décode à moitié : résultat incertain
                    lus = 5
                if SCENARIO == "doublepas":
                    # disquette PC 360 Ko (40 pistes) dans un lecteur 80 pistes : sans double pas, les
                    # cylindres impairs relisent la piste précédente (mauvais numéro) et ne passent pas
                    pas2 = open(sys.argv[-2], "rb").read(4) == b"PAS2"
                    lus = (9 if (pas2 or c % 2 == 0) else 0) if fmt == "ibm.360" else 0
                    n = 9 if fmt == "ibm.360" else n
                if SCENARIO == "pll" and bon:
                    # pistes 10 à 13 : 4 secteurs perdus avec les réglages de gw, 1 avec « period=1:phase=5 »,
                    # 2 avec le filtre ; la piste 20.0 n'est lue que par le réglage très souple
                    manque = 0
                    if 10 <= c <= 13 and h == 0:
                        manque = {"period=1:phase=5": 1}.get(pll, 2 if pll.startswith("lowpass") else 4)
                    if (c, h) == (20, 0):
                        manque = 0 if pll == "period=10:phase=80" else 3
                    lus = n - manque
                    grille_pll[(c, h)] = [k >= manque for k in range(n)]
                P(f"T{c}.{h}: IBM MFM ({lus}/{n} sectors) from Raw Flux (92519 flux in 400.12ms)")
                total_lus, total_att = total_lus + lus, total_att + n
        if grille_pll:
            P("Cyl-> " + "".join(str(c // 10) if c % 10 == 0 else " " for c in range(c0, c1 + 1)))
            P("H. S: " + "".join(str(c % 10) for c in range(c0, c1 + 1)))
            for h in range(2):
                for k in range(n):
                    P(f"{h}.{k:2d}: " + "".join("." if grille_pll.get((c, h), [True] * n)[k] else "X"
                                              for c in range(c0, c1 + 1)))
        if total_att and SCENARIO in ("pc360", "pll"):
            P(f"Found {total_lus} sectors of {total_att} ({100 * total_lus // total_att}%)")
        source = os.environ.get("FAUX_GW_IMAGE")
        if source and bon:
            open(sys.argv[-1], "wb").write(open(source, "rb").read())
        else:
            open(sys.argv[-1], "wb").write(b"\0" * 1024)
        return 0
    if action == "rpm":
        # lecteurs qui répondent mais dont le moteur ne tourne pas (ex. : A vu aussi en 2 sur une nappe de PC)
        if (option("--drive") or "A") in os.environ.get("FAUX_GW_IMMOBILES", "").split(","):
            P("Command Failed: No Index")
            return 0
        if SCENARIO == "noindex" or (SCENARIO == "lecteur_b" and option("--drive") == "A"):
            P("Command Failed: No Index")
            return 0
        import math
        for i in range(int(option("--nr", "1"))):
            time.sleep(PAUSE * 20)
            ecart = 5 * math.sin(i / 2) if SCENARIO == "fatigue" else 0.03 * math.sin(i)
            # vitesse propre à chaque adresse : FAUX_GW_RPM="A:300.2,B:359.5"
            vitesses = dict(x.split(":") for x in os.environ.get("FAUX_GW_RPM", "").split(",") if ":" in x)
            v = float(vitesses.get(option("--drive") or "A", 299.98)) + ecart
            # lecteurs à double vitesse : FAUX_GW_DOUBLE="B" → 300 si broche 2 haute, 360 sinon
            if (option("--drive") or "A") in os.environ.get("FAUX_GW_DOUBLE", "").split(","):
                v = (300.1 if _broche2() == "H" else 359.4) + ecart
            P(f"Rate: {v:.3f} rpm ; Period: {60000 / v:.3f} ms")
        if int(option("--nr", "1")) > 1:
            P("***")
            b = v - ecart
            for nom, x in (("FASTEST: ", b + .04), ("Ar.Mean: ", b + .01), ("Median:  ", b), ("SLOWEST: ", b - .03)):
                P(f"{nom} Rate: {x:.3f} rpm ; Period: {60000 / x:.3f} ms")
        return 0
    if action == "delays":
        return 0
    if action == "seek" and SCENARIO == "track0":
        P("Command Failed: Track 0 not found")
        return 0
    if action == "erase":
        P("Erasing c=0-81:h=0-1, revs=1")
        for c in range(82):
            for h in range(2):
                time.sleep(PAUSE)
                P(f"T{c}.{h}: Erasing Track")
        return 0
    if action == "clean":
        for p in range(int(option("--passes", "3"))):
            time.sleep(PAUSE * 20)
            P(f"Pass {p}: 9 0 19 10 29 20 39 30 ")
        return 0
    if action == "reset":
        if os.path.exists(FICHIER_BROCHE2):
            os.remove(FICHIER_BROCHE2)
        return 0
    if action == "seek":
        return 0
    if action == "pin" and len(sys.argv) > 2 and sys.argv[2] == "set":
        with open(FICHIER_BROCHE2, "w") as f:
            f.write(sys.argv[-1])
        P(f"Pin {sys.argv[-2]} is set " + ("High (5v)" if sys.argv[-1] == "H" else "Low (0v)"))
        return 0
    if action == "pin":
        # broche 28 = protection : basse (0 V) quand la disquette est protégée
        if SCENARIO == "vieuxfw":
            P("Command Failed: Invalid pin")
        else:
            P(f"Pin {sys.argv[-1]} is " + ("Low (0v)" if SCENARIO in ("protegee", "wp") else "High (5v)"))
        return 0
    if action == "update":
        P("Updating Greaseweazle V4.1 to version 1.6...")
        P("Done.")
        return 0
    P(f"Unknown action {action}")
    return 1


if __name__ == "__main__":
    sys.exit(main())

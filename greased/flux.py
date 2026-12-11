"""Lecture d'une archive .scp et mesure de la régularité du signal, face par face.

Un vrai enregistrement (MFM, FM, GCR) ne produit que des intervalles entre transitions proches de
multiples entiers d'une même « cellule » (2, 3, 4 × 2 µs en MFM double densité, par exemple). Une tête
qui ne lit rien produit du bruit : beaucoup de transitions (le compte seul ne les distingue pas d'un
signal, constaté sur un Tandon TM100-1 simple face : face 1 « remplie » de bruit), mais des intervalles
quelconques. On mesure donc la part des intervalles qui tombent près d'un multiple entier de la
meilleure cellule : proche de 100 % pour un enregistrement, autour de 30 à 40 % pour du bruit.
"""
import struct

BIN = 0.05            # largeur d'une case de l'histogramme, en µs
MAX_US = 12.0         # au-delà, ce n'est plus un intervalle de données ordinaire
TOLERANCE = 0.15      # écart admis au multiple entier, en fraction de cellule


def intervalles(chemin):
    """{(cylindre, face): [intervalles en µs]} pour toutes les pistes et tous les tours de l'archive."""
    with open(chemin, "rb") as f:
        d = f.read()
    if d[:3] != b"SCP" or len(d) < 16:
        raise ValueError("pas une archive .scp")
    tours, debut, fin, resolution = d[5], d[6], d[7], d[11]
    pas_ns = 25 * (resolution + 1)
    pistes = {}
    for t in range(debut, fin + 1):
        if 16 + 4 * t + 4 > len(d):
            break
        off = struct.unpack_from("<I", d, 16 + 4 * t)[0]
        if not off or d[off:off + 3] != b"TRK":
            continue
        liste = []
        for r in range(tours):
            _index, longueur, decalage = struct.unpack_from("<III", d, off + 4 + 12 * r)
            valeurs = struct.unpack_from(">%dH" % longueur, d, off + decalage)
            report = 0
            for v in valeurs:
                if v == 0:               # débordement : on ajoute 65536 au suivant
                    report += 65536
                    continue
                liste.append((report + v) * pas_ns / 1000.0)
                report = 0
        pistes[(t // 2, t % 2)] = liste
    return pistes


def regularite(liste):
    """Part (0 à 1) des intervalles proches d'un multiple entier de la meilleure cellule, ou None
    s'il y a trop peu d'intervalles pour conclure."""
    if len(liste) < 1000:
        return None
    nb = int(MAX_US / BIN) + 1
    hist = [0] * nb
    for i in liste:
        if i < MAX_US:
            hist[int(i / BIN)] += 1
    total = len(liste)
    meilleur = 0.0
    c = 0.9
    while c <= 4.5:
        dedans = 0
        for k, n in enumerate(hist):
            if n:
                x = (k + 0.5) * BIN / c
                if x >= 0.85 and abs(x - round(x)) <= TOLERANCE:
                    dedans += n
        meilleur = max(meilleur, dedans / total)
        c += 0.01
    return meilleur


def regularite_par_face(chemin):
    """{face: meilleure régularité parmi les pistes lues} — vide si l'archive est illisible.
    La meilleure et non la moyenne : une piste jamais écrite (piste 39 d'une disquette Apple II DOS 3.3, qui
    s'arrête à 34) n'est que du bruit et faisait passer une bonne tête pour « douteuse » (56 %, 11/12/2026).
    La question est « cette tête sait-elle lire un enregistrement ? »."""
    return analyser(chemin)[0]


def histogramme(liste, largeur=0.1, maximum=MAX_US):
    """Nombre d'intervalles par case de « largeur » µs, de 0 à « maximum » µs (pour le dessiner)."""
    nb = int(maximum / largeur)
    cases = [0] * nb
    for i in liste:
        k = int(i / largeur)
        if k < nb:
            cases[k] += 1
    return cases


def analyser(chemin):
    """(régularité par face, histogramme par face) en une seule lecture de l'archive ; ({}, {}) si illisible."""
    try:
        pistes = intervalles(chemin)
    except (OSError, ValueError, struct.error):
        return {}, {}
    regs, histos = {}, {}
    for (_c, h), liste in sorted(pistes.items()):
        r = regularite(liste)
        if r is not None:
            regs.setdefault(h, []).append(r)
        cases = histogramme(liste)
        if h in histos:
            histos[h] = [a + b for a, b in zip(histos[h], cases)]
        else:
            histos[h] = cases
    return {h: max(v) for h, v in regs.items() if v}, histos

"""Inventaire : tous les lecteurs de l'utilisateur, branchés ou non.

« Mes lecteurs » décrit ce qui est branché à chaque adresse (A, B, 0…) : un lecteur branché à la place d'un
autre le remplace. Le soir du 12/12/2026, neuf lecteurs sont passés par deux adresses et il n'en restait que
deux pour les étiquettes. L'inventaire garde chaque lecteur nommé, avec ses dernières mesures, quelle que soit
l'adresse. Il se remplit seul (lecteur nommé qui passe une vérification ou un bilan) et s'importe ou s'exporte
en JSON (sauvegarde, ou reprise d'une liste préparée).
"""
import datetime
import json

from .base_lecteurs import uniforme

CLE = "inventaire"
CHAMPS = ("format", "pistes", "faces", "rpm", "adresse", "bilan", "note", "ecritures", "lectures", "nb_lectures", "depuis_nettoyage",
          "nettoyage", "vitesses")
MESURES = ("rpm", "adresse", "bilan", "vitesses")      # ce que « Effacer ces mesures » retire (17/12/2026)


def lecteurs(config):
    """{nom: fiche} de l'inventaire (dictionnaire modifiable, enregistré dans les réglages)."""
    inv = config.get(CLE)
    if not isinstance(inv, dict):
        inv = config[CLE] = {}
    return inv


def noter(config, nom, **valeurs):
    """Ajoute ou met à jour un lecteur ; les valeurs vides ne remplacent pas ce qui est connu."""
    nom = uniforme(nom)
    if not nom:
        return None
    fiche = lecteurs(config).setdefault(nom, {})
    for cle in CHAMPS:
        v = valeurs.get(cle)
        if v in (None, "", {}):
            continue
        if cle in ("ecritures", "lectures") and isinstance(v, dict):
            fiche.setdefault(cle, {}).update(v)     # un format écrit n'efface pas les autres
        else:
            fiche[cle] = v
    fiche["maj"] = valeurs.get("maj") or datetime.date.today().isoformat()
    return fiche


def _lire(config, code):
    """Comme mes_lecteurs.lire, sans tkinter (nom, type, pistes, faces)."""
    fmt = str(config.get("format_lecteur", {}).get(code) or "").rstrip("r")
    pistes = str(config.get("pistes_lecteur", {}).get(code) or "").partition("@")[0]
    faces = str(config.get("faces_lecteur", {}).get(code) or "")
    faces = "1" if faces.startswith("1") else ("2" if faces.startswith("2") else "")
    return (str(config.get("nom_lecteur", {}).get(code) or ""), fmt if fmt in ("5", "35", "3") else "",
            pistes if pistes in ("40", "80") else "", faces)


def depuis_adresse(config, code, mesure=None):
    """Note dans l'inventaire le lecteur nommé à cette adresse, avec ce que GreasED en a mesuré."""
    nom, fmt, pistes, faces = _lire(config, code)
    if not nom:
        return None
    mesure = mesure or {}
    rpm = mesure.get("rpm") if mesure.get("etat") not in (None, "absent") else None
    fiche = noter(config, nom, format=fmt, pistes=pistes, faces=faces,
                  rpm=round(rpm, 1) if rpm else None, adresse=code, bilan=mesure.get("bilan"))
    if fiche is not None and rpm:
        # lecteur à double vitesse vérifiée : « 300/360 » sur la liste et l'étiquette, pas la vitesse du moment
        dv = config.get("double_vitesse", {}).get(code)
        if dv and dv.get("nom", "") == nom:
            fiche["vitesses"] = "300/360"
        else:
            fiche.pop("vitesses", None)
    return fiche


def effacer_mesures(config, nom):
    """Mesures prises sous ce nom par un autre lecteur (renommage, 17/12/2026) : on les retire, l'historique des
    lectures et des écritures reste. Le prochain bilan du vrai lecteur les remet."""
    fiche = lecteurs(config).get(nom)
    for cle in MESURES:
        (fiche or {}).pop(cle, None)


def noter_ecriture(config, code, profil, ok):
    """Résultat d'une écriture vérifiée, par format, pour le lecteur nommé à cette adresse : c'est ce qu'il a
    réellement réussi ou raté, pas une déduction de sa fiche (Mitsumi D359M3 : format Apple 800 Ko réussi,
    Sony MPF920 de 2008 et Panasonic JU-256A en échec, 13/12/2026). Sert aux étiquettes."""
    nom = _lire(config, code)[0]
    if not nom or not profil:
        return None
    # Une réussite prouve que le lecteur sait écrire ce format : un échec ensuite vient le plus souvent de la
    # disquette (3M HD fatiguée qui faisait échouer le Mitsumi en 1,44 Mo, 17/12/2026). On garde donc ✔, en
    # comptant l'échec ; un échec suivi d'une réussite passe à ✔.
    avant = (lecteurs(config).get(nom, {}).get("ecritures") or {}).get(profil) or {}
    r = {"ok": bool(ok) or bool(avant.get("ok")), "date": datetime.date.today().isoformat()}
    if not ok and avant.get("ok"):
        r["echecs"] = int(avant.get("echecs") or 0) + 1
        r["date"] = avant.get("date") or r["date"]          # date de la réussite
    elif avant.get("echecs") and ok:
        r["echecs"] = int(avant["echecs"])
    return noter(config, nom, adresse=code, ecritures={profil: r})


def noter_lecture(config, code, profil, trouves=None, attendus=None):
    """Résultat d'une lecture terminée pour le lecteur nommé à cette adresse (base de compatibilité, 0.25).
    Par format : dernier résultat (secteurs trouvés sur attendus), nombre de lectures et de lectures complètes.
    Toute lecture, même sans format (flux brut), compte dans « nb_lectures » du lecteur : c'est le compteur qui
    servira au rappel de nettoyage des têtes."""
    nom = _lire(config, code)[0]
    if not nom:
        return None
    fiche = lecteurs(config).setdefault(nom, {})
    fiche["nb_lectures"] = int(fiche.get("nb_lectures") or 0) + 1
    fiche["depuis_nettoyage"] = int(fiche.get("depuis_nettoyage") or 0) + 1
    if profil and attendus:
        par_format = fiche.setdefault("lectures", {})
        avant = par_format.get(profil) or {}
        complete = trouves is not None and trouves >= attendus
        par_format[profil] = {
            "ok": complete, "trouves": trouves, "attendus": attendus,
            "date": datetime.date.today().isoformat(),
            "nb": int(avant.get("nb") or 0) + 1,
            "completes": int(avant.get("completes") or 0) + (1 if complete else 0),
        }
    return noter(config, nom, adresse=code)


def noter_nettoyage(config, code):
    """Nettoyage des têtes terminé pour le lecteur nommé à cette adresse : le compteur repart de zéro."""
    nom = _lire(config, code)[0]
    if not nom:
        return None
    fiche = lecteurs(config).setdefault(nom, {})
    fiche["depuis_nettoyage"] = 0
    fiche["nettoyage"] = datetime.date.today().isoformat()
    return noter(config, nom, adresse=code)


def libelle_format(profil):
    """Nom court d'un format pour une étiquette : « Mac/IIGS 800 Ko », « PC 720 Ko », « Apple II »…"""
    from . import formats
    from . import langue
    from .langue import _f
    p = str(profil or "")
    if p == "mac.800":
        return _f("Mac/IIGS {0} Ko", 800)
    if p == "mac.400":
        return _f("Mac {0} Ko", 400)
    if p.startswith("apple2."):
        return "Apple II"
    if p.startswith("ibm."):
        octets = formats.octets_attendus(p)
        if octets:
            ko = octets // 1024
            if ko < 1000:
                return _f("PC {0} Ko", ko)
            return _f("PC {0} Mo", langue.nombre(ko / 1000, 2 if ko % 100 else 1))
    for debut, nom in (("amiga.", "Amiga"), ("atarist.", "Atari ST"), ("commodore.", "Commodore")):
        if p.startswith(debut):
            return nom
    return p


def changer_note(config, nom, texte):
    """Note libre sur un lecteur (provenance, réparation…) ; un texte vide l'efface."""
    fiche = lecteurs(config).setdefault(uniforme(nom), {})
    texte = " ".join(str(texte or "").split())
    if texte:
        fiche["note"] = texte
    else:
        fiche.pop("note", None)
    fiche["maj"] = datetime.date.today().isoformat()


def _fusionner(a, b):
    """Deux fiches du même lecteur : la plus riche l'emporte, l'autre complète ; rien d'acquis n'est perdu."""
    richesse = lambda f: (bool(f.get("bilan")), bool(f.get("note")), str(f.get("maj") or ""), len(f))
    a, b = sorted((a, b), key=richesse, reverse=True)
    f = dict(b, **{c: v for c, v in a.items() if v not in (None, "", {})})
    for cle in ("ecritures", "lectures"):
        par = {p: dict(r) for p, r in (b.get(cle) or {}).items()}
        for p, r in (a.get(cle) or {}).items():
            if p not in par or r.get("ok") or not par[p].get("ok"):
                par[p] = dict(r)                 # une réussite reste acquise
        if par:
            f[cle] = par
    for cle in ("nb_lectures", "depuis_nettoyage"):
        if a.get(cle) is not None or b.get(cle) is not None:
            f[cle] = int(a.get(cle) or 0) + int(b.get(cle) or 0)
    if a.get("note") and b.get("note") and a["note"] != b["note"]:
        f["note"] = a["note"] + " / " + b["note"]
    f["maj"] = max(str(a.get("maj") or ""), str(b.get("maj") or "")) or datetime.date.today().isoformat()
    return f


def uniformiser_noms(config):
    """Réglages d'avant le 18/12/2026 : met les marques en majuscules partout où un nom de lecteur est gardé, et
    réunit les doublons (« TANDON TM50-1 » et « Tandon TM50-1 »). Renvoie les noms réunis."""
    reunis, inv = [], {}
    for nom, fiche in lecteurs(config).items():
        u = uniforme(nom)
        fiche = fiche if isinstance(fiche, dict) else {}
        if u in inv:
            inv[u] = _fusionner(inv[u], fiche)
            reunis.append(u)
        else:
            inv[u] = fiche
    config[CLE] = inv
    noms = config.get("nom_lecteur") or {}
    for code in list(noms):
        noms[code] = uniforme(noms[code])
    if config.get("modeles_perso"):
        perso = {}
        for nom, fiche in config["modeles_perso"].items():
            perso[uniforme(nom)] = dict(perso.get(uniforme(nom)) or {}, **(fiche or {}))
        config["modeles_perso"] = perso
    if config.get("modeles_favoris"):
        config["modeles_favoris"] = list(dict.fromkeys(uniforme(n) for n in config["modeles_favoris"]))
    for cle in ("double_vitesse", "vitesse_fixe"):
        for r in (config.get(cle) or {}).values():
            if isinstance(r, dict) and r.get("nom"):
                r["nom"] = uniforme(r["nom"])
    ab = config.get("meme_lecteur_ab") or {}
    if ab.get("nom"):
        ab["nom"] = uniforme(ab["nom"])
    if ab.get("noms"):
        ab["noms"] = {c: uniforme(n) for c, n in ab["noms"].items()}
    return list(dict.fromkeys(reunis))


def retirer(config, nom):
    lecteurs(config).pop(nom, None)


def exporter(config, chemin):
    liste = [dict(fiche, nom=nom) for nom, fiche in sorted(lecteurs(config).items())]
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump({"greased_inventaire": 1, "lecteurs": liste}, f, ensure_ascii=False, indent=2)
    return len(liste)


def importer(config, chemin):
    """Ajoute les lecteurs du fichier ; un lecteur déjà connu est mis à jour seulement si le fichier est plus
    récent (date « maj »). Renvoie le nombre de lecteurs ajoutés ou mis à jour."""
    with open(chemin, encoding="utf-8") as f:
        donnees = json.load(f)
    liste = donnees.get("lecteurs") if isinstance(donnees, dict) else donnees
    if not isinstance(liste, list):
        raise ValueError("format")
    n = 0
    for fiche in liste:
        if not isinstance(fiche, dict) or not str(fiche.get("nom") or "").strip():
            continue
        connu = lecteurs(config).get(uniforme(fiche["nom"]))
        if connu and str(connu.get("maj") or "") > str(fiche.get("maj") or ""):
            continue
        noter(config, fiche["nom"], **{c: fiche.get(c) for c in CHAMPS + ("maj",)})
        n += 1
    return n


def suivre_double_vitesse(config, code, ancien, nouveau):
    """Nouveau nom à cette adresse : la double vitesse mesurée est oubliée. Garder le résultat quand le modèle
    restait le même (essai du 17/12/2026) l'a fait passer au premier TEAC FD-55GFR, branché à la place du second
    et renommé : même modèle, autre lecteur, réglé peut-être autrement. Le bilan et l'écriture la revérifient
    seuls (une dizaine de secondes) : l'oublier ne coûte presque rien, la garder à tort fausse la vitesse."""
    if ancien == nouveau:
        return
    for cle in ("double_vitesse", "vitesse_fixe"):
        dv = config.get(cle, {}).get(code)
        if dv and dv.get("nom", "") == ancien:
            config[cle].pop(code, None)

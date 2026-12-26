"""Tests sans matériel : python3 -m unittest discover -s tests"""
import os
import sys
import tempfile
import time
import unittest

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ["GREASED_LANGUE"] = "fr"   # les tests vérifient les textes français de référence
sys.path.insert(0, RACINE)

from greased import analyse, commandes, execution, formats  # noqa: E402

FAUX = os.path.join(RACINE, "tests", "faux_gw.py")
GW = [sys.executable, FAUX]


class TestCommandes(unittest.TestCase):

    def setUp(self):
        self.dossier = tempfile.mkdtemp()

    def test_lecture_simple(self):
        f = os.path.join(self.dossier, "pc.img")
        a = commandes.lire(["gw"], f, "A", "ibm.1440")
        self.assertEqual(a, ["gw", "read", "--drive", "A", "--format", "ibm.1440", f])

    def test_lecture_options_avancees(self):
        f = os.path.join(self.dossier, "c64.scp")
        a = commandes.lire(["gw"], f, "b", "", revs="5", retries="4", seek_retries="2",
                           cylindres="0-39", faces="0", pas="2", raw=False, device="COM3")
        self.assertEqual(a, ["gw", "read", "--device", "COM3", "--drive", "B", "--revs", "5",
                             "--retries", "4", "--seek-retries", "2",
                             "--tracks", "c=0-39:h=0:step=2", f])

    def test_profil_obligatoire_pour_img(self):
        with self.assertRaises(commandes.ErreurParametre):
            commandes.lire(["gw"], os.path.join(self.dossier, "x.img"), "A", "")

    def test_adf_sans_profil_accepte(self):
        a = commandes.lire(["gw"], os.path.join(self.dossier, "x.adf"), "0", "")
        self.assertNotIn("--format", a)

    def test_refus_injection(self):
        for mauvais in ("ibm.1440;rm -rf /", "--raw", "a b"):
            with self.assertRaises(commandes.ErreurParametre):
                commandes.lire(["gw"], os.path.join(self.dossier, "x.img"), "A", mauvais)
        with self.assertRaises(commandes.ErreurParametre):
            commandes.lire(["gw"], os.path.join(self.dossier, "x.scp::index=1"), "A", "")
        with self.assertRaises(commandes.ErreurParametre):
            commandes.lire(["gw"], os.path.join(self.dossier, "x.scp"), "A", "", device="--force")
        with self.assertRaises(commandes.ErreurParametre):
            commandes.lire(["gw"], os.path.join(self.dossier, "x.scp"), "Z", "")

    def test_extension_lecture_seule(self):
        with self.assertRaises(commandes.ErreurParametre):
            commandes.lire(["gw"], os.path.join(self.dossier, "x.ipf"), "A", "")

    def test_pistes_invalides(self):
        for c in ("0-", "80-10", "abc", "0-999"):
            with self.assertRaises(commandes.ErreurParametre):
                commandes.specification_pistes(c, "", None)

    def test_broche_protection(self):
        a = commandes.broche(["gw"], "B", 28)
        self.assertEqual(a, ["gw", "pin", "get", "--drive", "B", "28"])
        self.assertIs(analyse.niveau_broche("Pin 28 is Low (0v)"), False)
        self.assertIs(analyse.niveau_broche("Pin 28 is High (5v)"), True)
        self.assertIsNone(analyse.niveau_broche("Command Failed: Invalid pin"))

    def test_disquette_ou_lecteur(self):
        bon = "T0.0: Raw Flux (60000 flux in 200.00ms)\nT0.1: Raw Flux (60000 flux in 200.00ms)"
        use = "T0.0: Raw Flux (60000 flux in 200.00ms)\nT0.1: Raw Flux (6000 flux in 200.00ms)"
        self.assertEqual(analyse.comparer_surfaces(use, bon)[2], "disquette")
        self.assertEqual(analyse.comparer_surfaces(bon, use)[2], "lecteur")
        self.assertEqual(analyse.comparer_surfaces(bon, "")[2], "lecteur")
        self.assertIsNone(analyse.comparer_surfaces(bon, bon)[2])

    def test_remplissage_profil_perso(self):
        import tempfile
        from greased import profils_perso as pp
        with tempfile.NamedTemporaryFile("w", suffix=".cfg", delete=False) as f:
            f.write("disk bw14\ncyls = 40\nheads = 2\ntracks * ibm.mfm\nsecs = 18\nbps = 256\n"
                    "rate = 250\nend\nend\ndisk trop\ncyls = 80\nheads = 2\ntracks * ibm.mfm\n"
                    "secs = 11\nbps = 512\nrate = 250\nend\nend\n")
        p = pp.parametres(f.name, "bw14")
        self.assertEqual((p["secs"], p["bps"], p["rate"]), (18, 256, 250))
        self.assertLess(pp.remplissage(p), 97)                       # serré mais faisable
        self.assertGreater(pp.remplissage(pp.parametres(f.name, "trop")), 100)
        self.assertEqual(pp.remplissage({"codage": "ibm.mfm", "secs": 9, "bps": 512, "rate": 250}), 85)
        os.unlink(f.name)

    def test_ecriture_non_verifiee(self):
        t, n = analyse.traduire("No tracks verified (Reason: Verify unavailable)")
        self.assertEqual(n, "alerte")
        t, n = analyse.traduire("150 tracks verified; 10 tracks *not* verified (Reason: Verify unavailable)")
        self.assertIn("150", t)
        titres = [f["titre"] for f in analyse.diagnostiquer("No tracks verified (Reason: Verify unavailable)")]
        self.assertEqual(len(titres), 1)

    def test_controle_technique(self):
        from greased import bilan_lecteur as bl
        rpm = "\n".join(f"Rate: {v} rpm ; Period: 200.0 ms" for v in (300.1, 300.2, 300.1)) + \
              "\nMedian:   Rate: 300.100 rpm ; Period: 199.9 ms"
        self.assertEqual(bl.point_vitesse(rpm)["niveau"], "ok")
        lent = rpm.replace("300.", "289.")
        self.assertEqual(bl.point_vitesse(lent)["niveau"], "erreur")          # près de 4 % trop lent
        self.assertEqual(bl.point_vitesse("Command Failed: GetFluxStatus: No Index")["niveau"], "erreur")
        bon = "\n".join(f"T{c}.{h}: Raw Flux (50000 flux in 200.00ms)" for c in (0, 40, 79) for h in (0, 1))
        pts = [bl.point_reponse(True, ""), bl.point_vitesse(rpm), bl.point_course(True), bl.point_tetes(bon),
               bl.point_protection("Pin 28 is High (5v)")]
        self.assertEqual(bl.synthese(pts)[0], "ok")
        pts[3] = bl.point_tetes(bon.replace("T0.1: Raw Flux (50000", "T0.1: Raw Flux (3000")
                                   .replace("T40.1: Raw Flux (50000", "T40.1: Raw Flux (3000")
                                   .replace("T79.1: Raw Flux (50000", "T79.1: Raw Flux (3000"))
        self.assertEqual(bl.synthese(pts)[0], "erreur")
        self.assertIn("[PROBLÈME]", bl.texte_rapport(pts, "A", "03/12/2026"))

    def test_surveillance_signal(self):
        sv = analyse.SurveillanceSignal()
        alertes = [sv.ligne(f"T{c}.0: Raw Flux ({50000 if c < 10 else 5000} flux in 200.00ms)") for c in range(30)]
        self.assertEqual(sum(1 for a in alertes if a), 1)               # une seule alerte
        sv = analyse.SurveillanceSignal()
        self.assertFalse(any(sv.ligne(f"T{c}.0: Raw Flux (50000 flux in 200.00ms)") for c in range(30)))
        fiches = [f["titre"] for f in analyse.diagnostiquer("T0.0: Macintosh GCR (0/12 sectors) from Raw Flux")]
        self.assertTrue(any("Mac" in t for t in fiches))
        self.assertTrue(analyse.diagnostiquer("serial.serialutil.SerialException: ClearCommError failed"))

    def test_fiches_dsk_linux(self):
        t = lambda x: [f["titre"] for f in analyse.diagnostiquer(x)]
        self.assertTrue(t("EDSK: Track 39.0 is too long (102640 bits @ GAP3=82; 102640 bits @ GAP3=0)"))
        self.assertTrue(t("could not open port /dev/ttyACM0: [Errno 16] Device or resource busy"))
        self.assertTrue(t("T2.0: IBM: WARNING: Track is 103.20% too long"))

    def test_duplication(self):
        import tempfile
        from greased import duplication as d
        dossier = tempfile.mkdtemp()
        a, b = os.path.join(dossier, "a.st"), os.path.join(dossier, "b.st")
        donnees = bytearray(80 * 2 * 9 * 512)
        open(a, "wb").write(donnees)
        donnees[(41 * 2 + 1) * 9 * 512 + 5] = 1                      # piste 41, face 1 abîmée
        open(b, "wb").write(donnees)
        self.assertEqual(d.pistes_differentes(a, a, 80, 2), [])
        self.assertEqual(d.pistes_differentes(a, b, 80, 2), [(41, 1)])
        self.assertIsNone(d.pistes_differentes(a, b, 81, 2))          # géométrie incohérente
        self.assertTrue(d.comparaison_par_piste_possible(".st"))
        self.assertFalse(d.comparaison_par_piste_possible(".msa"))
        pts = [d.point_lecture("Found 1440 sectors of 1440"), d.point_destination(True, False),
               d.point_ecriture(True, ""), d.point_comparaison([], True)]
        self.assertEqual(d.synthese(pts)[0], "ok")
        pts[3] = d.point_comparaison([(41, 1)], True)
        self.assertEqual(d.synthese(pts)[0], "erreur")
        self.assertEqual(d.point_destination(True, True)["niveau"], "erreur")

    def test_archives_zip(self):
        import tempfile, zipfile
        from greased import archives
        dossier = tempfile.mkdtemp()
        z = os.path.join(dossier, "jeu.zip")
        with zipfile.ZipFile(z, "w") as f:
            f.writestr("Jeu (Disk 2).adf", b"2" * 10)
            f.writestr("Jeu (Disk 1).adf", b"1" * 10)
            f.writestr("lisezmoi.txt", b"texte")
            f.writestr("__MACOSX/._Jeu (Disk 1).adf", b"x")
            f.writestr("../../piege.st", b"p" * 4)
        self.assertTrue(archives.est_archive(z))
        noms = archives.images(z)
        self.assertEqual(noms, ["../../piege.st", "Jeu (Disk 1).adf", "Jeu (Disk 2).adf"])
        chemin = archives.extraire(z, "Jeu (Disk 1).adf")
        self.assertEqual(open(chemin, "rb").read(), b"1" * 10)
        piege = archives.extraire(z, "../../piege.st")              # reste dans le dossier temporaire
        self.assertEqual(os.path.basename(piege), "piege.st")
        self.assertTrue(os.path.dirname(piege).startswith(tempfile.gettempdir()))

    def test_face_b_hswap(self):
        # Acorn DFS / BBC : chaque face est un disque séparé, image simple face à la bonne taille.
        self.assertEqual(commandes.specification_pistes("", "hswap", None), "h=0:hswap")
        # double pas : jamais au-delà de la dernière piste physique du lecteur (la tête taperait en butée)
        self.assertEqual(commandes.specification_pistes("", "", "2"), "c=0-40:step=2")
        self.assertEqual(commandes.specification_pistes("0-34", "0-1", "2"), "c=0-34:h=0-1:step=2")
        with self.assertRaises(commandes.ErreurParametre):
            commandes.specification_pistes("0-79", "", "2")
        a = commandes.lire(["gw"], os.path.join(self.dossier, "b.adm"), "A", "acorn.adfs.320",
                           cylindres="", faces="hswap")
        self.assertIn("--tracks", a)
        self.assertEqual(a[a.index("--tracks") + 1], "h=0:hswap")
        self.assertEqual(analyse.plage_pistes("Reading c=0-79:h=0:hswap revs=3"), (79, [0]))

    def test_profils_perso(self):
        from greased import profils_perso, machines
        sous = os.path.join(self.dossier, "sous.cfg")
        with open(sous, "w") as f:
            f.write("disk b\n  cyls = 40\nend\n")
        defs = os.path.join(self.dossier, "perso.cfg")
        with open(defs, "w") as f:
            f.write("# essai\ndisk rx50\n  cyls = 80\nend\nimport dec. \"sous.cfg\"\n")
        self.assertEqual(profils_perso.noms(defs), ["rx50", "dec.b"])
        machines.definir_profils_perso(["rx50"], defs)
        try:
            self.assertEqual(machines.famille_de("perso:rx50"), machines.PERSO)
            commandes.FICHIER_PROFILS_PERSO = defs
            a = commandes.lire(["gw"], os.path.join(self.dossier, "r.img"), "A", "perso:rx50")
            self.assertEqual(a[a.index("--diskdefs") + 1], defs)
            self.assertEqual(a[a.index("--format") + 1], "rx50")
            # un profil officiel n'emporte jamais le fichier personnel
            a = commandes.lire(["gw"], os.path.join(self.dossier, "r.img"), "A", "ibm.800")
            self.assertNotIn("--diskdefs", a)
            commandes.FICHIER_PROFILS_PERSO = None
            with self.assertRaises(commandes.ErreurParametre):
                commandes.lire(["gw"], os.path.join(self.dossier, "r.img"), "A", "perso:rx50")
        finally:
            commandes.FICHIER_PROFILS_PERSO = None
            machines.definir_profils_perso([])
        self.assertNotIn(machines.PERSO, [f[0] for f in machines.FAMILLES])

    def test_index_simule(self):
        a = commandes.lire(["gw"], os.path.join(self.dossier, "f.scp"), "A", "", fake_index="300rpm")
        self.assertEqual(a[a.index("--fake-index") + 1], "300rpm")
        f = os.path.join(self.dossier, "f.d64")
        open(f, "wb").close()
        a = commandes.ecrire(["gw"], f, "A", "", fake_index="360RPM")
        self.assertEqual(a[a.index("--fake-index") + 1], "360rpm")
        with self.assertRaises(commandes.ErreurParametre):
            commandes.lire(["gw"], os.path.join(self.dossier, "f.scp"), "A", "", fake_index="vite; rm")
        # fiche « face B » seulement si l'index était simulé
        titres = lambda t: [x["titre"] for x in analyse.diagnostiquer(t)]
        self.assertTrue(any("Face B" in x for x in titres("Failed to verify Track 0.0\ngw write --fake-index 300rpm")))
        self.assertFalse(any("Face B" in x for x in titres("Failed to verify Track 0.0")))

    def test_image_auto_format(self):
        # .dim indique lui-même son format : pas de profil obligatoire pour l'écrire
        self.assertFalse(formats.profil_requis(".dim"))
        f = os.path.join(self.dossier, "jeu.dim")
        open(f, "wb").close()
        a = commandes.ecrire(["gw"], f, "A", "")
        self.assertNotIn("--format", a)

    def test_ecriture_sans_profil(self):
        # .d88 / .imd décrivent chaque piste : gw les écrit sans --format ; pour les créer, un profil reste requis
        for ext in (".d88", ".imd", ".td0"):
            self.assertFalse(formats.profil_requis_ecriture(ext))
            f = os.path.join(self.dossier, "jeu" + ext)
            open(f, "wb").close()
            self.assertNotIn("--format", commandes.ecrire(["gw"], f, "A", ""))
        self.assertTrue(formats.profil_requis(".imd"))
        self.assertTrue(formats.profil_requis_ecriture(".img"))

    def test_grille_secteurs_reelle(self):
        # Disquette Cubase (Atari ST) : 6 secteurs manquants, un par piste sur les premières pistes
        from greased import rapport
        dossier = os.path.join(os.path.dirname(os.path.abspath(__file__)), "donnees")
        with open(os.path.join(dossier, "sortie_reelle_atarist720.txt"), encoding="utf-8") as f:
            g = analyse.grille_secteurs(f.read())
        self.assertEqual(len(g), 160)
        self.assertTrue(all(len(v) == 9 for v in g.values()))
        manques = {k: [i + 1 for i, ok in enumerate(v) if not ok] for k, v in g.items() if not all(v)}
        self.assertEqual(manques[(0, 1)], [6])
        self.assertEqual(sum(len(v) for v in manques.values()), 6)
        lignes = rapport.secteurs_manquants(g)
        self.assertEqual(len(lignes), 6)
        self.assertIn("6", lignes[0])
        self.assertEqual(analyse.grille_secteurs("T0.0: Raw Flux (1 flux in 200ms)"), {})

    def test_grille_secteurs_variable(self):
        # Nombre de secteurs variable (type Commodore) et cylindres non contigus (pas de 2)
        texte = "\n".join(["Cyl-> 0 1", "H. S: 0202", "0. 0: ....", "0. 1: ..X.", "0. 2: .. ."])
        g = analyse.grille_secteurs(texte)
        self.assertEqual(g[(0, 0)], [True, True, True])
        self.assertEqual(g[(12, 0)], [True, True, True])
        self.assertEqual(g[(10, 0)], [True, False])
        self.assertEqual(sorted(g), [(0, 0), (2, 0), (10, 0), (12, 0)])

    def test_serie_ecriture(self):
        from greased import serie
        s = serie.SerieEcriture(["/x/a.d88", "/x/b.d88", "/x/c.d88"])
        self.assertEqual((s.numero(), os.path.basename(s.courant())), (1, "a.d88"))
        s.noter(serie.OK)
        self.assertTrue(s.avancer())
        s.noter(serie.ECHEC)              # vérification ratée…
        s.noter(serie.OK)                 # … réussie au second essai
        self.assertEqual(s.essais[1], 2)
        self.assertTrue(s.avancer())
        s.noter(serie.PROTEGEE)
        self.assertFalse(s.avancer())     # plus d'image : fin de série
        self.assertTrue(s.terminee())
        self.assertEqual([os.path.basename(f) for f in s.a_refaire()], ["c.d88"])
        self.assertIn("2", s.bilan().splitlines()[0])
        # une image passée sans essai est notée à refaire
        s2 = serie.SerieEcriture(["a", "b"])
        s2.avancer()
        self.assertEqual(s2.a_refaire(), ["a"])

    def test_ecriture(self):
        f = os.path.join(self.dossier, "a.adf")
        open(f, "wb").close()
        a = commandes.ecrire(["gw"], f, "A", "", pre_erase=True, retries="5")
        self.assertEqual(a, ["gw", "write", "--drive", "A", "--retries", "5", "--pre-erase", f])
        with self.assertRaises(commandes.ErreurParametre):
            commandes.ecrire(["gw"], os.path.join(self.dossier, "absent.adf"), "A", "")

    def test_conversion(self):
        src = os.path.join(self.dossier, "a.scp")
        open(src, "wb").close()
        dst = os.path.join(self.dossier, "a.img")
        with self.assertRaises(commandes.ErreurParametre):
            commandes.convertir(["gw"], src, dst, "")
        a = commandes.convertir(["gw"], src, dst, "ibm.720")
        self.assertEqual(a, ["gw", "convert", "--format", "ibm.720", src, dst])

    def test_secteurs_materiels(self):
        f = os.path.join(self.dossier, "ns.scp")
        a = commandes.lire(["gw"], f, "0", "northstar.mfm.ds", hard_sectors=True)
        self.assertEqual(a[-2:], ["--hard-sectors", f])
        self.assertTrue(commandes.secteurs_materiels("micropolis.48tpi.ss"))
        self.assertFalse(commandes.secteurs_materiels("ibm.1440"))

    def test_effacer_nettoyer(self):
        self.assertEqual(commandes.effacer(["gw"], "A"), ["gw", "erase", "--drive", "A"])
        self.assertEqual(commandes.effacer(["gw"], "B", hfreq=True), ["gw", "erase", "--drive", "B", "--hfreq"])
        self.assertEqual(commandes.nettoyer(["gw"], "A", passes="3"),
                         ["gw", "clean", "--drive", "A", "--passes", "3"])
        with self.assertRaises(commandes.ErreurParametre):
            commandes.nettoyer(["gw"], "A", passes="99")

    def test_mise_a_jour(self):
        self.assertEqual(commandes.mise_a_jour(["gw"]), ["gw", "update"])
        self.assertEqual(commandes.mise_a_jour(["gw"], tag="v1.6", force=True),
                         ["gw", "update", "--tag", "v1.6", "--force"])


class TestAnalyse(unittest.TestCase):

    def test_compter(self):
        self.assertEqual(analyse.compter_pistes("c=0-79:h=0-1"), 160)
        self.assertEqual(analyse.compter_pistes("c=0-39:h=0"), 40)
        self.assertEqual(analyse.compter_pistes("c=0-7,9-12:h=0-1"), 24)

    def test_progression(self):
        p = analyse.Progression()
        p.lire_ligne("Reading c=0-79:h=0-1 revs=3")
        for c in range(40):
            p.lire_ligne(f"T{c}.0: IBM MFM (18/18 sectors) from Raw Flux (1 flux in 2ms)")
            p.lire_ligne(f"T{c}.1: IBM MFM (18/18 sectors) from Raw Flux (1 flux in 2ms)")
        self.assertAlmostEqual(p.fraction, 0.5)

    def test_traductions(self):
        t = analyse.traduire("T3.1: IBM MFM (17/18 sectors) from Raw Flux (1 flux in 2ms) (Retry #0.2)")
        self.assertEqual(t[1], "alerte")
        self.assertIn("17/18 secteurs", t[0])
        self.assertEqual(analyse.traduire("Command Failed: No Index")[1], "erreur")
        self.assertIn("vérification", analyse.traduire("T3.0: Writing Track (Verify Failure: Retry #1)")[0])

    def test_diagnostic(self):
        titres = [f["titre"] for f in analyse.diagnostiquer("Command Failed: Track 0 not found")]
        self.assertTrue(any("Track 0" in t for t in titres))
        self.assertTrue(analyse.echec_detecte("Command Failed: No Index"))
        self.assertFalse(analyse.echec_detecte("All tracks verified"))
        self.assertFalse(analyse.echec_detecte("T41.0: Giving up: 2 sectors missing"))
        self.assertEqual(analyse.secteurs_illisibles("Found 2876 sectors of 2880 (99%)"), (4, 2880))
        self.assertIsNone(analyse.secteurs_illisibles("Found 2880 sectors of 2880 (100%)"))

    def test_effacement_traduit(self):
        p = analyse.Progression()
        p.lire_ligne("Erasing c=0-81:h=0-1, revs=1")
        self.assertEqual(p.total, 164)
        self.assertIn("Effacement", analyse.traduire("Erasing c=0-81:h=0-1, revs=1")[0])
        self.assertIn("nettoyage", analyse.traduire("Pass 0: 9 0 19 10 ")[0])

    def test_carte_pistes(self):
        self.assertEqual(analyse.plage_pistes("Reading c=0-79:h=0-1 revs=3"), (79, [0, 1]))
        self.assertEqual(analyse.plage_pistes("Writing c=0-39:h=0"), (39, [0]))
        self.assertEqual(analyse.plage_pistes("Erasing c=0-81:h=0-1, revs=1"), (81, [0, 1]))
        self.assertEqual(analyse.etat_piste("T3.1: IBM MFM (18/18 sectors) from Raw Flux (1 flux in 2ms)"),
                         (3, 1, "ok"))
        self.assertEqual(analyse.etat_piste("T41.0: IBM MFM (16/18 sectors) from Raw Flux (1 flux in 2ms)"),
                         (41, 0, "partiel"))
        self.assertEqual(analyse.etat_piste("T41.0: Giving up: 2 sectors missing"), (41, 0, "incomplet"))
        self.assertEqual(analyse.etat_piste("T5.0: Writing Track (Flux: 200.0ms period)"), (5, 0, "fait"))
        self.assertEqual(analyse.etat_piste("Failed to verify Track 3.0"), (3, 0, "echec"))
        self.assertIsNone(analyse.etat_piste("Format ibm.1440"))

    def test_vitesse(self):
        sortie = ("Rate: 299.980 rpm ; Period: 200.013 ms\n***\n"
                  "Median:   Rate: 299.980 rpm ; Period: 200.013 ms\n")
        self.assertAlmostEqual(analyse.vitesse_mediane(sortie), 299.98)
        self.assertEqual(analyse.verdict_vitesse(299.98)[0], "ok")
        self.assertEqual(analyse.verdict_vitesse(359.0)[0], "ok")
        self.assertEqual(analyse.verdict_vitesse(280.0)[0], "alerte")
        self.assertIn("tours/min", analyse.traduire("Rate: 299.980 rpm ; Period: 200.013 ms")[0])
        self.assertIn("Médiane", analyse.traduire("Median:   Rate: 299.980 rpm ; Period: 200.013 ms")[0])

    def test_info(self):
        lignes, absent = analyse.analyser_info("Host Tools: 1.23\nDevice:\n  Firmware: 1.6\n")
        self.assertIn(("Firmware", "1.6"), lignes)
        self.assertFalse(absent)

    def test_profils(self):
        self.assertEqual(formats.geometrie("ibm.1440"), (80, 2))
        self.assertTrue(formats.profil_requis(".img"))
        self.assertFalse(formats.profil_requis(".scp"))


class TestMachines(unittest.TestCase):

    def test_profils_existent(self):
        from greased import geometrie, machines
        for fid, nom, entrees in machines.FAMILLES:
            for e in entrees:
                self.assertTrue(e[0] == "" or e[0] in geometrie.GEOMETRIE_V123, e[0])
                self.assertTrue(e[5] in formats.EXTENSIONS, e[5])

    def test_organisation(self):
        self.assertIn("18 secteurs de 512 octets", formats.organisation("ibm.1440"))
        self.assertIn("1 440 Ko", formats.organisation("ibm.1440"))
        self.assertIn("17 à 21 secteurs", formats.organisation("commodore.1541"))

    def test_famille(self):
        from greased import machines
        self.assertEqual(machines.famille_de("atarist.360"), "atarist")
        self.assertEqual(machines.famille_de("northstar.fm.ss"), "s100")
        self.assertEqual(machines.famille_de("ibm.1680"), machines.TOUS)
        self.assertEqual(machines.famille_de("ibm.1440"), "pc")
        self.assertEqual(machines.extension_conseillee("commodore.1541"), ".d64")


class TestSortieReelle(unittest.TestCase):
    """Sorties réelles de Greaseweazle 1.23 (V4.1, firmware 1.6), relevées lors des premiers tests."""

    def _lire(self, nom):
        with open(os.path.join(RACINE, "tests", "donnees", nom), encoding="utf-8") as f:
            return f.read()

    def test_atarist_protection(self):
        sortie = self._lire("sortie_reelle_atarist720.txt")
        suivi = analyse.SuiviPistes()
        p = analyse.Progression()
        for l in sortie.splitlines():
            suivi.lire_ligne(l)
            p.lire_ligne(l)
        self.assertEqual(p.total, 160)
        self.assertEqual(suivi.compte()["ok"], 154)
        self.assertEqual(suivi.compte()["incomplet"], 6)
        self.assertEqual(analyse.secteurs_illisibles(sortie), (6, 1440))
        self.assertIn("protection", analyse.motif_regulier(sortie))
        self.assertFalse(analyse.echec_detecte(sortie))

    def test_track0_absent_reel(self):
        sortie = ("** FATAL ERROR:\nTrack0 signal absent after seek to cylinder 0\n"
                  ' 1. Try "gw reset" to re-calibrate the drive-head position\n'
                  " 2. If the error persists try slowing down seek operations\n"
                  '     eg. "gw delays --step 20000" for 20ms per step\n')
        self.assertTrue(analyse.echec_detecte(sortie))
        traduits = [analyse.traduire(l) for l in sortie.splitlines()]
        self.assertIn("capteur de piste 0", traduits[1][0])
        self.assertIsNone(traduits[4])
        self.assertTrue(any("piste 0" in f["titre"] for f in analyse.diagnostiquer(sortie)))
        self.assertEqual(commandes.delais(["gw"], 20000), ["gw", "delays", "--step", "20000"])

    def test_outils_depannage(self):
        rpm = "\n".join(f"Rate: {v} rpm ; Period: 200.0 ms" for v in (300.1, 300.3, 299.9, 300.2))
        niveau, texte = analyse.verdict_stabilite(rpm)
        self.assertEqual(niveau, "ok")
        self.assertIn("299,9", texte)
        self.assertEqual(analyse.verdict_stabilite("Rate: 290.0 rpm\nRate: 300.0 rpm")[0], "erreur")
        surface = "\n".join(f"T{c}.{h}: Raw Flux ({n} flux in 200.00ms)"
                             for c in (0, 40, 79) for h, n in ((0, 44000), (1, 3000)))
        niveau, texte = analyse.verdict_surface(surface)
        self.assertEqual(niveau, "erreur")
        self.assertIn("tête du haut", texte)
        self.assertTrue(texte.startswith("✖"))          # la conclusion vient en premier
        self.assertIn("encrassée", texte)
        self.assertEqual(analyse.verdict_surface(surface.replace("3000", "43000"))[0], "ok")
        self.assertEqual(commandes.seek(["gw"], "A", 79), ["gw", "seek", "--drive", "A", "79"])

    def test_trois_pouces(self):
        sortie = self._lire("sortie_reelle_flux.txt")
        sup = analyse.support(sortie, rpm=300.0, famille="cpc")
        self.assertEqual((sup["densite"], sup["taille"]), ("DD", "3"))
        self.assertIn('3"', analyse.texte_support(sup))
        quarante = "Reading c=0-39:h=0 revs=2\n" + "\n".join(
            f"T{c}.0: IBM MFM (9/9 sectors) from Raw Flux (80000 flux in 400.00ms)" for c in range(40))
        self.assertEqual(analyse.support(quarante, rpm=300.0)["taille"], "5¼ ou 3")
        self.assertEqual(analyse.support(quarante, rpm=360.0)["taille"], "5¼")

    def test_atarist_relecture_avec_trou(self):
        """Deuxième lecture réelle : une piste de la zone a été récupérée (T2.1)."""
        sortie = self._lire("sortie_reelle_atarist720_relecture.txt")
        self.assertEqual(analyse.secteurs_illisibles(sortie), (5, 1440))
        self.assertIn("regroupés", analyse.motif_regulier(sortie))
        sup = analyse.support(sortie, rpm=300.0)
        self.assertEqual((sup["densite"], sup["taille"]), ("DD", "3½"))
        self.assertNotIn("(", sup["raison"])

    def test_flux_brut(self):
        sortie = self._lire("sortie_reelle_flux.txt")
        suivi = analyse.SuiviPistes()
        p = analyse.Progression()
        for l in sortie.splitlines():
            suivi.lire_ligne(l)
            p.lire_ligne(l)
        self.assertEqual(p.total, 164)
        self.assertEqual(suivi.compte()["ok"], 164)
        self.assertIsNone(analyse.secteurs_illisibles(sortie))
        self.assertIsNone(analyse.motif_regulier(sortie))

    def test_pas_de_motif_si_dispersé(self):
        sortie = "\n".join(f"T{c}.0: IBM MFM (9/9 sectors) from Raw Flux (1 flux in 2ms)" for c in range(80))
        sortie += "\nT5.0: Giving up: 1 sectors missing\nT40.1: Giving up: 3 sectors missing\nT70.0: Giving up: 1 sectors missing"
        self.assertIsNone(analyse.motif_regulier(sortie))


def _image_fat12(debut, oem, fichiers, taille=737280, spt=9):
    """Image FAT12 minimale : secteur de démarrage + racine avec les fichiers donnés."""
    import struct
    d = bytearray(taille)
    d[0:3] = debut
    d[3:11] = oem
    struct.pack_into("<HBHBHHBHHH", d, 11, 512, 2, 1, 2, 112, taille // 512, 0xF9, 3, spt, 2)
    racine = (1 + 2 * 3) * 512
    for i, (nom, dossier) in enumerate(fichiers):
        base, _, ext = nom.partition(".")
        e = racine + i * 32
        d[e:e + 11] = (base.ljust(8) + ext.ljust(3)).encode("ascii")
        d[e + 11] = 0x10 if dossier else 0x20
        struct.pack_into("<I", d, e + 28, 0 if dossier else 1234)
    return bytes(d)


class TestIdentification(unittest.TestCase):

    def _ecrire(self, nom, contenu):
        f = os.path.join(tempfile.mkdtemp(), nom)
        with open(f, "wb") as h:
            h.write(contenu)
        return f

    def test_atari(self):
        from greased import identification as I
        f = self._ecrire("a.st", _image_fat12(b"\x60\x38\x00", b"\x00" * 5 + b"\x85\xed\x55",
                                              [("JEU.PRG", False), ("AUTO", True)]))
        r = I.identifier(f)
        self.assertEqual(r.systeme, "Atari ST")
        self.assertEqual((r.profil, r.extension), ("atarist.720", ".st"))
        self.assertIn("AUTO/", r.liste_fichiers())

    def test_pc(self):
        from greased import identification as I
        f = self._ecrire("p.img", _image_fat12(b"\xeb\x3c\x90", b"MSDOS5.0", [("COMMAND.COM", False)],
                                               taille=1474560, spt=18))
        r = I.identifier(f)
        self.assertTrue(r.systeme.startswith("PC"))
        self.assertEqual(r.profil, "ibm.1440")

    def test_amiga(self):
        import struct
        from greased import identification as I
        d = bytearray(901120)
        d[0:4] = b"DOS\x01"
        racine = 880 * 512
        struct.pack_into(">I", d, racine, 2)
        struct.pack_into(">i", d, racine + 508, 1)
        d[racine + 432] = 8
        d[racine + 433:racine + 441] = b"Workbench"[:8]
        struct.pack_into(">I", d, racine + 24, 881)
        e = 881 * 512
        d[e + 432] = 1
        d[e + 433:e + 434] = b"C"
        struct.pack_into(">i", d, e + 508, 2)
        r = I.identifier(self._ecrire("w.adf", bytes(d)))
        self.assertEqual(r.systeme, "Amiga")
        self.assertEqual(r.volume, "Workbenc")
        self.assertEqual(r.fichiers, [("C", None)])

    def test_inconnu(self):
        from greased import identification as I
        self.assertIsNone(I.identifier(self._ecrire("x.img", bytes(737280))))


class TestRapport(unittest.TestCase):

    def test_empreintes(self):
        from greased import rapport
        f = os.path.join(tempfile.mkdtemp(), "a.img")
        with open(f, "wb") as h:
            h.write(b"GreasED")
        e = rapport.empreintes(f)
        self.assertEqual(e["taille"], 7)
        import hashlib
        self.assertEqual(e["sha1"], hashlib.sha1(b"GreasED").hexdigest())
        self.assertEqual(len(e["crc32"]), 8)
        self.assertIsNone(rapport.empreintes("/inexistant"))

    def test_carte_et_texte(self):
        from greased import rapport
        etats = {(0, 0): "ok", (0, 1): "ok", (1, 0): "incomplet", (2, 1): "echec"}
        lignes = rapport.carte_texte(etats, (3, [0, 1]))
        self.assertTrue(any(l.startswith("  Face 0 :  .?--") for l in lignes))
        self.assertTrue(any(l.startswith("  Face 1 :  .-X-") for l in lignes))
        texte = rapport.rediger([("Lecteur", "A")], ["/inexistant.img"], etats, (3, [0, 1]),
                                ["gw read --drive A x.img"], "Reading c=0-3:h=0-1 revs=2")
        self.assertIn("Lecteur : A", texte)
        self.assertIn("empreintes non calculées", texte)


class TestInterface(unittest.TestCase):
    """Nécessite un affichage (ignoré sinon)."""

    def test_page_suit_la_largeur(self):
        try:
            import tkinter as tk
            racine = tk.Tk()
        except Exception:
            self.skipTest("pas d'affichage disponible")
        from greased import interface
        try:
            cadre = interface.CadreDefilant(racine)
            cadre.pack(fill="both", expand=True)
            racine.geometry("500x300")
            racine.update()
            racine.geometry("900x400")
            racine.update()
            self.assertGreater(cadre.interieur.winfo_width(), 800)
        finally:
            racine.destroy()


class TestExecution(unittest.TestCase):

    def _executer(self, args, scenario="ok"):
        os.environ["FAUX_GW_SCENARIO"] = scenario
        ex = execution.Execution(args)
        ex.demarrer()
        lignes, code = [], None
        debut = time.time()
        while code is None and time.time() - debut < 30:
            genre, val = ex.file.get(timeout=30)
            if genre == "ligne":
                lignes.append(val)
            elif genre == "fin":
                code = val
        return lignes, code

    def test_lecture_complete(self):
        f = os.path.join(tempfile.mkdtemp(), "d.img")
        lignes, code = self._executer(commandes.lire(GW, f, "A", "ibm.1440"))
        self.assertEqual(code, 0)
        self.assertTrue(lignes[0].startswith("Reading"))
        self.assertTrue(os.path.exists(f))

    def test_echec_no_index(self):
        f = os.path.join(tempfile.mkdtemp(), "d.scp")
        lignes, code = self._executer(commandes.lire(GW, f, "A", ""), "noindex")
        self.assertEqual(code, 0)  # gw renvoie 0 ici : l'échec se lit dans la sortie
        self.assertTrue(analyse.echec_detecte("\n".join(lignes)))

    def test_profils_depuis_aide(self):
        self.assertIn("ibm.1440", execution.lister_profils(GW))
        self.assertEqual(execution.lire_version(GW)[0], "1.23")
        self.assertIsNone(execution.lire_version(["/inexistant/gw"])[0])

    def test_gw_introuvable(self):
        prefixe, msg = execution.trouver_gw("/chemin/inexistant/gw")
        self.assertIsNone(prefixe)
        self.assertIn("Sélectionnez", msg)

    def test_gw_exe_incomplet(self):
        d = tempfile.mkdtemp()
        seul = os.path.join(d, "gw.exe")
        open(seul, "wb").close()
        self.assertTrue(execution.gw_exe_incomplet(seul))
        open(os.path.join(d, "python311.dll"), "wb").close()
        os.mkdir(os.path.join(d, "lib"))
        self.assertFalse(execution.gw_exe_incomplet(seul))
        self.assertIn("DLL", execution.expliquer_code(-1073741515))

    def test_lancement_impossible(self):
        lignes, code = self._executer(["/chemin/inexistant/gw", "info"])
        self.assertEqual(code, -1)



class TestMisesAJour(unittest.TestCase):
    def test_comparaison_des_versions(self):
        from greased import mises_a_jour as m
        self.assertEqual(m.numeros("v0.22.0"), (0, 22))
        self.assertEqual(m.numeros("1.23+dirty"), (1, 23))
        self.assertIsNone(m.numeros("latest"))
        self.assertTrue(m.plus_recente("v0.22.1", "0.22.0"))
        self.assertTrue(m.plus_recente("0.100", "0.99.9"))
        self.assertFalse(m.plus_recente("v0.22.0", "0.22"))
        self.assertFalse(m.plus_recente("1.23", "1.24"))
        self.assertFalse(m.plus_recente("abc", "1.0"))

    def test_lecture_de_la_reponse_github(self):
        from greased import mises_a_jour as m
        r = m.lire_release({"tag_name": "v0.23.0", "html_url": "https://x/r", "body": "## Nouveautés\n- **A**"})
        self.assertEqual((r["version"], r["page"]), ("0.23.0", "https://x/r"))
        self.assertIsNone(m.lire_release({"tag_name": "v0.23.0", "prerelease": True}))
        self.assertIsNone(m.lire_release({"message": "Not Found"}))
        self.assertIsNone(m.lire_release(None))
        self.assertEqual(m.resume_notes("## Titre\n\n![img](x.png)\n- **Gras** [lien](http://a)"), "Titre\n\n- Gras lien")

    def test_reseau_absent_sans_erreur(self):
        from greased import mises_a_jour as m

        def panne(url):
            raise OSError("pas de réseau")
        self.assertIsNone(m.derniere_version(m.URL_GREASED, lecteur=panne))
        self.assertEqual(m.derniere_version("u", lecteur=lambda u: {"tag_name": "1.24"})["version"], "1.24")

    def test_frequence_et_version_ignoree(self):
        from greased import mises_a_jour as m
        self.assertTrue(m.recherche_due({}, maintenant=1e9))
        self.assertFalse(m.recherche_due({"maj_auto": False}, maintenant=1e9))
        self.assertFalse(m.recherche_due({"maj_derniere": 1e9 - 3600}, maintenant=1e9))
        self.assertTrue(m.recherche_due({"maj_derniere": 1e9 - 25 * 3600}, maintenant=1e9))
        self.assertTrue(m.recherche_due({"maj_derniere": "abc"}, maintenant=1e9))
        rel = {"version": "0.23.0"}
        self.assertTrue(m.a_signaler(rel, "0.22.0"))
        self.assertFalse(m.a_signaler(rel, "0.22.0", ignoree="0.23"))
        self.assertTrue(m.a_signaler({"version": "0.24.0"}, "0.22.0", ignoree="0.23.0"))
        self.assertFalse(m.a_signaler(None, "0.22.0"))


class TestUpdatED(unittest.TestCase):
    """Recherche et installation par UpdatED (manifeste signé), sans réseau : les téléchargements sont simulés."""

    SECRET = bytes(range(32))

    def setUp(self):
        from greased import updated
        self.updated = updated
        self.publique = updated.cle_publique(self.SECRET).hex()
        self.fichiers = {}
        self._vrai_telecharger = updated._telecharger
        updated._telecharger = self._faux_telecharger
        self.dossier = tempfile.mkdtemp()

    def tearDown(self):
        import shutil
        self.updated._telecharger = self._vrai_telecharger
        shutil.rmtree(self.dossier, ignore_errors=True)

    def _faux_telecharger(self, url, taille_max=0, delai=0):
        url = url.split("?")[0]                  # updated.py ajoute ?t=… contre le cache du serveur
        if url not in self.fichiers:
            raise self.updated.ErreurMaj("introuvable : " + url)
        return self.fichiers[url]

    def _publier(self, version, contenu, secret=None):
        """Comme outils/publier.py d'UpdatED : zip, manifeste et signature, servis à https://exemple.test/."""
        import hashlib
        import io
        import json
        import zipfile
        tampon = io.BytesIO()
        with zipfile.ZipFile(tampon, "w") as z:
            for nom, donnees in contenu.items():
                z.writestr(nom, donnees)
        donnees = tampon.getvalue()
        m = {"app": "greased", "version": version, "fichier": "greased-%s.zip" % version, "taille": len(donnees),
             "sha256": hashlib.sha256(donnees).hexdigest(), "notes": {"fr": "Nouveau", "en": "New"}}
        brut = json.dumps(m).encode("utf-8")
        base = "https://exemple.test/greased/"
        self.fichiers[base + "manifeste.json"] = brut
        self.fichiers[base + "manifeste.sig"] = self.updated.signer(secret or self.SECRET, brut).hex().encode()
        self.fichiers[base + m["fichier"]] = donnees

    def _outil(self, dossier=None):
        return self.updated.UpdatED("greased", "0.25.0", self.publique, dossier or self.dossier,
                                    base="https://exemple.test/")

    def test_cle_publique_d_updated(self):
        from greased import CLE_UPDATED
        self.assertEqual(len(bytes.fromhex(CLE_UPDATED)), 32)

    def test_nouvelle_version_signee(self):
        from greased import mises_a_jour as m
        self._publier("0.26.0", {"GreasED/GreasED.exe": b"exe"})
        r = m.derniere_version_updated(self._outil)
        self.assertEqual((r["version"], r["notes"], r["page"]), ("0.26.0", "Nouveau", m.PAGE_GREASED))
        self.assertEqual(r["manifeste"]["version"], "0.26.0")
        self.assertTrue(m.a_signaler(r, "0.25.0"))

    def test_a_jour_et_echecs(self):
        from greased import VERSION, mises_a_jour as m
        self._publier(VERSION, {"GreasED/GreasED.exe": b"exe"})
        r = m.derniere_version_updated(self._outil)
        self.assertEqual((r["version"], r["manifeste"]), (VERSION, None))
        self.assertFalse(m.a_signaler(r, VERSION))
        self._publier("0.26.0", {"GreasED/GreasED.exe": b"exe"}, secret=bytes(32))      # mauvaise clé
        self.assertIsNone(m.derniere_version_updated(self._outil))
        self.fichiers.clear()                                                       # pas encore publié
        self.assertIsNone(m.derniere_version_updated(self._outil))
        repli = m.derniere_version_greased(self._outil, lecteur=lambda u: {"tag_name": "v0.26.0", "html_url": "p"})
        self.assertEqual((repli["version"], repli.get("manifeste")), ("0.26.0", None))

    def test_installation_possible(self):
        from greased import mises_a_jour as m
        self.assertFalse(m.installation_possible(self.dossier, gele=False, plateforme="win32")[0])
        self.assertFalse(m.installation_possible(self.dossier, gele=True, plateforme="linux")[0])
        self.assertTrue(m.installation_possible(self.dossier, gele=True, plateforme="win32")[0])
        os.mkdir(os.path.join(self.dossier, ".git"))
        self.assertFalse(m.installation_possible(self.dossier, gele=True, plateforme="win32")[0])

    def _preparer(self, contenu):
        from greased import mises_a_jour as m
        self._publier("0.26.0", contenu)
        release = m.derniere_version_updated(self._outil)
        return m.preparer_installation(release, self.dossier, outil=self._outil, exe="GreasED.exe")

    def test_preparation_dans_le_dossier_maj(self):
        script = self._preparer({"GreasED/GreasED.exe": b"exe neuf", "GreasED/_internal/a.dll": b"dll"})
        neuf = os.path.join(self.dossier, ".maj", "neuf")
        self.assertEqual(sorted(os.listdir(neuf)), ["GreasED.exe", "_internal"])     # rien d'autre, déballé à part
        self.assertEqual(open(os.path.join(neuf, "GreasED.exe"), "rb").read(), b"exe neuf")
        self.assertEqual(os.path.dirname(script), os.path.join(self.dossier, ".maj"))
        with open(script, "rb") as f:
            brut = f.read()
        brut.decode("ascii")
        self.assertIn(b"\r\n", brut)
        self.assertEqual(sorted(os.listdir(self.dossier)), [".maj"])                 # GreasED pas encore touché

    def test_archive_sans_exe_refusee(self):
        with self.assertRaises(self.updated.ErreurMaj):
            self._preparer({"GreasED/autre.exe": b"x"})
        self.assertFalse(os.path.exists(os.path.join(self.dossier, ".maj")))

    def test_zip_modifie_refuse(self):
        self._publier("0.26.0", {"GreasED/GreasED.exe": b"exe"})
        from greased import mises_a_jour as m
        release = m.derniere_version_updated(self._outil)
        self.fichiers["https://exemple.test/greased/greased-0.26.0.zip"] += b"!"
        with self.assertRaises(self.updated.ErreurMaj):
            m.preparer_installation(release, self.dossier, outil=self._outil, exe="GreasED.exe")
        self.assertFalse(os.path.exists(os.path.join(self.dossier, "GreasED.exe")))

    def test_script_sans_bloc_autour_des_chemins(self):
        # un « ) » dans le chemin (C:\\Program Files (x86)) casserait un bloc ( ) : les chemins restent hors blocs
        from greased import mises_a_jour as m
        for ligne in m.SCRIPT_INSTALLATION.splitlines():
            if "%" in ligne:
                self.assertNotIn("(", ligne.replace('("%N%\\*")', ""), ligne)

    def test_bilan(self):
        from greased import mises_a_jour as m
        self.assertIsNone(m.bilan_installation(self.dossier))
        os.makedirs(os.path.join(self.dossier, ".maj"))
        with open(os.path.join(self.dossier, ".maj", "resultat.txt"), "w") as f:
            f.write("ok 0.26.0 \n")
        self.assertEqual(m.bilan_installation(self.dossier), ("ok", "0.26.0"))
        self.assertFalse(os.path.exists(os.path.join(self.dossier, ".maj")))

    @unittest.skipUnless(sys.platform.startswith("win"), "script Windows")
    def test_script_windows_de_bout_en_bout(self):
        """Le vrai script : attend la fin du processus, garde l'ancienne version, remplace, relance."""
        import subprocess
        from greased import mises_a_jour as m
        app = os.path.join(self.dossier, "GreasED (essai) é")
        os.makedirs(os.path.join(app, "_internal"))
        os.makedirs(os.path.join(app, "journaux"))
        for rel, txt in (("relance.cmd", "ancien"), ("_internal/a.dll", "ancienne dll"),
                         ("journaux/j.txt", "journal")):
            with open(os.path.join(app, *rel.split("/")), "w") as f:
                f.write(txt)
        marque = os.path.join(self.dossier, "relance.txt")
        nouveau = '@echo neuf>"%s"\r\n' % marque
        self._publier("0.26.0", {"GreasED/relance.cmd": nouveau, "GreasED/_internal/a.dll": "dll neuve",
                                 "GreasED/_internal/b.dll": "b"})
        release = m.derniere_version_updated(self._outil)
        script = m.preparer_installation(release, app, outil=lambda d: self._outil(d), exe="relance.cmd")
        attente = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(4)"])
        env = dict(os.environ, GREASED_PID=str(attente.pid), GREASED_APP=app, GREASED_MAJ=os.path.join(app, ".maj"),
                   GREASED_EXE="relance.cmd", GREASED_VERSION="0.25.0", GREASED_NOUVELLE="0.26.0")
        subprocess.run([os.path.join(os.environ["SystemRoot"], "System32", "cmd.exe"), "/d", "/c", script],
                       env=env, cwd=os.path.dirname(script), timeout=120)
        attente.wait()
        lire = lambda *c: open(os.path.join(app, *c)).read().strip()
        self.assertEqual(lire(".maj", "resultat.txt"), "ok 0.26.0", lire(".maj", "installation.txt"))
        self.assertEqual(lire("_internal", "a.dll"), "dll neuve")
        self.assertEqual(lire("_internal", "b.dll"), "b")
        self.assertEqual(lire("journaux", "j.txt"), "journal")
        self.assertEqual(lire(".ancienne-version", "_internal", "a.dll"), "ancienne dll")
        self.assertEqual(lire(".ancienne-version", "relance.cmd"), "ancien")
        self.assertFalse(os.path.exists(os.path.join(app, ".maj", "neuf")))
        for _i in range(100):
            if os.path.exists(marque):
                break
            time.sleep(0.2)
        self.assertEqual(open(marque).read().strip(), "neuf")
        self.assertEqual(m.bilan_installation(app), ("ok", "0.26.0"))


class TestNouveautes(unittest.TestCase):
    def test_quoi_de_neuf_une_seule_fois(self):
        from greased import nouveautes as n
        self.assertTrue(n.liste("0.22.0"))
        self.assertFalse(n.a_afficher({}, "0.22.0"))                          # tout premier lancement
        self.assertTrue(n.a_afficher({"langue": "fr"}, "0.22.0"))             # mise à jour depuis la 0.21
        self.assertTrue(n.a_afficher({"version_vue": "0.21.2"}, "0.22.0"))
        self.assertFalse(n.a_afficher({"version_vue": "0.22.0"}, "0.22.0"))   # déjà vu
        self.assertFalse(n.a_afficher({"version_vue": "0.21.2"}, "0.22.5"))   # rien de prévu pour cette version


class TestFormatsCommunaute(unittest.TestCase):
    def test_double_pas_limite_au_format(self):
        from greased import commandes
        a = commandes.lire(["gw"], os.path.join(tempfile.gettempdir(), "x.scp"), "B", "apple2.appledos.140", pas="2")
        self.assertIn("c=0-34:step=2", a)
        a = commandes.lire(["gw"], os.path.join(tempfile.gettempdir(), "x.scp"), "B", "", pas="2")
        self.assertIn("c=0-40:step=2", a)
    def test_zorba(self):
        from greased import commandes, profils_perso, machines
        p = "communaute:telcon.zorba"
        args = commandes._profil(p)
        self.assertEqual(args[0], "--diskdefs")
        self.assertTrue(os.path.isfile(args[1]))
        self.assertEqual(args[2:], ["--format", "telcon.zorba"])
        self.assertIn("telcon.zorba", profils_perso.noms(profils_perso.FICHIER_COMMUNAUTE))
        self.assertEqual(machines.famille_de(p), "pro")
        self.assertEqual(profils_perso.nom_gw(p), "telcon.zorba")


class TestTraduction(unittest.TestCase):
    """Chaque texte balisé _() / _f() des modules traduits doit avoir sa traduction anglaise."""

    MODULES = ("interface", "schemas", "carte", "execution", "commandes", "formats", "analyse", "machines",
               "rapport", "identification", "profils_perso", "serie", "bilan_lecteur", "duplication", "accueil", "archives", "mises_a_jour", "nouveautes", "rangement", "collection", "pochette", "bilan_visuel", "machine", "mes_lecteurs", "base_lecteurs", "compatibilite", "inventaire")
    NON_TRADUITS = {"By Emmanuel D.", "Cannot find the Greaseweazle device", "Cascadia Mono", "DejaVu Sans",
                    "DejaVu Sans Mono", "Segoe UI",
                    "import sys; from greaseweazle.cli import main; sys.exit(main())"}

    def test_pas_de_traduction_orpheline(self):
        # chaque clé du dictionnaire anglais doit encore exister dans le code (pas de texte mort)
        import ast
        from greased.traductions_en import EN
        dossier = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "greased")
        litteraux = set()
        for racine, _d, noms in os.walk(dossier):          # greased/ et ses sous-dossiers (pages/, 0.25)
            for nom in noms:
                if nom.endswith(".py") and nom != "traductions_en.py":
                    with open(os.path.join(racine, nom), encoding="utf-8") as f:
                        for n in ast.walk(ast.parse(f.read())):
                            if isinstance(n, ast.Constant) and isinstance(n.value, str):
                                litteraux.add(n.value)
        self.assertEqual([k[:60] for k in EN if k not in litteraux], [])

    def test_couverture(self):
        import ast
        from greased.traductions_en import EN
        manquants = []
        # tous les modules, pages/ et composants compris (ils échappaient au contrôle depuis le découpage, 16/12)
        modules = sorted({m for m in self.MODULES} | {
            os.path.relpath(os.path.join(r, n), os.path.join(RACINE, "greased"))[:-3]
            for r, _d, ns in os.walk(os.path.join(RACINE, "greased")) for n in ns
            if n.endswith(".py") and not n.startswith("traductions") and n != "__init__.py"})
        for m in modules:
            chemin = os.path.join(RACINE, "greased", m + ".py")
            with open(chemin, encoding="utf-8") as f:
                arbre = ast.parse(f.read())
            for n in ast.walk(arbre):
                if (isinstance(n, ast.Call) and getattr(n.func, "id", "") in ("_", "_f") and n.args
                        and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str)):
                    t = n.args[0].value
                    if t not in EN and t not in self.NON_TRADUITS:
                        manquants.append(f"{m}:{n.lineno}: {t[:60]!r}")
        self.assertEqual(manquants, [], "Textes sans traduction :\n" + "\n".join(manquants))

    def test_marques_identiques(self):
        import re
        from greased.traductions_en import EN
        for fr, en in EN.items():
            marques = lambda t: sorted(re.findall(r"\{(\d+)", t))
            self.assertEqual(marques(fr), marques(en), fr)


class TestCylindresImage(unittest.TestCase):
    """Géométrie lue dans l'en-tête des images écrites sans profil (pas de tête automatique)."""

    def _fichier(self, nom, contenu):
        import tempfile
        d = tempfile.mkdtemp()
        chemin = os.path.join(d, nom)
        with open(chemin, "wb") as f:
            f.write(contenu)
        return chemin

    def test_dmk(self):
        self.assertEqual(formats.cylindres_image(self._fichier("a.dmk", bytes([0, 40, 0x80, 0x19, 0x10]) + bytes(11))), 40)

    def test_hfe(self):
        self.assertEqual(formats.cylindres_image(self._fichier("a.hfe", b"HXCPICFE" + bytes([0, 35, 1, 0]))), 35)

    def test_imd(self):
        piste = lambda c: bytes([5, c, 0, 2, 1]) + bytes([1, 2]) + bytes([2, 0xE5]) + bytes([1]) + bytes(256)
        d = b"IMD 1.18: test\x1a" + b"".join(piste(c) for c in range(40))
        self.assertEqual(formats.cylindres_image(self._fichier("a.imd", d)), 40)

    def test_archive_profil_trois_tours(self):
        import tempfile
        d = tempfile.mkdtemp()
        args = commandes.lire(["gw"], os.path.join(d, "a.scp"), "B", "apple2.appledos.140")
        self.assertIn("--revs", args)
        self.assertEqual(args[args.index("--revs") + 1], "3")
        self.assertNotIn("--revs", commandes.lire(["gw"], os.path.join(d, "a.do"), "B", "apple2.appledos.140"))

    def test_d88(self):
        tete = bytearray(0x2B0)
        tete[0x1B] = 0x00                                    # 2D : deux faces
        for piste in range(80):                              # 40 cylindres × 2 faces
            tete[0x20 + 4 * piste:0x24 + 4 * piste] = (0x2B0 + piste).to_bytes(4, "little")
        self.assertEqual(formats.cylindres_image(self._fichier("a.d88", bytes(tete))), 40)

    def test_inconnu(self):
        self.assertIsNone(formats.cylindres_image(self._fichier("a.dmk", b"x")))
        self.assertIsNone(formats.cylindres_image(self._fichier("a.adf", bytes(100))))

    def test_ecriture_dmk_double_pas(self):
        f = self._fichier("a.dmk", bytes([0, 40, 0x80, 0x19, 0x10]) + bytes(11))
        args = commandes.ecrire(["gw"], f, "B", "", "", "", "2")
        self.assertIn("c=0-39:step=2", args)


class TestSupportLecture(unittest.TestCase):
    """Constats du 6/12/2026 : Teac à 360 tr/min annoncé à « 320 », Apple II annoncé « simple densité »."""

    LECTURE_3_TOURS = "\n".join(
        ["Reading c=0-34:h=0:step=2 revs=3"] +
        [f"T{c}.0 <- Drive {2 * c}.0: Apple2 GCR (16/16 sectors) from Raw Flux (93579 flux in 560.00ms)"
         for c in range(35)])

    def test_pas_de_vitesse_estimee_sur_plusieurs_tours(self):
        from greased import analyse
        sup = analyse.support(self.LECTURE_3_TOURS, profil="apple2.appledos.140")
        self.assertIsNone(sup["rpm"])

    def test_vitesse_mesuree_conservee(self):
        from greased import analyse
        sup = analyse.support(self.LECTURE_3_TOURS, rpm=359.6, profil="apple2.appledos.140")
        self.assertEqual(sup["taille"], "5¼")

    def test_apple_double_densite_gcr(self):
        from greased import analyse
        sup = analyse.support(self.LECTURE_3_TOURS, profil="apple2.appledos.140")
        self.assertEqual((sup["densite"], sup["codage"]), ("DD", "GCR"))
        self.assertIn("GCR", analyse.texte_support(sup))

    def test_ibm_inchange(self):
        from greased import analyse
        sortie = "Reading c=0-39:h=0-1 revs=2\n" + "\n".join(
            f"T{c}.0: IBM MFM (9/9 sectors) from Raw Flux (80000 flux in 400.00ms)" for c in range(40))
        sup = analyse.support(sortie, profil="ibm.360")
        self.assertEqual(sup["densite"], "DD")
        self.assertIsNone(sup["codage"])


class TestRangement(unittest.TestCase):
    """« Ranger cette disquette » : choix de la plateforme, copie vérifiée, jamais d'écrasement."""

    def setUp(self):
        import tempfile
        self.d = tempfile.mkdtemp()
        self.addCleanup(__import__("shutil").rmtree, self.d, True)

    def test_titre(self):
        from greased import rangement
        self.assertEqual(rangement.nettoyer_titre(' AppleWorks: "Amorçage"? '), "AppleWorks Amorçage")
        self.assertEqual(rangement.nettoyer_titre("CON"), "_CON")

    def test_proposer(self):
        from greased import rangement
        p = ["Amstrad-CPC", "Apple-IIGS", "Apple-II-Commun", "Atari-ST"]
        self.assertEqual(rangement.proposer(p, "Apple II"), "Apple-II-Commun")
        self.assertEqual(rangement.proposer(p, "Amstrad CPC / PCW"), "Amstrad-CPC")
        self.assertIsNone(rangement.proposer(p, "Thomson MO5"))
        # marque seule en commun : pas de proposition (Mac proposé dans Apple-IIGS, 13/12/2026)
        self.assertIsNone(rangement.proposer(["Apple-II-Commun", "Apple-IIGS"], "Apple Macintosh"))
        self.assertEqual(rangement.proposer(["Apple-IIGS", "Apple-Macintosh"], "Apple Macintosh"), "Apple-Macintosh")
        self.assertEqual(rangement.proposer(["Amstrad", "Atari-ST"], "Amstrad CPC / PCW"), "Amstrad")
        emmanuel = ["Amstrad-464", "Apple-II-Commun", "Apple-II-IIc", "Apple-II-IIe", "Apple-II-Plus", "Apple-IIGS",
                    "Apple-Mac-68k-Commun", "Apple-Mac-Intel", "Apple-Mac-PPC-Bureau", "Apple-Mac-PPC-Commun",
                    "Apple-Mac-PPC-PowerBook", "Atari-ST"]
        self.assertEqual(rangement.proposer(emmanuel, "Apple II"), "Apple-II-Commun")
        self.assertEqual(rangement.proposer(emmanuel, "Apple Macintosh"), "Apple-Mac-68k-Commun")

    def test_style_titre(self):
        from greased import rangement
        self.assertEqual(rangement.style_titre("AppleWorks Amorcage", None, ["Apple-II-Commun", "Amiga"]),
                         "AppleWorks-Amorcage")
        self.assertEqual(rangement.style_titre("AppleWorks Amorcage", None, ["Apple II", "Amiga"]),
                         "AppleWorks Amorcage")

    def test_dossiers(self):
        from greased import rangement
        for n in ("Apple-II-Commun", "_Docker", "Amiga"):
            os.makedirs(os.path.join(self.d, n))
        open(os.path.join(self.d, "notes.txt"), "w").close()
        self.assertEqual(rangement.dossiers(self.d), ["Amiga", "Apple-II-Commun"])

    def test_ranger(self):
        from greased import rangement
        src = os.path.join(self.d, "src")
        os.makedirs(src)
        fichiers = []
        for nom, contenu in (("disquette (5).do", b"A" * 1000), ("disquette (5).scp", b"B" * 5000),
                             ("disquette (5)_rapport.txt", b"rapport")):
            f = os.path.join(src, nom)
            open(f, "wb").write(contenu)
            fichiers.append(f)
        dest = rangement.destination(os.path.join(self.d, "nas"), "Apple-II-Commun", "AppleWorks")
        etapes = rangement.plan(fichiers, "disquette (5)", "AppleWorks", dest)
        self.assertEqual([os.path.basename(c) for _s, c in etapes],
                         ["AppleWorks.do", "AppleWorks.scp", "AppleWorks_rapport.txt"])
        # un fichier différent du même nom existe déjà : il n'est pas écrasé
        os.makedirs(dest)
        open(os.path.join(dest, "AppleWorks.scp"), "wb").write(b"autre")
        res = rangement.ranger(etapes, deplacer=True)
        self.assertEqual([r[2] for r in res], [rangement.COPIE, rangement.CONFLIT, rangement.COPIE])
        self.assertEqual(open(os.path.join(dest, "AppleWorks.scp"), "rb").read(), b"autre")
        self.assertFalse(os.path.exists(fichiers[0]))      # copié et vérifié : original supprimé
        self.assertTrue(os.path.exists(fichiers[1]))       # conflit : original gardé
        # relancer : déjà présent et identique
        res = rangement.ranger(etapes[1:2])
        self.assertEqual(res[0][2], rangement.CONFLIT)
        self.assertFalse(any(n.endswith(".partiel") for n in os.listdir(dest)))


class TestCollection(unittest.TestCase):
    """« Ma collection » : index des images du NAS, zips examinés en fond, recherche."""

    def setUp(self):
        import tempfile, zipfile
        self.d = tempfile.mkdtemp()
        self.addCleanup(__import__("shutil").rmtree, self.d, True)
        r = self.racine = os.path.join(self.d, "10_Plateforme")
        def f(rel, contenu=b"x"):
            c = os.path.join(r, rel)
            os.makedirs(os.path.dirname(c), exist_ok=True)
            open(c, "wb").write(contenu)
            return c
        f("Apple-II-Commun/Image/Originaux/AppleWorks-Amorcage/AppleWorks-Amorcage.do")
        f("Apple-II-Commun/Image/Jeux/Choplifter.dsk")
        f("Apple-II-Commun/Image/Jeux/Karateka.woz")
        f("Apple-II-Commun/Doc-logiciel/manuel.pdf")
        f("Atari-XL-XE/Image/Boulder Dash.atr")
        f("Amstrad-6128/Cassettes/jeu.cdt")
        for nom, membres in (("Amstrad-6128/Image/Gryzor.zip", ["Gryzor.dsk"]),
                             ("Atari-XL-XE/Image/lot.zip", ["a.atr"]),
                             ("Apple-II-Commun/Image/doc.zip", ["lisez-moi.txt"])):
            c = os.path.join(r, nom)
            os.makedirs(os.path.dirname(c), exist_ok=True)
            with zipfile.ZipFile(c, "w") as z:
                for m in membres:
                    z.writestr(m, "x")
        os.makedirs(os.path.join(r, "_Docker"))
        open(os.path.join(r, "_Docker", "x.dsk"), "w").close()

    def index(self):
        from greased import collection
        ix = collection.Index(os.path.join(self.d, "ix.sqlite"))
        self.addCleanup(ix.fermer)
        return ix

    def test_collection_choisie_trop_haut(self):
        r"""\\NAS\Retro choisi au lieu de \\NAS\Retro\10_Plateforme : la plateforme reste Apple-II-Commun,
        pas « 10_Plateforme » (constaté le 10/12/2026)."""
        import shutil
        from greased import rangement
        haut = os.path.join(self.d, "Retro")
        shutil.copytree(self.racine, os.path.join(haut, "10_Plateforme"))
        os.makedirs(os.path.join(haut, "30_Documentation"))
        ix = self.index()
        self.assertEqual(ix.parcourir(haut), 7)
        self.assertNotIn("10_Plateforme", ix.plateformes())
        self.assertIn("Apple-II-Commun", ix.plateformes())
        self.assertEqual(rangement.racine_plateformes(haut), os.path.join(haut, "10_Plateforme"))
        self.assertEqual(rangement.racine_plateformes(self.racine), self.racine)
        self.assertTrue(rangement.est_conteneur("10_Plateforme"))
        self.assertTrue(rangement.est_conteneur("Platforms"))
        self.assertFalse(rangement.est_conteneur("Apple-II-Commun"))
        # la vraie collection d'Emmanuel : « 10_Plateforme » et « 20_Machine » côte à côte (13/12/2026)
        self.assertEqual(rangement.racine_plateformes("R", ["#recycle", "00_A-trier", "10_Plateforme",
                                                           "20_Machine", "30_Outil", "40_Commun"]),
                         os.path.join("R", "10_Plateforme"))

    def test_parcours_et_zips(self):
        from greased import collection
        ix = self.index()
        self.assertEqual(ix.parcourir(self.racine), 7)      # ni pdf, ni cdt, ni _Docker
        self.assertEqual(ix.zips_a_examiner(), 3)
        self.assertEqual(ix.examiner_zips(), 3)
        n = ix.compter()
        self.assertEqual(n.get(collection.OK), 3)           # .do, .dsk, zip avec .dsk
        self.assertEqual(n.get(collection.GRIS), 4)         # .woz, .atr, zip de .atr, zip sans image
        lignes, total = ix.chercher("gryzor")
        self.assertEqual((total, lignes[0]["etat"], lignes[0]["contenu"]), (1, collection.OK, "Gryzor.dsk"))
        _l, total = ix.chercher("", "Apple-II-Commun", utilisables=True)
        self.assertEqual(total, 2)
        _l, total = ix.chercher("boulder dash")
        self.assertEqual(total, 1)
        _l, total = ix.chercher("amorcage")                 # trouvé par le nom du dossier
        self.assertEqual(total, 1)

    def test_zips_deja_examines_conserves(self):
        ix = self.index()
        ix.parcourir(self.racine)
        ix.examiner_zips()
        ix.parcourir(self.racine)
        self.assertEqual(ix.zips_a_examiner(), 0)

    def test_interruption(self):
        ix = self.index()
        self.assertIsNone(ix.parcourir(self.racine, arret=lambda: True))


class TestOrdreApple(unittest.TestCase):
    """Un .dsk Apple II peut être en ordre DOS ou ProDOS : le bon profil se lit dans le contenu."""

    D = [0, 13, 11, 9, 7, 5, 3, 1, 14, 12, 10, 8, 6, 4, 2, 15]
    P = [0, 2, 4, 6, 8, 10, 12, 14, 1, 3, 5, 7, 9, 11, 13, 15]

    def reordonner(self, src, a, b):
        out = bytearray(len(src))
        for t in range(35):
            for i in range(16):
                j = b.index(a[i])
                out[t * 4096 + j * 256: t * 4096 + j * 256 + 256] = src[t * 4096 + i * 256: t * 4096 + i * 256 + 256]
        return bytes(out)

    def test_dos33(self):
        from greased import formats
        d = bytearray(143360)
        t = 17 * 4096
        d[t + 1], d[t + 0x27], d[t + 0x34], d[t + 0x35] = 17, 122, 35, 16
        d[t + 14 * 256 + 1], d[t + 14 * 256 + 2] = 17, 13
        self.assertEqual(formats.ordre_apple(bytes(d)), "do")
        self.assertEqual(formats.ordre_apple(self.reordonner(d, self.D, self.P)), "po")

    def test_prodos(self):
        from greased import formats
        p = bytearray(143360)
        p[1024 + 4], p[1024 + 0x23], p[1024 + 0x24] = 0xF5, 0x27, 0x0D
        self.assertEqual(formats.ordre_apple(bytes(p)), "po")
        self.assertEqual(formats.ordre_apple(self.reordonner(p, self.P, self.D)), "do")
        self.assertIsNone(formats.ordre_apple(bytes(143360)))

    def test_trs80_dsk_grise(self):
        from greased import collection
        self.assertEqual(collection.classer("VisiCalc.dsk", "TRS-80-Model-4")[0], collection.GRIS)
        self.assertEqual(collection.classer("Choplifter.dsk", "Apple-II-Commun")[0], collection.OK)


class TestExtractionUnique(unittest.TestCase):
    def test_meme_zip_extrait_une_fois(self):
        import tempfile, zipfile
        from greased import archives
        d = tempfile.mkdtemp()
        self.addCleanup(__import__("shutil").rmtree, d, True)
        z = os.path.join(d, "jeu.zip")
        with zipfile.ZipFile(z, "w") as f:
            f.writestr("jeu.dsk", b"x" * 100)
        a = archives.extraire(z, "jeu.dsk")
        self.assertEqual(archives.extraire(z, "jeu.dsk"), a)

    def test_ordre_naturel(self):
        from greased import archives
        self.assertEqual(sorted(["Disk10.dsk", "Disk2.dsk", "disk1.dsk"], key=archives.ordre_naturel),
                         ["disk1.dsk", "Disk2.dsk", "Disk10.dsk"])



class TestEtiquettes(unittest.TestCase):
    """Étiquettes DYMO des lecteurs (12/12/2026) : rien d'inventé dans « Bon pour »."""

    def test_toshiba_dd_80(self):
        from greased import etiquettes as e
        d = e.donnees("0", "TOSHIBA FDD 5623A0K", "5", "80", "", {"etat": "disquette", "rpm": 293.3})
        self.assertTrue(any("double pas" in b for b in d["bons"]))
        self.assertTrue(any("1,2" in n for n in d["non"]))
        self.assertIn("293,3", d["releve"])

    def test_teac_hd(self):
        from greased import etiquettes as e
        d = e.donnees("B", "TEAC FD-55GFR", "", "", "", None)
        self.assertTrue(any("1,2" in b for b in d["bons"]))
        self.assertEqual(d["non"], [])
        self.assertIn("300/360", d["caracteristiques"])

    def test_inconnu_rien_d_invente(self):
        from greased import etiquettes as e
        d = e.donnees("1", "", "", "", "", None)
        self.assertEqual((d["bons"], d["non"], d["caracteristiques"]), ([], [], ""))
        self.assertTrue(d["vide"])

    def test_page_format_99012(self):
        from greased import etiquettes as e
        html = e.page([e.donnees("0", "TOSHIBA FDD 5623A0K", "5", "80", "", None)])
        self.assertIn("size: 89mm 36mm", html)
        self.assertIn("TOSHIBA FDD 5623A0K", html)


class TestEtiquettesDansEdge(unittest.TestCase):
    """18/12/2026 : Edge s'ouvrait sur sa page d'accueil, pas sur les étiquettes."""

    def test_le_fichier_est_passe_au_programme(self):
        from unittest import mock
        from greased import etiquettes as e
        with mock.patch.object(e, "chemin_edge", return_value="msedge.exe"), \
                mock.patch.object(e.subprocess, "Popen") as lance:
            chemin = e.ouvrir([e.donnees("B", "TANDON TM50-1", "5", "40", "1", None)])
        exe, url = lance.call_args[0][0]
        self.assertTrue(exe == "msedge.exe" and url.startswith("file:///") and url.endswith("etiquettes.html"))
        self.assertTrue(os.path.isfile(chemin))

    @unittest.skipUnless(os.name == "nt", "Windows seulement")
    def test_edge_trouve_sous_windows(self):
        from greased import etiquettes as e
        self.assertTrue(str(e.chemin_edge()).lower().endswith("msedge.exe"))


class TestNoteLecteur(unittest.TestCase):
    def test_note_sur_etiquette_puis_effacee(self):
        from greased import etiquettes as e, inventaire
        cfg = {"nom_lecteur": {"B": "TANDON TM50-1"}}
        inventaire.changer_note(cfg, "TANDON TM50-1", " Vient du TRS-80  Model 4P ")
        inventaire.depuis_adresse(cfg, "B", {"etat": "disquette", "rpm": 298.0})      # une mesure ne l'efface pas
        note = inventaire.lecteurs(cfg)["TANDON TM50-1"]["note"]
        self.assertEqual(note, "Vient du TRS-80 Model 4P")
        self.assertIn(note, e.page([e.donnees("B", "TANDON TM50-1", "5", "40", "1", None, note=note)]))
        inventaire.changer_note(cfg, "TANDON TM50-1", "")
        self.assertNotIn("note", inventaire.lecteurs(cfg)["TANDON TM50-1"])


class TestMarquesEnMajuscules(unittest.TestCase):
    def test_uniforme(self):
        from greased.base_lecteurs import fiches, uniforme
        for a, b in (("Tandon TM50-1", "TANDON TM50-1"), ("sony mpf920 (2006)", "SONY mpf920 (2006)"),
                     ("YE-Data YD-380B", "Y-E DATA YD-380B"), ("Texas Peripherals 10-5355", "TEXAS PERIPHERALS 10-5355"),
                     ("Lecteur de tonton Gérard", "Lecteur de tonton Gérard"), ("Canonique X", "Canonique X"), ("", "")):
            self.assertEqual(uniforme(a), b)
        for f in fiches():
            self.assertEqual(f["modele"], uniforme(f["modele"]))

    def test_reglages_existants_sans_perte(self):
        from greased import inventaire
        cfg = {"nom_lecteur": {"A": "TANDON TM50-1", "B": "Tandon TM50-1"}, "modeles_favoris": ["Sony MPF920"],
               "double_vitesse": {"B": {"nom": "Teac FD-55GFR"}},
               "meme_lecteur_ab": {"reponse": "un", "garde": "B", "nom": "Tandon TM50-1", "rpm": 298.0},
               "inventaire": {"TANDON TM50-1": {"rpm": 298.0, "adresse": "A", "maj": "2026-12-18", "nb_lectures": 1},
                              "Tandon TM50-1": {"rpm": 297.3, "adresse": "B", "bilan": {"niveau": "ok"}, "nb_lectures": 2,
                                                "note": "Sorti d'un TRS-80 Model 4P", "maj": "2026-12-18",
                                                "ecritures": {"ibm.180": {"ok": True}}}}}
        self.assertEqual(inventaire.uniformiser_noms(cfg), ["TANDON TM50-1"])
        f = cfg["inventaire"]["TANDON TM50-1"]
        self.assertEqual((len(cfg["inventaire"]), f["adresse"], f["rpm"], f["note"], f["nb_lectures"]),
                         (1, "B", 297.3, "Sorti d'un TRS-80 Model 4P", 3))
        self.assertTrue(f["ecritures"]["ibm.180"]["ok"])
        self.assertEqual((cfg["nom_lecteur"]["B"], cfg["meme_lecteur_ab"]["nom"], cfg["modeles_favoris"],
                          cfg["double_vitesse"]["B"]["nom"]),
                         ("TANDON TM50-1", "TANDON TM50-1", ["SONY MPF920"], "TEAC FD-55GFR"))
        self.assertEqual(inventaire.uniformiser_noms(cfg), [])            # relancé : plus rien à faire


class TestInventaire(unittest.TestCase):
    """12/12/2026 : neuf lecteurs testés, seuls les deux derniers branchés restaient pour les étiquettes."""

    def test_garde_les_lecteurs_debranches(self):
        from greased import inventaire
        cfg = {"nom_lecteur": {"0": "TOSHIBA FDD 5623A0K"}, "format_lecteur": {"0": "5"}, "pistes_lecteur": {"0": "80"}}
        inventaire.depuis_adresse(cfg, "0", {"etat": "disquette", "rpm": 293.33})
        cfg["nom_lecteur"]["0"] = "TANDON TM50-1"
        inventaire.depuis_adresse(cfg, "0", {"etat": "disquette", "rpm": 298.0, "bilan": {"niveau": "ok", "date": "2026-12-12"}})
        inv = inventaire.lecteurs(cfg)
        self.assertEqual(set(inv), {"TOSHIBA FDD 5623A0K", "TANDON TM50-1"})
        self.assertEqual(inv["TOSHIBA FDD 5623A0K"]["rpm"], 293.3)
        self.assertEqual(inv["TANDON TM50-1"]["bilan"]["niveau"], "ok")

    def test_export_import(self):
        import tempfile, os
        from greased import inventaire
        cfg = {}
        inventaire.noter(cfg, "SONY MPF920 (2006)", format="35", rpm=300.3, maj="2026-12-12")
        chemin = os.path.join(tempfile.mkdtemp(), "l.json")
        self.assertEqual(inventaire.exporter(cfg, chemin), 1)
        autre = {}
        self.assertEqual(inventaire.importer(autre, chemin), 1)
        self.assertEqual(inventaire.lecteurs(autre)["SONY MPF920 (2006)"]["rpm"], 300.3)

if __name__ == "__main__":
    unittest.main()

class TestFace1Muette(unittest.TestCase):
    def grille(self, f1):
        return ("Cyl-> 0         1\nH. S: 0123456789012\n"
                + "".join(f"0. {s}: .............\n" for s in range(9))
                + "".join(f"1. {s}: {f1}\n" for s in range(9)))

    def test_face_1_illisible(self):
        self.assertTrue(analyse.face_1_muette(self.grille("XXXXXXXXXXXXX")))

    def test_deux_faces_lues(self):
        self.assertFalse(analyse.face_1_muette(self.grille(".............")))
        self.assertFalse(analyse.face_1_muette(self.grille("XXXXXX.XXXXXX")))
        self.assertFalse(analyse.face_1_muette(""))


def _ecrire_scp(chemin, pistes):
    """Archive .scp minimale : pistes = {(cyl, face): [intervalles en µs]}, un tour, résolution 25 ns."""
    import struct
    fin = max(2 * c + h for c, h in pistes)
    entete = bytearray(b"SCP" + bytes([0x19, 0x80, 1, 0, fin, 0, 0, 0, 0]) + b"\0\0\0\0")
    table = bytearray(4 * 168)
    corps = bytearray()
    base = len(entete) + len(table)
    for (c, h), ivs in sorted(pistes.items()):
        t = 2 * c + h
        valeurs = [max(1, round(i * 1000 / 25)) for i in ivs]
        donnees = struct.pack(">%dH" % len(valeurs), *valeurs)
        piste = b"TRK" + bytes([t]) + struct.pack("<III", 8000000, len(valeurs), 16) + donnees
        struct.pack_into("<I", table, 4 * t, base + len(corps))
        corps += piste
    with open(chemin, "wb") as f:
        f.write(entete + table + corps)


class TestRegulariteSignal(unittest.TestCase):
    """TANDON TM100-1 simple face (6/12/2026) : la face 1 donnait autant de transitions que la face 0
    (du bruit), et le bilan concluait « les deux têtes fonctionnent »."""

    def setUp(self):
        import random
        random.seed(3)
        self.mfm = [random.choice((4.0, 6.0, 8.0)) + random.gauss(0, 0.15) for _ in range(20000)]
        self.bruit = [0.5 + random.expovariate(1 / 2.5) for _ in range(20000)]

    def test_regularite(self):
        from greased import flux
        self.assertGreater(flux.regularite(self.mfm), 0.9)
        self.assertLess(flux.regularite(self.bruit), analyse.SEUIL_BRUIT)
        self.assertIsNone(flux.regularite([4.0] * 10))

    def test_archive_scp(self):
        from greased import flux
        with tempfile.TemporaryDirectory() as d:
            chemin = os.path.join(d, "surface.scp")
            _ecrire_scp(chemin, {(0, 0): self.mfm, (0, 1): self.bruit, (40, 0): self.mfm, (40, 1): self.bruit})
            regs = flux.regularite_par_face(chemin)
            self.assertGreater(regs[0], 0.9)
            self.assertLess(regs[1], analyse.SEUIL_BRUIT)
            self.assertEqual(flux.regularite_par_face(os.path.join(d, "absent.scp")), {})

    def test_verdict_bruit(self):
        surface = "\n".join(f"T{c}.{h}: Raw Flux ({n} flux in 600.00ms)"
                            for c in (0, 20, 39) for h, n in ((0, 111000), (1, 123000)))
        self.assertEqual(analyse.verdict_surface(surface)[0], "ok")       # sans régularité : l'ancien piège
        avec = surface + "\n" + analyse.ligne_regularites({0: 0.97, 1: 0.31})
        self.assertEqual(analyse.regularites(avec), {0: 0.97, 1: 0.31})
        niveau, texte = analyse.verdict_surface(avec)
        self.assertEqual(niveau, "alerte")            # lecteur ou disquette simple face : pas une panne d'office
        self.assertIn("ne lit que du bruit", texte)
        self.assertIn("simple face", texte)
        self.assertNotIn("Les deux têtes", texte)
        deux = surface + "\n" + analyse.ligne_regularites({0: 0.97, 1: 0.95})
        self.assertEqual(analyse.verdict_surface(deux)[0], "ok")

    def test_bilan_reel_du_11_12(self):
        """Lecteur B, 11/12/2026 : 56 % en bas, 39 % en haut. Le bilan disait « les deux têtes fonctionnent »."""
        surface = "\n".join(f"T{c}.{h}: Raw Flux ({n} flux in 600.00ms)"
                            for c in (0, 40, 79) for h, n in ((0, 111000), (1, 123000)))
        niveau, texte = analyse.verdict_surface(surface + "\n" + analyse.ligne_regularites({0: 0.56, 1: 0.39}))
        self.assertEqual(niveau, "alerte")
        self.assertIn("La tête du haut ne lit que du bruit", texte)
        self.assertIn("La tête du bas lit un signal peu net (56 %)", texte)
        self.assertNotIn("Les deux têtes", texte)
        niveau, texte = analyse.verdict_surface(surface + "\n" + analyse.ligne_regularites({0: 0.56, 1: 0.97}))
        self.assertEqual(niveau, "alerte")
        niveau, texte = analyse.verdict_surface(surface + "\n" + analyse.ligne_regularites({0: 0.30, 1: 0.39}))
        self.assertEqual(niveau, "erreur")
        self.assertIn("Aucune tête", texte)


class TestLecteurSimpleFace(unittest.TestCase):
    def test_tandon_simple_face(self):
        """TANDON TM100-1 (une seule tête), 11/12/2026 : « le lecteur a un problème » sans dire lequel."""
        from greased import bilan_lecteur
        surface = "\n".join(f"T{c}.{h}: Raw Flux ({n} flux in 600.00ms)"
                            for c in (0, 20, 39) for h, n in ((0, 111000), (1, 123000)))
        surface += "\n" + analyse.ligne_regularites({0: 0.81, 1: 0.38})
        self.assertEqual(bilan_lecteur.point_tetes(surface)["niveau"], "alerte")
        p = bilan_lecteur.point_tetes(surface, simple_face=True)
        self.assertEqual(p["niveau"], "ok")
        self.assertIn("simple face", p["resume"])


class TestFormatDuBilan(unittest.TestCase):
    def test_choix_memorise_passe_avant_la_supposition(self):
        try:
            from greased import bilan_visuel as bv
        except ImportError:
            self.skipTest("tkinter absent")
        lecteur_b = {"rpm": 299, "taille": "3½", "probable": True}      # 5¼ DD 80 pistes : ressemble à un 3½
        self.assertEqual(bv.format_probable(lecteur_b, "80@300"), "35")
        self.assertEqual(bv.format_probable(lecteur_b, "80@300", "5"), "5")
        self.assertEqual(bv.format_probable(lecteur_b, "80@300", ""), "35")
class TestVitesseImpossible(unittest.TestCase):
    def test_4297_tr_min(self):
        """11/12/2026 : Tandon + Sony 3½ sur le même câble, « HD · 4297 tr/min » affiché comme si de rien n'était."""
        from greased import bilan_lecteur
        self.assertFalse(analyse.vitesse_plausible(4297.0))
        self.assertFalse(analyse.vitesse_plausible(407.0))     # deuxième essai, même câble
        self.assertFalse(analyse.vitesse_plausible(539.0))
        self.assertTrue(analyse.vitesse_plausible(297.6))
        self.assertTrue(analyse.vitesse_plausible(360.2))
        niveau, texte = analyse.verdict_vitesse(4696.0)
        self.assertEqual(niveau, "erreur")
        self.assertIn("parasité", texte)
        sortie = "\n".join(f"Rate: {v} rpm ; Period: {60000 / v:.3f} ms" for v in (4296.0, 4297.0, 4298.0))
        self.assertEqual(bilan_lecteur.point_vitesse(sortie)["niveau"], "erreur")


class TestDeuxIndex(unittest.TestCase):
    def test_vitesse_qui_glisse(self):
        """Tandon + Sony, 2e essai du 11/12/2026 : 409 → 418 et 394 → 399, plausibles mais fausses."""
        def sortie(*v):
            return "\n".join(f"Rate: {x} rpm ; Period: {60000 / x:.3f} ms" for x in v)
        self.assertTrue(analyse.index_double_probable(sortie(398.993, 394.502)))
        self.assertTrue(analyse.index_double_probable(sortie(469.661, 463.701, 457.947)))
        self.assertFalse(analyse.index_double_probable(sortie(297.6, 297.7, 297.5)))      # lecteur sain
        self.assertFalse(analyse.index_double_probable(sortie(359.6, 359.7)))
        self.assertFalse(analyse.index_double_probable(sortie(285.0, 291.0, 284.0)))      # irrégulier, pas glissant
        from greased import bilan_lecteur
        self.assertEqual(bilan_lecteur.point_vitesse(sortie(398.993, 394.502))["niveau"], "erreur")


class TestMesLecteurs(unittest.TestCase):
    def test_aller_retour(self):
        from unittest import mock
        try:
            from greased import mes_lecteurs as ml
        except ImportError:
            self.skipTest("tkinter absent")
        config = {"format_lecteur": {"B": "5r"}, "pistes_lecteur": {"B": "80@360"}, "faces_lecteur": {"A": 1}}
        self.assertEqual(ml.lire(config, "B"), ("", "5", "80", ""))
        self.assertEqual(ml.lire(config, "A"), ("", "", "", "1"))
        with mock.patch("greased.execution.enregistrer_config"):
            ml.ecrire(config, "B", " Teac FD-55GFR ", "5", "80", "2", classe="360")
            ml.ecrire(config, "A", "SONY MPF920", "35", "80", "", classe="300")
        self.assertEqual(config["format_lecteur"]["B"], "5r")           # « retournable » gardé
        self.assertEqual(config["pistes_lecteur"]["B"], "80@360")
        self.assertEqual(config["faces_lecteur"]["B"], "2@360")
        self.assertNotIn("A", config["faces_lecteur"])
        self.assertEqual(config["pistes_lecteur"]["A"], "80@300")
        self.assertEqual(ml.lire(config, "B"), ("TEAC FD-55GFR", "5", "80", "2"))


class TestUnSeulLecteurEnAEtB(unittest.TestCase):
    """TANDON TM50-1 seul sur la nappe, vu en A et en B (18/12/2026)."""

    def _app(self, reponses, noms=None, drive="B"):
        try:
            from greased.pages import verification as v
        except ImportError:
            self.skipTest("tkinter absent")
        from unittest import mock
        classe = next(c for c in vars(v).values() if isinstance(c, type) and "_fusionner_a_et_b" in vars(c))

        class App(classe):
            def __init__(self):
                self.racine, self.journal = None, []
                self.lecteurs = {"A": {"etat": "disquette", "rpm": 297.965}, "B": {"etat": "disquette", "rpm": 297.998}}
                self.config = {"drive": drive, "nom_lecteur": dict(noms or {}), "pistes_lecteur": {}}

            def journaliser(self, t, *a):
                self.journal.append(t)

            def _afficher_lecteurs(self):
                pass

            def utiliser_lecteur(self, c):
                self.config["drive"] = c
        self.questions = []
        reponses = list(reponses)

        def dialogue(parent, titre, *a, **k):
            self.questions.append(titre)
            return mock.Mock(resultat=reponses.pop(0))
        for p in (mock.patch.object(v, "Dialogue", dialogue), mock.patch.object(v.execution, "enregistrer_config")):
            p.start()
            self.addCleanup(p.stop)
        return App()

    def test_un_seul_puis_plus_de_question(self):
        app = self._app(["un"], {"A": "TANDON TM50-1", "B": "TANDON TM50-1"})
        app._fusionner_a_et_b()
        self.assertEqual(list(app.lecteurs), ["B"])
        self.assertEqual(app.config["nom_lecteur"], {"B": "TANDON TM50-1"})
        self.assertEqual(app._doublon_affiche("B"), "A")
        self.assertTrue(app._doublon_connu("A", 298.06))
        app.lecteurs["A"] = {"etat": "disquette", "rpm": 298.06}
        app._fusionner_a_et_b()
        self.assertEqual((list(app.lecteurs), len(self.questions)), (["B"], 1))

    def test_deux_lecteurs_gardes(self):
        app = self._app(["deux"], {"A": "SONY MPF920", "B": "PANASONIC JU-256A"})
        app._fusionner_a_et_b()
        app._fusionner_a_et_b()
        self.assertEqual((sorted(app.lecteurs), len(self.questions)), (["A", "B"], 1))

    def test_fenetre_fermee_ne_change_rien(self):
        app = self._app([None], {"A": "X", "B": "Y"})
        app._fusionner_a_et_b()
        self.assertEqual(sorted(app.lecteurs), ["A", "B"])
        self.assertNotIn("meme_lecteur_ab", app.config)

    def test_modele_perime(self):
        app = self._app(["un", "A"], {"A": "TANDON TM50-1", "B": "Y-E DATA YD-380"})
        app.config["pistes_lecteur"] = {"A": "40@298", "B": "80@360"}
        app._fusionner_a_et_b()
        self.assertEqual(app.config["nom_lecteur"], {"B": "TANDON TM50-1"})
        self.assertEqual(app.config["pistes_lecteur"], {"B": "40@298"})

    def test_autre_lecteur_ensuite(self):
        app = self._app(["un", "deux"], {"B": "TANDON TM50-1"})
        app._fusionner_a_et_b()
        app.lecteurs["A"] = {"etat": "disquette", "rpm": 300.2}      # un vrai second lecteur
        app._fusionner_a_et_b()
        self.assertEqual((sorted(app.lecteurs), len(self.questions)), (["A", "B"], 1))
        app.config["nom_lecteur"]["B"] = "PANASONIC JU-256A"
        app.lecteurs["A"]["rpm"] = 298.0
        self.assertFalse(app._doublon_connu("A", 298.0))


class TestAbsenceDeSecteurs(unittest.TestCase):
    def _sortie(self, flux, trouves):
        return "".join("T%d.0: IBM MFM (0/9 sectors) from Raw Flux (%s)\n" % (c, flux) for c in range(40)) + \
            "Found %d sectors of 360 (0%%)" % trouves

    def test_muet_format_ou_partiel(self):
        self.assertEqual(analyse.absence_de_secteurs(self._sortie("0 flux in 0.00ms", 0)), "muet")
        self.assertEqual(analyse.absence_de_secteurs(self._sortie("37312 flux in 246.15ms", 0)), "format")
        self.assertIsNone(analyse.absence_de_secteurs(self._sortie("37312 flux in 246.15ms", 350)))
        self.assertIsNone(analyse.absence_de_secteurs("T0.0: Raw Flux (0 flux in 0.00ms)"))


class TestZonesVides(unittest.TestCase):
    """12/12/2026 : bilan réel du Toshiba sur une disquette en partie vide ; la tête du bas était dite « faible »."""
    SORTIE = ("T0.0: Raw Flux (65780 flux in 390.42ms)\nT0.1: Raw Flux (67395 flux in 374.41ms)\n"
              "T20.0: Raw Flux (1069 flux in 325.94ms)\nT20.1: Raw Flux (73015 flux in 405.78ms)\n"
              "T40.0: Raw Flux (16408 flux in 367.16ms)\nT40.1: Raw Flux (72467 flux in 403.19ms)\n"
              "T59.0: Raw Flux (2628 flux in 363.13ms)\nT59.1: Raw Flux (4383 flux in 404.40ms)\n"
              "T79.0: Raw Flux (30704 flux in 399.25ms)\nT79.1: Raw Flux (29716 flux in 388.64ms)\n")

    def test_zone_vide_pas_tete_faible(self):
        from greased import analyse
        niveau, texte = analyse.verdict_surface(self.SORTIE)
        self.assertEqual(niveau, "ok")
        self.assertIn("20", texte)

    def test_tete_vraiment_faible(self):
        from greased import analyse
        t = "".join(f"T{c}.0: Raw Flux (20000 flux in 400ms)\nT{c}.1: Raw Flux (70000 flux in 400ms)\n"
                    for c in (0, 40, 79))
        self.assertEqual(analyse.verdict_surface(t)[0], "alerte")


class TestPasDeTeteDecale(unittest.TestCase):
    """12/12/2026 : disquette écrite par le Toshiba (80 pistes) relue en double pas par le TEAC."""
    def test_double(self):
        from greased import analyse
        t = "T0.0: IBM MFM (9/9 sectors)\n" + "".join(
            f"T{c}.0: Ignoring unexpected sector C:{2*c} H:0 R:3 N:2\n" for c in range(1, 20))
        self.assertEqual(analyse.pas_de_tete_decale(t), ("double", 19))

    def test_moitie(self):
        from greased import analyse
        t = "".join(f"T{c}.1: Ignoring unexpected sector C:{c//2} H:1 R:1 N:2\n" for c in range(1, 80, 2))
        self.assertEqual(analyse.pas_de_tete_decale(t)[0], "moitie")

    def test_alerte_pendant_la_lecture(self):
        from greased import analyse
        sv = analyse.SurveillanceSignal()
        alertes = [sv.ligne(f"T{c}.0: Ignoring unexpected sector C:{2*c} H:0 R:{r} N:2")
                   for c in range(1, 6) for r in (1, 2)]
        self.assertEqual(sum(1 for a in alertes if a), 1)      # une seule fois
        self.assertIsNone(alertes[0])                           # pas avant trois cylindres

    def test_rien(self):
        from greased import analyse
        self.assertIsNone(analyse.pas_de_tete_decale("T5.0: Ignoring unexpected sector C:5 H:1 R:3 N:2\n"))


class TestVitesseDecalee(unittest.TestCase):
    """TOSHIBA FDD 5623A0K, 12/12/2026 : 293,3 tr/min à 0,03 % près. Écart constant = réglage, pas frottement."""
    SORTIE = ("Rate: 293.254 rpm ; Period: 204.601 ms\nRate: 293.309 rpm ; Period: 204.563 ms\n"
              "Rate: 293.337 rpm ; Period: 204.543 ms\n***\n"
              "FASTEST:  Rate: 293.337 rpm ; Period: 204.543 ms\nAr.Mean:  Rate: 293.300 rpm ; Period: 204.569 ms\n"
              "Median:   Rate: 293.309 rpm ; Period: 204.563 ms\nSLOWEST:  Rate: 293.254 rpm ; Period: 204.601 ms\n")

    def test_conseil_reglage(self):
        from greased import bilan_lecteur
        p = bilan_lecteur.point_vitesse(self.SORTIE)
        self.assertEqual(p["niveau"], bilan_lecteur.ALERTE)
        self.assertIn("réglage", p["conseil"])
        self.assertNotIn("courroie du lecteur est à réviser", p["conseil"])


class TestBaseLecteurs(unittest.TestCase):
    def test_references_ajoutees(self):
        from greased import base_lecteurs as b
        attendus = {"ALPS DF354H911C": "ALPS DF354H", "DF354H(121F)": "ALPS DF354H",
                    "ALPS ELECTRIC DF354N120F": "ALPS DF354N", "SFD-321B": "SAMSUNG SFD-321B",
                    "MITSUMI D353F3": "MITSUMI D353F3", "Nec Fd1231h": "NEC FD1231H",
                    "TOSHIBA ND-3561GR": "TOSHIBA ND-3561GR", "SONY MP-F11W-U0": "SONY MP-F11W"}
        for nom, modele in attendus.items():
            self.assertEqual(b.chercher(nom)["modele"], modele, nom)
        self.assertEqual(b.chercher("SFD-321B")["tolerance_pct"], 1.5)

    def test_references_525(self):
        from greased import base_lecteurs as b
        attendus = {"DIGITAL RX50": "DEC RX50", "CANON MD5501": "CANON MD5501", "NEC FD1055": "NEC FD1055",
                    "NEC FD1157C": "NEC FD1157C", "MITSUBISHI MF504C-312M": "MITSUBISHI MF504C"}
        for nom, modele in attendus.items():
            self.assertEqual(b.chercher(nom)["modele"], modele, nom)
        self.assertEqual(b.chercher("FD1157C")["tolerance_pct"], 2)
        self.assertEqual(b.chercher("RX50")["faces"], 1)
        self.assertFalse(b.chercher("RX50")["constructeur"])

    def test_favoris(self):
        """12/12/2026 : étoile pour mettre ses lecteurs en tête de liste."""
        from greased import base_lecteurs as b
        noms = b.modeles()
        liste = b.avec_favoris(noms, ["SONY MPF920", "TEAC FD-55GFR", "Inconnu"])
        self.assertEqual(liste[:2], ["★ SONY MPF920", "★ TEAC FD-55GFR"])
        self.assertEqual(len(liste), len(noms))
        self.assertEqual(b.sans_etoile("★ TEAC FD-55GFR"), "TEAC FD-55GFR")
        self.assertEqual(b.chercher(b.sans_etoile("★ SONY MPF920"))["modele"], "SONY MPF920")
        self.assertIn("SONY MPF920", b.suggestions("★ Sony"))

    def test_cle_pas_debut_de_nombre(self):
        from greased import base_lecteurs as b
        self.assertIsNone(b.chercher("Amstrad FD-10"))       # 5¼" : pas le FD-1 3"
        self.assertIsNotNone(b.chercher("Amstrad FD-1"))
        self.assertEqual(b.chercher("PANASONIC JU-475-3BGM")["modele"], "PANASONIC JU-475")   # suffixe après tiret
        self.assertEqual(b.chercher("TEAC FD-55GFR 149-U5")["modele"], "TEAC FD-55GFR")
        self.assertEqual(b.chercher("Ye-Data YD-380B")["tolerance_pct"], 1.5)

    def test_recherche(self):
        from greased import base_lecteurs as bl
        self.assertEqual(bl.chercher("Teac FD-55GFR-149-U")["modele"], "TEAC FD-55GFR")
        self.assertEqual(bl.chercher("fd 55 gfr")["modele"], "TEAC FD-55GFR")       # espaces, minuscules
        self.assertEqual(bl.chercher("FD-55GF")["modele"], "TEAC FD-55GF")
        self.assertIsNone(bl.chercher("SONY MPF920-Z")["pas_ms"])          # non documenté par la source citée
        self.assertEqual(bl.chercher("FD-55GFR")["tolerance_pct"], 1.5)
        self.assertEqual(bl.chercher("TANDON TM100-1")["faces"], 1)
        self.assertEqual(bl.chercher("TM100-2")["faces"], 2)
        self.assertIsNone(bl.chercher("Lecteur inconnu XYZ"))
        self.assertIsNone(bl.chercher("FD"))
        perso = {"Chinon FZ-502": {"format": "5", "pistes": 80, "faces": 2, "notes": [], "source": ""}}
        self.assertTrue(bl.chercher("chinon fz-502", perso)["perso"])

    def test_fiche_completee_par_l_utilisateur(self):
        """La base couvre les lecteurs courants ; l'utilisateur complète ou corrige, et c'est sa valeur qui gagne."""
        from greased import base_lecteurs as bl
        perso = {"TEAC FD-235HF": {"pas_ms": 3, "notes": ["mesuré sur mon exemplaire"], "source": "manuel"}}
        f = bl.chercher("FD-235HF", perso)
        self.assertEqual(f["pas_ms"], 3)
        self.assertEqual(f["format"], "35")                 # le reste vient de la base
        self.assertTrue(f["complete"])
        self.assertIsNone(bl.chercher("FD-235HF")["pas_ms"])    # la base elle-même n'est pas modifiée
        nouveau = {"Epson SMD-340": {"format": "35", "pistes": 80, "faces": 2}}
        self.assertEqual(bl.chercher("epson smd-340", nouveau)["pistes"], 80)

    def test_vitesse_comparee_a_la_fiche(self):
        from greased import base_lecteurs as bl, bilan_lecteur
        def sortie(*v):
            return "\n".join(f"Rate: {x} rpm ; Period: {60000 / x:.3f} ms" for x in v)
        tandon, teac = bl.chercher("TM100-1"), bl.chercher("FD-55GFR")
        p = bilan_lecteur.point_vitesse(sortie(297.6, 297.7, 297.6), tandon)
        self.assertEqual(p["niveau"], "ok")
        self.assertIn("dans la tolérance du TANDON TM100-1", p["resume"])
        p = bilan_lecteur.point_vitesse(sortie(359.6, 359.7, 359.6), tandon)   # 360 alors que la fiche dit 300
        self.assertEqual(p["niveau"], "alerte")
        self.assertIn("prévoit 300", p["resume"])
        self.assertEqual(bilan_lecteur.point_vitesse(sortie(359.6, 359.7), teac)["niveau"], "ok")   # double vitesse
        p = bilan_lecteur.point_vitesse(sortie(303.9, 304.0, 303.9), tandon)     # +1,3 % : dans les ±1,5 % du TM100
        self.assertEqual(p["niveau"], "ok")
        self.assertIn("dans la tolérance", p["resume"])
        p = bilan_lecteur.point_vitesse(sortie(306.0, 306.1, 306.0), tandon)     # +2 % : hors tolérance
        self.assertEqual(p["niveau"], "alerte")
        self.assertIn("±1,5 %", p["resume"])
        self.assertEqual(bilan_lecteur.point_vitesse(sortie(299.9, 300.0), teac)["niveau"], "ok")

    def test_suggestions(self):
        """12/12/2026 : « SONY » tapé ne donnait rien ; « MFP920 » (faute courante) non plus."""
        from greased import base_lecteurs as bl
        self.assertEqual(bl.suggestions("SONY"), ["SONY MP-F11W", "SONY MPF920"])

    def test_point_a_surveiller_nomme(self):
        """12/12/2026 : « un point est à surveiller… mais lequel ? »"""
        from greased import bilan_lecteur as b
        niveau, phrase = b.synthese([b.point("vitesse", "Vitesse de rotation", b.ALERTE, ""),
                                     b.point("tetes", "Têtes de lecture", b.OK, "")])
        self.assertEqual(niveau, b.ALERTE)
        self.assertIn("vitesse de rotation", phrase)

    def test_ecart_vitesse_explique(self):
        from greased import bilan_lecteur as b, base_lecteurs as bl, analyse
        sortie = ("Rate: 293.3 rpm ; Period: 204.6 ms\n" * 3 + "***\nFASTEST:  Rate: 293.4 rpm ; Period: 204.5 ms\n"
                  "Median:   Rate: 293.3 rpm ; Period: 204.6 ms\nSLOWEST:  Rate: 293.2 rpm ; Period: 204.7 ms\n")
        p = b.point_vitesse(sortie, bl.chercher("TOSHIBA FDD 5623A0K"))
        self.assertEqual(p["niveau"], b.ALERTE)
        self.assertIn("2,2", p["resume"])
        self.assertIn("lent", p["resume"])
        niv, texte = analyse.verdict_vitesse(293.3)
        self.assertEqual(niv, "ok")
        self.assertIn("lent", texte)

    def test_fiche_perso_ne_masque_pas_la_base(self):
        """12/12/2026 : une fiche perso « Tandon » masquait la fiche « Tandon TM50-1 »."""
        from greased import base_lecteurs as bl
        perso = {"Tandon": {"format": "5", "pistes": 40}}
        self.assertEqual(bl.chercher("TANDON TM50-1", perso)["modele"], "TANDON TM50-1")
        self.assertEqual(bl.chercher("Tandon", perso)["modele"], "Tandon")
        self.assertEqual(bl.chercher("Mon Tandon bricolé", {"Tandon bricolé": {"pistes": 80}})["modele"],
                         "Tandon bricolé")

    def test_zero_flux_n_est_pas_un_succes(self):
        """12/12/2026, Shugart SA400L : « T0.0: Raw Flux (0 flux in 0.00ms) » affiché « flux capturé »."""
        from greased import analyse
        self.assertEqual(analyse.traduire("T0.0: Raw Flux (0 flux in 0.00ms)")[1], "erreur")
        self.assertEqual(analyse.traduire("T0.0: Raw Flux (73606 flux in 391.68ms)")[1], "ok")
        self.assertEqual(analyse.flux_minimum("T0.0: Raw Flux (0 flux in 0.00ms)\n"), 0)

    def test_liste_alphabetique(self):
        from greased import base_lecteurs as bl
        noms = bl.modeles({"aaa perso": {}})
        self.assertEqual(noms, sorted(noms, key=bl.cle_tri))
        self.assertEqual(noms[0], "aaa perso")
        fav = bl.avec_favoris(noms, ["TEAC FD-55GFR", "SONY MPF920"])
        self.assertEqual(fav[:2], ["★ SONY MPF920", "★ TEAC FD-55GFR"])
        self.assertIn("TEAC FD-55GFR", bl.suggestions("teac"))
        self.assertEqual(len(bl.suggestions("TM100")), 4)
        self.assertEqual(bl.suggestions("S"), [])
        self.assertEqual(bl.chercher("SONY MFP920")["modele"], "SONY MPF920")
        self.assertIn("SONY MPF920", bl.modeles())

    def test_aucune_fiche_sans_source_documentee(self):
        """Règle de la base : chaque valeur chiffrée vient d'une source ; sans source, pas de pas de tête."""
        from greased import base_lecteurs as bl
        for f in bl.fiches():
            if not f["source"]:
                self.assertIsNone(f["pas_ms"], f["modele"])
            self.assertIn(f["format"], ("5", "35", "3"), f["modele"])
            self.assertTrue(bl.resume(f))


class TestAccesCollection(unittest.TestCase):
    def test_nas_qui_ne_repond_pas_ne_fige_pas(self):
        """11/12/2026 : NAS injoignable, os.path.exists bloquait l'interface (appli impossible à fermer)."""
        import time
        from unittest import mock
        from greased import collection
        lent = lambda c: time.sleep(3) or True
        with mock.patch("os.path.exists", lent):
            debut = time.monotonic()
            self.assertIsNone(collection.existe_vite(r"\\SKYLINER\Retro\x.d64", 0.3))
            self.assertLess(time.monotonic() - debut, 1.0)
        self.assertTrue(collection.existe_vite(__file__))
        self.assertFalse(collection.existe_vite(__file__ + ".absent"))

    def test_lettre_deja_reliee(self):
        from greased import rangement
        self.assertEqual(rangement.partage(r"\\SKYLINER\Retro\10_Plateforme"), r"\\skyliner\retro")
        self.assertIsNone(rangement.partage(r"R:\10_Plateforme"))
        connexions = {"R:": r"\\skyliner\Retro", "S:": r"\\autre\partage"}
        self.assertEqual(rangement.lettres_reliees(connexions, r"\\SKYLINER\Retro\10_Plateforme"), ["R:"])

    def test_conseil_identifiants(self):
        from greased import rangement
        err = OSError(13, "Mot de passe incorrect")
        err.winerror = 1326
        texte = rangement.conseil_acces(err, r"\\SKYLINER\Retro\10_Plateforme", {"R:": r"\\SKYLINER\Retro"})
        self.assertIn("domaine", texte)
        self.assertIn("R:", texte)
        self.assertEqual(rangement.conseil_acces(OSError("x"), "/tmp", {}), "")

    def test_racine_trop_basse(self):
        from greased import rangement
        self.assertEqual(rangement.racine_trop_basse(r"R:\10_Plateforme\Apple-II-Commun\Image\Originaux"),
                         r"R:\10_Plateforme")
        self.assertEqual(rangement.racine_trop_basse(r"R:\10_Plateforme\Apple-II-Commun", ["Image", "Docs"]),
                         r"R:\10_Plateforme")
        self.assertIsNone(rangement.racine_trop_basse(r"R:\10_Plateforme", ["Apple-II-Commun", "Amiga"]))


class TestMachineDuFichier(unittest.TestCase):
    """Ma collection : la machine devinée d'après le fichier, pas d'après le dossier (demande du 10/12/2026)."""

    def test_deviner(self):
        from greased import machine as m
        self.assertEqual(m.deviner("Lemmings.adf", 901120), ("Amiga", True))
        self.assertEqual(m.deviner("x.D64"), ("Commodore 64", True))
        self.assertEqual(m.deviner("Choplifter.dsk", 143360), ("Apple II", True))
        self.assertEqual(m.deviner("Golf.dsk", 116480)[0], "Apple II (DOS 3.2)")
        self.assertEqual(m.deviner("Gryzor.dsk", 194816, b"EXTENDED CPC DSK File\r\nDisk-Info\r\n"),
                         ("Amstrad CPC / +3", False))
        self.assertEqual(m.deviner("jeu.dsk", 205056, b"MV - CPCEMU Disk-File\r\n"), ("Amstrad CPC / +3", False))
        self.assertEqual(m.deviner("oric.dsk", 1000, b"MFM_DISK"), ("Oric", True))
        self.assertEqual(m.deviner("VisiCalc.dsk", 102400), ("TRS-80", False))
        self.assertEqual(m.deviner("dos.img", 1474560), ("PC", False))
        self.assertEqual(m.deviner("inconnu.img", 737280), (None, False))     # PC, MSX ou Atari ST : on ne tranche pas
        self.assertEqual(m.deviner("flux.scp", 5000000), (None, False))
        self.assertTrue(m.besoin_entete("Gryzor.dsk", 194816))
        self.assertFalse(m.besoin_entete("Choplifter.dsk", 143360))
        self.assertEqual(m.libelle("MSX", False), "MSX (probable)")
        self.assertEqual(m.libelle(None, False), "")

    def test_index_et_zip(self):
        import zipfile
        from greased import collection
        with tempfile.TemporaryDirectory() as d:
            racine = os.path.join(d, "Retro", "10_Plateforme")
            divers = os.path.join(racine, "Divers")
            os.makedirs(divers)
            open(os.path.join(divers, "Choplifter.dsk"), "wb").write(b"\0" * 143360)
            open(os.path.join(divers, "Gryzor.dsk"), "wb").write(b"EXTENDED CPC DSK File\r\n" + b"\0" * 4000)
            with zipfile.ZipFile(os.path.join(divers, "lot.zip"), "w") as z:
                z.writestr("Lemmings.adf", b"\0" * 901120)
            ix = collection.Index(os.path.join(d, "ix.sqlite"))
            try:                    # fermé avant la suppression du dossier (Windows refuse un fichier ouvert)
                ix.parcourir(os.path.join(d, "Retro"))
                ix.examiner_zips()
                par_nom = {l["nom"]: l for l in ix.chercher("")[0]}
                trouves_amiga = ix.chercher("amiga")[1]
            finally:
                ix.fermer()
            self.assertEqual(par_nom["Choplifter.dsk"]["machine"], "Apple II")
            self.assertEqual(par_nom["Gryzor.dsk"]["machine"], "Amstrad CPC / +3")
            self.assertEqual(par_nom["lot.zip"]["machine"], "Amiga")
            self.assertEqual(par_nom["Choplifter.dsk"]["plateforme"], "Divers")
            self.assertEqual(trouves_amiga, 1)          # la machine se cherche comme un mot du nom


class TestImageMalRangee(unittest.TestCase):
    def test_mal_rangee(self):
        from greased import machine as m
        self.assertTrue(m.mal_rangee("Amstrad CPC / +3", "Apple-II-Commun"))
        self.assertFalse(m.mal_rangee("Apple II", "Apple-II-Commun"))
        self.assertFalse(m.mal_rangee("Amstrad CPC / +3", "Amstrad-6128"))
        self.assertFalse(m.mal_rangee("MSX", "Divers"))                  # dossier neutre : rien à signaler
        self.assertFalse(m.mal_rangee("Commodore 64", "C64"))
        self.assertFalse(m.mal_rangee(None, "Apple-II-Commun"))


class TestIndexAncien(unittest.TestCase):
    def test_zip_deja_lu_relu_pour_la_machine(self):
        """Index d'un essai précédent (sans colonne machine) : les .zip déjà examinés sont relus une fois."""
        import sqlite3
        import zipfile
        from greased import collection
        with tempfile.TemporaryDirectory() as d:
            plat = os.path.join(d, "col", "Amiga")
            os.makedirs(plat)
            zp = os.path.join(plat, "lot.zip")
            with zipfile.ZipFile(zp, "w") as z:
                z.writestr("Lemmings.adf", b"\0" * 10)
            st = os.stat(zp)
            p = os.path.join(d, "ix.sqlite")
            c = sqlite3.connect(p)
            c.execute("CREATE TABLE fichiers (chemin TEXT PRIMARY KEY, plateforme TEXT, nom TEXT, texte TEXT, ext TEXT, "
                      "taille INTEGER, mtime REAL, etat TEXT, raison TEXT, contenu TEXT, zip_vu INTEGER DEFAULT 0)")
            c.execute("INSERT INTO fichiers VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                      (zp, "Amiga", "lot.zip", "lot", ".zip", st.st_size, st.st_mtime, "ok", "", "Lemmings.adf", 1))
            c.commit()
            c.close()
            ix = collection.Index(p)
            try:                    # fermé avant la suppression du dossier (Windows refuse un fichier ouvert)
                ix.parcourir(os.path.join(d, "col"))
                self.assertEqual(ix.zips_a_examiner(), 1)
                ix.examiner_zips()
                self.assertEqual(ix.chercher("")[0][0]["machine"], "Amiga")
            finally:
                ix.fermer()


class TestCorrectionMachine(unittest.TestCase):
    """Clic droit dans Ma collection : la machine corrigée à la main l'emporte, survit à la reconstruction de
    l'index, et sert au filtre Machine (demande du 10/12/2026)."""

    def test_correction_et_filtre(self):
        from greased import collection, machine as m
        with tempfile.TemporaryDirectory() as d:
            jeux = os.path.join(d, "col", "30_Outil", "FinalGROM99", "06-Games")
            os.makedirs(jeux)
            for nom in ("atari.dsk", "parsec.dsk"):
                open(os.path.join(jeux, nom), "wb").write(b"\0" * 184320)    # TI-99 sans en-tête reconnu
            ix = collection.Index(os.path.join(d, "ix.sqlite"))
            try:
                ix.parcourir(os.path.join(d, "col"))
                chemins = ix.chemins_du_dossier(jeux)
                self.assertEqual(len(chemins), 2)
                self.assertEqual(ix.chercher("", machine="PC")[1], 2)            # « PC (probable) » deviné
                ix.corriger(chemins, "TI-99/4A")
                lignes, total = ix.chercher("", machine="TI-99/4A")
                self.assertEqual((total, lignes[0]["machine_sure"]), (2, 2))
                self.assertEqual(m.libelle("TI-99/4A", 2), "TI-99/4A (corrigée)")
                self.assertIn("TI-99/4A", ix.machines())
                self.assertEqual(ix.chercher("ti 99")[1], 2)                    # la correction se cherche aussi
                ix.parcourir(os.path.join(d, "col"))                              # reconstruction : gardée
                self.assertEqual(ix.chercher("", machine="TI-99/4A")[1], 2)
                ix.corriger(chemins[:1], None)
                self.assertEqual(ix.chercher("", machine="TI-99/4A")[1], 1)
                self.assertEqual(ix.chercher("", machine=collection.INCONNUE)[1], 0)
            finally:
                ix.fermer()

    def test_contenu_reconnu(self):
        from greased import machine as m
        ti = b"GAMES".ljust(10) + b"\x00\x00\x00DSK"
        self.assertEqual(m.deviner("atari.dsk", 184320, ti), ("TI-99/4A", True))
        mac = bytearray(1100)
        mac[1024:1026] = b"BD"
        self.assertEqual(m.deviner("At Ease Installer.img", 1474560, bytes(mac)), ("Macintosh", True))
        dos = bytearray(1100)
        dos[0], dos[510:512] = 0xEB, b"\x55\xaa"
        self.assertEqual(m.deviner("dos.img", 1474560, bytes(dos)), ("PC", True))
        self.assertEqual(m.deviner("disk.img", 819200), ("Macintosh", False))


class TestTailleImage(unittest.TestCase):
    def test_taille_comparee_au_format(self):
        import tempfile
        from greased import formats
        d = tempfile.mkdtemp()
        bon = os.path.join(d, "jeu.po"); open(bon, "wb").write(b"\0" * 819200)
        petit = os.path.join(d, "dos.po"); open(petit, "wb").write(b"\0" * 143360)
        self.assertEqual(formats.octets_attendus("mac.800"), 819200)
        self.assertIsNone(formats.taille_incoherente(bon, "mac.800"))
        self.assertEqual(formats.taille_incoherente(petit, "mac.800"), (143360, 819200))
        self.assertIsNone(formats.taille_incoherente(petit, "apple2.prodos.140"))

    def test_images_de_test(self):
        from greased import images_test, formats
        for profil in images_test.GEOMETRIES:
            if profil == "commodore.1541":
                continue    # .d64 standard de 35 pistes ; le profil gw en prévoit 40 (test_image_c64)
            donnees = images_test.contenu(profil)
            self.assertEqual(len(donnees), formats.octets_attendus(profil), profil)
        d = images_test.contenu("ibm.720")
        # secteur n° 3 de la face 1 du cylindre 5 : (5 × 2 + 1) × 9 + 2
        self.assertTrue(d[((5 * 2 + 1) * 9 + 2) * 512:].startswith(b"GreasED test 720K  C05 H1 S3 "))

    def test_etiquette_vitesse_fixe(self):
        from greased import etiquettes
        d = etiquettes.donnees("B", "TEAC FD-55GFR", "5", "80", "2", mesure={"etat": "disquette", "rpm": 359.0,
                                                                          "vitesse_fixe": True})
        self.assertIn("360 tr/min fixe", d["caracteristiques"])
        self.assertNotIn("300/360", d["caracteristiques"])
        self.assertTrue(any("vitesse fixe 360" in n for n in d["non"]))

    def test_images_apple2(self):
        from greased import images_test
        d = images_test.contenu("apple2.appledos.140")
        vtoc = d[17 * 16 * 256:]
        self.assertEqual((vtoc[1], vtoc[2], vtoc[3], vtoc[0x34], vtoc[0x35]), (17, 15, 3, 35, 16))
        self.assertEqual(vtoc[0x38:0x3C], bytes(4))                  # piste 0 occupée
        self.assertEqual(vtoc[0x38 + 4 * 17:0x3A + 4 * 17], bytes(2))  # piste 17 (catalogue) occupée
        self.assertTrue(d[(5 * 16 + 3) * 256:].startswith(b"GreasED test DOS 3.3  piste 05 secteur 03 "))
        self.assertTrue(images_test.nom_fichier("apple2.appledos.140").endswith(".do"))
        p = images_test.contenu("apple2.prodos.140")
        self.assertEqual(p[2 * 512 + 5:2 * 512 + 17], b"GREASED.TEST")
        self.assertEqual(int.from_bytes(p[2 * 512 + 41:2 * 512 + 43], "little"), 280)
        self.assertTrue(p[100 * 512:].startswith(b"GreasED test Apple II 140K  bloc 100  piste 12 "))

    def test_image_c64(self):
        from greased import images_test
        d = images_test.contenu("commodore.1541")
        self.assertEqual(len(d), 174848)                        # 683 secteurs de 256 octets
        bam = d[357 * 256:358 * 256]                            # piste 18, secteur 0
        self.assertEqual(bam[0:3], bytes([18, 1, 0x41]))
        self.assertEqual(bam[4 * 18], 17)                       # piste 18 : 19 secteurs, BAM et répertoire pris
        self.assertEqual(sum(bam[4 * t] for t in range(1, 36) if t != 18), 664)   # « 664 BLOCKS FREE »
        self.assertEqual(bam[0x90:0x9C], b"GREASED TEST")
        self.assertTrue(d[(21 + 4) * 256:].startswith(b"GreasED test C64 1541  piste 02 secteur 04 "))
        self.assertTrue(images_test.nom_fichier("commodore.1541").endswith(".d64"))



class TestDoubleVitesse(unittest.TestCase):
    def test_commande_broche(self):
        self.assertEqual(commandes.regler_broche(["gw"], 2, "h"), ["gw", "pin", "set", "2", "H"])
        with self.assertRaises(commandes.ErreurParametre):
            commandes.regler_broche(["gw"], 2, "x")

    def test_verdicts(self):
        self.assertEqual(analyse.verdict_double_vitesse(300.2, 359.6)[0], "ok")
        self.assertIn("«\u00a0Broche\u00a02\u00a0=\u00a0H\u00a0»", analyse.verdict_double_vitesse(300.2, 359.6)[1])
        self.assertIn("=\u00a0L\u00a0» pour les disquettes double", analyse.verdict_double_vitesse(359.6, 300.2)[1])
        self.assertIn("Vitesse fixe de 360", analyse.verdict_double_vitesse(359.0, 359.1)[1])
        self.assertIn("Vitesse fixe de 300", analyse.verdict_double_vitesse(300.0, 300.4)[1])
        self.assertEqual(analyse.verdict_double_vitesse(None, 300)[0], "erreur")


class TestBilanDoubleVitesse(unittest.TestCase):
    def test_note_double_vitesse(self):
        from greased import bilan_lecteur, base_lecteurs
        sortie = "\n".join(f"Rate: {359.0 + k * 0.01:.3f} rpm ; Period: 167.1 ms" for k in range(10))
        p = bilan_lecteur.point_vitesse(sortie, base_lecteurs.chercher("TEAC FD-55GFR"))
        self.assertIn("double vitesse", str(p).lower())
        p = bilan_lecteur.point_vitesse(sortie, base_lecteurs.chercher("TEAC FD-55G / GR"))
        self.assertNotIn("Lecteur à double vitesse", str(p))


class TestDoubleVitesseMemorisee(unittest.TestCase):
    def test_vitesse_profil_et_niveaux(self):
        self.assertEqual(formats.vitesse_profil("ibm.360"), 300)
        self.assertEqual(formats.vitesse_profil("ibm.1200"), 360)
        self.assertEqual(formats.vitesse_profil("apple2.appledos.140"), 300)
        self.assertIsNone(formats.vitesse_profil("inconnu"))
        self.assertEqual(analyse.niveaux_double_vitesse(359.0, 299.2), {"300": "L", "360": "H"})
        self.assertIsNone(analyse.niveaux_double_vitesse(359.0, 359.1))

    def test_bilan_dit_la_vitesse_dd(self):
        from greased import bilan_lecteur, base_lecteurs
        dv = {"300": "L", "360": "H", "rpm": [359.0, 299.2], "date": "17/12/2026"}
        sortie = "\n".join(f"Rate: {299.2 + k * 0.01:.3f} rpm ; Period: 200.5 ms" for k in range(10))
        p = bilan_lecteur.point_vitesse(sortie, base_lecteurs.chercher("TEAC FD-55GFR"), dv)
        self.assertIn("attendu : 300", str(p))
        self.assertIn("double densité", str(p))
        self.assertEqual(p["niveau"], "ok")
        sortie = "\n".join(f"Rate: {359.0 + k * 0.01:.3f} rpm ; Period: 167.1 ms" for k in range(10))
        self.assertIn("refaites", str(bilan_lecteur.point_vitesse(sortie, base_lecteurs.chercher("TEAC FD-55GFR"), dv)))
        p = bilan_lecteur.point_vitesse(sortie, base_lecteurs.chercher("TEAC FD-55GFR"), None, (359.0, 359.1))
        self.assertIn("Vitesse fixe", p["resume"])
        self.assertIn("autre lecteur", p["conseil"])


class TestDoubleVitesseRenommage(unittest.TestCase):
    def test_suit_le_meme_modele(self):
        from greased import inventaire
        config = {"double_vitesse": {"B": {"300": "L", "360": "H", "nom": "TEAC FD-55GFR (2b)"}}}
        # même modèle, autre exemplaire possible (deux TEAC FD-55GFR) : oublié aussi
        inventaire.suivre_double_vitesse(config, "B", "TEAC FD-55GFR (2b)", "TEAC FD-55GFR")
        self.assertNotIn("B", config["double_vitesse"])


class TestInventaireDoubleVitesse(unittest.TestCase):
    def test_vitesses_et_effacement(self):
        from greased import inventaire, etiquettes
        config = {"nom_lecteur": {"B": "TEAC FD-55GFR (2)"}, "format_lecteur": {"B": "5"},
                  "double_vitesse": {"B": {"300": "L", "360": "H", "nom": "TEAC FD-55GFR (2)"}}}
        f = inventaire.depuis_adresse(config, "B", {"etat": "disquette", "rpm": 299.2})
        self.assertEqual(f["vitesses"], "300/360")
        d = etiquettes.donnees("B", "TEAC FD-55GFR (2)", "5", "80", "2", mesure={"etat": "disquette", "rpm": 299.2,
                                                                                 "vitesses": "300/360"})
        self.assertIn("300/360 tr/min (double vitesse)", d["releve"])
        inventaire.noter_ecriture(config, "B", "ibm.360", True)
        inventaire.effacer_mesures(config, "TEAC FD-55GFR (2)")
        f = inventaire.lecteurs(config)["TEAC FD-55GFR (2)"]
        self.assertNotIn("rpm", f)
        self.assertNotIn("adresse", f)
        self.assertIn("ibm.360", f["ecritures"])


class TestExportCollection(unittest.TestCase):
    def test_csv_et_html(self):
        from greased import collection
        with tempfile.TemporaryDirectory() as d:
            idx = collection.Index(os.path.join(d, "c.sqlite"))
            idx.con.execute("INSERT INTO fichiers (chemin, plateforme, nom, texte, ext, taille, mtime, etat) "
                            "VALUES (?,?,?,?,?,?,?,?)", (os.path.join(d, "Apple II", "Wizardry <1>.do"), "Apple II",
                                                       "Wizardry <1>", "wizardry", ".do", 143360, 0, "ok"))
            lignes, total = idx.chercher(limite=None)
            self.assertEqual(total, 1)
            csv_ = os.path.join(d, "a.csv")
            html_ = os.path.join(d, "a.html")
            collection.exporter_csv(lignes, csv_)
            collection.exporter_html(lignes, html_, "Ma collection")
            texte = open(csv_, encoding="utf-8-sig").read()
            self.assertIn("Wizardry <1>;Apple II", texte)
            page = open(html_, encoding="utf-8").read()
            self.assertIn("Wizardry &lt;1&gt;", page)
            self.assertNotIn("Wizardry <1>", page)
            idx.fermer()


class TestLectureCiblee(unittest.TestCase):
    def test_plages_et_commande(self):
        from greased import lecture_ciblee as lc
        self.assertEqual(lc.plages([9, 3, 4, 5, 5]), "3-5,9")
        self.assertEqual(lc.plages([0, 39, 79]), "0,39,79")
        d = tempfile.gettempdir()            # /tmp n'existe pas sous Windows (build du 17/12/2026)
        args = lc.commande(["gw"], "B", os.path.join(d, "x.scp"), [0, 39, 79], faces="0", revs="1")
        self.assertEqual(args[args.index("--tracks") + 1], "c=0,39,79:h=0")
        self.assertNotIn("--format", args)
        args = lc.commande_pistes(["gw"], "A", os.path.join(d, "y.scp"), [(3, 0), (4, 1)], pas=2)
        self.assertIn("c=3-4:h=0-1:step=2", args[args.index("--tracks") + 1])
        with self.assertRaises(commandes.ErreurParametre):
            lc.commande(["gw"], "A", os.path.join(d, "z.scp"), [])

    def test_pistes_incompletes(self):
        from greased import lecture_ciblee as lc
        sortie = "Cyl-> 0\nH. S: 0123\n0. 0: ..X.\n0. 1: ....\n1. 0: ...X\n1. 1: ....\n"
        self.assertEqual(lc.pistes_incompletes(sortie), [(2, 0), (3, 1)])
        self.assertEqual(lc.texte_pistes([(2, 0), (3, 1)]), "2.0, 3.1")


class TestEcritureReussieGardee(unittest.TestCase):
    def test_echec_apres_reussite(self):
        from greased import inventaire
        config = {"nom_lecteur": {"A": "MITSUMI D359M3"}, "format_lecteur": {"A": "35"}}
        inventaire.noter_ecriture(config, "A", "ibm.1440", False)
        self.assertFalse(inventaire.lecteurs(config)["MITSUMI D359M3"]["ecritures"]["ibm.1440"]["ok"])
        inventaire.noter_ecriture(config, "A", "ibm.1440", True)
        inventaire.noter_ecriture(config, "A", "ibm.1440", False)
        r = inventaire.lecteurs(config)["MITSUMI D359M3"]["ecritures"]["ibm.1440"]
        self.assertTrue(r["ok"])
        self.assertEqual(r["echecs"], 1)


class TestProtectionProbable(unittest.TestCase):
    def grille(self, pistes_vides=(), trous=()):
        lignes = ["Cyl-> 0         1         2         3    ", "H. S: 01234567890123456789012345678901234"]
        for k in range(16):
            lignes.append(f"0.{k:2d}: " + "".join("X" if c in pistes_vides or (c, k) in trous else "."
                                                 for c in range(35)))
        return "\n".join(lignes)

    def test_pistes_entieres_ou_secteurs_epars(self):
        self.assertTrue(analyse.protection_probable(self.grille(pistes_vides=range(3, 35))))
        epars = [(c, (c * 7) % 16) for c in range(0, 35, 2)] + [(c, (c * 3) % 16) for c in range(1, 35, 3)]
        self.assertFalse(analyse.protection_probable(self.grille(trous=epars)))
        self.assertFalse(analyse.protection_probable("rien"))


class TestCylindresScp(unittest.TestCase):
    def test_entete(self):
        import struct
        d = os.path.join(tempfile.mkdtemp(), "a.scp")
        tete = bytearray(16 + 4 * 168); tete[:3] = b"SCP"; tete[7] = 79
        for t in range(80):
            struct.pack_into("<I", tete, 16 + 4 * t, 1000 + t)
        open(d, "wb").write(tete)
        self.assertEqual(formats.cylindres_scp(d), 40)       # PC 360 Ko : 40 cylindres, 2 faces
        self.assertIsNone(formats.cylindres_scp(__file__))


class TestLecturesNotees(unittest.TestCase):
    def test_lecture_par_format_et_compteur(self):
        from greased import inventaire
        config = {"nom_lecteur": {"B": "TEAC FD-55GFR"}}
        inventaire.noter_lecture(config, "B", "apple2.appledos.140", 560, 560)
        inventaire.noter_lecture(config, "B", "apple2.appledos.140", 552, 560)
        inventaire.noter_lecture(config, "B", None)                   # flux brut : compté, sans format
        inventaire.noter_lecture(config, "A", "ibm.720", 1440, 1440)  # pas de nom à A : rien n'est noté
        fiche = inventaire.lecteurs(config)["TEAC FD-55GFR"]
        self.assertEqual(fiche["nb_lectures"], 3)
        l = fiche["lectures"]["apple2.appledos.140"]
        self.assertEqual((l["nb"], l["completes"], l["ok"], l["trouves"], l["attendus"]), (2, 1, False, 552, 560))
        self.assertEqual(len(inventaire.lecteurs(config)), 1)


class TestPartageCompatibilite(unittest.TestCase):
    def test_modele_de_la_base_seulement(self):
        from greased import inventaire, compatibilite
        config = {"nom_lecteur": {"A": "MITSUMI D359M3", "B": "Lecteur de tonton Gérard"}}
        inventaire.noter_ecriture(config, "A", "mac.800", True)
        inventaire.noter_lecture(config, "B", "ibm.720", 1440, 1440)
        t = compatibilite.texte(config, "0.25.0", "1.23")
        self.assertIn("MITSUMI D359M3", t)
        self.assertIn("`mac.800`", t)
        self.assertNotIn("Gérard", t)                 # nom saisi librement : jamais envoyé
        self.assertIn("modèle inconnu", t)
        self.assertIsNone(compatibilite.texte({}, "0.25.0", "1.23"))


class TestEcrituresTestees(unittest.TestCase):
    def test_resultat_note_puis_etiquette(self):
        from greased import inventaire, etiquettes
        config = {"nom_lecteur": {"A": "MITSUMI D359M3"}, "format_lecteur": {"A": "35"}}
        inventaire.noter_ecriture(config, "A", "mac.800", True)
        inventaire.noter_ecriture(config, "A", "ibm.1440", False)
        inventaire.noter_ecriture(config, "B", "ibm.720", True)      # pas de nom à B : rien n'est noté
        fiche = inventaire.lecteurs(config)["MITSUMI D359M3"]
        self.assertEqual(set(fiche["ecritures"]), {"mac.800", "ibm.1440"})
        self.assertEqual(len(inventaire.lecteurs(config)), 1)
        inventaire.noter(config, "MITSUMI D359M3", ecritures={"ibm.720": {"ok": True, "date": "2026-12-13"}})
        self.assertEqual(len(inventaire.lecteurs(config)["MITSUMI D359M3"]["ecritures"]), 3)
        d = etiquettes.donnees("A", "MITSUMI D359M3", "35", "80", "2", ecritures=fiche["ecritures"])
        self.assertIn("Mac/IIGS 800 Ko", d["ecrit_oui"])
        self.assertIn("PC 1,44 Mo", d["ecrit_non"])
        self.assertIn("Écriture testée", etiquettes.page([d]))


class TestPasDeTeteEcriture(unittest.TestCase):
    """21/12/2026 : DiagED (.do) écrit pour un //c, démarrage OK puis « piste 2 » lue à la place de la piste 1 :
    signature d'un format 40 pistes écrit en pas simple sur un lecteur 80 pistes."""

    def _app(self, memo):
        try:
            from greased.pages import ecrire, lire
        except ImportError:
            self.skipTest("tkinter absent")

        class Var:
            def __init__(self, v=""):
                self.v = v

            def get(self):
                return self.v

            def set(self, v):
                self.v = v

        class App(ecrire.EcritureMixin, lire.LectureMixin):
            pass
        app = App.__new__(App)
        app.config = {"pistes_lecteur": {"B": memo}, "nom_lecteur": {"B": "TEAC FD-55GFR"}}
        app.lecteurs = {}
        app.journaliser = lambda *a, **k: None
        app.racine = type("R", (), {"after_idle": lambda self, f: None})()
        app.prefixe = ["gw"]
        app.e_drive, app.e_cyl, app.e_faces, app.e_pas = Var("B"), Var(), Var(), Var("1")
        f = os.path.join(tempfile.mkdtemp(), "diag2.do")
        with open(f, "wb") as fh:
            fh.write(bytes(143360))
        app.e_fichier = Var(f)
        for nom in ("e_noverify", "e_preerase", "e_eraseempty", "e_reverse", "e_hard"):
            setattr(app, nom, Var(False))
        app.e_retries, app.var_device, app.e_densel, app.e_fake = Var(), Var(), Var(), Var()
        app._densel_effectif = lambda code, nom, v: v
        app.double_vitesse = lambda code: None
        app.vitesse_fixe_360 = lambda code: False
        return app

    def test_pas_garde_apres_remise_a_zero_du_champ(self):
        from unittest import mock
        app = self._app("80")
        app._pistes_confirmees = {"B"}
        with mock.patch("greased.execution.enregistrer_config"):
            self.assertTrue(app._pas_pour_format_40_pistes("B", "apple2.appledos.140", app.e_pas, app.e_cyl))
        pas = app.e_pas.get()
        app.e_pas.set("")          # ce que fait after_idle pendant la fenêtre de confirmation
        args = app._commande_ecriture("apple2.appledos.140", pas)
        self.assertIn("c=0-34:step=2", args)
        self.assertIn("Double pas : OUI", app._ligne_pas_de_tete("apple2.appledos.140", pas)[0])

    def test_reponse_40_contraire_a_la_fiche_reposee(self):
        from unittest import mock
        app = self._app("40")
        with mock.patch("greased.pages.lire.Dialogue") as dlg, mock.patch("greased.execution.enregistrer_config"):
            dlg.return_value.resultat = "80"
            self.assertTrue(app._pas_pour_format_40_pistes("B", "apple2.appledos.140", app.e_pas, app.e_cyl))
            self.assertIn("80 pistes", dlg.call_args[0][2])     # le nom peut être périmé : on demande
        self.assertEqual(app.e_pas.get(), "2")
        self.assertEqual(app.config["pistes_lecteur"]["B"], "80")

    def test_alerte_pas_simple_et_memorisation_80(self):
        from unittest import mock
        app = self._app("40")
        app.config["nom_lecteur"] = {}
        alerte = app._alerte_pas_simple("apple2.appledos.140", "")
        self.assertIn("pas simple", alerte)
        self.assertIsNone(app._alerte_pas_simple("apple2.appledos.140", "2"))
        self.assertIsNone(app._alerte_pas_simple("ibm.1440", ""))
        app.config["nom_lecteur"] = {"B": "Tandon TM100-2"}
        self.assertIsNone(app._alerte_pas_simple("apple2.appledos.140", ""))
        with mock.patch("greased.execution.enregistrer_config"):
            app._memoriser_lecteur_80_pistes("B")
        self.assertEqual(app.config["pistes_lecteur"]["B"], "80")

    def test_360_tr_min_mesure_impose_le_double_pas(self):
        """21/12/2026 : TEAC noté « 40 pistes » ; relecture de DiagED en pas simple, piste 1 vide."""
        import datetime
        from unittest import mock
        app = self._app("40@300")
        app.config["nom_lecteur"] = {}
        app.lecteurs = {"B": {"etat": "ok", "rpm": 359.0,
                              "date": datetime.datetime.now().strftime("%d/%m à %H:%M")}}
        with mock.patch("greased.pages.lire.Dialogue") as dlg, mock.patch("greased.execution.enregistrer_config"):
            self.assertTrue(app._pas_pour_format_40_pistes("B", "apple2.appledos.140", app.e_pas, app.e_cyl))
            dlg.assert_not_called()
        self.assertEqual(app.e_pas.get(), "2")
        self.assertTrue(app.config["pistes_lecteur"]["B"].startswith("80"))

    def test_tandon_a_la_place_du_teac_pas_force(self):
        """Tandon 40 pistes (300 tr/min) branché en B, où le TEAC était noté : rien n'est forcé en 80."""
        import datetime
        app = self._app("40@300")
        app.double_vitesse = lambda code: {"300": "L", "360": "H"}      # souvenir du TEAC, même nom
        app.lecteurs = {"B": {"etat": "ok", "rpm": 299.5,
                              "date": datetime.datetime.now().strftime("%d/%m à %H:%M")}}
        self.assertIsNone(app._preuve_80_pistes("B"))
        app.lecteurs["B"] = {"etat": "ok", "rpm": 359.0, "date": "01/01 à 00:01"}   # mesure ancienne
        self.assertIsNone(app._preuve_80_pistes("B"))


class TestGardeFousEcriture(unittest.TestCase):
    """21/12/2026 : DiagED pour Apple II, TEAC puis Tandon, « Verify Failure » à la piste 0."""

    def test_lecteur_qui_n_ecrit_pas(self):
        avant = "Reading c=0:h=0 revs=1\nT0.0: Raw Flux (43638 flux in 213.46ms)"
        niveau, texte = analyse.verdict_ecriture(avant, "T0.0: Raw Flux (81758 flux in 398.50ms)")
        self.assertEqual(niveau, "erreur")          # deux tours (index manqué) : toujours ~41 000 par tour
        self.assertIn("Rien n'a été écrit", texte)
        self.assertIn("broche 24", texte)
        self.assertEqual(analyse.verdict_ecriture(avant, "T0.0: Raw Flux (212 flux in 200.10ms)")[0], "ok")
        self.assertEqual(analyse.verdict_ecriture("T0.0: Raw Flux (30 flux in 200.0ms)", avant)[0], "alerte")
        self.assertEqual(analyse.verdict_ecriture("", avant)[0], "erreur")

    def test_no_index_sans_rien_avoir_fait(self):
        self.assertTrue(analyse.no_index_avant_toute_piste(
            "Format apple2.appledos.140\nWriting c=0-34:h=0:step=2\nCommand Failed: GetFluxStatus: No Index"))
        self.assertTrue(analyse.no_index_avant_toute_piste(
            "Reading c=0-1,17-18,40:h=0-1 revs=2\nCommand Failed: GetFluxStatus: No Index"))
        self.assertFalse(analyse.no_index_avant_toute_piste(
            "T0.0: Writing Track (Flux: 200.0ms period)\nT1.0 -> Drive 2.0: Writing Track\nNo Index"))
        self.assertFalse(analyse.no_index_avant_toute_piste("T0.0: Verify Failure"))

    def test_outil_au_catalogue(self):
        from greased import outils
        o = outils.outil("ecrit")
        self.assertTrue(o["ecrit"])
        self.assertIn("piste 0", o["aide"])

    def test_echange_de_lecteur_vu_par_la_vitesse(self):
        from unittest import mock
        try:
            from greased.pages import verification
        except ImportError:
            self.skipTest("tkinter absent")

        class App(verification.VerificationMixin):
            pass
        app = App.__new__(App)
        app.config = {"nom_lecteur": {"B": "TEAC FD-55GFR"}}
        notes = []
        app.journaliser = lambda t, *a: notes.append(t)
        with mock.patch("greased.execution.enregistrer_config"):
            app._controler_modele("B", 359.0)                 # le TEAC au repos : référence notée
            self.assertNotIn("B", app._modele_douteux)
            app._controler_modele("B", 298.1)                 # Tandon à sa place, même nom : signalé
        self.assertIn("B", app._modele_douteux)
        self.assertIn("Mes lecteurs", notes[-1])
        app.config["nom_lecteur"]["B"] = "Tandon TM100-2"     # fiche : 300 tr/min
        with mock.patch("greased.execution.enregistrer_config"):
            app._controler_modele("B", 298.1)
        self.assertNotIn("B", app._modele_douteux)
        with mock.patch("greased.execution.enregistrer_config"):
            app._controler_modele("B", 359.0)
        self.assertIn("B", app._modele_douteux)

    def test_modele_80_pistes_verifie_suffit(self):
        """« Je ne mets pas automatiquement ce réglage ? » (Lyssois, 21/12/2026) : TEAC déclaré et vu à la
        vérification, le double pas se règle seul, sans question."""
        from unittest import mock
        try:
            from greased.pages import ecrire, lire
        except ImportError:
            self.skipTest("tkinter absent")
        app = TestPasDeTeteEcriture._app(self, "")
        app.config["vitesse_repos"] = {"B": {"nom": "TEAC FD-55GFR", "classe": "300"}}
        with mock.patch("greased.pages.lire.Dialogue") as dlg, mock.patch("greased.execution.enregistrer_config"):
            self.assertTrue(app._pas_pour_format_40_pistes("B", "apple2.appledos.140", app.e_pas, app.e_cyl))
            dlg.assert_not_called()
        self.assertEqual(app.e_pas.get(), "2")
        app2 = TestPasDeTeteEcriture._app(self, "")
        app2.config["vitesse_repos"] = {"B": {"nom": "TEAC FD-55GFR", "classe": "300"}}
        app2._modele_douteux = {"B": "autre vitesse"}          # autre lecteur soupçonné : on demande
        with mock.patch("greased.pages.lire.Dialogue") as dlg, mock.patch("greased.execution.enregistrer_config"):
            dlg.return_value.resultat = None
            self.assertFalse(app2._pas_pour_format_40_pistes("B", "apple2.appledos.140", app2.e_pas, app2.e_cyl))
            dlg.assert_called_once()


class TestDeuxImg(unittest.TestCase):
    """.2mg (21/12/2026) : en-tête retiré, données copiées telles quelles, original intact."""

    def _fabriquer(self, donnees, fmt, longueur=None, blocs=0):
        import struct
        entete = bytearray(64)
        entete[:4] = b"2IMG"
        entete[4:8] = b"GRSD"
        struct.pack_into("<HH", entete, 8, 64, 1)
        struct.pack_into("<IIIII", entete, 12, fmt, 0, blocs, 64, len(donnees) if longueur is None else longueur)
        d = tempfile.mkdtemp()
        chemin = os.path.join(d, "Jeu disque 1.2mg")
        with open(chemin, "wb") as f:
            f.write(bytes(entete) + donnees + b"COMMENTAIRE")
        return chemin

    def test_prodos_800(self):
        from greased import deux_img, images_test
        donnees = images_test.contenu("mac.800")
        chemin = self._fabriquer(donnees, 1)
        avant = open(chemin, "rb").read()
        copie = deux_img.convertir(chemin)
        self.assertTrue(copie.endswith("Jeu disque 1.po"))
        self.assertEqual(open(copie, "rb").read(), donnees)
        self.assertEqual(open(chemin, "rb").read(), avant)          # original intact
        self.assertEqual(deux_img.convertir(chemin), copie)          # une seule conversion par séance

    def test_prodos_longueur_par_blocs(self):
        from greased import deux_img, images_test
        donnees = images_test.contenu("mac.800")
        copie = deux_img.convertir(self._fabriquer(donnees, 1, longueur=0, blocs=1600))
        self.assertEqual(os.path.getsize(copie), 819200)

    def test_dos_140(self):
        from greased import deux_img, formats, images_test
        donnees = images_test.contenu("apple2.appledos.140")
        copie = deux_img.convertir(self._fabriquer(donnees, 0))
        self.assertTrue(copie.endswith(".do"))
        self.assertEqual(formats.profil_apple(copie), ("apple2.appledos.140", True))

    def test_refus(self):
        from greased import deux_img
        with self.assertRaises(deux_img.Erreur2mg):
            deux_img.convertir(self._fabriquer(bytes(232960), 2))        # nibbles
        with self.assertRaises(deux_img.Erreur2mg):
            deux_img.convertir(self._fabriquer(bytes(1000), 1))          # taille inconnue
        with self.assertRaises(deux_img.Erreur2mg):
            deux_img.lire_entete(b"PAS UN 2MG" + bytes(80))

    def test_collection(self):
        from greased import collection
        self.assertEqual(collection.classer("Karateka.2mg")[0], collection.OK)

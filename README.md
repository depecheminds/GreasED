# GreasED

**Interface graphique en français pour [Greaseweazle](https://github.com/keirf/greaseweazle)** — by Emmanuel D.

Lire une disquette vers un fichier image, écrire une image sur disquette, convertir des images,
effacer une disquette, nettoyer les têtes, interroger l'appareil et mettre à jour son firmware,
sans taper une seule commande.

GreasED ne traite pas les disquettes lui-même : il construit et lance les outils officiels `gw`,
puis traduit et explique leurs résultats.

![Lire une disquette](docs/captures/1-lire.jpg)

## Télécharger (Windows)

Page **[Releases](../../releases)** du dépôt → fichier `GreasED-vX.Y.Z-windows.zip`.

1. Décompressez **tout** le zip.
2. Lancez `GreasED.exe`.

Python n'est pas nécessaire et les outils Greaseweazle 1.23 sont inclus. Windows SmartScreen peut
avertir au premier lancement (programme non signé) : « Informations complémentaires » →
« Exécuter quand même ».

## Fonctions

- **Choix du format par machine** : on choisit l'ordinateur d'origine (PC, Amiga, Atari ST,
  C64, Mac, Apple II, MSX, Thomson, BBC, Spectrum…) puis le format ; une fiche indique les
  machines concernées, le type de disquette, la géométrie et le fichier conseillé.
- **Lire une disquette** : choix guidé du lecteur, du profil de format et du type d'image,
  aperçu du nom de fichier, ajout de la date, **série de disquettes** numérotées (-001, -002…)
  avec enchaînement « disquette suivante », jamais d'écrasement d'un fichier existant.
- **Écrire une disquette** : format présélectionné d'après l'extension et la taille de l'image,
  double confirmation.
- **Convertir une image** : par exemple `.scp` → `.img` / `.adf` / `.hfe`.
- **Appareil et outils** : détection, mesure de vitesse du lecteur, retour en piste 0,
  effacement, nettoyage des têtes, réinitialisation, mise à jour du firmware.
- **Journal et aide** : déroulement traduit, sortie brute de `gw`, copie des détails d'erreur,
  fiches de dépannage (No Index, Track 0 not found, Flux Overflow…), glossaire.
- Explications détaillées repliables (ⓘ), réglages mémorisés d'une session à l'autre.

## Captures d'écran

| | |
|---|---|
| ![Lire une disquette](docs/captures/1-lire.jpg) | ![Écrire une disquette](docs/captures/2-ecrire.jpg) |
| **Lire une disquette** | **Écrire une disquette** |
| ![Convertir une image](docs/captures/3-convertir.jpg) | ![Appareil et outils](docs/captures/4-appareil.jpg) |
| **Convertir une image** | **Appareil et outils** |
| ![Journal et aide](docs/captures/5-journal.jpg) | |
| **Journal et aide** | |

## Lancer depuis les sources

Prérequis : Python 3.8+ avec Tkinter, et les outils Greaseweazle.

- Windows : `py lancer_greased.pyw` ou double-clic sur `lancer_greased.bat`.
  Placez le dossier décompressé `greaseweazle-1.23` à côté de GreasED (ou dans son dossier
  parent) : il est trouvé automatiquement. Sinon, bouton « Choisir gw… ». `gw.exe` ne
  fonctionne pas seul, sans les fichiers de son archive.
- Linux / macOS : `python3 lancer_greased.pyw`, avec `gw` dans le PATH (et la règle udev
  sous Linux).

Réglages : `%APPDATA%\GreasED\reglages.json` (Windows) ou `~/.config/GreasED/reglages.json`.

## Organisation

| Fichier | Rôle |
|---|---|
| `lancer_greased.pyw` | point d'entrée, signale toute erreur de démarrage |
| `greased/interface.py` | fenêtre Tkinter : navigation, pages, récapitulatifs, confirmations |
| `greased/commandes.py` | validation et construction des commandes `gw` (listes d'arguments, jamais de shell) |
| `greased/execution.py` | recherche de `gw`, exécution en arrière-plan, arrêt, réglages |
| `greased/analyse.py` | progression, traduction des messages, fiches de dépannage |
| `greased/formats.py`, `geometrie.py` | types d'images et profils relevés dans Greaseweazle 1.23 |
| `.github/workflows/windows.yml` | compilation de `GreasED.exe` et publication du zip sur tag `v*` |
| `tests/` | tests automatiques et faux `gw` simulant l'appareil |

## Tests

```
python -m unittest discover -s tests
```

`tests/faux_gw.py` imite `gw` (scénarios `ok`, `noindex`, `absent`, `secteurs`, `verify` via
`FAUX_GW_SCENARIO`).

## Publier une nouvelle version

Augmenter `VERSION` dans `greased/__init__.py` et pousser sur `main` : GitHub Actions
(workflow « Windows ») lance les tests, construit `GreasED.exe`, y ajoute Greaseweazle 1.23
(empreinte SHA-256 vérifiée) et crée la release `vX.Y.Z` avec le zip. Sans changement de
version, le zip est seulement disponible comme artefact dans l'onglet Actions.

## Sécurité des opérations

- Aucune écriture, aucun effacement ni aucune mise à jour sans case à cocher puis confirmation.
- Les paramètres sont validés ; les chemins contenant `::` (options de fichier de gw) sont refusés.
- La commande exacte est affichée avant exécution et conservée dans le journal.

## Licence

GreasED : [MIT](LICENSE). Greaseweazle : domaine public (Unlicense), par Keir Fraser.

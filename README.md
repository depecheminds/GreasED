# GreasED

Interface graphique en français pour [Greaseweazle](https://github.com/keirf/Greaseweazle) :
lire une disquette vers une image, écrire une image sur disquette, convertir des images,
interroger l'appareil et mettre à jour son firmware, sans taper de commande.

GreasED ne traite pas les disquettes lui-même : il construit et lance les commandes
officielles `gw` (lecture, écriture, conversion…) puis interprète leur sortie.

## Prérequis

- **Python 3.8 ou plus récent avec Tkinter.**
  - Windows : l'installateur de python.org inclut Tkinter (case « tcl/tk and IDLE » cochée par défaut).
  - Debian/Ubuntu : `sudo apt install python3-tk`.
- **Les outils Greaseweazle** (version de référence : 1.23) :
  - Windows : archive `greaseweazle-tools-…-win.zip` des
    [releases officielles](https://github.com/keirf/Greaseweazle/releases), décompressée en entier.
    `gw.exe` ne fonctionne pas seul (il a besoin de `python3xx.dll` et du dossier `lib` livrés avec) :
    laissez-le dans son dossier et sélectionnez-le avec le bouton « Choisir gw… ».
  - Linux/macOS : `gw` installé dans le PATH (voir le wiki Greaseweazle), plus la règle udev sous Linux.

Aucune dépendance Python supplémentaire n'est nécessaire.

## Lancement

- **Windows** : double-cliquez sur `lancer_greased.bat`. Il trouve Python, vérifie sa version
  et affiche les erreurs éventuelles au lieu de se fermer sans rien dire.
- **Linux / macOS** : `python3 lancer_greased.pyw`.

Si GreasED ne démarre pas, le détail de l'erreur est enregistré dans `greased-erreur.txt`.
Le Python du Microsoft Store convient s'il est réellement installé ; si taper `python` ouvre
la boutique, Python n'est pas installé : utilisez l'installateur de python.org.

Les réglages (chemin de `gw`, dernier dossier, lecteur, port) sont enregistrés dans
`%APPDATA%\GreasED\reglages.json` (Windows) ou `~/.config/GreasED/reglages.json`.

## Organisation

| Fichier | Rôle |
|---|---|
| `lancer_greased.pyw` | point d'entrée |
| `greased/interface.py` | fenêtre Tkinter : 5 onglets, récapitulatifs, confirmations, journal |
| `greased/commandes.py` | validation des réglages et construction des commandes `gw` (listes d'arguments, jamais de shell) |
| `greased/execution.py` | recherche de `gw`, exécution en arrière-plan, arrêt, réglages |
| `greased/analyse.py` | progression, traduction des messages de `gw`, fiches de dépannage |
| `greased/formats.py`, `greased/geometrie.py` | types d'images et profils, relevés dans le code source de Greaseweazle 1.23 |
| `tests/` | tests automatiques et faux `gw` qui simule l'appareil |

## Tests sans matériel

```
python3 -m unittest discover -s tests
```

`tests/faux_gw.py` imite la sortie de `gw` (scénarios `ok`, `noindex`, `absent`, `secteurs`,
`verify` via la variable `FAUX_GW_SCENARIO`). Pour essayer l'interface sans appareil, sélectionnez
ce fichier avec « Choisir gw… » (Linux/macOS ; il doit être exécutable).

## Sécurité des opérations

- Aucune écriture ni mise à jour sans action explicite : case à cocher sur la page, puis
  récapitulatif avec une seconde case à cocher avant que le bouton de confirmation s'active.
- Les noms de fichiers, profils, ports et plages de pistes sont validés ; les chemins
  contenant `::` (syntaxe d'options de fichier de gw) sont refusés.
- La commande exacte est affichée dans le récapitulatif et dans les détails techniques du journal.

## État : à valider sur du matériel réel

Les fonctions ont été testées uniquement avec le faux `gw` et une capture des écrans ; **aucune
opération n'a encore été vérifiée avec un vrai Greaseweazle**. Points à contrôler :

1. Lecture d'une disquette PC 1,44 Mo en `.img` et en `.scp` (progression, bilan des secteurs).
2. Écriture avec vérification ; message en cas de disquette protégée (`Disk is Write Protected`).
3. Messages réels « No Index » / « Track 0 not found » (lecteur vide, mauvais lecteur).
4. Arrêt en cours de lecture : sous Windows, le processus est tué (pas de Ctrl+C propre) ;
   vérifier que « Réinitialiser » éteint bien le moteur ensuite.
5. `gw info` et `gw update` sur un appareil réel (format exact des lignes, durée, accès Internet).
6. Fonctionnement avec le `gw.exe` autonome de Windows (encodage de la sortie, absence de fenêtre console).
7. Sous Linux, les boîtes de dialogue de fichiers de Tk : elles s'affichent en français si les
   traductions Tk sont installées, sinon en anglais.

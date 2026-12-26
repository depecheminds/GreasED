# Compatibilité des lecteurs

Ce que des lecteurs de disquettes ont **réellement** réussi ou raté avec GreasED et Greaseweazle : lectures terminées et écritures vérifiées, format par format.

- Chaque résultat est un témoignage sur **un exemplaire** de lecteur : il n'engage pas forcément tout le modèle (deux SONY MPF920 de 2006 et de 2008 peuvent se comporter différemment).
- Seuls des résultats obtenus sur du vrai matériel figurent ici. Rien n'est déduit de la fiche technique.
- Pour ajouter vos résultats : page **Lecteurs** → **Partager mes résultats…** (GreasED 0.25 et suivantes). Seul le modèle du lecteur est envoyé.

## En un coup d'œil

Pour chaque lecteur et chaque format : **écrit** (écriture vérifiée) et **lu** (lecture complète). ✔ réussi · ✘ échoué · case vide : pas encore essayé.

### Lecteurs 3½"

| Lecteur | PC 720 Ko | PC 1,44 Mo | Mac/IIGS 800 Ko |
|---|:---:|:---:|:---:|
| [CITIZEN Z1DE (Z1D)](#citizen-z1de-z1d) | écrit ✔ | écrit ✔ | écrit ✘ |
| [MITSUMI D359M3](#mitsumi-d359m3) | écrit ✔ | écrit ✔ | écrit ✔ · lu ✔ |
| [PANASONIC JU-256A](#panasonic-ju-256a) | écrit ✔ |  | écrit ✘ |
| [SONY MPF920 (2008)](#sony-mpf920-2008) | écrit ✔ |  | écrit ✘ |

### Lecteurs 5¼"

| Lecteur | PC 180 Ko | Apple II (DOS 3.3) | PC 360 Ko |
|---|:---:|:---:|:---:|
| [TANDON TM50-1](#tandon-tm50-1) | écrit ✔ |  |  |
| [TEAC FD-55GFR](#teac-fd-55gfr) |  | lu ✔ | écrit ✔ · lu ✔ |

## Détail par lecteur

### CITIZEN Z1DE (Z1D)

Lecteur 3½".

| Essai | Format | Profil gw | Résultat | Date |
|---|---|---|---|---|
| écriture vérifiée | PC 720 Ko | `ibm.720` | ✔ 160 pistes vérifiées | 17/12/2026 |
| écriture vérifiée | PC 1,44 Mo | `ibm.1440` | ✔ 160 pistes vérifiées (une piste au 3e essai) | 17/12/2026 |
| écriture vérifiée | Mac/IIGS 800 Ko | `mac.800` | ✘ échec dès la piste 0 (même disquette écrite sans erreur par un MITSUMI D359M3) | 17/12/2026 |

### MITSUMI D359M3

Lecteur 3½".

| Essai | Format | Profil gw | Résultat | Date |
|---|---|---|---|---|
| écriture vérifiée | PC 720 Ko | `ibm.720` | ✔ 160 pistes vérifiées | 17/12/2026 |
| écriture vérifiée | PC 1,44 Mo | `ibm.1440` | ✔ 160 pistes vérifiées | 17/12/2026 |
| écriture vérifiée | Mac/IIGS 800 Ko | `mac.800` | ✔ 160 pistes vérifiées | 13/12/2026, 15/12/2026, 17/12/2026 |
| lecture | Mac/IIGS 800 Ko | `mac.800` | ✔ 1600/1600 secteurs (2 lectures complètes sur 2) | 15/12/2026 |

### PANASONIC JU-256A

Lecteur 3½".

| Essai | Format | Profil gw | Résultat | Date |
|---|---|---|---|---|
| écriture vérifiée | PC 720 Ko | `ibm.720` | ✔ | 13/12/2026 |
| écriture vérifiée | Mac/IIGS 800 Ko | `mac.800` | ✘ échec dès la piste 0 | 13/12/2026 |

### SONY MPF920 (2008)

Lecteur 3½".

| Essai | Format | Profil gw | Résultat | Date |
|---|---|---|---|---|
| écriture vérifiée | PC 720 Ko | `ibm.720` | ✔ | 13/12/2026 |
| écriture vérifiée | Mac/IIGS 800 Ko | `mac.800` | ✘ échec face 0 vers les pistes 64-65 | 13/12/2026 |

### TANDON TM50-1

Lecteur 5¼".

| Essai | Format | Profil gw | Résultat | Date |
|---|---|---|---|---|
| écriture vérifiée | PC 180 Ko | `ibm.180` | ✔ relue par un TEAC FD-55GFR en double pas | 13/12/2026 |

### TEAC FD-55GFR

Lecteur 5¼".

| Essai | Format | Profil gw | Résultat | Date |
|---|---|---|---|---|
| lecture | Apple II (DOS 3.3) | `apple2.appledos.140` | ✔ 560/560 secteurs | 13/12/2026 |
| lecture | PC 360 Ko | `ibm.360` | ✔ 720/720 secteurs | 16/12/2026 |
| écriture vérifiée | PC 360 Ko | `ibm.360` | ✔ 160 pistes vérifiées, en double pas, à 300 tr/min (2e exemplaire, double vitesse, broche 2 = L) | 17/12/2026 |

## Ce que montrent ces premiers résultats

- Le format Apple 3½" 800 Ko (Macintosh et Apple IIGS, codage GCR à vitesse variable) est exigeant à l'**écriture** : sur quatre lecteurs PC 3½" essayés, un seul l'a écrit. Si l'écriture échoue avec « Verify Failure », essayez un autre lecteur.
- Un lecteur qui échoue en `mac.800` peut écrire parfaitement les formats PC.

[English version](compatibility.md)

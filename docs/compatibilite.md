# Compatibilité des lecteurs

Ce que des lecteurs de disquettes ont **réellement** réussi ou raté avec GreasED et Greaseweazle : lectures terminées et écritures vérifiées, format par format.

- Chaque ligne est un témoignage sur **un exemplaire** de lecteur : elle n'engage pas forcément tout le modèle (deux Sony MPF920 de 2006 et de 2008 peuvent se comporter différemment).
- Seuls des résultats obtenus sur du vrai matériel figurent ici. Rien n'est déduit de la fiche technique.
- Pour ajouter vos résultats : page **Lecteurs** → **Partager mes résultats…** (GreasED 0.25 et suivantes). Seul le modèle du lecteur est envoyé.

| Lecteur | Essai | Format | Profil gw | Résultat | Témoignages | Date |
|---|---|---|---|---|---|---|
| Citizen Z1DE (Z1D) | écriture vérifiée | Mac/IIGS 800 Ko | `mac.800` | ✘ échec dès la piste 0 (même disquette écrite sans erreur par un Mitsumi D359M3) | 1 | 17/12/2026 |
| Citizen Z1DE (Z1D) | écriture vérifiée | PC 1,44 Mo | `ibm.1440` | ✔ 160 pistes vérifiées (une piste au 3e essai) | 1 | 17/12/2026 |
| Citizen Z1DE (Z1D) | écriture vérifiée | PC 720 Ko | `ibm.720` | ✔ 160 pistes vérifiées | 1 | 17/12/2026 |
| Mitsumi D359M3 | écriture vérifiée | Mac/IIGS 800 Ko | `mac.800` | ✔ 160 pistes vérifiées | 1 | 13/12/2026, 15/12/2026, 17/12/2026 |
| Mitsumi D359M3 | lecture | Mac/IIGS 800 Ko | `mac.800` | ✔ 1600/1600 secteurs (2 lectures complètes sur 2) | 1 | 15/12/2026 |
| Mitsumi D359M3 | écriture vérifiée | PC 1,44 Mo | `ibm.1440` | ✔ 160 pistes vérifiées | 1 | 17/12/2026 |
| Mitsumi D359M3 | écriture vérifiée | PC 720 Ko | `ibm.720` | ✔ 160 pistes vérifiées | 1 | 17/12/2026 |
| Panasonic JU-256A | écriture vérifiée | Mac/IIGS 800 Ko | `mac.800` | ✘ échec dès la piste 0 | 1 | 13/12/2026 |
| Panasonic JU-256A | écriture vérifiée | PC 720 Ko | `ibm.720` | ✔ | 1 | 13/12/2026 |
| Sony MPF920 (2008) | écriture vérifiée | Mac/IIGS 800 Ko | `mac.800` | ✘ échec face 0 vers les pistes 64-65 | 1 | 13/12/2026 |
| Sony MPF920 (2008) | écriture vérifiée | PC 720 Ko | `ibm.720` | ✔ | 1 | 13/12/2026 |
| Tandon TM50-1 | écriture vérifiée | PC 180 Ko | `ibm.180` | ✔ (relue par un TEAC FD-55GFR en double pas) | 1 | 13/12/2026 |
| TEAC FD-55GFR | lecture | Apple II (DOS 3.3) | `apple2.appledos.140` | ✔ 560/560 secteurs | 1 | 13/12/2026 |
| TEAC FD-55GFR | lecture | PC 360 Ko | `ibm.360` | ✔ 720/720 secteurs | 1 | 16/12/2026 |

## Ce que montrent ces premiers résultats

- Le format Apple 3½" 800 Ko (Macintosh et Apple IIGS, codage GCR à vitesse variable) est exigeant à l'**écriture** : sur quatre lecteurs PC 3½" essayés, un seul l'a écrit. Si l'écriture échoue avec « Verify Failure », essayez un autre lecteur.
- Un lecteur qui échoue en `mac.800` peut écrire parfaitement les formats PC.

[English version](compatibility.md)

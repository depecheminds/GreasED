<p align="center"><img src="assets/greased.png" width="96" alt="Logo GreasED"></p>

# GreasED

*[English version](README.en.md)*

**L'interface graphique de [Greaseweazle](https://github.com/keirf/greaseweazle), en français et en anglais** — by Emmanuel D.

Sauvegarder, réécrire, dupliquer, vérifier et dépanner des disquettes d'ordinateurs anciens et
d'instruments de musique, **sans taper une seule commande**. Et quand ça échoue, **GreasED explique
pourquoi et quoi essayer**, en clair.

- 🧭 **Pour débuter** : on choisit sa machine, GreasED choisit le bon format et explique chaque
  étape en langage courant. Un écran d'accueil demande simplement « Que voulez-vous faire ? ».
- 🗄️ **Pour les collectionneurs** : archive flux `.scp` et image pour émulateur en une seule lecture,
  rapports avec empreintes, séries de disquettes, duplication vérifiée piste par piste.
- 🛟 **Quand ça ne marche pas** : chaque message d'erreur de Greaseweazle est traduit, avec ses causes
  possibles et les pistes à essayer, de la plus simple à la plus compliquée ; bilan de santé du lecteur,
  outils de dépannage de la mécanique, recherche du bon branchement, fiches tirées de la FAQ officielle
  et des forums.
- 🎹 **Pour les musiciens** : Akai, Ensoniq, E-mu, General Music… et préparation des images pour Gotek.
- 🔍 **Toujours transparent** : la commande `gw` exacte est affichée avant chaque opération, et la
  sortie brute de Greaseweazle reste consultable. Rien d'irréversible sans votre confirmation.

Windows (prêt à l'emploi) · Linux et macOS depuis les sources · gratuit et open source.

<p align="center"><img src="docs/captures/10-accueil.jpg" width="720" alt="Écran d'accueil de GreasED : six tâches, afficheur d'état et lecteurs détectés"></p>

Nouveau look « disquette » depuis la version 0.22 : coque anthracite, étiquette crème, volet orange,
et un **afficheur d'état** façon écran à cristaux liquides qui indique en permanence le lecteur choisi,
l'état de l'appareil et la progression de l'opération en cours.

## Nouveau dans la version 0.25

La 0.25 range GreasED **par objet** : vos disquettes et vos images d'un côté, votre matériel de l'autre. Les
essais ont été faits sur du vrai matériel, notamment deux TEAC FD-55GFR réglés différemment et un Apple //c.

- 🧭 **Une barre de gauche rangée par objet** : « Disquettes et images » (Lire, Écrire, Convertir, Ma
  collection) et « Matériel » (Lecteurs, Greaseweazle). Chaque fonction a un seul nom et une seule place, et
  une **icône en couleur**, la même partout.
- 💽 **La page Lecteurs** : fiches et inventaire, étiquettes, lecteurs branchés, « Lecteur pas trouvé ? »,
  bilan de santé, outils de dépannage et nettoyage des têtes, au même endroit. La carte Greaseweazle et son
  firmware ont leur propre page.
- ⏱️ **Double vitesse des lecteurs 5¼" haute densité** : un lecteur 1,2 Mo doit tourner à 300 tours/min pour
  les disquettes double densité (PC 360 Ko, Apple II…) et à 360 pour les 1,2 Mo. Le bilan de santé le vérifie
  tout seul, GreasED s'en souvient, et Lire et Écrire règlent ensuite la bonne vitesse (signal de densité,
  `--densel`). Un lecteur réglé en vitesse fixe 360 est signalé, avec quoi faire, et GreasED prévient avant
  d'y écrire une disquette double densité.
- 🏷️ **Une étiquette pour identifier chaque lecteur** : dans « Mes lecteurs », vous indiquez le modèle
  (choisi dans la base de lecteurs ou décrit par vous) ; GreasED en fait une étiquette à imprimer et à coller
  sur le lecteur, avec ses caractéristiques (taille, densités, pistes, faces, vitesse), les mesures réalisées
  (vitesse mesurée, double vitesse, bilan de santé et sa date) et les formats qu'il a vraiment écrits. Une seule
  étiquette par lecteur réel, à refaire quand de nouvelles mesures arrivent.
- 📋 **« Tous mes lecteurs »** : une liste de tous vos lecteurs, branchés ou non, avec le nombre de lectures depuis le
  dernier nettoyage et « Mesures fausses ? » pour effacer des mesures notées par erreur.
- 🤝 **Partager mes résultats** : ce que vos lecteurs ont réellement lu et écrit, prêt à partager ; seul le
  modèle est envoyé. Ces témoignages alimentent le [tableau de compatibilité](docs/compatibilite.md).
- 🧽 **Protéger vos lecteurs des disquettes moisies** : rappel quotidien avant la première lecture, conseil de
  nettoyage après une lecture très mauvaise (sauf disquette visiblement protégée).
- 🧪 **Disquettes de test Apple II et Commodore 64** : *Écrire une disquette* → « Fabriquer une image de
  test… » propose aussi l'Apple II 5¼" (DOS 3.3 et ProDOS) et le C64 (lecteur 1541). La disquette est vide ;
  l'ordinateur d'origine la liste (`CATALOG` sur Apple II, `LOAD"$",8` sur C64) : c'est la preuve qu'il relit
  ce que le lecteur du PC a écrit. Elle ne démarre pas : elle ne contient aucun logiciel d'Apple ni de Commodore.
- 💿 **Originaux du commerce** : une case dans *Lire une disquette* garde l'archive flux avec ses protections
  et vérifie que la disquette est protégée en écriture avant de la lire. Les protections sont expliquées dans
  *Comprendre les termes*.
- 🔁 **Récupérer davantage de secteurs** : *Convertir* → « Essayer plusieurs réglages… » redécode une archive
  `.scp` avec plusieurs réglages de Greaseweazle et garde l'image la plus complète, sans refaire tourner la
  disquette.
- 🧰 **Quel outil ?** : dans *Journal et aide*, tous les outils rangés par problème, avec où les trouver, ce
  qu'il leur faut et s'ils écrivent sur la disquette.
- 📤 **Exporter Ma collection** en page web ou en tableur (CSV).
- 🍎 **Images .2mg** (Apple II, IIGS) écrites directement, seules ou dans un .zip, sans jamais modifier
  l'original. Les disquettes 3½" de 800 Ko ont leur entrée « Apple II, IIGS » → « ProDOS 3½" — 800 Ko (Apple
  IIGS, UniDisk 3.5) ». **Essayé** : Apple II DeskTop démarre sur un vrai Apple //c.
- 💾 **Disquettes Apple II 40 pistes** : double pas gardé pour l'écriture en série et la copie, affiché avant
  d'écrire ; nouvel outil « Le lecteur écrit-il ? ».
- ✨ **Interface plus claire** : les étapes suivent le même ordre d'une page à l'autre, chaque réglage est placé
  avant les boutons qui s'en servent, et plus rien n'est coupé sur un écran de 1240 px.

## Nouveau dans la version 0.24

La 0.24 contient aussi tout ce qui était prévu pour la 0.23, qui n'a pas été publiée à part. **Si vous
venez de la 0.22, tout ce qui suit est nouveau pour vous.** Les essais ont été faits sur du vrai
matériel, lecteur par lecteur : 5¼" TEAC FD-55GFR, Toshiba FDD 5623A0K et Tandon TM50-1, 3½" Sony
MPF920, Mitsumi D359M3 et Panasonic JU-256A.

- 🩺 **Bilan de santé en direct** : rapide (1 minute) ou complet (2 minutes), chaque étape se déroule sur
  le dessin de votre disquette (5¼", 3½" ou 3"), avec « Que faire ? » quand une étape est orange ou rouge.
  Il ne se laisse plus tromper par un lecteur simple face, une vitesse impossible ou deux lecteurs qui se
  gênent sur la nappe. [Détails](#-comprendre-et-soigner-son-lecteur)
- 💽 **Mes lecteurs et la base de lecteurs** : tapez la référence de votre lecteur (« FD-55GFR »,
  « MPF920 »…), GreasED affiche sa fiche technique avec sa source et remplit les réglages. Rien d'inventé :
  ce qui n'est pas documenté est dit tel quel. Les retours d'expérience du banc sont dans les fiches.
- 🗂️ **Ma collection** : toutes vos images au même endroit, même sur un NAS, machine devinée d'après le
  fichier lui-même, écriture sur disquette en quelques clics.
- 📥 **Ranger dans ma collection** : après une lecture, un clic copie l'archive, l'image et le rapport dans
  le bon dossier de plateforme, avec une copie vérifiée. GreasED suit votre façon de ranger (dossier
  conteneur « 10_Plateforme », sous-dossier « Image\Originaux », noms avec tirets) et ignore les dossiers
  système du NAS (`#recycle`, `@eaDir`…).
- 🧪 **Images de test** : *Écrire une disquette* → « Fabriquer une image de test… » crée une disquette PC
  (160 Ko à 1,44 Mo) ou Apple IIGS (800 Ko) dont **chaque secteur porte son adresse**. Pour savoir si un
  lecteur écrit vraiment, ou comparer deux lecteurs, sans avoir besoin d'une disquette d'origine. La taille
  d'une image est aussi comparée à celle qu'attend le format choisi, avant d'écrire.
- 🍏 **Disquettes Mac et Apple IIGS (800 Ko)** : leur codage (GCR Apple) passe mal sur beaucoup de lecteurs
  PC. Sur notre banc, le Mitsumi D359M3 a écrit les 160 pistes ; un Sony MPF920 de 2008 et un Panasonic
  JU-256A ont échoué. Quand la vérification échoue sur ce format, l'aide le dit et propose quoi essayer.
- 🔌 **Lecteurs mieux trouvés** : lecteur réglé sur une autre adresse (A/B ou 0/1/2) retrouvé tout seul,
  « Est-ce toujours le … ? » quand un lecteur a été échangé, mauvais pas de tête repéré dès les premières
  pistes d'une lecture.
- 🛠️ **Corrections** : plus de gel au lancement d'une écriture, dossier de destination créé à la demande,
  « Quoi de neuf ? » relisible à tout moment (bouton dans *Journal et aide*).

<p align="center"><img src="docs/captures/15-image-test.jpg" width="640" alt="Écrire une disquette : fenêtre « Fabriquer une image de test », formats PC 180 Ko à 1,44 Mo et Apple IIGS 800 Ko"></p>

<p align="center"><img src="docs/captures/16-ranger.jpg" width="640" alt="Ranger dans ma collection : plateforme proposée d'après la machine, sous-dossier Image/Originaux, aperçu des fichiers copiés"></p>

## Pour qui ?

- **Les amateurs d'informatique ancienne** : sauvegarder les disquettes d'Amiga, Atari ST,
  Commodore 64, Apple II, Amstrad, BBC Micro, MSX, Macintosh, PC… avant qu'elles ne deviennent
  illisibles, les réécrire, ou créer des images pour les émulateurs.
- **Les musiciens** qui ont encore un échantillonneur, une boîte à rythmes ou un synthé à
  disquettes : Akai (S900, S950, S1000, MPC60, MPC2000), Ensoniq (EPS, ASR-10, Mirage),
  E-mu SP-1200, General Music, Sequential… GreasED permet de **sauvegarder** vos disquettes de sons
  et de séquences sur l'ordinateur, de **refaire des disquettes** à partir de ces sauvegardes, et
  de créer des **images pour un Gotek** (l'émulateur de lecteur sur clé USB qui remplace le lecteur
  d'origine). Les formats « musique » sont récents : vos retours sont précieux.

Il faut un boîtier USB **Greaseweazle** et un **lecteur de disquette de PC** (3½" ou 5¼" selon vos
disquettes). Le logiciel est gratuit, pour Windows.

<p align="center"><img src="docs/captures/affiche.jpg" width="460" alt="GreasED : disquettes d'ordinateurs rétro et d'instruments de musique"></p>

## Guide rapide pour les musiciens

**Ce qu'il faut :** un boîtier USB Greaseweazle, un lecteur de disquette **3½" de PC** (un lecteur
1,44 Mo lit aussi les disquettes double densité des Akai S900/S950, Ensoniq EPS…), le câble plat
fourni, et GreasED sur un PC Windows.

1. **Sauvegarder une disquette** — page *Lire une disquette* → « Ordinateur d'origine » :
   *Instruments de musique* → choisissez votre machine. GreasED propose le bon type de fichier
   (`.img` pour la plupart, `.hfe` pour la SP-1200). Pour les formats encore peu testés, il garde
   aussi une copie `.scp` complète, au cas où.
2. **Préparer pour un Gotek** — cochez « Nommer pour un Gotek » si votre Gotek a son firmware
   d'origine (fichiers `DSKA0000`, `DSKA0001`…), puis copiez les fichiers sur la clé USB. Avec
   FlashFloppy, gardez vos propres noms.
3. **Refaire une disquette** — page *Écrire une disquette* : choisissez l'image, insérez une
   disquette de la bonne densité, confirmez. La disquette est relue pour vérification.
4. **Gagner du temps** — « ★ Mes réglages » enregistre votre combinaison (par exemple
   « Akai S950 vers Gotek ») pour la réappliquer en un clic.

Un doute, un échec, une réussite ? Bouton **« ✉ Signaler un résultat »** : chaque retour fait
avancer la prise en charge des instruments.

## L'histoire de GreasED

Au départ, il y avait un excellent outil, Greaseweazle, et une ligne de commande.

Pour moi, ça allait. Mais chaque fois qu'un ami me demandait comment sauver ses disquettes, ça
tournait au cours magistral : quel profil choisir, quelle option, pourquoi cette erreur… Les
interfaces que je trouvais ne correspondaient pas à leurs besoins, et elles étaient presque
toujours en anglais. Or certains de mes amis sont franchement fâchés avec l'anglais, surtout
quand il devient technique.

J'ai donc voulu rendre ce formidable outil **accessible à tous** : une interface qui guide pas à
pas, qui explique chaque choix avec des mots simples, qui traduit les messages d'erreur et propose
des pistes. Et qui ne laisse rien effacer sans prévenir.

D'abord en français, bien sûr. Puis en anglais, quand des amis passionnés de l'autre côté de
l'Atlantique s'y sont intéressés. Ensuite sont venus les musiciens et leurs échantillonneurs.

GreasED ne remplace pas Greaseweazle : il lui sert de **porte d'entrée**. Tout le mérite technique
revient à Keir Fraser, son auteur.

— Emmanuel

## Un parcours guidé, pas à pas

![Choix guidé du format : ordinateur d'origine, format, fiche explicative](docs/captures/0-choix-guide.jpg)

- **On part de ce que l'on connaît : l'ordinateur.** Pas besoin de savoir ce qu'est un profil
  `apple2.appledos.140` : on choisit « Apple II », puis « DOS 3.3 — 140 Ko ».
- **Une fiche explique chaque format** : machines concernées (modèles précis : Macintosh 128K/512K,
  1040 ST, MSX2, Pentagon…), type de disquette (3½" ou 5¼", densité, faces), organisation exacte
  (secteurs, codage, débit, capacité, tirée des définitions officielles de Greaseweazle), repères
  pour la reconnaître et fichier conseillé. Les 140 profils de Greaseweazle 1.23 sont classés
  dans 20 familles de machines.
- **Des valeurs sûres par défaut.** En cas de doute, « Je ne sais pas — copie universelle »
  produit une archive flux `.scp` qui garde tout et pourra être convertie plus tard.
- **Le bon type de fichier est proposé automatiquement** selon le format, et en écriture le
  format est présélectionné d'après l'image choisie.
- **Les explications détaillées sont à portée de clic** (ⓘ) sans encombrer la page.
- **Le bouton d'action reste toujours visible** dans une barre fixe en bas de chaque page, avec
  le résumé des choix en cours ; le journal et la carte des pistes se replient pour laisser la
  place aux pages sur les petits écrans.
- **Un récapitulatif avant chaque opération** : ce qui va se passer, le résultat attendu et la
  commande exacte. Écriture, effacement et mise à jour du firmware demandent une double
  confirmation.
- **Une vue « disquette » en direct** : chaque face est un disque et chaque piste un anneau qui
  se colore pendant la lecture ou l'écriture (vert : lue, orange : difficile, rouge : échec),
  avec le bras de lecture qui suit la piste en cours. Au survol, une info-bulle détaille la
  piste ; un compteur indique pistes traitées, problèmes, durée et temps restant estimé.
- **« Et maintenant ? »** : après une lecture, un clic suffit pour ouvrir le dossier, convertir
  le fichier ou l'écrire sur une autre disquette.
- **Les erreurs sont traduites et expliquées** : « No Index », « Track 0 not found »… sont
  accompagnées de causes possibles et de pistes de solution.

Et en cas de problème de branchement, un schéma vaut mieux qu'un long discours :

![Schéma de branchement d'un lecteur sur une nappe à torsade](docs/captures/6-schema-branchement.png)

## Télécharger (Windows)

Page **[Releases](../../releases)** du dépôt → fichier `GreasED-vX.Y.Z-windows.zip`.

1. Décompressez **tout** le zip.
2. Lancez `GreasED.exe`.

Python n'est pas nécessaire et les outils Greaseweazle 1.23 sont inclus. Windows SmartScreen peut
avertir au premier lancement (programme non signé) : « Informations complémentaires » →
« Exécuter quand même ».

**Versions de Windows** : Windows 10 et 11, rien d'autre à installer. Windows 8.1 :
**un utilisateur l'a fait fonctionner** (GreasED 0.25 et Greaseweazle 4.1, fin décembre 2026), mais il n'a
pas été essayé de notre côté ; il faut d'abord installer le pilote du Greaseweazle avec
Zadig (procédure dans la page « Software Installation » du wiki de Greaseweazle). Windows 7 et
Windows 8 (sans le .1) ne sont pas pris en charge.

Les notes de chaque version donnent l'**empreinte SHA-256** du zip et de `GreasED.exe`, pour
vérifier que le fichier téléchargé est intact :
`Get-FileHash .\GreasED-vX.Y.Z-windows.zip -Algorithm SHA256` (PowerShell).

### Mettre à jour

- GreasED vérifie au démarrage, une fois par jour au plus, s'il existe une nouvelle version de GreasED
  (dans [UpdatED](https://github.com/depecheminds/UpdatED), le dépôt public des versions) ou des outils
  Greaseweazle, et l'affiche dans un bandeau. Vous pouvez aussi lancer la recherche vous-même : page
  *Greaseweazle* → « Rechercher les mises à jour », ou la désactiver sur la même page.
  **Rien ne s'installe sans votre accord.**
- **Mise à jour d'un clic** (`GreasED.exe`) : « Installer » télécharge la nouvelle version, vérifie sa
  **signature** (Ed25519), sa taille et son empreinte SHA-256, puis GreasED se ferme, remplace ses fichiers
  et redémarre. L'ancienne version est gardée dans le dossier `.ancienne-version` ; vos réglages, journaux
  et disquettes ne sont pas touchés. Si le dossier de GreasED est protégé en écriture (Program Files),
  le bandeau propose le téléchargement à la place.
- Ou à la main : téléchargez le zip, décompressez-le **dans un nouveau dossier**, et
  lancez le nouveau `GreasED.exe`. Vos réglages sont conservés, car ils sont rangés à part
  (`%APPDATA%\GreasED\reglages.json`) : lecteurs et leurs noms, dossier de collection, réglages
  enregistrés, fiches de lecteurs que vous avez créées. Une fois la nouvelle version essayée, l'ancien
  dossier peut être supprimé.
- Le **firmware** du Greaseweazle se met à jour à part : *Vérifier l'installation* le propose quand une
  version plus récente est fournie avec les outils, et la page *Greaseweazle* → « Mettre à jour le
  firmware… » le fait à la demande. GreasED explique les risques et demande toujours confirmation avant.

## Fonctions

### 🩺 Comprendre et soigner son lecteur

- **Bilan de santé du lecteur, en direct** (nouveau en 0.24) : choisissez le lecteur et son type de
  disquette, puis un bilan **rapide** (1 minute) ou **complet** (2 minutes : 20 tours de mesure de vitesse,
  trois allers-retours de la tête, cinq pistes lues par face). Rien n'est écrit. Chaque étape se déroule
  sur le dessin de la disquette (5¼", 3½" ou 3", retournable ou non) : trou d'index qui s'allume à chaque
  tour, tête qui suit la piste demandée, protection, et la **régularité du signal** lu par chaque tête
  (pics nets pour un enregistrement, bosse plate pour du bruit). Résultat en **vert / orange / rouge** ;
  une étape en défaut s'ouvre avec **« Que faire ? »** et les actions concrètes. Le compte rendu se
  copie en un clic, et le dernier résultat reste affiché sous le lecteur.

  <p align="center"><img src="docs/captures/13-bilan-direct.jpg" width="640" alt="Bilan de santé en direct : disquette 5¼ dessinée, cinq étapes, « Que faire ? » pour une tête qui ne lit que du bruit"></p>

  Le bilan ne se laisse pas tromper : un lecteur **simple face** ou une disquette écrite d'un seul côté
  (Apple II, Commodore) n'est pas déclaré « en panne » ; une **vitesse impossible** (signal d'index
  parasité) ou **deux lecteurs qui se gênent sur la même nappe** sont signalés au lieu d'être affichés
  comme une vitesse ; un lecteur 40 pistes n'est jamais poussé contre sa butée.
- **Mes lecteurs** (nouveau en 0.24) : ce que GreasED a mesuré et ce que vous savez de chaque lecteur, au
  même endroit — nom du modèle, type de disquette, 40 ou 80 pistes, simple ou double face. Certaines
  choses ne se mesurent pas (un 5¼" double densité tourne comme un 3½") : vos réponses servent ensuite
  partout, et l'icône de chaque lecteur suit. On l'ouvre depuis le menu de gauche, ou par « ＋ Indiquer le
  modèle » sous un lecteur dont on ne connaît pas encore la référence.
- **Base de lecteurs** (nouveau en 0.24) : tapez la référence de votre lecteur (« FD-55GFR », « MPF920 »,
  « TM100-1 »…), ou choisissez-la dans la liste (taper « Sony » ou « Teac » suffit pour voir les
  modèles connus) : GreasED affiche sa **fiche technique**, dans l'application — format, pistes, faces,
  densités, vitesse, temps de pas de la tête, particularités (sélection fixe, cavaliers, simple face) —
  avec la **source** (fiche technique ou manuel). Un clic remplit vos réglages. La base couvre les lecteurs
  les plus courants, et **chacun l'enrichit** : compléter ou corriger une fiche, ou créer celle d'un modèle
  absent (vos valeurs passent avant celles de la base). Le temps de pas constructeur s'affiche aussi à côté du réglage de vitesse de la tête. Règle de
  la base : rien d'inventé, chaque valeur vient d'une source ; ce qui n'est pas documenté est dit tel quel.

  <p align="center"><img src="docs/captures/14-mes-lecteurs.jpg" width="560" alt="Mes lecteurs : nom, type de disquette, pistes et faces de chaque lecteur"></p>

- **Vérifier l'installation** : en un clic, six contrôles avec voyant vert / orange / rouge —
  outils `gw`, appareil branché, firmware, rotation du lecteur (vitesse comparée à 300 et
  360 tours/min), déplacement de la tête, lecture d'une piste (rien n'est écrit). Accessible
  depuis l'accueil (carte « Vérifier l'installation ») ; si l'accueil est désactivé, cette page s'ouvre au
  démarrage tant qu'une vérification complète n'a pas réussi.
- **Solutions et schéma en cas de problème** : chaque contrôle en échec affiche une liste de
  solutions à vérifier, avec un **schéma de branchement** (nappe à torsade, connecteurs A et B,
  broche 1, alimentation). Si le lecteur ne répond pas en A, GreasED essaie B (et inversement)
  et propose d'utiliser le bon lecteur d'un clic.
- En cas d'échec du retour en piste 0, la vérification **réessaie seule en ralentissant la tête**
  (12 puis 20 ms par pas) et indique la vitesse qui fonctionne ; les solutions proposées commencent
  par le plus simple : débrancher et rebrancher le Greaseweazle.
- **Mise à jour du firmware en un clic** depuis la vérification, quand une nouvelle version est
  signalée (avec confirmation des risques), suivie d'une nouvelle vérification.
- **Lecteurs détectés, toujours visibles** : la vérification cherche aussi les autres lecteurs
  du même câble (A et B, ou unités 0 à 2 du bus Shugart). Chaque lecteur trouvé s'affiche en
  permanence dans la colonne de gauche avec son badge (3½" / 5¼" / 3", SD / DD / HD) et sa vitesse ;
  un clic le choisit dans toutes les pages. Les informations sont conservées d'une session à
  l'autre et mises à jour après chaque lecture.
- **Cadenas de protection** dans « Lecteurs détectés » : disquette protégée en écriture ou non
  (`gw pin get 28`), relu automatiquement en ouvrant « Écrire une disquette », au choix d'un lecteur et avant chaque
  écriture (une disquette protégée est signalée avant les confirmations), ou d'un clic sur le cadenas.
- **Outils de dépannage du lecteur** (page Lecteurs), sans écriture : *Exercer la
  tête* (dix retours lents en piste 0, pour dégripper et voir si le moteur reçoit les ordres),
  *Balayer toute la course* (écoute de la mécanique), *Mesure longue de la vitesse* (régularité de
  rotation sur 20 tours), *Test de surface rapide* (signal des deux têtes au bord, au milieu et au
  centre), réglage de la *vitesse de déplacement de la tête* (`gw delays --step`).
- **Dépannage en direct** : pendant ces tests, la vue disquette montre ce qui se passe — le disque
  tourne à la vitesse mesurée (trou d'index qui s'allume à chaque tour, courbe de régularité), la
  tête se déplace vers la piste demandée et passe au vert ou au rouge selon la réponse du lecteur.
- ***Trouver mon lecteur*** : essaie chaque adresse (A, B, puis 0 à 3), indique où le lecteur
  répond et si le disque tourne, puis explique le branchement (nappe avec ou sans croisement,
  cavalier DS0/DS1, alimentation).
- ***Disquette ou lecteur ?*** : compare le signal de la disquette qui pose problème à celui d'une
  disquette témoin lue dans le même lecteur, pour savoir lequel des deux soupçonner.
- **Fiches de dépannage nourries par l'expérience** : en plus de la FAQ officielle, GreasED reconnaît
  les problèmes que rencontrent réellement les utilisateurs sur les forums — cavalier d'écriture,
  disquette HD écrite en double densité, appareil qui décroche quand le lecteur démarre, disquettes
  Mac mal lues par certains lecteurs de PC, image DSK impossible à écrire, port occupé sous Linux…
  Toujours présentés comme des pistes, jamais comme un diagnostic certain.
- **Vérifications avant chaque opération** : le récapitulatif signale ce qui risque d'échouer
  d'après ce que GreasED sait du lecteur — format 40 pistes dans un lecteur 1,2 Mo (régler le
  pas de tête sur 2), disquette 5¼" choisie sur un lecteur mesuré comme 3½" (ou l'inverse). Ce
  sont des indices, jamais un blocage.
- **Arrêt sûr** : après un arrêt en cours d'opération, l'appareil est remis au repos
  automatiquement (moteur éteint, lecteur désélectionné).

### 🗂️ Ma collection (nouveau en 0.24)

- **Toutes vos images au même endroit**, même sur un NAS : GreasED parcourt une fois le dossier de
  votre collection (un sous-dossier par plateforme), lit aussi le contenu des `.zip`, puis la recherche
  est instantanée. Les formats que Greaseweazle ne sait pas écrire apparaissent en gris, avec la raison.
- **La machine devinée d'après le fichier lui-même** (extension, taille, en-tête : un `.dsk` de
  140 Ko est de l'Apple II, un `.dsk` « EXTENDED CPC DSK » de l'Amstrad…), « probable » quand plusieurs
  machines restent possibles, rien quand on ne peut pas trancher. Une image rangée dans le dossier d'une
  autre machine est signalée en orange. Un dossier « 10_Plateforme » ou « Plateformes » n'est jamais pris
  pour une plateforme : ce sont ses sous-dossiers qui comptent.
- **Écrire sur une disquette en quelques clics** depuis la liste. Pour l'Apple II, GreasED lit dans
  l'image si un `.dsk` est rangé dans l'ordre DOS 3.3 ou ProDOS, pour que la disquette écrite démarre.
- **Ranger une disquette lue** : un clic copie l'archive, l'image et le rapport dans
  `<collection>\<plateforme>\Image\Originaux\<titre>`, avec une copie vérifiée (SHA-256). Rien n'est
  jamais renommé, déplacé ni écrasé dans votre collection.
- Si le NAS refuse vos identifiants (par exemple sur un PC relié au domaine d'une entreprise ou d'une
  université), GreasED explique pourquoi et propose la lettre de lecteur déjà reliée au partage.

### 💾 Sauvegarder ses disquettes

- **Choix du format par machine** : on choisit l'ordinateur d'origine (PC, Amiga, Atari ST,
  C64, Mac, Apple II, MSX, Thomson, BBC, Spectrum…) puis le format ; une fiche indique les
  machines concernées, le type de disquette, la géométrie et le fichier conseillé.
- **Lire une disquette** : choix guidé du lecteur, du profil de format et du type d'image,
  aperçu du nom de fichier, ajout de la date, **série de disquettes** numérotées (-001, -002…)
  avec enchaînement « disquette suivante », jamais d'écrasement d'un fichier existant.
- **Examiner la disquette** (page Lire) : en quelques secondes, GreasED lit seulement quelques
  pistes, devine le format, affiche si possible le contenu et propose de l'utiliser pour la
  lecture. Rien n'est enregistré.
- **Mode archivage** : une seule lecture produit à la fois l'archive flux `.scp` (conservation)
  et l'image pour émulateur (`.adf`, `.st`, `.img`…), fabriquée à partir de l'archive. Depuis la
  0.22, l'archive enregistre **le signal réellement lu**, protections et secteurs douteux compris.
  Les archives faites avec un format choisi par une version précédente ne contenaient que les
  secteurs décodés : relisez ces disquettes. GreasED prévient si une image ne contient que des
  secteurs marqués illisibles.
- **Rapport de lecture** (`_rapport.txt`) à côté de l'image : date, lecteur, format, résultat,
  carte des pistes, commandes, et empreintes CRC32 / MD5 / SHA-1 de chaque fichier produit.
- **Carte des pistes animée** : chaque piste prend sa couleur pendant la lecture — lue (vert),
  relue après nouvel essai (jaune), incomplète (orange), illisible (rouge), écrite (bleu) ;
  le survol d'une piste indique le nombre de secteurs lus.
- **Carte secteur par secteur** : à la fin d'une lecture, chaque piste de la vue disquette est
  découpée en ses secteurs ; les secteurs manquants apparaissent en rouge et le survol d'une piste
  affiche son détail. Le dessin reprend l'aspect de la disquette (5¼", 3½" ou 3"). Le rapport de
  lecture liste les secteurs manquants.
- **Alerte pendant la lecture** si le signal capté s'effondre (tête qui s'encrasse sur une
  disquette moisie) : mieux vaut s'arrêter tôt que d'abîmer la tête et les disquettes suivantes.
- **Type de disquette mesuré** : densité (SD, DD, HD) calculée à partir du signal magnétique,
  nombre de faces et de pistes, taille 3½" ou 5¼" déduite quand c'est possible ; un **badge**
  dessine la disquette correspondante (3½" ou 5¼", couleur selon la densité), après une lecture
  et sur la page de vérification. Le modèle exact du lecteur, lui, ne peut pas être connu.
- **Identification du contenu** : après lecture ou conversion, GreasED regarde dans l'image
  (secteur de démarrage, système de fichiers FAT12 ou AmigaDOS) et indique la machine probable
  et les premiers fichiers (par exemple « Atari ST probable — fichiers .PRG, dossier AUTO »).
  Si le format choisi ne correspond pas, il propose de créer l'image dans le bon format.
- **Deviner le format d'une archive `.scp`** : pour une archive d'origine inconnue, GreasED
  essaie les formats courants (PC, Amiga, Atari, Mac, Commodore, Apple II) sur les premières
  pistes, retient le meilleur, identifie le contenu et propose la conversion. Rien n'est modifié.
- **Secteurs manquants regroupés** : quand le même nombre de secteurs manque sur plusieurs
  pistes voisines, le rapport présente les deux explications possibles (protection anti-copie
  ou zone abîmée), indique comment les départager et conseille de garder l'archive `.scp`.
- **Nommer pour un Gotek** (`DSKA0000`, `DSKA0001`…) et **mode archivage coché d'office** pour les
  formats encore peu testés.
- **★ Mes réglages** : enregistrez une combinaison (machine, format, dossier, type d'image, options)
  sous un nom, et réappliquez-la en un clic.

### ✍️ Écrire et convertir

- **Écrire une disquette** : format présélectionné d'après l'extension et la taille de l'image,
  double confirmation.
- **Écriture en série** : choisissez plusieurs images, GreasED demande d'insérer chaque disquette et
  attend votre clic avant chaque écriture. En cas d'échec : réessayer, passer ou arrêter ; une
  disquette protégée en écriture (peut-être un original) est signalée ; bilan à la fin.
- **Écriture sans profil des images autodescriptives** (`.d88`, `.imd`, `.td0`, `.nfd`, `.dmk`,
  `.dim`, `.dcp`) : le fichier décrit lui-même chaque piste. Pratique pour les jeux PC-88 / PC-98.
- **Écritures de flux signalées « non vérifiées »** : une image `.scp` ou `.hfe` ne peut pas être
  relue pour contrôle ; GreasED le dit clairement au lieu d'afficher « succès », et explique comment
  vérifier le résultat.
- **Dupliquer une disquette** *(nouveau)* : depuis l'accueil, insérez l'original et cliquez sur
  « Commencer » : GreasED trouve le format tout seul (vous le confirmez), lit l'original, vous demande d'insérer la disquette de destination, vérifie qu'elle tourne
  et qu'elle n'est pas protégée, l'écrit avec vérification, puis **relit la copie et la compare à
  l'original piste par piste**. Compte rendu vert / orange / rouge ; les fichiers intermédiaires sont
  supprimés à la fin. Un seul lecteur suffit : on change de disquette entre les deux étapes.
- **Images dans un `.zip`** *(nouveau)* : choisissez directement l'archive dans *Écrire* ou *Convertir* ;
  s'il y a plusieurs disquettes dedans, GreasED vous demande laquelle. L'image est extraite dans un
  dossier temporaire, effacé à la fermeture ; l'archive n'est pas modifiée.
- **Convertir une image** : par exemple `.scp` → `.img` / `.adf` / `.hfe`.

### 🖥️ Machines, instruments et formats

- **Instruments de musique** : échantillonneurs Akai (S900, S950, S1000, MPC60, MPC2000),
  Ensoniq (EPS, ASR-10, Mirage), E-mu SP-1200 (image `.hfe` pour Gotek), General Music,
  Sequential. Aussi Sharp X68000 et Epson PF-10 (lecture 40 pistes réglée d'office).
- **Disquettes 3" (Amstrad CPC / PCW, Spectrum +3)** : badge spécifique ; en choisissant
  « Amstrad CPC, PCW », la lecture est limitée aux pistes 0 à 41, face 0 (lecteur 3" à 40 pistes
  et une seule tête), avec l'explication pour lire la face B en retournant la disquette.
- **Apple II** — *testé sur du vrai matériel* : un System Master DOS 3.3 et Locksmith 6.0 ont été
  lus à 560 secteurs sur 560, convertis en `.do` et démarrés dans un émulateur. Les disquettes se
  lisent avec un **lecteur 5¼" de PC** branché sur le Greaseweazle ; un lecteur Apple Disk II
  d'origine ne s'y branche pas directement. Greaseweazle 1.23 ne crée pas de fichiers `.woz` et ne
  décode pas le 13 secteurs (DOS 3.2) : pour un jeu du commerce, souvent protégé, gardez la copie
  flux `.scp`, même si l'image `.do` est complète.
- **Disquettes 40 pistes dans un lecteur 80 pistes** *(nouveau)* : Apple II, Commodore 1541,
  PC 360 Ko, BBC Micro, TRS-80… GreasED demande une fois si le lecteur est un 40 ou un 80 pistes,
  s'en souvient et règle seul le pas de tête, en lecture comme en écriture, y compris pour les
  images sans profil (`.dmk`, `.hfe`, `.imd`, dont il lit le nombre de pistes). Pour écrire du
  40 pistes avec un lecteur 80 pistes, prenez une disquette **neuve ou démagnétisée** : sinon les
  anciennes pistes intermédiaires restent et peuvent gêner le lecteur d'origine.
- **Formats de la communauté** *(nouveau)* : des formats absents de Greaseweazle, fournis avec
  GreasED et crédités à ceux qui les ont établis. Premier : **Telcon Zorba** (portable CP/M), grâce
  à David ; décodage vérifié sur sa vraie disquette de démarrage.
- **Face B des disquettes** : option `hswap` pour lire chaque face dans une image séparée
  (Acorn DFS / BBC), et « Index simulé » (`--fake-index`) pour la face B des disquettes « flippy ».
- **Profils personnels** : pour un format inconnu de Greaseweazle, un fichier de définitions
  (même syntaxe que `diskdefs.cfg`) ajoute ses profils aux listes ; il n'est transmis à `gw` que
  pour ces profils.

### 🤝 Confort et aide

- **Écran d'accueil** *(nouveau)* : six grandes cartes (lire, écrire, dupliquer, bilan de santé,
  vérifier l'installation, journal et aide), avec en haut le choix du lecteur (A ou B). Il peut être masqué au démarrage et reste accessible en haut de la
  colonne de gauche.
- **Afficheur d'état** *(nouveau)* dans le bandeau : lecteur choisi, appareil prêt ou non, et
  progression de l'opération en cours, en vert, ambre ou rouge.
- **Nouvelles versions signalées** *(nouveau)* : au démarrage (une fois par jour au plus), GreasED
  regarde sur GitHub s'il existe une version plus récente de GreasED ou des outils Greaseweazle. Si
  oui, un bandeau le dit, avec les nouveautés et un bouton qui ouvre la page de téléchargement.
  Rien n'est téléchargé ni installé tout seul. Recherche manuelle et désactivation sur la page
  *Greaseweazle* ; sans Internet, rien ne s'affiche.

- **Français ou anglais** : choix **FR | EN** en bas de la colonne de gauche (GreasED redémarre
  dans la langue choisie). Au premier lancement, la langue suit celle de Windows. Tout est traduit :
  pages, fiches de dépannage, formats, journal et rapports.

- **Signaler un résultat** (Journal et aide, et après chaque lecture) : GreasED prépare un message
  avec la version, le profil, le lecteur et la sortie de Greaseweazle, chemins anonymisés. Vous le
  relisez puis l'ouvrez comme *Issue* GitHub, ou le copiez dans un e-mail. Rien n'est envoyé seul.
- **Journal enregistré automatiquement** dans le dossier `journaux` à côté de GreasED (un fichier
  par jour, une section par séance, avec la sortie brute de Greaseweazle) : pratique pour demander
  de l'aide sans copier-coller.
- **Lecteurs** : mesure de vitesse, double vitesse, retour en piste 0, outils de dépannage, nettoyage des
  têtes. **Greaseweazle** : détection de la carte, réinitialisation, mise à jour du firmware, profils de
  format personnels. L'effacement d'une disquette est à la fin de la page *Écrire*.
- **Journal et aide** : déroulement traduit, sortie brute de `gw`, copie des détails d'erreur,
  fiches de dépannage (No Index, Track 0 not found, Flux Overflow…), « Quel outil ? », glossaire.
- Explications détaillées repliables (ⓘ), réglages mémorisés d'une session à l'autre.

## Vos retours

GreasED progresse grâce à vos essais sur du vrai matériel. Le plus simple : bouton
**« ✉ Signaler un résultat »** dans GreasED, ou directement une [Issue](../../issues).
Indiquez la machine ou l'instrument d'origine, le lecteur, le profil choisi et le résultat sur
la vraie machine.

**Questions et retours** : une question, une idée, un essai à partager ? Rendez-vous dans les
[Discussions](../../discussions), en français ou en anglais. Les tickets ([Issues](../../issues)) restent le
bon endroit pour un bug qu'on peut reproduire.

**Formats qui attendent encore un premier essai réel** : Akai MPC60 et MPC2000, E-mu SP-1200,
Ensoniq ASR-10, Epson PF-10, Sharp X68000, NEC PC-88 / PC-98, l'index simulé pour la face B des
disquettes « flippy », l'outil « Disquette ou lecteur ? »
la **duplication** (testée avec l'appareil simulé ; un premier essai avec deux vraies disquettes
est le bienvenu), la lecture et l'écriture du **Telcon Zorba**, et l'écriture d'images TRS-80 `.dmk`.
Le **bilan de santé** a besoin de vos résultats pour affiner ses seuils de vert, d'orange et de rouge :
le bouton « Copier le compte rendu » est fait pour ça.

### 🤝 Partagez ce que vos lecteurs savent vraiment faire

Un lecteur PC peut écrire parfaitement le 1,44 Mo et rater complètement les disquettes Mac : seul un
essai réel le dit. GreasED note, lecteur par lecteur, ce que chacun a **réellement** lu et écrit
(écritures vérifiées, secteurs lus sur attendus). Page **Lecteurs** → **« Partager mes résultats… »** :

1. GreasED prépare le texte : le **modèle** du lecteur (jamais le nom que vous lui avez donné, ni vos
   fichiers ou dossiers), le format, le résultat et la date. Vous le relisez avant tout envoi.
2. **« Ouvrir sur GitHub »** crée une demande préremplie, ou **« Copier le texte »** pour un e-mail ou un
   forum. Rien n'est envoyé tout seul.
3. Les témoignages reçus alimentent le **[tableau de compatibilité des lecteurs](docs/compatibilite.md)**.

<p align="center"><img src="docs/captures/18-partager.jpg" width="640" alt="Partager mes résultats : texte préparé par GreasED, avec le modèle des lecteurs et leurs résultats, boutons Copier le texte et Ouvrir sur GitHub"></p>

<p align="center"><img src="docs/captures/19-partage-github.jpg" width="640" alt="Le résultat partagé sur GitHub : tableau des lecteurs, formats et résultats"></p>

**Quel lecteur choisir ?** Les retours d'expérience, lecteur par lecteur, sont rassemblés dans
[docs/lecteurs.md](docs/lecteurs.md) et dans le [tableau de compatibilité](docs/compatibilite.md).
Ajoutez-y le vôtre !

Bon à savoir : Greaseweazle mesure la vitesse réelle du lecteur et compense à la lecture comme à
l'écriture. Une disquette japonaise 2HD (360 tours/min) se lit donc aussi sur un lecteur à
300 tours/min, du moment qu'il est en mode haute densité.

## Captures d'écran

| | |
|---|---|
| ![Écran d'accueil](docs/captures/10-accueil.jpg) | ![Lire une disquette](docs/captures/1-lire.jpg) |
| **Écran d'accueil** et afficheur d'état | **Lire une disquette** : carte des pistes et « Et maintenant ? » |
| ![Choix guidé du format](docs/captures/0-choix-guide.jpg) | ![Écrire une disquette](docs/captures/2-ecrire.jpg) |
| **Choix guidé du format** et « Examiner la disquette » | **Écrire une disquette**, avec « Fabriquer une image de test » |
| ![Image de test](docs/captures/15-image-test.jpg) | ![Convertir une image](docs/captures/3-convertir.jpg) |
| **Image de test** : chaque secteur porte son adresse | **Convertir une image** |
| ![Bilan de santé en direct](docs/captures/13-bilan-direct.jpg) | ![Mes lecteurs](docs/captures/14-mes-lecteurs.jpg) |
| **Bilan de santé en direct** : vert, orange, rouge et « Que faire ? » | **Mes lecteurs** : nom, type, pistes et faces de chaque lecteur |
| ![Appareil et outils](docs/captures/4-appareil.jpg) | ![Mesure de la vitesse](docs/captures/8-depannage.jpg) |
| **Appareil et outils** | **Outils de dépannage** : mesure de la vitesse en direct |
| ![Ma collection](docs/captures/12-collection.jpg) | ![Ranger dans ma collection](docs/captures/16-ranger.jpg) |
| **Ma collection** : machine devinée d'après le fichier | **Ranger dans ma collection** : copie vérifiée, rien n'est écrasé |
| ![Dupliquer une disquette](docs/captures/11-duplication.jpg) | ![Instruments de musique](docs/captures/7-musique.jpg) |
| **Dupliquer une disquette** : compte rendu de la copie | **Instruments de musique** : échantillonneurs Akai |
| ![Journal et aide](docs/captures/5-journal.jpg) | ![Aide disquettes Mac](docs/captures/17-depannage-gcr.jpg) |
| **Journal et aide** : « Signaler un résultat » et « Quoi de neuf ? » | **Dépannage** : disquette Mac ou IIGS qui ne se vérifie pas |
| ![Schéma de branchement](docs/captures/6-schema-branchement.png) |  |
| **Schéma de branchement** et ordre de branchement |  |

## Lancer depuis les sources

Prérequis : Python 3.8+ avec Tkinter, et les outils Greaseweazle.

- Windows : `py lancer_greased.pyw` ou double-clic sur `lancer_greased.bat`.
  Placez le dossier décompressé `greaseweazle-1.23` à côté de GreasED (ou dans son dossier
  parent) : il est trouvé automatiquement. Sinon, bouton « Choisir gw… ». `gw.exe` ne
  fonctionne pas seul, sans les fichiers de son archive.
- Linux / macOS : `python3 lancer_greased.pyw`, avec `gw` dans le PATH (et la règle udev
  sous Linux). L'interface est développée et testée sous Linux avec un appareil simulé ; un premier
  retour avec un vrai Greaseweazle sous Linux ou macOS est le bienvenu.

Réglages : `%APPDATA%\GreasED\reglages.json` (Windows) ou `~/.config/GreasED/reglages.json`.

## Organisation

| Fichier | Rôle |
|---|---|
| `lancer_greased.pyw` | point d'entrée, signale toute erreur de démarrage |
| `greased/interface.py` | fenêtre Tkinter : navigation, pages, récapitulatifs, confirmations |
| `greased/theme.py`, `icone.py` | couleurs du thème « disquette », afficheur d'état, logo |
| `greased/accueil.py` | écran d'accueil |
| `greased/duplication.py` | assistant « Dupliquer une disquette » et comparaison piste par piste |
| `greased/bilan_lecteur.py` | bilan de santé du lecteur (vert / orange / rouge) |
| `greased/archives.py` | images contenues dans un `.zip` |
| `greased/commandes.py` | validation et construction des commandes `gw` (listes d'arguments, jamais de shell) |
| `greased/execution.py` | recherche de `gw`, exécution en arrière-plan, arrêt, réglages |
| `greased/analyse.py` | progression, traduction des messages, fiches de dépannage |
| `greased/carte.py`, `schemas.py` | carte animée des pistes, schéma de branchement, badges de disquette |
| `greased/identification.py` | reconnaissance du contenu d'une image (FAT12 Atari / PC, AmigaDOS) |
| `greased/rapport.py`, `machines.py` | rapport de lecture, machines et formats proposés |
| `greased/formats.py`, `geometrie.py` | types d'images et profils relevés dans Greaseweazle 1.23 |
| `.github/workflows/windows.yml` | compilation de `GreasED.exe` et publication du zip à chaque nouvelle version |
| `tests/` | tests automatiques et faux `gw` simulant l'appareil |

## Tests

```
python -m unittest discover -s tests
```

`tests/faux_gw.py` imite `gw`, y compris des pannes (variable `FAUX_GW_SCENARIO` : `ok`,
`noindex`, `absent`, `secteurs`, `verify`, `track0`, `track0b`, `track0lent`, `lecteur_b`,
`firmware`).

## Publier une nouvelle version

Augmenter `VERSION` dans `greased/__init__.py` et pousser sur `main` : GitHub Actions
(workflow « Windows ») lance les tests, construit `GreasED.exe`, y ajoute Greaseweazle 1.23
(empreinte SHA-256 vérifiée) et crée la release `vX.Y.Z` avec le zip. Sans changement de
version, le zip est seulement disponible comme artefact dans l'onglet Actions.

## Sécurité des opérations

- Aucune écriture, aucun effacement ni aucune mise à jour sans confirmation explicite : un récapitulatif, avec une case à cocher obligatoire.
- Les paramètres sont validés ; les chemins contenant `::` (options de fichier de gw) sont refusés.
- La commande exacte est affichée avant exécution et conservée dans le journal.

## Licence

**GreasED est distribué sous licence [MIT](LICENSE).** En pratique :

- il est **gratuit**, pour tout usage : personnel, dans un club, une association, un musée ou une entreprise ;
- vous pouvez le copier, le modifier et le redistribuer, même dans une version modifiée, à condition de
  **conserver la mention de copyright et le texte de la licence** (fichier `LICENSE`) ;
- il est fourni **« tel quel », sans garantie**. Avant d'écrire sur une disquette importante, faites-en
  une copie `.scp`.

**Greaseweazle**, les outils `gw` inclus dans le zip et le firmware de l'appareil sont l'œuvre de Keir
Fraser et sont dans le **domaine public** ([Unlicense](https://github.com/keirf/greaseweazle/blob/master/COPYING)) :
ils peuvent être redistribués librement. GreasED est un projet indépendant : il utilise les outils
officiels de Greaseweazle, mais n'est pas un projet officiel de Greaseweazle.

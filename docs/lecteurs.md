# Lecteurs de disquettes : retours d'expérience

*[English version](drives.md)*

Cette page rassemble ce qui a été **réellement observé** avec GreasED sur du vrai matériel.
Ce n'est pas un classement : un lecteur se comporte selon son état (courroie, tête, réglages,
cavaliers) autant que selon son modèle. Un lecteur noté « fragile » ici peut très bien marcher
chez vous, et inversement.

Chaque ligne indique la date et le banc d'essai. Les conseils généraux, plus bas, sont séparés
des observations : ils n'ont pas tous été vérifiés ici.

**Banc d'essai** : Greaseweazle V4.1, firmware 1.6, logiciel Greaseweazle 1.23, Windows 11.

## Ce qui a été observé

| Lecteur | Type | Lecture | Écriture | Remarques |
|---|---|---|---|---|
| **Teac FD-55GFR** (7193-U) | 5¼", 80 pistes, haute densité, 360 tr/min mesurés | ✅ Très bon. Lit 560 secteurs sur 560 sur une disquette Apple II où le Tandon peinait. | ✅ Images Apple II écrites et relues sans erreur (35 pistes sur 35, plusieurs disquettes, déc. 2026). | Disquettes 40 pistes lues et écrites en double pas, automatiquement. Le démarrage des disquettes écrites sur un vrai Apple II **reste à confirmer**. |
| **Tandon TM50-1**, simple face, 40 pistes (carte logique 210440, carte d'asservissement 210437), issu d'un TRS-80 Model 4P | 5¼", 40 pistes, 298 tr/min | ⚠️ Face 0 : correcte mais parfois limite (sur certaines disquettes Apple II, erreurs que le Teac n'a pas). Face 1 : rien, normal pour un lecteur simple face. | ⚠️ Le 6/12/2026 : « Verify Failure » dès la piste 0. ✅ Le 13/12/2026 : une image PC 180 Ko écrite et vérifiée sur ses 40 pistes, puis relue 360 secteurs sur 360 par le Teac (premier contrôle croisé). | D'abord pris pour un TM100-1 ; identifié TM50-1 par les numéros de cartes du manuel Tandon. Répond aux adresses 0, 1 et 2 à la fois (toutes les sélections fermées) : **à utiliser seul sur la nappe**. Avec un second lecteur, les deux envoyaient leur signal d'index en même temps (vitesses fantaisistes, 11/12/2026). Après un changement de lecteur, la première vérification peut échouer en piste 0 jusqu'à une réinitialisation du Greaseweazle (GreasED la fait désormais tout seul). |
| **Sony MPF920** (exemplaires de 2006 et 2008) | 3½", 80 pistes, haute densité, 300 tr/min | ✅ Bon (bilans en bon état). | ✅ Formats PC. ❌ **Format Apple 3½" 800 Ko** (`mac.800`, Mac et Apple IIGS), exemplaire de 2008 : échecs de vérification face 0 vers les pistes 64-65, sur deux disquettes DD (13/12/2026). | L'exemplaire de 2006 n'a pas encore été essayé en Apple 800 Ko. |
| **Mitsumi D359M3** | 3½", 80 pistes, haute densité, 300 tr/min | ✅ Bon. | ✅ Formats PC. ✅ **Format Apple 3½" 800 Ko** (`mac.800`) : 160 pistes écrites et vérifiées, une seule nouvelle tentative (13/12/2026). | **Le lecteur du banc qui écrit les disquettes Mac / Apple IIGS 800 Ko.** Reconnaissance de la disquette par un vrai Apple IIGS : **à confirmer**. |
| **Panasonic JU-256A** (JU-256A198PC) | 3½", 80 pistes, « 3 modes », 300 tr/min | ✅ Bon. | ✅ PC 720 Ko : 160 pistes vérifiées. ❌ **Format Apple 3½" 800 Ko** : échec dès la piste 0, sur une disquette que ce même lecteur écrit parfaitement en PC (13/12/2026). | |

## Ce que nous en retenons

- **Pour les machines 5¼" (Apple II, Commodore 1541, TRS-80…), un bon lecteur 5¼" 80 pistes
  haute densité suffit**, y compris pour les disquettes 40 pistes. GreasED détecte le cas et
  règle le double pas tout seul. Sa vitesse de 360 tr/min n'est pas un problème : Greaseweazle
  mesure la vitesse réelle et compense, à la lecture comme à l'écriture.
- **Un lecteur 40 pistes d'origine n'est pas forcément un meilleur choix.** Il a l'avantage
  d'avoir une tête de la bonne largeur, mais il a souvent quarante ans de service derrière lui.
- **Si un lecteur échoue en écriture, essayez la même disquette sur un autre lecteur** avant
  d'accuser la disquette. C'est ainsi qu'on a vu ici que le problème venait du Tandon, pas de la disquette.
- **Disquettes 3½" Mac et Apple IIGS (800 Ko, codage GCR Apple) : tout dépend du lecteur.**
  Beaucoup de lecteurs PC lisent et écrivent mal ce codage, surtout sur les pistes les plus
  intérieures ou les plus extérieures, alors qu'ils sont parfaits en PC. Sur ce banc, le
  **Mitsumi D359M3** y arrive, le Sony MPF920 de 2008 et le Panasonic JU-256A non. Si l'écriture
  échoue, **essayez un autre lecteur 3½"** avant d'accuser la disquette. Les lecteurs Teac et
  Toshiba 3½" sont réputés les plus tolérants (avis de la communauté, non vérifié ici).
- **Si un lecteur répond à plusieurs adresses**, GreasED le signale : c'est en général un réglage
  de sélection du lecteur, pas une panne.

## Conseils généraux (non vérifiés sur ce banc)

- Une tête 80 pistes est plus étroite qu'une tête 40 pistes. Pour écrire une disquette qui sera
  lue par un lecteur 40 pistes d'origine, une disquette **neuve ou effacée en masse** donne en
  principe un résultat plus fiable qu'une disquette déjà écrite par un lecteur 40 pistes : sinon,
  des restes de l'ancien contenu peuvent subsister au bord des pistes.
- En 3½", un lecteur PC haute densité courant convient pour les formats PC, Atari ST et Amiga.
  Pour écrire une disquette double densité, utilisez une vraie disquette DD (sans le trou HD),
  ou soyez conscient que le résultat peut être moins fiable.

## Partager votre expérience

Vos retours sont les bienvenus, même négatifs : le bouton **« ✉ Signaler un résultat »** dans
GreasED, ou une [Issue](https://github.com/depecheminds/GreasED/issues) sur GitHub. Indiquez :

- le modèle exact du lecteur (étiquette au dos ou sur le dessus) ;
- le type de disquette et la machine d'origine ;
- ce qui a marché ou non, en lecture et en écriture ;
- si possible, le journal de GreasED (bouton « Copier »).

## Lecteurs non compatibles

Les lecteurs **ZIP, Jaz, SuperDisk LS-120 ou SyQuest** ne peuvent pas se brancher sur Greaseweazle. Greaseweazle utilise la nappe 34 broches d'un lecteur de disquettes ordinaire et décode lui-même le signal magnétique. Ces lecteurs-là décodent tout à l'intérieur et ne livrent que des données, en SCSI, sur le port parallèle, en IDE ou en USB.

Pour sauvegarder leurs disques, branchez le lecteur sur un PC et faites une image brute du disque entier avec un outil d'imagerie de disque. Si un lecteur ZIP claque de façon répétée, arrêtez aussitôt : un lecteur abîmé peut endommager le disque, et un disque abîmé le lecteur suivant.

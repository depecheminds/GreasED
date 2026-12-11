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
| **Tandon TM100-1**, simple face, 40 pistes ( carte logique 210440, carte d'asservissement 210437), issu d'un TRS-80 Model 4P | 5¼", 40 pistes, 300 tr/min | ⚠️ Face 0 : correcte mais limite. Face 1 : rien (0 secteur sur 360 d'une disquette PC 360 Ko que le Teac relit à 100 %), normal pour un lecteur simple face. Sur une disquette AppleWorks, image identique à celle du Teac ; sur d'autres, erreurs que le Teac n'a pas. | ❌ Échec systématique : « Verify Failure » dès la piste 0. La même disquette s'écrit sans problème sur le Teac. | Répond à plusieurs adresses (B, 0, 1, 2 ; A pas toujours) : réglage de sélection du lecteur (cavalier ou « shunt ») à vérifier, non modifiable sur cet exemplaire. **Ne partage pas la nappe** : avec un Sony MPF920 en A (11/12/2026), les deux lecteurs envoyaient leur signal d'index en même temps ; vitesses mesurées fantaisistes, différentes à chaque essai (4297, 828, 539, 463, 414, 395 tr/min), deux périodes complémentaires (72 + 128 ≈ 200 ms, un tour à 300 tr/min). Remplacé par le Teac, tout est rentré dans l'ordre. À utiliser seul sur la nappe. Il écrit bien quelque chose (l'ancien contenu de la piste 0 disparaît), mais mal : le Teac ne relit que 3 ou 4 secteurs sur 16 d'une piste écrite par le Tandon. Écriture trop faible ou mauvais contact tête/disquette (feutre presseur usé ?), cause exacte **non établie**. |
| **Sony MPF920** | 3½", 80 pistes, haute densité | Utilisé comme lecteur A du banc. | — | Pas encore de retour détaillé. |

## Ce que nous en retenons

- **Pour les machines 5¼" (Apple II, Commodore 1541, TRS-80…), un bon lecteur 5¼" 80 pistes
  haute densité suffit**, y compris pour les disquettes 40 pistes. GreasED détecte le cas et
  règle le double pas tout seul. Sa vitesse de 360 tr/min n'est pas un problème : Greaseweazle
  mesure la vitesse réelle et compense, à la lecture comme à l'écriture.
- **Un lecteur 40 pistes d'origine n'est pas forcément un meilleur choix.** Il a l'avantage
  d'avoir une tête de la bonne largeur, mais il a souvent quarante ans de service derrière lui.
- **Si un lecteur échoue en écriture, essayez la même disquette sur un autre lecteur** avant
  d'accuser la disquette. C'est ainsi qu'on a vu ici que le problème venait du Tandon, pas de la disquette.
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

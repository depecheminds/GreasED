"""« Quoi de neuf ? » : résumé affiché une seule fois, au premier lancement d'une nouvelle version.

Un nouvel utilisateur (aucun réglage enregistré) ne le voit pas : tout est nouveau pour lui, l'écran
d'accueil suffit. Celui qui met à jour le voit une fois, puis plus jamais pour cette version.
"""
from . import mises_a_jour
from .langue import _


def liste(version, vue=None):
    """Nouveautés d'une version : liste de (symbole, titre, explication) ; vide si rien à signaler.
    vue : dernière version vue par l'utilisateur. Qui passe de la 0.22 à la 0.24 voit aussi la 0.23."""
    if mises_a_jour.numeros(version) == (0, 25):
        nouveau = [
            ("•", _("Une barre de gauche rangée par objet"),
             _("Deux groupes : « Disquettes et images » (Lire, Écrire, Convertir, Ma collection) et « Matériel » "
               "(Lecteurs, Greaseweazle). L'ancienne page « Appareil et outils » est partagée en deux : tout ce qui "
               "concerne vos lecteurs est sur la page Lecteurs, la carte et son firmware sur la page Greaseweazle. "
               "« Effacer une disquette » se trouve maintenant à la fin de la page Écrire.")),
            ("•", _("La page Lecteurs"),
             _("Fiches et inventaire, étiquettes, lecteurs branchés, « Lecteur pas trouvé ? », bilan de santé, "
               "outils de dépannage et nettoyage des têtes : tout ce qui touche à un lecteur, au même endroit.")),
            ("•", _("Des icônes en couleur"),
             _("Chaque fonction a désormais son icône, la même partout : dans la barre de gauche et sur les "
               "boutons. Un coup d'œil suffit pour reconnaître Lire, Écrire, Convertir ou le bilan.")),
            ("•", _("Étiquettes des lecteurs"),
             _("Page Lecteurs → « Étiquettes à imprimer… » : une étiquette à coller sur chaque lecteur pour "
               "l'identifier (format DYMO 99012, 36 × 89 mm). Elle reprend le modèle indiqué dans « Mes "
               "lecteurs », ses caractéristiques, les mesures réalisées (vitesse, bilan de santé) et les formats "
               "qu'il a réellement écrits. Un même lecteur ne donne plus qu'une étiquette.")),
            ("•", _("Tous mes lecteurs"),
             _("La liste de tous vos lecteurs, branchés ou non, avec leurs dernières mesures : un lecteur "
               "nommé y entre dès qu'il passe une vérification ou un bilan. Les étiquettes la reprennent ; "
               "elle s'exporte et s'importe pour la sauvegarder.")),
            ("•", _("Récupérer davantage de secteurs d'une archive"),
             _("Page Convertir, « Essayer plusieurs réglages… » : GreasED redécode une archive .scp avec plusieurs réglages de "
               "Greaseweazle et garde l'image la plus complète. Utile pour une disquette fragile : elle ne "
               "tourne qu'une fois, tout le reste se fait à partir de l'archive.")),
            ("•", _("Protéger vos lecteurs des disquettes moisies"),
             _("Une fois par jour, avant la première lecture, un rappel pour inspecter les disquettes anciennes "
               "et vérifier les têtes. Après une lecture très mauvaise, GreasED propose de nettoyer les têtes "
               "avant la disquette suivante. « Tous mes lecteurs » compte les lectures depuis le dernier "
               "nettoyage.")),
            ("•", _("Partager mes résultats"),
             _("Page Lecteurs : ce que vos lecteurs ont réellement lu et écrit, prêt à partager (page GitHub "
               "préremplie ou texte à copier). Seul le modèle du lecteur est envoyé. Ces témoignages "
               "alimentent le tableau de compatibilité des lecteurs.")),
            ("•", _("Double vitesse ?"),
             _("Page Lecteurs : mesure la vitesse avec le signal de densité (broche 2) haut puis bas. Un lecteur "
               "5¼\" haute densité réglé en vitesse fixe de 360 tours/min est reconnu, et le test indique quel "
               "réglage « Broche 2 » convient aux disquettes double densité. GreasED s'en souvient : Lire et Écrire "
               "règlent ensuite seuls la broche 2 pour ce lecteur.")),
            ("•", _("Les protections contre la copie expliquées"),
             _("Journal et aide → Comprendre les termes : pourquoi une image de secteurs ne reproduit pas une "
               "protection, et pourquoi faire une archive flux d'un original du commerce.")),
            ("•", _("Les adresses qui ne répondent plus"),
             _("Dans « Mes lecteurs », un bandeau signale les adresses où plus aucun lecteur ne répond (après "
               "un changement de câble, par exemple) et les oublie d'un clic. Le lecteur reste dans « Tous mes "
               "lecteurs ».")),
            ("•", _("Un lecteur vu deux fois"),
             _("Certains lecteurs anciens répondent en A et en B. GreasED demande combien de lecteurs sont branchés, "
               "retient la réponse et n'affiche plus qu'un seul lecteur.")),
            ("•", _("Des pistes de panne plus précises"),
             _("Sans index, GreasED fait tourner le moteur et vous demande ce que vous voyez. Après une lecture "
               "sans aucun secteur, il distingue un lecteur muet d'un mauvais format. Si la piste 0 ne répond pas, "
               "il réinitialise d'abord la carte.")),
            ("•", _("Une note sur chaque lecteur"),
             _("Dans « Tous mes lecteurs » : sa provenance, une réparation, un réglage. Elle s'imprime aussi sur "
               "l'étiquette.")),
            ("•", _("Originaux du commerce"),
             _("Lire une disquette, étape 3 : cochez « Original du commerce ». L'archive flux est gardée avec ses "
               "protections, et GreasED vérifie que la disquette est protégée en écriture avant de la lire.")),
            ("•", _("Quel outil ?"),
             _("Journal et aide → « Quel outil ? » : tous les outils de GreasED rangés par problème, avec où les "
               "trouver, ce qu'il leur faut et s'ils écrivent sur la disquette.")),
            ("•", _("Exporter Ma collection"),
             _("Ma collection → « Exporter la liste… » : la liste affichée, avec ses filtres, en page web à lire "
               "ou imprimer, ou en tableur (CSV).")),
            ("•", _("Images .2mg (Apple II, IIGS)"),
             _("Écrire une disquette accepte les .2mg, seuls ou dans un .zip : GreasED retire l'en-tête et écrit "
               "une copie .po ou .do (140 Ko ou 800 Ko pour UniDisk 3.5). Le fichier d'origine n'est pas modifié.")),
            ("•", _("Disquettes de test Apple II et Commodore 64"),
             _("Écrire une disquette → « Fabriquer une image de test… » propose aussi l'Apple II 5¼\" (DOS 3.3 et "
               "ProDOS) et le Commodore 64 (lecteur 1541) : une disquette vide que l'ordinateur sait lister "
               "(CATALOG sur Apple II, LOAD\"$\",8 sur C64), pour vérifier qu'il relit ce que le lecteur du PC a "
               "écrit.")),
        ]
        if not vue or mises_a_jour.plus_recente("0.24.0", vue):
            nouveau += liste("0.24.0", vue)
        return nouveau
    if mises_a_jour.numeros(version) == (0, 24):
        nouveau = [
            ("•", _("Bilan de santé en direct"),
             _("Choisissez le lecteur et son type de disquette, puis un bilan rapide (1 minute) ou complet "
               "(2 minutes). Chaque étape se déroule sur le dessin de la disquette (5¼, 3½ ou 3 pouces, "
               "retournable ou non), avec la raison du test ; en cas de souci, « Que faire ? » donne les "
               "actions concrètes.")),
            ("•", _("Mes lecteurs"),
             _("Nom, type de disquette, 40 ou 80 pistes, simple ou double face : ce que vous savez de chaque "
               "lecteur, au même endroit. Tapez la référence (« FD-55GFR », « MPF920 »…) : GreasED affiche la "
               "fiche constructeur, avec sa source, et remplit les réglages d'un clic.")),
            ("•", _("Images de test"),
             _("Écrire une disquette → « Fabriquer une image de test… » : une disquette PC (180 Ko à 1,44 Mo) ou Apple IIGS (800 Ko) dont "
               "chaque secteur porte son adresse, pour vérifier qu'un lecteur écrit bien ou comparer deux "
               "lecteurs. La taille de l'image est aussi comparée à celle qu'attend le format choisi.")),
            ("•", _("Vue des outils redessinée"),
             _("Pendant le bilan et les outils : la vitesse et sa courbe, la tête qui se déplace sur son rail, "
               "une règle des pistes ; la fenêtre du bilan suit exactement le même mouvement.")),
        ]
        if not vue or mises_a_jour.plus_recente("0.23.0", vue):        # 0.23 jamais vue
            nouveau += liste("0.23.0")
        return nouveau
    if mises_a_jour.numeros(version) == (0, 23):
        return [
            ("•", _("Ma collection"),
             _("Toutes les images de votre collection (NAS compris), rangées par plateforme : cherchez un titre, "
               "puis écrivez-le sur une disquette en quelques clics. La machine est devinée d'après le fichier "
               "lui-même, et une image rangée dans le dossier d'une autre machine est signalée. Les formats que "
               "Greaseweazle ne sait pas écrire apparaissent en gris, avec la raison.")),
            ("•", _("Ranger dans ma collection"),
             _("Après une lecture, un clic range l'archive, l'image et le rapport dans le dossier de la plateforme, "
               "avec une copie vérifiée. Rien n'est jamais écrasé.")),
            ("•", _("Apple II : le bon format choisi tout seul"),
             _("Un .dsk peut être rangé dans l'ordre DOS 3.3 ou ProDOS : GreasED le lit dans l'image, pour que la "
               "disquette écrite démarre.")),
            ("•", _("Lecteurs mieux reconnus"),
             _("Bascule automatique vers le seul lecteur branché, bouton « Lecteur pas trouvé ? », question 40 ou "
               "80 pistes reposée quand on change de lecteur.")),
            ("•", _("Bilan de santé plus juste"),
             _("Une tête qui ne lit que du bruit est repérée, avec la bonne explication (lecteur simple face, "
               "disquette écrite d'un seul côté, tête sale) ; le bilan suit votre réponse « 40 ou 80 pistes ». "
               "Une vitesse impossible, ou deux lecteurs qui se gênent sur la même nappe, sont signalés au lieu "
               "d'être affichés comme une vitesse.")),
            ("•", _("Disquette effacée avant une écriture en double pas"),
             _("Avec un lecteur 80 pistes, les anciennes pistes intermédiaires sont effacées pour ne pas gêner "
               "la machine d'origine.")),
        ]
    if mises_a_jour.numeros(version) == (0, 22):
        return [
            ("•", _("Écran d'accueil"),
             _("« Que voulez-vous faire ? » : six grandes cartes pour démarrer sans chercher.")),
            ("•", _("Dupliquer une disquette"),
             _("Lecture de l'original, écriture vérifiée, puis la copie est relue et comparée piste par piste.")),
            ("•", _("Afficheur d'état"),
             _("En haut de la fenêtre : lecteur choisi, appareil prêt, progression de l'opération.")),
            ("•", _("Nouvelles versions signalées"),
             _("Un bandeau vous prévient quand une mise à jour existe (désactivable dans Appareil Greaseweazle).")),
            ("•", _("Images dans un .zip"),
             _("Écrire ou convertir directement depuis l'archive, sans décompresser.")),
            ("•", _("Nouveau look"),
             _("Les couleurs d'une disquette : coque anthracite, étiquette crème, volet orange.")),
            ("•", _("Disquettes 40 pistes dans un lecteur 80 pistes"),
             _("Apple II, Commodore, PC 360 Ko, TRS-80… : GreasED demande une fois le type de lecteur et règle "
               "seul le pas de tête, en lecture comme en écriture.")),
            ("•", _("Vraies archives flux"),
             _("Le mode archivage enregistre désormais le signal réellement lu, protections et secteurs douteux "
               "compris. Les archives faites avec un format choisi par une version précédente "
               "ne contenaient que les secteurs décodés : relisez ces disquettes.")),
            ("•", _("Testé sur du vrai matériel"),
             _("Apple II DOS 3.3 validé de bout en bout : lecture, image .do, démarrage dans un émulateur.")),
        ]
    return []


def a_afficher(config_au_demarrage, version):
    """Faut-il montrer « Quoi de neuf ? » ? (config lue au démarrage, avant toute modification)"""
    vue = config_au_demarrage.get("version_vue")
    if vue is None and not config_au_demarrage:
        return False                                   # tout premier lancement
    if vue and not mises_a_jour.plus_recente(version, vue):
        return False                                   # déjà vue (ou retour à une version plus ancienne)
    return bool(liste(version, vue))


def texte(version, vue=None):
    return "\n\n".join(f"{s}  {t}\n     {e}" for s, t, e in liste(version, vue))

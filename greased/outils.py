"""Catalogue des outils de GreasED (0.25) : un seul endroit qui dit, pour chaque outil, où il se trouve, à quoi
il sert, quand s'en servir, ce qu'il lui faut et s'il écrit sur la disquette.

Le plan de la 0.25 prévoit que les menus soient construits à partir de ce catalogue. Il sert déjà à l'onglet
« Quel outil ? » de Journal et aide et aux outils détaillés de la page Lecteurs (même texte aux deux endroits).
Sans tkinter : les pages y cherchent l'outil par son identifiant et y branchent leur propre commande.
"""
from .langue import _

# numéros de page : mêmes valeurs que composants.PAGE_* (sans importer tkinter)
LIRE, ECRIRE, CONVERTIR, APPAREIL, JOURNAL, VERIFICATION, ACCUEIL, COLLECTION, LECTEURS = range(9)

SANS, AVEC, NETTOYAGE = "sans", "avec", "nettoyage"        # disquette nécessaire


def _o(ident, nom, page, categorie, quand, aide, disquette, ecrit=False):
    return {"id": ident, "nom": nom, "page": page, "categorie": categorie, "quand": quand, "aide": aide,
            "disquette": disquette, "ecrit": ecrit}


def categories():
    return [_("Pour commencer"), _("Lecteur absent ou muet"), _("Vitesse et rotation"),
            _("Tête et lecture"), _("Disquette inconnue ou illisible"), _("Récupérer davantage"),
            _("Entretien"), _("Appareil Greaseweazle")]


def catalogue():
    """Liste ordonnée des outils. Le texte « aide » est celui affiché à côté du bouton."""
    c = categories()
    return [
        _o("verification", _("Vérifier l'installation"), VERIFICATION, c[0],
           _("Premier branchement, ou après avoir changé un câble ou un lecteur."),
           _("Vérifie l'appareil, chaque lecteur branché, la rotation et la lecture d'une piste, avec le schéma "
             "de branchement si quelque chose manque."), AVEC),
        _o("bilan", _("Bilan de santé du lecteur"), LECTEURS, c[0],
           _("Avant de confier des disquettes précieuses à un lecteur, ou quand les lectures échouent."),
           _("Avec une disquette, sans rien écrire, environ une minute. Vérifie tout à la suite : le lecteur "
             "répond, la vitesse et sa régularité, le déplacement de la tête, les deux têtes de lecture et la "
             "protection. Résultat en vert, orange ou rouge, avec quoi faire en clair."), AVEC),
        _o("trouver", _("Lecteur pas trouvé ?"), LECTEURS, c[1],
           _("Un lecteur branché n'apparaît pas dans la colonne de gauche."),
           _("Essaie toutes les adresses (A, B, puis 0 à 3), sans écrire."), SANS),
        _o("tete_zero", _("Ramener la tête au cylindre 0"), LECTEURS, c[1],
           _("Pour savoir quel lecteur répond à une adresse : celui qui bouge."),
           _("Envoie la tête au bord du disque ; le voyant du lecteur s'allume."), SANS),
        _o("vitesse", _("Mesurer la vitesse"), LECTEURS, c[2],
           _("Vérifier rapidement qu'un disque tourne et à quelle vitesse."),
           _("Quelques tours, tête immobile."), AVEC),
        _o("double_vitesse", _("Double vitesse ?"), LECTEURS, c[2],
           _("Lecteur 5¼\" haute densité : savoir s'il passe à 300 tours/min pour les disquettes double densité."),
           _("Deux mesures, signal de densité haut puis bas ; le bilan de santé le fait aussi tout seul."), AVEC),
        _o("mesure_longue", _("Mesure longue de la vitesse"), LECTEURS, c[2],
           _("Les lectures échouent au hasard, d'une fois sur l'autre."),
           _("Avec une disquette. Vingt mesures de la vitesse de rotation pour juger de sa régularité. Utile "
             "quand les lectures échouent au hasard : un moteur fatigué ou une disquette qui frotte font varier "
             "la vitesse."), AVEC),
        _o("exercer", _("Exercer la tête"), LECTEURS, c[3],
           _("« Track 0 not found », ou tête qui semble grippée."),
           _("Sans disquette. Dix demandes lentes de retour en piste 0. À utiliser quand la vérification signale "
             "« tête de lecture » en échec : aide à dégripper, et permet de voir ou d'entendre si le moteur de la "
             "tête reçoit les ordres."), SANS),
        _o("balayer", _("Balayer toute la course"), LECTEURS, c[3],
           _("Les dernières pistes (vers le centre) échouent, ou la tête fait un bruit irrégulier."),
           _("Sans disquette. La tête va trois fois de la piste 0 à la dernière piste et revient. Écoutez : le "
             "bruit doit être régulier sur tout le trajet. Un à-coup ou un arrêt signale un point dur sur le "
             "rail ou la vis."), SANS),
        _o("surface", _("Test de surface rapide"), LECTEURS, c[3],
           _("Une face entière ne se lit pas : tête sale ou défectueuse ?"),
           _("Avec une disquette remplie, idéalement double face. Lit le signal brut au bord, au milieu et au "
             "centre, sur les deux faces, sans rien décoder. Montre si chaque tête lit bien : une face muette "
             "signale une tête encrassée ou défectueuse."), AVEC),
        _o("disquette_ou_lecteur", _("Disquette ou lecteur ?"), LECTEURS, c[3],
           _("Une disquette ne se lit pas et vous ne savez pas qui accuser."),
           _("Deux lectures du signal brut dans le même lecteur : la disquette qui pose problème, puis une "
             "disquette témoin qui se lit bien. La comparaison indique si c'est la disquette ou le lecteur qu'il "
             "faut soupçonner."), AVEC),
        _o("ecrit", _("Le lecteur écrit-il ?"), LECTEURS, c[3],
           _("Une écriture échoue dès la piste 0 (« Verify Failure ») : le lecteur écrit-il vraiment ?"),
           _("Avec une disquette sans valeur, déjà écrite. Lit la piste 0, l'efface, puis la relit : si "
             "l'ancien contenu est toujours là, rien n'arrive à la tête (protection, nappe, lecteur ou "
             "Greaseweazle). Efface la piste 0 de la face 0, rien d'autre."), AVEC, ecrit=True),
        _o("examiner", _("Examiner la disquette"), LIRE, c[4],
           _("Vous ne connaissez pas le format d'une disquette."),
           _("Lit seulement quelques pistes, devine le format et montre le contenu quand c'est possible. Rien "
             "n'est enregistré."), AVEC),
        _o("deviner", _("Deviner le format de l'archive"), CONVERTIR, c[4],
           _("Vous avez une archive .scp sans savoir quel format elle contient."),
           _("Essaie les formats possibles sur l'archive, sans toucher à la disquette."), SANS),
        _o("redecoder", _("Essayer plusieurs réglages…"), CONVERTIR, c[5],
           _("Une archive .scp d'une disquette fragile donne une image incomplète."),
           _("Redécode l'archive avec plusieurs réglages de Greaseweazle et garde l'image la plus complète ; la "
             "disquette ne tourne pas une fois de plus."), SANS),
        _o("nettoyer", _("Nettoyer les têtes"), LECTEURS, c[6],
           _("Après une disquette moisie ou abîmée, ou quand plusieurs disquettes échouent."),
           _("Avec une disquette de nettoyage, jamais abrasive. Fait aller et venir la tête."), NETTOYAGE),
        _o("effacer", _("Effacer une disquette"), ECRIRE, c[6],
           _("Réutiliser une disquette pour un autre système."),
           _("Efface magnétiquement toutes les pistes. Inutile avant d'écrire une image : l'écriture remplace "
             "tout."), AVEC, ecrit=True),
        _o("partager", _("Partager mes résultats"), LECTEURS, c[6],
           _("Contribuer au tableau de compatibilité des lecteurs."),
           _("Ce que vos lecteurs ont réellement lu et écrit ; seul le modèle est envoyé, et vous voyez le texte "
             "avant."), SANS),
        _o("appareil", _("Détecter l'appareil"), APPAREIL, c[7],
           _("GreasED ne trouve pas la carte Greaseweazle."),
           _("Interroge la carte : modèle, firmware, port."), SANS),
        _o("firmware", _("Mettre à jour le firmware"), APPAREIL, c[7],
           _("Seulement si GreasED ou Greaseweazle signale un firmware trop ancien."),
           _("Remplace le programme de la carte (pas de la disquette) ; confirmation obligatoire."), SANS,
           ecrit=True),
    ]


def outil(ident):
    return next(o for o in catalogue() if o["id"] == ident)


def besoin(o):
    """« Sans disquette », « Avec une disquette »… : ce qu'il faut avant de lancer l'outil."""
    texte = {SANS: _("sans disquette"), AVEC: _("avec une disquette"),
             NETTOYAGE: _("avec une disquette de nettoyage")}[o["disquette"]]
    if o["ecrit"]:
        texte += " · " + (_("écrit sur la carte Greaseweazle") if o["page"] == APPAREIL
                          else _("écrit sur la disquette"))
    return texte

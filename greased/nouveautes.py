"""« Quoi de neuf ? » : résumé affiché une seule fois, au premier lancement d'une nouvelle version.

Un nouvel utilisateur (aucun réglage enregistré) ne le voit pas : tout est nouveau pour lui, l'écran
d'accueil suffit. Celui qui met à jour le voit une fois, puis plus jamais pour cette version.
"""
from . import mises_a_jour
from .langue import _


def liste(version):
    """Nouveautés d'une version : liste de (symbole, titre, explication) ; vide si rien à signaler."""
    if mises_a_jour.numeros(version) == (0, 24):
        return [
            ("•", _("Bilan de santé en direct"),
             _("Le bilan s'affiche étape par étape sur le dessin de votre disquette (5¼, 3½ ou 3 pouces, "
               "retournable ou non), avec la raison de chaque test et la régularité du signal lu par chaque tête.")),
        ]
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
             _("Une tête qui ne lit que du bruit (lecteur simple face, tête usée) n'est plus comptée comme bonne, "
               "et le bilan suit votre réponse « 40 ou 80 pistes ».")),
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
             _("Un bandeau vous prévient quand une mise à jour existe (désactivable dans Appareil et outils).")),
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
    return bool(liste(version))


def texte(version):
    return "\n\n".join(f"{s}  {t}\n     {e}" for s, t, e in liste(version))

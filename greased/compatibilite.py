"""Base de compatibilité des lecteurs (0.25) : « Partager mes résultats ».

GreasED note dans l'inventaire ce que chaque lecteur a réellement réussi ou raté : écritures vérifiées
(inventaire.noter_ecriture) et lectures terminées (inventaire.noter_lecture). Ce module en fait un texte à
partager (Issue GitHub préremplie ou texte à copier), que l'utilisateur relit avant tout envoi.

Aucune donnée personnelle : seulement le modèle tel qu'il figure dans la base livrée avec GreasED (sinon
« modèle inconnu »), jamais le nom donné au lecteur, ni chemin, ni nom de fichier, ni numéro de série.
Un exemplaire n'engage pas le modèle : le texte le rappelle, et le tableau public comptera les témoignages.
"""
from . import base_lecteurs, inventaire
from .langue import _, _f


def modele_public(nom):
    """Nom du modèle dans la base de GreasED, ou None : un nom saisi librement peut être personnel."""
    fiche = base_lecteurs.chercher(nom)
    return fiche["modele"] if fiche else None


def resultats(config):
    """[(modèle ou None, type, essai, format, résultat lisible, date)] pour tous les lecteurs de l'inventaire,
    triés par modèle puis par format. type : « écriture » ou « lecture »."""
    lignes = []
    for nom, fiche in inventaire.lecteurs(config).items():
        modele = modele_public(nom)
        for profil, r in sorted((fiche.get("ecritures") or {}).items()):
            lignes.append((modele, _("écriture vérifiée"), profil, inventaire.libelle_format(profil),
                           "✔" if r.get("ok") else "✘", r.get("date") or ""))
        for profil, r in sorted((fiche.get("lectures") or {}).items()):
            detail = _f("{0}/{1} secteurs", r.get("trouves"), r.get("attendus"))
            if (r.get("nb") or 0) > 1:
                detail += " · " + _f("{0} lecture(s) complète(s) sur {1}", r.get("completes") or 0, r.get("nb"))
            lignes.append((modele, _("lecture"), profil, inventaire.libelle_format(profil),
                           ("✔ " if r.get("ok") else "✘ ") + detail, r.get("date") or ""))
    lignes.sort(key=lambda x: (x[0] is None, base_lecteurs.cle_tri(x[0] or ""), x[2], x[1]))
    return lignes


def texte(config, version_greased, version_gw):
    """Texte Markdown à partager ; None s'il n'y a encore aucun résultat."""
    lignes = resultats(config)
    if not lignes:
        return None
    t = [_("Résultats de compatibilité des lecteurs (GreasED)"), "",
         _f("GreasED {0} · Greaseweazle (outils) {1}", version_greased, version_gw or "?"), "",
         "| " + " | ".join((_("Lecteur"), _("Essai"), _("Format"), _("Profil gw"), _("Résultat"), _("Date"))) + " |",
         "|---|---|---|---|---|---|"]
    for modele, essai, profil, fmt, res, date in lignes:
        t.append(f"| {modele or _('modèle inconnu')} | {essai} | {fmt} | `{profil}` | {res} | {date} |")
    inconnus = sum(1 for x in lignes if x[0] is None)
    t += ["", _("Un résultat concerne un exemplaire de lecteur : il n'engage pas forcément tout le modèle.")]
    if inconnus:
        t.append(_("« modèle inconnu » : lecteur absent de la base de GreasED ; son nom n'est pas envoyé. "
                   "Indiquez la référence exacte (étiquette du lecteur) si vous le souhaitez."))
    return "\n".join(t)

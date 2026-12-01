"""Écriture en série : plusieurs images écrites l'une après l'autre sur des disquettes.

Ce module ne fait que tenir le compte (quelle image, quel résultat) ; l'interface décide quand
écrire. Chaque disquette demande une action de l'utilisateur : rien ne s'enchaîne seul, car
écrire efface la disquette insérée et GreasED ne peut pas savoir laquelle c'est.
"""
import os

from .langue import _, _f

OK, ECHEC, PROTEGEE, SAUTEE = "ok", "echec", "protegee", "sautee"


class SerieEcriture:
    def __init__(self, fichiers):
        self.fichiers = list(fichiers)
        self.rang = 0                  # image en cours (0 = première)
        self.etats = {}                # rang -> OK / ECHEC / PROTEGEE / SAUTEE
        self.essais = {}               # rang -> nombre de tentatives

    def __len__(self):
        return len(self.fichiers)

    def courant(self):
        return self.fichiers[self.rang] if self.rang < len(self.fichiers) else None

    def numero(self):
        return self.rang + 1

    def noter(self, etat):
        self.etats[self.rang] = etat
        self.essais[self.rang] = self.essais.get(self.rang, 0) + 1

    def avancer(self):
        """Passe à l'image suivante ; faux s'il n'y en a plus."""
        if self.rang < len(self.fichiers) and self.rang not in self.etats:
            self.etats[self.rang] = SAUTEE
        self.rang += 1
        return self.rang < len(self.fichiers)

    def terminee(self):
        return self.rang >= len(self.fichiers)

    def a_refaire(self):
        return [self.fichiers[i] for i, e in sorted(self.etats.items()) if e != OK]

    def lignes(self):
        """Une ligne par image : « 3 · nom.d88 — état »."""
        libelles = {OK: _("écrite et vérifiée"), ECHEC: _("échec, à refaire"),
                    PROTEGEE: _("disquette protégée, à refaire"), SAUTEE: _("passée, à refaire")}
        sortie = []
        for i, f in enumerate(self.fichiers):
            if i in self.etats:
                etat = libelles[self.etats[i]]
            elif i == self.rang:
                etat = _("prochaine")
            else:
                etat = _("en attente")
            sortie.append(f"{i + 1} · {os.path.basename(f)} — {etat}")
        return sortie

    def bilan(self):
        reussies = sum(1 for e in self.etats.values() if e == OK)
        texte = _f("{0} disquette(s) écrite(s) et vérifiée(s) sur {1}.", reussies, len(self.fichiers))
        refaire = self.a_refaire()
        restantes = [f for i, f in enumerate(self.fichiers) if i not in self.etats]
        if refaire:
            texte += "\n\n" + _("À refaire :") + "\n" + "\n".join("  • " + os.path.basename(f) for f in refaire)
        if restantes:
            texte += "\n\n" + _("Pas encore écrites :") + "\n" + "\n".join("  • " + os.path.basename(f)
                                                                           for f in restantes)
        return texte

"""Le monde : une grille avec des murs et un trésor."""


class Monde:
    """La grille sur laquelle évolue le robot."""

    def __init__(self, largeur, hauteur, murs, tresor):
        self._largeur = largeur    # nombre de colonnes
        self._hauteur = hauteur    # nombre de lignes
        self._murs = murs          # les cases occupées par un mur
        self._tresor = tresor      # la case du trésor

    def est_libre(self, x, y):
        """Vrai si (x, y) est dans la grille et n'est pas un mur."""
        dans_la_grille = 0 <= x < self._largeur and 0 <= y < self._hauteur
        return dans_la_grille and (x, y) not in self._murs

    def est_tresor(self, x, y):
        """Vrai si le trésor se trouve sur la case (x, y)."""
        return (x, y) == self._tresor

    def get_largeur(self):
        return self._largeur

    def get_hauteur(self):
        return self._hauteur

    def get_murs(self):
        return self._murs

    def get_tresor(self):
        return self._tresor

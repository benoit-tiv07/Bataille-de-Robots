"""Géométrie du monde : les classes Position et Orientation."""

# Les 4 directions possibles : (déplacement en x, déplacement en y).
# Attention : l'axe y descend vers le BAS de l'écran, donc le Nord est (0, -1).
DIRECTIONS = [(1, 0), (0, -1), (-1, 0), (0, 1)]
NOMS = ["Est", "Nord", "Ouest", "Sud"]


class Position:
    """Une case de la grille : x (la colonne) et y (la ligne)."""

    def __init__(self, x=0, y=0):
        self._x = x          # la colonne
        self._y = y          # la ligne

    def get_x(self):
        return self._x

    def get_y(self):
        return self._y

    def set(self, nouveau_x, nouveau_y):
        """Change les coordonnées de la position."""
        self._x = nouveau_x
        self._y = nouveau_y

    def __str__(self):
        return f"({self._x}, {self._y})"


class Orientation:
    """Le sens dans lequel regarde un robot.
    0 = Est, 1 = Nord, 2 = Ouest, 3 = Sud."""

    def __init__(self, valeur=0):
        self._valeur = valeur % 4    # toujours un nombre entre 0 et 3

    def get_valeur(self):
        return self._valeur

    def suivante(self):
        """Quart de tour vers la GAUCHE (sens trigonométrique) :
        Est -> Nord -> Ouest -> Sud -> Est ..."""
        self._valeur = (self._valeur + 1) % 4

    def precedente(self):
        """Quart de tour vers la DROITE (sens inverse) :
        Est -> Sud -> Ouest -> Nord -> Est ..."""
        self._valeur = (self._valeur - 1) % 4

    def vecteur(self):
        """Renvoie (dx, dy) : le déplacement quand on avance tout droit."""
        return DIRECTIONS[self._valeur]

    def nom(self):
        return NOMS[self._valeur]

    def __str__(self):
        return self.nom()

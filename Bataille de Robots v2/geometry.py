import random

# Les 8 directions, dans l'ordre des orientations du TP (figure 2) :
# 0=Est, 1=Nord-Est, 2=Nord, 3=Nord-Ouest, 4=Ouest, 5=Sud-Ouest, 6=Sud, 7=Sud-Est
# (l'axe y pointe vers le BAS, comme dans la grille du TP)
DIRECTIONS_8 = [(1, 0), (1, -1), (0, -1), (-1, -1),
                (-1, 0), (-1, 1), (0, 1), (1, 1)]
NOMS_8 = ["Est", "Nord-Est", "Nord", "Nord-Ouest",
          "Ouest", "Sud-Ouest", "Sud", "Sud-Est"]


class Position:
    """Position discrète (x, y) sur la grille."""

    def __init__(self, x=0, y=0):
        self._x = x
        self._y = y

    def get_x(self): return self._x
    def set_x(self, newx): self._x = newx
    def get_y(self): return self._y
    def set_y(self, newy): self._y = newy

    def set(self, newx, newy):
        self._x = newx
        self._y = newy

    def translate(self, dx, dy):
        self._x += dx
        self._y += dy

    def calcul_translation(self, dx, dy):
        """Renvoie une NOUVELLE position translatée (ne modifie pas celle-ci)."""
        return Position(self._x + dx, self._y + dy)

    def est_dans_le_monde(self, xmin, xmax, ymin, ymax):
        """Vrai si xmin <= x < xmax et ymin <= y < ymax."""
        return (xmin <= self._x < xmax) and (ymin <= self._y < ymax)

    def __str__(self):
        return f"({self._x},{self._y})"


class Orientation:
    """Orientation discrète parmi 4 ou 8 directions."""

    def __init__(self, nb_orientations=4, orientation=0):
        self._nb_orientations = nb_orientations
        self._orientation = orientation % nb_orientations

    def get_nb_orientations(self): return self._nb_orientations
    def get_orientation(self): return self._orientation

    def set_orientation(self, new_o):
        self._orientation = new_o % self._nb_orientations

    def suivante(self):
        """Tourne d'un cran dans le sens trigonométrique (Est -> Nord -> Ouest...)."""
        self._orientation = (self._orientation + 1) % self._nb_orientations

    def precedente(self):
        """Tourne d'un cran dans le sens des aiguilles d'une montre."""
        self._orientation = (self._orientation - 1) % self._nb_orientations

    def inverser(self):
        """Demi-tour."""
        self._orientation = (self._orientation
                             + self._nb_orientations // 2) % self._nb_orientations

    def alea(self):
        self._orientation = random.randint(0, self._nb_orientations - 1)

    def calcule_orientation(self, o):
        return (self._orientation + o) % self._nb_orientations

    def _indice_8(self):
        # Avec 4 orientations, on saute une direction sur deux (0,2,4,6)
        return self._orientation * (8 // self._nb_orientations)

    def vecteur(self):
        """Renvoie (dx, dy) : le déplacement d'une case dans cette orientation."""
        return DIRECTIONS_8[self._indice_8()]

    def nom(self):
        """Nom lisible de l'orientation (Est, Nord-Est...)."""
        return NOMS_8[self._indice_8()]

    def __str__(self):
        return str(self._orientation)

    def to_str(self):
        return self.__str__()

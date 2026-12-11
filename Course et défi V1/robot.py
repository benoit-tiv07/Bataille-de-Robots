"""Le robot du défi."""


class Robot:
    """Un robot qui se déplace sur la grille du monde.

    La CLASSE Robot est un plan de construction : tous les robots ont un
    nom, une position et une orientation, et savent avancer et tourner.
    Chaque robot créé avec Robot(...) est un OBJET (une « instance »)
    de cette classe.
    """

    def __init__(self, monde, nom, position, orientation):
        """Constructeur : appelé quand on écrit Robot(...)."""
        self._monde = monde              # le monde du robot
        self._nom = nom                  # son nom
        self._position = position        # un objet Position (x, y)
        self._orientation = orientation  # un objet Orientation

    def avancer(self):
        """Avance d'une case dans la direction du robot.
        Renvoie True s'il a bougé, False s'il est bloqué (mur, bord)."""
        dx, dy = self._orientation.vecteur()        # de combien bouger
        nouveau_x = self._position.get_x() + dx     # colonne visée
        nouveau_y = self._position.get_y() + dy     # ligne visée
        if self._monde.est_libre(nouveau_x, nouveau_y):  # case libre ?
            self._position.set(nouveau_x, nouveau_y)     # oui : on y va
            return True
        return False                                     # non : on reste

    def tourner_sens_trigo(self):
        """Quart de tour vers la gauche (sens trigonométrique)."""
        self._orientation.suivante()

    def tourner_sens_anti_trigo(self):
        """Quart de tour vers la droite (sens inverse)."""
        self._orientation.precedente()

    def get_position(self):
        return self._position

    def get_orientation(self):
        return self._orientation

    def __str__(self):
        return (f"{self._nom} en {self._position}, "
                f"regarde vers {self._orientation}")

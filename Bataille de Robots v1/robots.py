from abc import ABC, abstractmethod

from geometry import Position, Orientation
from arme import creer_arme

COULEURS = ["#e74c3c", "#3498db", "#2ecc71", "#f39c12", "#9b59b6",
            "#1abc9c", "#e67e22", "#34495e", "#fd79a8", "#00b894"]

# Points de vie à la création (énoncé du TP, partie bonus)
PV_OBSTINE = 100
PV_FOU = 150


class Robot(ABC):
    _compteur_couleur = 0

    def __init__(self, monde, nom, position, orientation,
                 points_de_vie, armes=None, couleur=None):
        self._monde = monde
        self._nom = nom
        self._position = position if position else Position()
        self._orientation = orientation
        self._activite = False
        self._points_de_vie_max = points_de_vie
        self._points_de_vie = points_de_vie
        self._armes = list(armes) if armes else [creer_arme("Pistolet")]
        self._arme_courante = self._armes[0]
        if couleur is None:
            couleur = COULEURS[Robot._compteur_couleur % len(COULEURS)]
            Robot._compteur_couleur += 1
        self._couleur = couleur

        # Le robot s'ajoute lui-même au monde dès sa création
        self._monde.ajoute(self)

    # --- accesseurs -------------------------------------------------------
    def get_nom(self): return self._nom
    def set_nom(self, new_name): self._nom = new_name
    def get_position(self): return self._position
    def get_orientation(self): return self._orientation
    def get_monde(self): return self._monde
    def get_couleur(self): return self._couleur
    def get_points_de_vie(self): return self._points_de_vie
    def get_points_de_vie_max(self): return self._points_de_vie_max
    def get_arme(self): return self._arme_courante
    def is_active(self): return self._activite

    def start(self): self._activite = True
    def stop(self): self._activite = False

    # --- vie et armes -----------------------------------------------------
    def vivant(self):
        return self._points_de_vie > 0

    def perd_vie(self, points):
        self._points_de_vie = max(0, self._points_de_vie - points)

    def equiper(self, arme):
        """Ajoute l'arme à l'arsenal du robot (si besoin) et la sélectionne."""
        for a in self._armes:
            if a.get_nom() == arme.get_nom():
                self._arme_courante = a
                return
        self._armes.append(arme)
        self._arme_courante = arme

    def attaque(self):
        """Tire dans la direction du robot avec son arme courante.

        Renvoie le robot touché (le premier rencontré sur la ligne de tir,
        à portée de l'arme), ou None si le tir n'a touché personne.
        """
        if not self.vivant():
            return None
        arme = self._arme_courante
        dx, dy = self._orientation.vecteur()
        x0, y0 = self._position.get_x(), self._position.get_y()
        for d in range(1, arme.get_distance() + 1):
            cible = self._monde.robot_en(x0 + dx * d, y0 + dy * d)
            if cible is not None:
                cible.perd_vie(arme.get_puissance())
                return cible
        return None

    # --- déplacement ------------------------------------------------------
    def _avancer(self):
        """Avance d'une case ; si c'est le bord du monde ou une case déjà
        occupée, reste sur place et fait demi-tour."""
        dx, dy = self._orientation.vecteur()
        cible = self._position.calcul_translation(dx, dy)
        dans_le_monde = cible.est_dans_le_monde(
            0, self._monde.get_largeur(), 0, self._monde.get_hauteur())
        if dans_le_monde and self._monde.robot_en(cible.get_x(), cible.get_y()) is None:
            self._position.set(cible.get_x(), cible.get_y())
        else:
            self._orientation.inverser()

    @abstractmethod
    def deplacer(self):
        pass

    def __str__(self):
        return (f"{self._nom} en {self._position}, orientation : "
                f"{self._orientation.nom()} | PV : {self._points_de_vie} "
                f"| arme : {self._arme_courante.get_nom()}")


class RobotFou(Robot):
    """Se déplace dans une des 8 directions tirée au hasard à chaque pas."""

    def __init__(self, monde, nom="Fou", position=None, armes=None, couleur=None):
        super().__init__(monde, nom, position, Orientation(8, 0),
                         PV_FOU, armes, couleur)

    def deplacer(self):
        if not self.is_active() or not self.vivant():
            return
        self._orientation.alea()
        self._avancer()


class RobotObstine(Robot):
    """Avance toujours dans la même direction (4 possibles), jusqu'au bord."""

    def __init__(self, monde, nom="Obstine", position=None, orientation=0,
                 armes=None, couleur=None):
        super().__init__(monde, nom, position, Orientation(4, orientation),
                         PV_OBSTINE, armes, couleur)

    def tourner_sens_trigo(self):
        # Est -> Nord -> Ouest -> Sud (sens inverse des aiguilles d'une montre)
        self._orientation.suivante()

    def tourner_sens_anti_trigo(self):
        self._orientation.precedente()

    def deplacer(self):
        if not self.is_active() or not self.vivant():
            return
        self._avancer()

import random
from abc import ABC, abstractmethod

from geometry import Position, Orientation, DIRECTIONS_8
from arme import creer_arme

COULEURS = ["#e74c3c", "#3498db", "#2ecc71", "#f39c12", "#9b59b6",
            "#1abc9c", "#e67e22", "#34495e", "#fd79a8", "#00b894"]

# Points de vie à la création (énoncé du TP, partie bonus)
PV_OBSTINE = 100
PV_FOU = 150

# Probabilité qu'un robot fou fonce vers l'ennemi le plus proche (sinon : hasard)
CHANCE_CHASSE = 0.6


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
        self._depart = None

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

    # --- sauvegarde de la configuration de départ ------------------------
    def memoriser_depart(self):
        """Mémorise la position et l'orientation avant la bataille."""
        self._depart = (self._position.get_x(), self._position.get_y(),
                        self._orientation.get_orientation())

    def retour_au_depart(self):
        """Remet le robot en pleine forme à sa position de départ."""
        if self._depart is not None:
            x, y, o = self._depart
            self._position.set(x, y)
            self._orientation.set_orientation(o)
        self._points_de_vie = self._points_de_vie_max
        self.stop()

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

    def _robot_vise(self, dx, dy):
        """Premier robot rencontré dans la direction (dx, dy), à portée de l'arme.
        Le tir s'arrête sur un mur ou au bord du monde. Renvoie None si personne."""
        portee = self._arme_courante.get_distance()
        x0, y0 = self._position.get_x(), self._position.get_y()
        for d in range(1, portee + 1):
            x, y = x0 + dx * d, y0 + dy * d
            if not self._monde.est_dans_le_monde(x, y) or self._monde.est_mur(x, y):
                return None
            cible = self._monde.robot_en(x, y)
            if cible is not None:
                return cible
        return None

    def attaque(self):
        """Cherche un ennemi à portée dans toutes les directions que le robot
        sait prendre (4 pour l'obstiné, 8 pour le fou). S'il en trouve un, il se
        tourne vers lui et tire ; sinon il ne tire pas.

        Renvoie le robot touché, ou None."""
        if not self.vivant():
            return None
        nb = self._orientation.get_nb_orientations()
        o_courante = self._orientation.get_orientation()
        # on regarde d'abord devant soi, puis les autres directions dans un ordre aléatoire
        autres = [o for o in range(nb) if o != o_courante]
        random.shuffle(autres)
        for o in [o_courante] + autres:
            dx, dy = DIRECTIONS_8[o * (8 // nb)]
            cible = self._robot_vise(dx, dy)
            if cible is not None:
                self._orientation.set_orientation(o)
                cible.perd_vie(self._arme_courante.get_puissance())
                return cible
        return None

    def ennemi_le_plus_proche(self):
        """Renvoie le robot vivant le plus proche (en nombre de pas, murs contournés),
        ou None si aucun ennemi n'est atteignable."""
        dist = self._monde.distances_depuis(self._position.get_x(), self._position.get_y())
        meilleur, d_min = None, None
        for robot in self._monde.get_vivants():
            if robot is self:
                continue
            p = robot.get_position()
            d = dist.get((p.get_x(), p.get_y()))
            if d is not None and (d_min is None or d < d_min):
                meilleur, d_min = robot, d
        return meilleur

    # --- déplacement ------------------------------------------------------
    def _case_devant(self):
        dx, dy = self._orientation.vecteur()
        return self._position.get_x() + dx, self._position.get_y() + dy

    def _peut_avancer(self):
        x, y = self._case_devant()
        return self._monde.est_libre(x, y)

    def _avancer(self):
        """Avance d'une case, ou change de direction si c'est impossible :
        - au bord du monde : demi-tour (règle du TP) ;
        - devant un mur ou un autre robot : quart de tour au hasard.
        Renvoie une phrase décrivant ce qui s'est passé."""
        if self._peut_avancer():
            x, y = self._case_devant()
            self._position.set(x, y)
            return f"avance vers {self._orientation.nom()}"
        x, y = self._case_devant()
        if not self._monde.est_dans_le_monde(x, y):
            self._orientation.inverser()
            return f"est au bord du monde : demi-tour vers {self._orientation.nom()}"
        if random.random() < 0.5:
            self._orientation.suivante()
        else:
            self._orientation.precedente()
        return f"est bloqué : tourne vers {self._orientation.nom()}"

    @abstractmethod
    def deplacer(self):
        """Joue le déplacement du robot et renvoie une phrase qui le décrit."""

    def __str__(self):
        return (f"{self._nom} en {self._position}, orientation : "
                f"{self._orientation.nom()} | PV : {self._points_de_vie} "
                f"| arme : {self._arme_courante.get_nom()}")


class RobotFou(Robot):
    """Se déplace dans une des 8 directions : le plus souvent vers l'ennemi le plus
    proche (CHANCE_CHASSE), sinon au hasard."""

    def __init__(self, monde, nom="Fou", position=None, armes=None, couleur=None):
        super().__init__(monde, nom, position, Orientation(8, 0),
                         PV_FOU, armes, couleur)

    def deplacer(self):
        if not self.is_active() or not self.vivant():
            return "ne bouge pas"
        libres = []
        for o in range(8):
            self._orientation.set_orientation(o)
            if self._peut_avancer():
                libres.append(o)
        if not libres:
            return "est entouré : il ne peut pas bouger"

        ennemi = self.ennemi_le_plus_proche()
        if ennemi is not None and random.random() < CHANCE_CHASSE:
            # il se rapproche de l'ennemi le plus proche, en contournant les murs
            pe = ennemi.get_position()
            dist = self._monde.distances_depuis(pe.get_x(), pe.get_y())

            def distance_apres(o):
                dx, dy = DIRECTIONS_8[o]
                case = (self._position.get_x() + dx, self._position.get_y() + dy)
                return dist.get(case, 10 ** 6)

            choix = min(libres, key=lambda o: (distance_apres(o), random.random()))
            self._orientation.set_orientation(choix)
            return f"🎯 fonce vers {ennemi.get_nom()} : " + self._avancer()

        self._orientation.set_orientation(random.choice(libres))
        return "🎲 tire une direction au hasard : " + self._avancer()


class RobotObstine(Robot):
    """Avance toujours tout droit ; ne change de direction que s'il est bloqué."""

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
            return "ne bouge pas"
        return self._avancer()

import random

from geometry import Position
from robots import RobotFou, RobotObstine
from arme import ARMES_DISPONIBLES, creer_arme


class Monde:
    """L'arène dans laquelle les robots se battent."""

    def __init__(self, nom="Monde", hauteur=128, largeur=128):
        self._nom = nom
        self._hauteur = hauteur
        self._largeur = largeur
        self._les_robots = []
        self._numero = 0

    def __str__(self):
        chaine = "".join("   " + str(r) + "\n" for r in self._les_robots)
        return (f"Monde : {self._nom}\n   hauteur : {self._hauteur}\n"
                f"   largeur : {self._largeur}\n"
                f"   nombre de robots : {self.nb_robots()}\n{chaine}")

    # --- accesseurs -------------------------------------------------------
    def get_nom(self): return self._nom
    def set_nom(self, new_name): self._nom = new_name
    def get_hauteur(self): return self._hauteur
    def set_hauteur(self, new_hauteur): self._hauteur = new_hauteur
    def get_largeur(self): return self._largeur
    def set_largeur(self, new_largeur): self._largeur = new_largeur

    # --- gestion des robots ----------------------------------------------
    def ajoute(self, robot):
        if robot not in self._les_robots:
            self._les_robots.append(robot)

    def enleve(self, robot):
        if robot in self._les_robots:
            self._les_robots.remove(robot)

    def nettoyer(self):
        self._les_robots.clear()

    def nb_robots(self):
        return len(self._les_robots)

    def get_robots(self):
        return list(self._les_robots)

    def get_vivants(self):
        return [r for r in self._les_robots if r.vivant()]

    def robot_en(self, x, y):
        """Renvoie le robot VIVANT situé en (x, y), ou None."""
        for r in self._les_robots:
            p = r.get_position()
            if r.vivant() and p.get_x() == x and p.get_y() == y:
                return r
        return None

    def prochain_numero(self):
        self._numero += 1
        return self._numero

    def active_robots(self):
        for r in self._les_robots:
            r.start()

    def desactive_robots(self):
        for r in self._les_robots:
            r.stop()

    def _case_libre(self):
        for _ in range(500):
            x = random.randint(0, self._largeur - 1)
            y = random.randint(0, self._hauteur - 1)
            if self.robot_en(x, y) is None:
                return x, y
        return None

    def peuple(self, nombre_robots):
        """Ajoute des robots (fous ou obstinés, une chance sur deux) sur des
        cases libres, avec une arme tirée au hasard."""
        for _ in range(nombre_robots):
            case = self._case_libre()
            if case is None:
                break
            x, y = case
            arme = creer_arme(random.choice(list(ARMES_DISPONIBLES)))
            nom = f"Robot{self.prochain_numero()}"
            if random.random() > 0.5:
                RobotObstine(self, nom, Position(x, y), random.randint(0, 3), [arme])
            else:
                RobotFou(self, nom, Position(x, y), [arme])

    # --- déroulement du combat -------------------------------------------
    def tour(self):
        """Fait jouer chaque robot actif et vivant (dans un ordre aléatoire) :
        il se déplace, puis il tire.

        Renvoie la liste des tirs réussis, chacun sous la forme
        (attaquant, cible, (x_att, y_att), (x_cible, y_cible)).
        """
        evenements = []
        ordre = self.get_robots()
        random.shuffle(ordre)
        for robot in ordre:
            if robot.vivant() and robot.is_active():
                robot.deplacer()
                cible = robot.attaque()
                if cible is not None:
                    pa, pc = robot.get_position(), cible.get_position()
                    evenements.append((robot, cible,
                                       (pa.get_x(), pa.get_y()),
                                       (pc.get_x(), pc.get_y())))
        return evenements

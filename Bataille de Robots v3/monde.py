import random
from collections import deque

from geometry import Position
from robots import RobotFou, RobotObstine
from arme import ARMES_DISPONIBLES, creer_arme

# Après ce nombre de manches sans aucun tir, c'est la « mort subite »
MORT_SUBITE_MANCHES = 6


class ResultatTour:
    """Ce qui s'est passé pendant le tour d'UN robot."""

    def __init__(self, robot, action):
        self.robot = robot          # le robot qui vient de jouer
        self.action = action        # phrase décrivant son déplacement
        self.cible = None           # robot touché (ou None)
        self.depart = None          # (x, y) du tireur
        self.arrivee = None         # (x, y) de la cible


class Monde:
    """L'arène : une grille avec des murs et des robots qui jouent chacun leur tour."""

    def __init__(self, nom="Monde", hauteur=128, largeur=128):
        self._nom = nom
        self._hauteur = hauteur
        self._largeur = largeur
        self._les_robots = []
        self._murs = set()
        self._numero = 0
        self._indice = 0     # prochain robot à jouer
        self._manche = 1     # une manche = chaque robot a joué une fois
        self._tours_sans_tir = 0

    def __str__(self):
        chaine = "".join("   " + str(r) + "\n" for r in self._les_robots)
        return (f"Monde : {self._nom}\n   hauteur : {self._hauteur}\n"
                f"   largeur : {self._largeur}\n   murs : {len(self._murs)}\n"
                f"   nombre de robots : {self.nb_robots()}\n{chaine}")

    # --- accesseurs -------------------------------------------------------
    def get_nom(self): return self._nom
    def set_nom(self, new_name): self._nom = new_name
    def get_hauteur(self): return self._hauteur
    def set_hauteur(self, new_hauteur): self._hauteur = new_hauteur
    def get_largeur(self): return self._largeur
    def set_largeur(self, new_largeur): self._largeur = new_largeur
    def get_manche(self): return self._manche

    # --- la grille et ses murs -------------------------------------------
    def est_dans_le_monde(self, x, y):
        return Position(x, y).est_dans_le_monde(0, self._largeur, 0, self._hauteur)

    def est_mur(self, x, y):
        return (x, y) in self._murs

    def get_murs(self):
        return set(self._murs)

    def est_libre(self, x, y):
        """Vrai si on peut se tenir en (x, y) : dans le monde, pas de mur, pas de robot vivant."""
        return (self.est_dans_le_monde(x, y)
                and not self.est_mur(x, y)
                and self.robot_en(x, y) is None)

    def ajoute_mur(self, x, y):
        """Pose un mur. Renvoie False si c'est impossible (hors monde ou robot présent)."""
        if not self.est_dans_le_monde(x, y) or self.robot_en(x, y) is not None:
            return False
        self._murs.add((x, y))
        return True

    def enleve_mur(self, x, y):
        self._murs.discard((x, y))

    def effacer_murs(self):
        self._murs.clear()

    def charger_carte(self, lignes):
        """Remplace les murs par ceux du dessin ('#' = mur). Les robots qui se
        retrouvent dans un mur sont déplacés sur une case libre.
        Renvoie le nombre de robots déplacés."""
        self._murs.clear()
        for y, ligne in enumerate(lignes):
            for x, c in enumerate(ligne):
                if c == "#" and self.est_dans_le_monde(x, y):
                    self._murs.add((x, y))
        deplaces = 0
        for r in self._les_robots:
            p = r.get_position()
            if self.est_mur(p.get_x(), p.get_y()):
                case = self.case_libre()
                if case is not None:
                    p.set(case[0], case[1])
                    deplaces += 1
        return deplaces

    def distances_depuis(self, x, y):
        """Nombre de pas (8 directions) pour aller de (x, y) à chaque case, en
        contournant les murs. Renvoie un dictionnaire {(x, y): distance}."""
        dist = {(x, y): 0}
        file = deque([(x, y)])
        while file:
            cx, cy = file.popleft()
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    case = (cx + dx, cy + dy)
                    if case in dist or not self.est_dans_le_monde(*case) or self.est_mur(*case):
                        continue
                    dist[case] = dist[(cx, cy)] + 1
                    file.append(case)
        return dist

    def murs_aleatoires(self, densite=0.12):
        """Remplace les murs par des murs posés au hasard (sur ~densite des cases)."""
        self._murs.clear()
        for x in range(self._largeur):
            for y in range(self._hauteur):
                if self.robot_en(x, y) is None and random.random() < densite:
                    self._murs.add((x, y))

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

    def retour_au_depart(self):
        """Remet tous les robots à leur place de départ, en pleine forme."""
        for r in self._les_robots:
            r.retour_au_depart()

    def case_libre(self):
        """Renvoie une case libre au hasard (ou None s'il n'y en a pas)."""
        for _ in range(500):
            x = random.randint(0, self._largeur - 1)
            y = random.randint(0, self._hauteur - 1)
            if self.est_libre(x, y):
                return x, y
        return None

    def peuple(self, nombre_robots):
        """Ajoute des robots (fous ou obstinés, une chance sur deux) sur des
        cases libres, avec une arme tirée au hasard."""
        for _ in range(nombre_robots):
            case = self.case_libre()
            if case is None:
                break
            x, y = case
            arme = creer_arme(random.choice(list(ARMES_DISPONIBLES)))
            nom = f"Robot{self.prochain_numero()}"
            if random.random() > 0.5:
                RobotObstine(self, nom, Position(x, y), random.randint(0, 3), [arme])
            else:
                RobotFou(self, nom, Position(x, y), [arme])

    # --- déroulement de la bataille, UN robot à la fois -------------------
    def demarrer_partie(self):
        self._indice = 0
        self._manche = 1
        self._tours_sans_tir = 0

    def get_tours_sans_tir(self):
        """Nombre de tours de robot joués depuis le dernier tir réussi."""
        return self._tours_sans_tir

    def est_mort_subite(self):
        """Vrai si personne n'a touché personne depuis MORT_SUBITE_MANCHES manches."""
        return self._tours_sans_tir > MORT_SUBITE_MANCHES * max(1, len(self.get_vivants()))

    def robot_suivant(self):
        """Désigne le prochain robot vivant et actif (dans l'ordre de création)."""
        n = len(self._les_robots)
        for _ in range(n):
            if self._indice >= n:
                self._indice = 0
                self._manche += 1
            robot = self._les_robots[self._indice]
            self._indice += 1
            if robot.vivant() and robot.is_active():
                return robot
        return None

    def jouer_tour(self):
        """Fait jouer le prochain robot : il choisit son déplacement, puis il tire
        si quelqu'un est dans sa ligne de tir. Renvoie un ResultatTour (ou None)."""
        robot = self.robot_suivant()
        if robot is None:
            return None
        resultat = ResultatTour(robot, robot.deplacer())
        cible = robot.attaque()
        self._tours_sans_tir = 0 if cible is not None else self._tours_sans_tir + 1
        if cible is not None:
            pa, pc = robot.get_position(), cible.get_position()
            resultat.cible = cible
            resultat.depart = (pa.get_x(), pa.get_y())
            resultat.arrivee = (pc.get_x(), pc.get_y())
        return resultat

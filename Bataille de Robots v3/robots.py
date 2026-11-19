import random
from abc import ABC, abstractmethod

from geometry import Position, Orientation, DIRECTIONS_8
from arme import creer_arme

COULEURS = ["#e74c3c", "#3498db", "#2ecc71", "#f39c12", "#9b59b6",
            "#1abc9c", "#e67e22", "#34495e", "#fd79a8", "#00b894"]

# Points de vie à la création (énoncé du TP, partie bonus)
PV_OBSTINE = 100
PV_FOU = 150

# Le robot fou est « fou » : une fois sur 4 environ, il fait n'importe quoi
CHANCE_HASARD = 0.25
# Sous cette fraction de points de vie, le robot fou prend la fuite
SEUIL_FUITE = 0.3

# Poids utilisés par le robot fou pour juger une case (à modifier pour changer son caractère !)
BONUS_TIR = 5        # + si, depuis cette case, il peut toucher l'ennemi
MALUS_MENACE = 2     # - par ennemi qui pourrait le toucher sur cette case
MALUS_DISTANCE = 0.8 # - par case d'écart avec la distance idéale à l'ennemi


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

    def peut_toucher(self, x0, y0, x1, y1, portee, ignorer=()):
        """Vrai si un tir parti de (x0, y0) atteint (x1, y1) : même ligne, colonne
        ou diagonale, à portée, sans mur ni robot entre les deux."""
        dx, dy = x1 - x0, y1 - y0
        d = max(abs(dx), abs(dy))
        if d == 0 or d > portee:
            return False
        if not (dx == 0 or dy == 0 or abs(dx) == abs(dy)):
            return False
        sx = (dx > 0) - (dx < 0)
        sy = (dy > 0) - (dy < 0)
        for i in range(1, d):
            x, y = x0 + sx * i, y0 + sy * i
            if self._monde.est_mur(x, y):
                return False
            autre = self._monde.robot_en(x, y)
            if autre is not None and autre not in ignorer:
                return False
        return True

    def nb_menaces(self, x, y):
        """Nombre d'ennemis qui pourraient me toucher si je me tenais en (x, y)."""
        n = 0
        for e in self._monde.get_vivants():
            if e is self:
                continue
            pe = e.get_position()
            if self.peut_toucher(pe.get_x(), pe.get_y(), x, y,
                                 e.get_arme().get_distance(), ignorer=(self, e)):
                n += 1
        return n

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
    """Robot qui réfléchit un peu : à chaque tour, il compare les cases où il peut
    aller (et celle où il est) et choisit la meilleure.

    Une case est bonne si :
      - on peut y toucher l'ennemi le plus proche (bien aligné, à portée) ;
      - peu d'ennemis peuvent nous y toucher ;
      - on y est à la bonne distance de l'ennemi (pas collé, pas trop loin).
    Quand il lui reste très peu de PV, il cherche surtout à s'éloigner
    (sauf en « mort subite », quand plus personne ne se touche depuis un moment).
    Et comme il est fou, une fois sur quatre il fait n'importe quoi.
    """

    def __init__(self, monde, nom="Fou", position=None, armes=None, couleur=None):
        super().__init__(monde, nom, position, Orientation(8, 0),
                         PV_FOU, armes, couleur)

    def deplacer(self):
        if not self.is_active() or not self.vivant():
            return "ne bouge pas"
        o_depart = self._orientation.get_orientation()
        libres = []
        for o in range(8):
            self._orientation.set_orientation(o)
            if self._peut_avancer():
                libres.append(o)
        self._orientation.set_orientation(o_depart)

        ennemi = self.ennemi_le_plus_proche()
        if ennemi is None or random.random() < CHANCE_HASARD:
            if not libres:
                return "est entouré : il ne peut pas bouger"
            self._orientation.set_orientation(random.choice(libres))
            return "🎲 fait n'importe quoi : " + self._avancer()

        x0, y0 = self._position.get_x(), self._position.get_y()
        pe = ennemi.get_position()
        ex, ey = pe.get_x(), pe.get_y()
        dist = self._monde.distances_depuis(ex, ey)
        portee = self._arme_courante.get_distance()
        distance_ideale = max(2, portee - 1)
        fuite = self._points_de_vie < SEUIL_FUITE * self._points_de_vie_max
        malus_menace = MALUS_MENACE
        if self._monde.est_mort_subite():
            # Mort subite : plus de fuite, plus de prudence, on se rapproche !
            fuite, malus_menace, distance_ideale = False, 0, 1

        def score(x, y):
            s = random.random() * 1.5          # un peu de hasard : il est fou
            if self.peut_toucher(x, y, ex, ey, portee, ignorer=(self, ennemi)):
                s += 1 if fuite else BONUS_TIR
            s -= malus_menace * self.nb_menaces(x, y)
            d = dist.get((x, y), 99)
            if fuite:
                s += 0.5 * d                    # plus c'est loin, mieux c'est
            else:
                s -= MALUS_DISTANCE * abs(d - distance_ideale)
            return s

        options = [(None, x0, y0)]
        for o in libres:
            dx, dy = DIRECTIONS_8[o]
            options.append((o, x0 + dx, y0 + dy))
        o_choisie, _, _ = max(options, key=lambda opt: score(opt[1], opt[2]))

        if o_choisie is None:
            return f"👀 reste en place et surveille {ennemi.get_nom()}"
        self._orientation.set_orientation(o_choisie)
        if fuite:
            return f"🏃 fuit {ennemi.get_nom()} : " + self._avancer()
        return f"🎯 manœuvre contre {ennemi.get_nom()} : " + self._avancer()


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

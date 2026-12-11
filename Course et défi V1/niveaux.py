"""Les niveaux du défi. Chaque niveau est un dessin :
S = départ du robot, T = trésor, # = mur, . = case libre.
Pour inventer un niveau, copie un bloc, change le dessin... et c'est prêt !"""

import random
from collections import deque

from geometry import DIRECTIONS


class Niveau:
    def __init__(self, nom, consigne, orientation, largeur, hauteur, murs, depart, tresor):
        self.nom = nom
        self.consigne = consigne
        self.orientation = orientation      # 0 = Est, 1 = Nord, 2 = Ouest, 3 = Sud
        self.largeur = largeur
        self.hauteur = hauteur
        self.murs = murs
        self.depart = depart
        self.tresor = tresor
        # nombre minimal d'actions (avancer / tourner) pour gagner, calculé automatiquement
        self.minimum = actions_minimales(self)


def actions_minimales(niveau):
    """Nombre minimal d'actions (avancer ou tourner) pour atteindre le trésor."""
    debut = (niveau.depart[0], niveau.depart[1], niveau.orientation)
    distance = {debut: 0}
    file = deque([debut])
    while file:
        x, y, o = file.popleft()
        d = distance[(x, y, o)]
        if (x, y) == niveau.tresor:
            return d
        suivants = [(x, y, (o + 1) % 4), (x, y, (o - 1) % 4)]
        dx, dy = DIRECTIONS[o]
        nx, ny = x + dx, y + dy
        if 0 <= nx < niveau.largeur and 0 <= ny < niveau.hauteur and (nx, ny) not in niveau.murs:
            suivants.append((nx, ny, o))
        for s in suivants:
            if s not in distance:
                distance[s] = d + 1
                file.append(s)
    return None


def niveau_depuis_dessin(nom, consigne, orientation, dessin):
    murs, depart, tresor = set(), None, None
    for y, ligne in enumerate(dessin):
        for x, c in enumerate(ligne):
            if c == "#":
                murs.add((x, y))
            elif c == "S":
                depart = (x, y)
            elif c == "T":
                tresor = (x, y)
    return Niveau(nom, consigne, orientation, len(dessin[0]), len(dessin), murs, depart, tresor)


NIVEAUX = [
    niveau_depuis_dessin(
        "1 · Tout droit",
        "Le robot regarde vers l'Est. Amène-le jusqu'au trésor (le losange jaune).",
        0,
        ["..........",
         "..........",
         "..........",
         ".S......T.",
         "..........",
         "..........",
         ".........."]),

    niveau_depuis_dessin(
        "2 · Le virage",
        "Il faut tourner une fois. Vers la gauche = sens trigonométrique (↺).",
        0,
        ["..........",
         "......T...",
         "..........",
         "..........",
         "..........",
         ".S........",
         ".........."]),

    niveau_depuis_dessin(
        "3 · Demi-tour",
        "Le trésor est derrière le robot ! Un demi-tour, ce sont deux quarts de tour.",
        0,
        ["..........",
         "..........",
         "..........",
         "..T....S..",
         "..........",
         "..........",
         ".........."]),

    niveau_depuis_dessin(
        "4 · Le mur",
        "Un mur bloque le passage. Contourne-le par le haut ou par le bas !",
        0,
        ["..........",
         "....#.....",
         "....#.....",
         ".S..#...T.",
         "....#.....",
         "....#.....",
         ".........."]),

    niveau_depuis_dessin(
        "5 · Le serpent",
        "Un long chemin en zigzag. Astuce : le « × » répète une commande, ça évite de cliquer 9 fois.",
        0,
        ["S.........",
         "#########.",
         "..........",
         ".#########",
         "T........."]),
]


def niveau_aleatoire():
    """Fabrique un niveau au hasard, toujours possible à résoudre."""
    for _ in range(1000):
        largeur, hauteur = 10, 7
        murs = {(x, y) for x in range(largeur) for y in range(hauteur) if random.random() < 0.2}
        libres = [(x, y) for x in range(largeur) for y in range(hauteur) if (x, y) not in murs]
        if len(libres) < 2:
            continue
        depart, tresor = random.sample(libres, 2)
        niveau = Niveau("🎲 Niveau au hasard",
                        "Un niveau tiré au hasard : à vous de trouver le chemin !",
                        random.randint(0, 3), largeur, hauteur, murs, depart, tresor)
        if niveau.minimum is not None and 8 <= niveau.minimum <= 22:
            return niveau
    return NIVEAUX[3]

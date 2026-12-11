"""Le labyrinthe du défi. Il est dessiné en texte :
S = départ du robot, T = trésor, # = mur, . = case libre.
Pour changer de labyrinthe, modifie le dessin... et c'est prêt !"""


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


NIVEAU = niveau_depuis_dessin(
    "Le labyrinthe",
    "Écris un programme Python pour guider le robot jusqu'au trésor (le losange jaune). "
    "Il regarde vers l'Est.",
    0,
    ["S.#.......",
     "#.####.#..",
     "..#....##.",
     ".##.#.##..",
     "........#.",
     "#.##.#.##.",
     "....#...#.",
     ".#.###.##.",
     "#..#....#.",
     "#.##..###T"])

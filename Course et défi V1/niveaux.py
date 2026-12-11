"""Les labyrinthes du défi. Ils sont dessinés en texte :
S = départ du robot, T = trésor, # = mur, . = case libre.
Pour changer un labyrinthe, modifie son dessin... et c'est prêt !"""

import sys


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


# Deux labyrinthes de difficulté équivalente, un par groupe d'élèves.
# Lancer le groupe 1 :  python main.py 1      Lancer le groupe 2 :  python main.py 2
NIVEAUX = {
    1: niveau_depuis_dessin(
        "Labyrinthe 1",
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
         "#.##..###T"]),

    2: niveau_depuis_dessin(
        "Labyrinthe 2",
        "Écris un programme Python pour guider le robot jusqu'au trésor (le losange jaune). "
        "Il regarde vers l'Est.",
        0,
        ["##.##..#.T",
         "#....#...#",
         "..##......",
         "#...#..##.",
         "###.#.##..",
         "#.#..###.#",
         "....#.#...",
         "#.#.....##",
         "#.#.##.###",
         "S..###.###"]),
}


def choisir_niveau(arguments):
    """Le numéro du groupe (1 ou 2) est donné après « python main.py » (1 par défaut)."""
    for texte in arguments:
        if texte.isdigit() and int(texte) in NIVEAUX:
            return NIVEAUX[int(texte)]
    return NIVEAUX[1]


NIVEAU = choisir_niveau(sys.argv[1:])

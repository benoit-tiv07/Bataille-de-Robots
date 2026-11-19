class Arme:
    """Une arme : un nom, une portée (en cases) et une puissance (PV retirés)."""

    def __init__(self, nom, distance, puissance):
        self._nom = nom
        self._distance = distance
        self._puissance = puissance

    def get_nom(self): return self._nom
    def get_distance(self): return self._distance
    def get_puissance(self): return self._puissance

    def __str__(self):
        return f"{self._nom} (portée {self._distance}, puissance {self._puissance})"


# ---------------------------------------------------------------------------
# CATALOGUE D'ARMES : le public peut proposer de nouvelles armes !
# Il suffit d'ajouter une ligne :  "Nom": (portée, puissance)
# ---------------------------------------------------------------------------
ARMES_DISPONIBLES = {
    "Pistolet": (3, 10),
    "Fusil": (6, 15),
    "Sniper": (10, 20),
    "Lance-flammes": (2, 30),
}


def creer_arme(nom):
    distance, puissance = ARMES_DISPONIBLES[nom]
    return Arme(nom, distance, puissance)

"""Les phrases d'explication affichées pendant l'exécution (vocabulaire : classe,
objet, attribut, méthode, paramètre, constructeur, boucle, condition...)."""

import linecache

PROGRAMME = "<programme>"

# Explication générale de chaque méthode
FONCTIONS = {
    "Robot.__init__":
        "Le CONSTRUCTEUR __init__ s'exécute automatiquement quand on écrit Robot(...). "
        "Il reçoit des PARAMÈTRES (monde, nom, position, orientation) et les range dans les "
        "ATTRIBUTS de l'objet. « self » désigne l'objet en train d'être créé.",
    "Robot.avancer":
        "Une MÉTHODE est une action que l'objet sait faire. Ici, avancer() utilise les attributs "
        "du robot (sa position et son orientation) pour décider s'il peut avancer d'une case.",
    "Robot.tourner_sens_trigo":
        "Tourner à gauche (sens trigonométrique) : le robot demande à son attribut « orientation » "
        "(qui est lui-même un objet !) de passer à l'orientation suivante.",
    "Robot.tourner_sens_anti_trigo":
        "Tourner à droite (sens inverse) : le robot demande à son orientation de passer "
        "à l'orientation précédente.",
    "Orientation.__init__":
        "Un objet Orientation retient juste un nombre : 0 = Est, 1 = Nord, 2 = Ouest, 3 = Sud. "
        "Le « % 4 » garantit qu'on reste toujours entre 0 et 3.",
    "Orientation.suivante":
        "On ajoute 1 à la valeur ; le « % 4 » fait revenir à 0 après 3. "
        "Est → Nord → Ouest → Sud → Est : on tourne en rond sans jamais sortir de 0..3.",
    "Orientation.precedente":
        "On retire 1 à la valeur ; le « % 4 » évite d'obtenir un nombre négatif. "
        "Est → Sud → Ouest → Nord → Est.",
    "Orientation.vecteur":
        "L'orientation renvoie un couple (dx, dy) : de combien de cases on se déplace en x et en y. "
        "Exemple : Nord = (0, -1), car l'axe y descend vers le bas de l'écran.",
    "Orientation.get_valeur":
        "Un ACCESSEUR : une méthode qui permet de LIRE un attribut sans y toucher directement.",
    "Orientation.nom":
        "Cette méthode traduit le nombre en mot (0 → « Est »...) en cherchant dans la liste NOMS.",
    "Position.__init__":
        "Un objet Position retient deux nombres : x (la colonne) et y (la ligne).",
    "Position.get_x":
        "Un ACCESSEUR (« getter ») : il permet de LIRE l'attribut x sans y toucher directement.",
    "Position.get_y":
        "Un ACCESSEUR (« getter ») : il permet de LIRE l'attribut y sans y toucher directement.",
    "Position.set":
        "Un MODIFIEUR (« setter ») : une méthode qui CHANGE les attributs de l'objet. "
        "C'est ici que la position du robot change vraiment.",
    "Monde.est_libre":
        "Le monde répond à la question « cette case est-elle libre ? » : elle doit être dans la grille "
        "et ne pas être un mur. La méthode renvoie True ou False (un booléen).",
}

# Explications ligne par ligne : (morceau de code à repérer, explication)
LIGNES = [
    ("self._monde = monde",
     "ATTRIBUT : on mémorise le monde dans l'objet (self._monde) pour pouvoir s'en servir plus tard."),
    ("self._nom = nom",
     "ATTRIBUT : l'objet retient son nom. Le paramètre « nom » reçoit ce qu'on a écrit entre parenthèses."),
    ("self._position = position",
     "ATTRIBUT : le robot garde un objet Position. Un objet peut donc en contenir d'autres !"),
    ("self._orientation = orientation",
     "ATTRIBUT : le robot garde aussi un objet Orientation. Le constructeur est terminé : le robot existe."),
    ("self._orientation.vecteur()",
     "Le robot demande à son orientation de combien de cases il doit bouger. "
     "Il reçoit deux valeurs, rangées dans les variables dx et dy."),
    ("nouveau_x =",
     "On LIT la colonne actuelle avec get_x(), puis on ajoute dx : c'est la colonne de la case visée."),
    ("nouveau_y =",
     "On LIT la ligne actuelle avec get_y(), puis on ajoute dy : c'est la ligne de la case visée."),
    ("if self._monde.est_libre",
     "Une CONDITION (if) : le robot interroge le monde pour savoir si la case visée est libre."),
    ("self._position.set(",
     "La case est libre : on MODIFIE l'attribut position du robot. C'est ici que le robot bouge vraiment !"),
    ("return True",
     "return : la méthode se termine et renvoie True (« j'ai bougé »)."),
    ("return False",
     "Mur ou bord du monde : le robot ne bouge pas et la méthode renvoie False."),
    ("self._orientation.suivante()",
     "Le robot DÉLÈGUE : il demande à son orientation de tourner. Chaque objet s'occupe de ce qui le concerne."),
    ("self._orientation.precedente()",
     "Le robot DÉLÈGUE : il demande à son orientation de tourner dans l'autre sens."),
    ("self._valeur = valeur % 4",
     "ATTRIBUT : la valeur est mémorisée. Le « % 4 » (reste de la division par 4) garde un nombre entre 0 et 3."),
    ("self._valeur = (self._valeur + 1) % 4",
     "On passe à l'orientation suivante : +1, et on revient à 0 après 3."),
    ("self._valeur = (self._valeur - 1) % 4",
     "On passe à l'orientation précédente : -1, et on revient à 3 après 0."),
    ("return DIRECTIONS[self._valeur]",
     "On va chercher dans la liste DIRECTIONS le déplacement qui correspond à la valeur de l'orientation."),
    ("self._x = x", "ATTRIBUT : la position retient sa colonne x."),
    ("self._y = y", "ATTRIBUT : la position retient sa ligne y."),
    ("self._x = nouveau_x", "On MODIFIE l'attribut x de la position."),
    ("self._y = nouveau_y", "On MODIFIE l'attribut y de la position. Le robot est maintenant sur sa nouvelle case."),
    ("return self._x", "return : on renvoie la valeur de l'attribut x."),
    ("return self._y", "return : on renvoie la valeur de l'attribut y."),
    ("dans_la_grille =", "On vérifie que la case est bien dans la grille (colonne et ligne entre 0 et la taille)."),
    ("return dans_la_grille", "La case est libre si elle est dans la grille ET qu'elle n'est pas un mur."),
]


def _explication_programme(texte):
    t = texte.strip()
    if "Robot(" in t:
        return ("🏗 On CRÉE un objet : un robot est fabriqué à partir de la CLASSE Robot (le plan de "
                "construction). Python va exécuter le constructeur __init__ avec les valeurs écrites "
                "entre parenthèses. L'objet est rangé dans la variable « robot ».")
    if t.startswith("for"):
        return ("🔁 Une BOUCLE « for » : les lignes décalées en dessous sont répétées plusieurs fois "
                "(autant que le nombre dans range). Une boucle évite de recopier la même ligne.")
    if "tourner_sens_anti_trigo" in t:
        return ("📞 On APPELLE la méthode tourner_sens_anti_trigo() de l'objet robot : "
                "quart de tour vers la droite. Syntaxe : objet.méthode().")
    if "tourner_sens_trigo" in t:
        return ("📞 On APPELLE la méthode tourner_sens_trigo() de l'objet robot : "
                "quart de tour vers la gauche. Syntaxe : objet.méthode().")
    if "avancer" in t:
        return ("📞 On APPELLE la méthode avancer() de l'objet robot : on lui demande d'avancer d'une case. "
                "Syntaxe : objet.méthode().")
    return "Une ligne du programme principal."


def expliquer(ev, texte_ligne_programme=""):
    """Renvoie une phrase d'explication pour l'événement ev."""
    if ev.genre == "erreur":
        return "⚠ Erreur : " + ev.message
    if ev.genre == "fin":
        return "🏁 Fin du programme."
    if ev.fichier == PROGRAMME:
        return _explication_programme(texte_ligne_programme)

    base = FONCTIONS.get(ev.qualname, "")
    if ev.genre == "appel":
        return f"➡ Python entre dans la méthode {ev.qualname}(). " + base
    if ev.genre == "retour":
        texte = f"↩ Fin de {ev.qualname}()."
        if ev.fonction == "avancer":
            if ev.bloque:
                texte += " Elle renvoie False : le robot est bloqué, il n'a pas bougé."
            else:
                texte += " Elle renvoie True : le robot a avancé."
        return texte
    # événement "ligne" dans une méthode : on cherche une explication précise
    source = linecache.getline(ev.chemin, ev.ligne).strip()
    for morceau, phrase in LIGNES:
        if morceau in source:
            return phrase
    return base

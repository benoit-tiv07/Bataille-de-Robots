"""Exécute le programme de l'équipe en « espionnant » Python ligne par ligne
(sys.settrace), pour pouvoir rejouer l'exécution au ralenti et l'expliquer.

Ce module ne dépend pas de Tkinter : il fabrique seulement la liste des événements."""

import copy
import os
import sys

from geometry import Position, Orientation
from monde import Monde
from robot import Robot

PROGRAMME = "<programme>"
FICHIERS_SUIVIS = {"robot.py", "geometry.py", "monde.py"}
ACTIONS = ("avancer", "tourner_sens_trigo", "tourner_sens_anti_trigo")


class Evenement:
    """Une étape de l'exécution : « Python est à telle ligne de tel fichier »."""

    def __init__(self, genre, fichier, chemin, fonction, qualname, ligne, premiere, etat,
                 bloque=False, valeur=None, message=""):
        self.genre = genre          # "appel", "ligne", "retour", "fin" ou "erreur"
        self.fichier = fichier      # robot.py, geometry.py, monde.py ou <programme>
        self.chemin = chemin        # chemin complet du fichier
        self.fonction = fonction    # nom de la méthode (ex. avancer)
        self.qualname = qualname    # nom avec la classe (ex. Robot.avancer)
        self.ligne = ligne          # numéro de la ligne exécutée
        self.premiere = premiere    # numéro de la première ligne de la méthode
        self.etat = etat            # état du robot à ce moment (dictionnaire ou None)
        self.bloque = bloque        # le robot a-t-il été bloqué ?
        self.valeur = valeur        # valeur renvoyée (pour "retour")
        self.message = message      # message d'erreur éventuel


def etat_robot(objet):
    """Photographie du robot : nom, x, y et orientation (None si pas encore créés)."""
    if not isinstance(objet, Robot):
        return None
    position = getattr(objet, "_position", None)
    orientation = getattr(objet, "_orientation", None)
    return {"nom": getattr(objet, "_nom", None),
            "x": getattr(position, "_x", None),
            "y": getattr(position, "_y", None),
            "valeur": getattr(orientation, "_valeur", None)}


def _lire_etat(frame, ns):
    if frame.f_code.co_name == "__init__":
        soi = frame.f_locals.get("self")
        if isinstance(soi, Robot):
            return etat_robot(soi)
    return etat_robot(ns.get("robot"))


def executer_trace(code, ns):
    """Exécute code dans l'espace de noms ns et renvoie la liste des événements."""
    evenements = []

    def nom_qualifie(frame):
        nom = frame.f_code.co_name
        soi = frame.f_locals.get("self")
        return f"{type(soi).__name__}.{nom}" if soi is not None else nom

    def trace(frame, event, arg):
        chemin = frame.f_code.co_filename
        fichier = os.path.basename(chemin)
        if fichier != PROGRAMME and fichier not in FICHIERS_SUIVIS:
            return None
        nom = frame.f_code.co_name
        premiere = frame.f_code.co_firstlineno
        if event == "call":
            if fichier != PROGRAMME:
                evenements.append(Evenement("appel", fichier, chemin, nom, nom_qualifie(frame),
                                            premiere, premiere, _lire_etat(frame, ns)))
        elif event == "line":
            evenements.append(Evenement("ligne", fichier, chemin, nom, nom_qualifie(frame),
                                        frame.f_lineno, premiere, _lire_etat(frame, ns)))
        elif event == "return":
            if fichier != PROGRAMME:
                evenements.append(Evenement("retour", fichier, chemin, nom, nom_qualifie(frame),
                                            frame.f_lineno, premiere, _lire_etat(frame, ns),
                                            bloque=(nom == "avancer" and arg is False),
                                            valeur=arg))
        return trace

    ancienne = sys.gettrace()
    sys.settrace(trace)
    try:
        exec(code, ns)
    except Exception as erreur:  # une erreur du programme ne doit pas faire planter l'appli
        evenements.append(Evenement("erreur", PROGRAMME, PROGRAMME, "", "", 0, 0, None,
                                    message=f"{type(erreur).__name__} : {erreur}"))
    finally:
        sys.settrace(ancienne)
    return evenements


def compter_actions(evenements):
    """Nombre d'actions (avancer / tourner) effectuées dans ces événements."""
    return sum(1 for e in evenements
               if e.genre == "appel" and e.fichier == "robot.py" and e.fonction in ACTIONS)


MODES_DETAIL = ("complet", "premiere", "programme")


def filtrer(evenements, mode, deja_vus):
    """Choisit ce qu'on va rejouer à l'écran.

    mode = "complet"   : toutes les étapes, y compris à l'intérieur des méthodes ;
    mode = "premiere"  : le détail d'une méthode n'est montré que la 1re fois qu'elle est appelée
                         (les fois suivantes, on passe directement à son résultat) ;
    mode = "programme" : seulement les lignes du programme principal.

    deja_vus est un ensemble qui mémorise les méthodes déjà montrées en détail.
    Dans les modes abrégés, l'état affiché est celui obtenu APRÈS la ligne."""
    if mode == "complet":
        return list(evenements)
    indices = [i for i, e in enumerate(evenements) if e.fichier == PROGRAMME and e.genre == "ligne"]
    if not indices:
        return list(evenements)
    resultat = []
    for k, i in enumerate(indices):
        fin = indices[k + 1] if k + 1 < len(indices) else len(evenements)
        segment = evenements[i:fin]
        corps = [e for e in segment if e.genre != "fin"]
        fins = [e for e in segment if e.genre == "fin"]
        signature = next((e.qualname for e in corps if e.genre == "appel"), None)
        if mode == "programme" or (signature is not None and signature in deja_vus):
            ev = copy.copy(corps[0])
            ev.etat = corps[-1].etat
            ev.bloque = any(e.bloque for e in corps)
            resultat.append(ev)
        else:
            if signature is not None:
                deja_vus.add(signature)
            resultat += corps
        resultat += fins
    return resultat


def traduire(commande):
    """Une commande (action, n) devient une ou deux lignes de Python."""
    action, n = commande
    if n <= 1:
        return [f"robot.{action}()"]
    return [f"for _ in range({n}):", f"    robot.{action}()"]


class Session:
    """Un monde + un robot + le programme déjà exécuté."""

    def __init__(self, niveau):
        self.niveau = niveau
        self.reinitialiser("Équipe")

    def reinitialiser(self, nom_equipe):
        """Remet le monde et le robot à zéro (le robot sera recréé par la 1re ligne)."""
        niveau = self.niveau
        self.monde = Monde(niveau.largeur, niveau.hauteur, niveau.murs, niveau.tresor)
        self.ns = {"monde": self.monde, "Robot": Robot,
                   "Position": Position, "Orientation": Orientation}
        self.nb_executees = 0
        self.nom = ""
        self.entete = []
        self.changer_nom(nom_equipe)

    def changer_nom(self, nom_equipe):
        """Le nom ne peut changer que tant que rien n'a été exécuté."""
        if self.nb_executees > 0 and self.entete:
            return
        nom = "".join(c for c in nom_equipe if c not in '"\\\n')[:20].strip() or "Équipe"
        x, y = self.niveau.depart
        self.nom = nom
        self.entete = [
            "# Le monde (la grille) existe déjà : c'est la variable « monde »",
            f'robot = Robot(monde, "{nom}", Position({x}, {y}), Orientation({self.niveau.orientation}))',
        ]

    def lignes(self, commandes):
        """Toutes les lignes du programme : en-tête + une ou deux lignes par commande."""
        resultat = list(self.entete)
        for commande in commandes:
            resultat += traduire(commande)
        return resultat

    def executer(self, commandes):
        """Exécute les lignes pas encore exécutées et renvoie les événements."""
        lignes = self.lignes(commandes)
        nouvelles = lignes[self.nb_executees:]
        if not nouvelles:
            return []
        source = "\n" * self.nb_executees + "\n".join(nouvelles)
        code = compile(source, PROGRAMME, "exec")
        evenements = executer_trace(code, self.ns)
        evenements.append(Evenement("fin", PROGRAMME, PROGRAMME, "", "", len(lignes), 0,
                                    etat_robot(self.ns.get("robot"))))
        self.nb_executees = len(lignes)
        return evenements

    def est_au_tresor(self):
        etat = etat_robot(self.ns.get("robot"))
        if etat is None or etat["x"] is None:
            return False
        return self.monde.est_tresor(etat["x"], etat["y"])

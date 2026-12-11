"""Exécute le programme écrit par les élèves en « espionnant » Python ligne par ligne
(sys.settrace), pour pouvoir le rejouer au ralenti sur le plateau.

Ce module ne dépend pas de Tkinter : il fabrique seulement la liste des événements."""

import os
import sys

from geometry import Position, Orientation
from monde import Monde
from robot import Robot

PROGRAMME = "<programme>"
LIMITE_LIGNES = 300       # au-delà, on arrête le programme (boucle infinie ?)


class ProgrammeTropLong(Exception):
    """Le programme exécute trop de lignes : il ne s'arrêtera sans doute jamais."""


class Evenement:
    """Une étape de la lecture : « le programme vient d'exécuter telle ligne »."""

    def __init__(self, genre, ligne, etat, message=""):
        self.genre = genre          # "ligne" ou "erreur"
        self.ligne = ligne          # numéro de la ligne du programme
        self.etat = etat            # état du robot APRÈS cette ligne (dictionnaire ou None)
        self.bloque = False         # le robot a-t-il heurté un mur pendant cette ligne ?
        self.message = message      # message d'erreur (pour "erreur")


def etat_robot(objet):
    """Photographie du robot : nom, x, y et orientation (None si pas encore créé)."""
    if not isinstance(objet, Robot):
        return None
    position = getattr(objet, "_position", None)
    orientation = getattr(objet, "_orientation", None)
    return {"nom": getattr(objet, "_nom", None),
            "x": getattr(position, "_x", None),
            "y": getattr(position, "_y", None),
            "valeur": getattr(orientation, "_valeur", None)}


def message_erreur(erreur):
    """Une phrase simple en français pour une erreur Python."""
    if isinstance(erreur, ProgrammeTropLong):
        return "Ton programme est trop long ou ne s'arrête jamais (boucle infinie ?)."
    if isinstance(erreur, IndentationError):
        return "Problème de décalage : vérifie les espaces au début de la ligne."
    if isinstance(erreur, SyntaxError):
        return "Faute d'écriture : vérifie les parenthèses, les « : » et les guillemets."
    if isinstance(erreur, NameError):
        return "Python ne connaît pas ce mot : vérifie l'orthographe (robot, Robot, monde...)."
    if isinstance(erreur, AttributeError):
        return "Le robot ne sait pas faire ça : vérifie le nom de la méthode (robot.avancer()...)."
    if isinstance(erreur, TypeError):
        return f"Il manque (ou il y a trop de) valeurs entre les parenthèses : {erreur}"
    return f"{type(erreur).__name__} : {erreur}"


def _ligne_erreur(erreur):
    """Numéro de la dernière ligne du programme traversée par l'erreur (0 si inconnu)."""
    ligne = 0
    trace = erreur.__traceback__
    while trace is not None:
        if trace.tb_frame.f_code.co_filename == PROGRAMME:
            ligne = trace.tb_lineno
        trace = trace.tb_next
    return ligne


def executer_trace(code, ns):
    """Exécute code dans l'espace de noms ns et renvoie la liste des événements
    (un par ligne exécutée du programme)."""
    evenements = []

    def noter_etat():
        """L'état du robot est celui obtenu APRÈS la dernière ligne exécutée."""
        if evenements and evenements[-1].genre == "ligne":
            evenements[-1].etat = etat_robot(ns.get("robot"))

    def trace_programme(frame, event, arg):
        if event == "line":
            noter_etat()
            if len(evenements) >= LIMITE_LIGNES:
                raise ProgrammeTropLong()
            evenements.append(Evenement("ligne", frame.f_lineno, etat_robot(ns.get("robot"))))
        return trace_programme

    def trace_avancer(frame, event, arg):
        if event == "return" and arg is False and evenements:
            evenements[-1].bloque = True      # avancer() a renvoyé False : mur !
        return trace_avancer

    def trace(frame, event, arg):             # appelée à chaque nouvelle fonction
        chemin = frame.f_code.co_filename
        if chemin == PROGRAMME:
            return trace_programme
        if os.path.basename(chemin) == "robot.py" and frame.f_code.co_name == "avancer":
            return trace_avancer
        return None                           # le reste (Position, Monde...) ne nous intéresse pas

    ancienne = sys.gettrace()
    sys.settrace(trace)
    try:
        exec(code, ns)
        noter_etat()
    except Exception as erreur:  # une erreur du programme ne doit pas faire planter l'appli
        noter_etat()
        evenements.append(Evenement("erreur", _ligne_erreur(erreur), etat_robot(ns.get("robot")),
                                    message_erreur(erreur)))
    finally:
        sys.settrace(ancienne)
    return evenements


class Session:
    """Un monde + un robot (créé par le programme de l'élève)."""

    def __init__(self, niveau):
        self.niveau = niveau
        self.reinitialiser()

    def reinitialiser(self):
        """Remet le monde à zéro (le robot sera recréé par la 1re ligne du programme)."""
        niveau = self.niveau
        self.monde = Monde(niveau.largeur, niveau.hauteur, niveau.murs, niveau.tresor)
        self.ns = {"monde": self.monde, "Robot": Robot,
                   "Position": Position, "Orientation": Orientation}

    def programme_depart(self):
        """Le texte que l'élève voit au début, et qu'il complète."""
        x, y = self.niveau.depart
        return "\n".join([
            "# Le monde (la grille) existe déjà : c'est la variable « monde »",
            f'robot = Robot(monde, "Équipe 1", Position({x}, {y}), Orientation({self.niveau.orientation}))',
            "",
            "# À toi d'écrire la suite ! Les commandes du robot :",
            "#   robot.avancer()",
            "#   robot.tourner_sens_trigo()         (quart de tour à gauche)",
            "#   robot.tourner_sens_anti_trigo()    (quart de tour à droite)",
            "",
            ""])

    def executer(self, texte):
        """Exécute le texte écrit par l'élève (depuis un monde remis à zéro)
        et renvoie les événements."""
        try:
            code = compile(texte, PROGRAMME, "exec")
        except (SyntaxError, ValueError) as erreur:
            return [Evenement("erreur", getattr(erreur, "lineno", 0) or 0, None, message_erreur(erreur))]
        return executer_trace(code, self.ns)

    def est_au_tresor(self):
        etat = etat_robot(self.ns.get("robot"))
        if etat is None or etat["x"] is None:
            return False
        return self.monde.est_tresor(etat["x"], etat["y"])

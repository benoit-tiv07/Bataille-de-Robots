import math
import os
import random
import re
import time
import tkinter as tk
from tkinter import ttk, messagebox, font as tkfont

from geometry import DIRECTIONS
from niveaux import NIVEAU
from debogueur import Session

# Texte net sur les écrans Windows « zoomés » (125 %, 150 %, 175 %...).
try:
    import ctypes
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:          # autre système, ou Windows trop ancien : tant pis
    pass

# ---------------------------------------------------------------------------
# RÉGLAGES FACILES À MODIFIER EN DIRECT
# ---------------------------------------------------------------------------
LARGEUR_PLATEAU = 600      # taille maximale du plateau (pixels à 100 %)
HAUTEUR_PLATEAU = 390
VITESSE_MS = 600           # délai entre deux étapes de la lecture (curseur modifiable)
TAILLE_POLICE_CODE = 12    # taille de la police du code (augmente-la pour un projecteur !)
# ---------------------------------------------------------------------------

DOSSIER = os.path.dirname(os.path.abspath(__file__))
MESSAGE_OBJECTIF = ("Guide le robot jusqu'au trésor : écris ton programme, "
                    "puis clique sur « Lecture » (ou appuie sur F5).")

# --- Palette (la même que sur la fiche élève) -------------------------------
ENCRE = "#1F2147"          # texte principal, bleu nuit
ENCRE_DOUCE = "#5C5F80"
FOND = "#EEF1F6"           # fond gris bleuté très clair
CARTE = "#FFFFFF"
BORD = "#D9DEE8"
NUIT = "#23254F"           # bandeau du titre
NUIT_2 = "#33366E"
JAUNE = "#FFC93C"
BLEU_GRIS = "#B7BAE0"      # petits textes du bandeau
GRIS_CLAIR = "#E9EDF3"     # surlignage de la ligne en cours

# Les 4 gestes du robot : une couleur chacun (icône / texte lisible sur blanc)
AVANCER, AVANCER_TXT, AVANCER_FOND = "#2F6FE4", "#1D5BD0", "#E8F0FF"
GAUCHE, GAUCHE_TXT, GAUCHE_FOND = "#F07C1B", "#B4480A", "#FFF0E1"
DROITE, DROITE_TXT, DROITE_FOND = "#8B5CF6", "#7339E0", "#F1EAFF"
BOUCLE, BOUCLE_TXT, BOUCLE_FOND = "#E0407A", "#C02462", "#FDE8F0"

VERT, VERT_FONCE = "#178443", "#116B35"
BLEU, BLEU_FONCE = "#2F6FE4", "#1F56BE"
AMBRE, AMBRE_FONCE = "#F59E0B", "#D98806"
ROUGE = "#D93636"

COULEUR_MUR, MUR_HAUT, MUR_BAS = "#4A5089", "#6A71B3", "#363B70"
SOL_1, SOL_2, SOL_OMBRE = "#FFFFFF", "#F1F4F9", "#DCE2EC"
COULEUR_ROBOT, ROBOT_BORD, ROBOT_CLAIR = "#14A3A0", "#0B7471", "#8FE3DC"
COULEUR_TRESOR, TRESOR_BORD, TRESOR_CLAIR, TRESOR_OMBRE = "#FFC93C", "#C98A00", "#FFE895", "#F2A900"
COULEUR_TRACE = "#9AA9C7"
CONFETTIS = [JAUNE, AVANCER, GAUCHE, DROITE, BOUCLE, COULEUR_ROBOT, "#22C55E"]

# Coloration du code (élève et fichiers des classes)
MOTIF_CODE = re.compile(
    r'(?P<doc>"""[\s\S]*?(?:"""|$))'
    r'|(?P<chaine>"[^"\n]*"?|\'[^\'\n]*\'?)'
    r'|(?P<comm>#[^\n]*)'
    r'|(?P<avancer>\bavancer\b)'
    r'|(?P<droite>\btourner_sens_anti_trigo\b)'
    r'|(?P<gauche>\btourner_sens_trigo\b)'
    r'|(?P<boucle>\b(?:for|in|range|while)\b)'
    r'|(?P<mot>\b(?:def|class|return|if|elif|else|and|or|not|import|from|self|'
    r'True|False|None|break|pass)\b)'
    r'|(?P<objet>\b(?:robot|Robot|Position|Orientation|monde)\b)'
    r'|(?P<nombre>\b\d+\b)')


def choisir_police(racine, *noms):
    """Le premier nom de police installé sur l'ordinateur (sinon le dernier)."""
    dispo = set(tkfont.families(racine))
    for nom in noms:
        if nom in dispo:
            return nom
    return noms[-1]


def rect_arrondi(c, x0, y0, x1, y1, r, **options):
    """Rectangle aux coins arrondis sur un Canvas."""
    r = max(0, min(r, (x1 - x0) / 2, (y1 - y0) / 2))
    points = [x0 + r, y0, x0 + r, y0, x1 - r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y0 + r,
              x1, y1 - r, x1, y1 - r, x1, y1, x1 - r, y1, x1 - r, y1, x0 + r, y1, x0 + r, y1,
              x0, y1, x0, y1 - r, x0, y1 - r, x0, y0 + r, x0, y0 + r, x0, y0]
    return c.create_polygon(points, smooth=True, **options)


def melanger(c1, c2, p):
    """Couleur entre c1 (p = 0) et c2 (p = 1)."""
    noms = {"white": "#FFFFFF", "black": "#000000"}
    c1, c2 = noms.get(c1, c1), noms.get(c2, c2)
    a =[int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * p) for x, y in zip(a, b))


def etoile(c, cx, cy, r_ext, r_int, branches=5, angle=-90, **options):
    points = []
    for i in range(branches * 2):
        r = r_ext if i % 2 == 0 else r_int
        a = math.radians(angle + i * 180 / branches)
        points += [cx + r * math.cos(a), cy + r * math.sin(a)]
    return c.create_polygon(points, **options)


# ---------------------------------------------------------------------------
# Petites icônes dessinées (pas d'images, pas d'émojis : net à toutes les tailles)
# ---------------------------------------------------------------------------
def _fleche_arc(c, cx, cy, r, debut, etendue, couleur, ep):
    c.create_arc(cx - r, cy - r, cx + r, cy + r, start=debut, extent=etendue,
                 style="arc", outline=couleur, width=ep)
    a = math.radians(debut + etendue)
    ex, ey = cx + r * math.cos(a), cy - r * math.sin(a)
    sens = 1 if etendue > 0 else -1
    dx, dy = -math.sin(a) * sens, -math.cos(a) * sens          # tangente
    h = ep * 2.0
    c.create_polygon(ex + dx * h, ey + dy * h, ex - dy * h * 0.9, ey + dx * h * 0.9,
                     ex + dy * h * 0.9, ey - dx * h * 0.9, fill=couleur, outline=couleur)


def icone(c, nom, x, y, s, couleur):
    """Dessine l'icône « nom » centrée en (x, y), dans un carré de côté s."""
    h = s / 2
    ep = max(2, s / 7)
    if nom == "lecture":
        c.create_polygon(x - h * 0.55, y - h * 0.8, x + h * 0.8, y, x - h * 0.55, y + h * 0.8,
                         fill=couleur, outline=couleur, joinstyle="round", width=ep * 0.6)
    elif nom == "pause":
        for dx in (-h * 0.42, h * 0.42):
            c.create_rectangle(x + dx - h * 0.2, y - h * 0.75, x + dx + h * 0.2, y + h * 0.75,
                               fill=couleur, outline="")
    elif nom == "etape":
        c.create_polygon(x - h * 0.75, y - h * 0.7, x + h * 0.35, y, x - h * 0.75, y + h * 0.7,
                         fill=couleur, outline=couleur)
        c.create_rectangle(x + h * 0.45, y - h * 0.7, x + h * 0.8, y + h * 0.7, fill=couleur, outline="")
    elif nom == "depart":
        _fleche_arc(c, x, y, h * 0.7, 120, -290, couleur, ep)
    elif nom == "annuler":
        c.create_line(x + h * 0.75, y + h * 0.6, x + h * 0.75, y - h * 0.05, x - h * 0.6, y - h * 0.05,
                      fill=couleur, width=ep, capstyle="round", joinstyle="round")
        c.create_polygon(x - h * 0.85, y - h * 0.05, x - h * 0.3, y - h * 0.55, x - h * 0.3, y + h * 0.45,
                         fill=couleur, outline=couleur)
    elif nom == "avancer":
        c.create_line(x - h * 0.8, y, x + h * 0.25, y, fill=couleur, width=ep * 1.2, capstyle="round")
        c.create_polygon(x + h * 0.9, y, x + h * 0.1, y - h * 0.62, x + h * 0.1, y + h * 0.62,
                         fill=couleur, outline=couleur)
    elif nom == "gauche":
        _fleche_arc(c, x, y + h * 0.1, h * 0.68, -60, 250, couleur, ep)
    elif nom == "droite":
        _fleche_arc(c, x, y + h * 0.1, h * 0.68, 240, -250, couleur, ep)
    elif nom == "repeter":
        _fleche_arc(c, x, y, h * 0.72, 200, 150, couleur, ep)
        _fleche_arc(c, x, y, h * 0.72, 20, 150, couleur, ep)
    elif nom == "fichier":
        c.create_polygon(x - h * 0.6, y - h * 0.85, x + h * 0.2, y - h * 0.85, x + h * 0.6, y - h * 0.45,
                         x + h * 0.6, y + h * 0.85, x - h * 0.6, y + h * 0.85,
                         fill="", outline=couleur, width=ep * 0.7, joinstyle="round")
        for k in (-0.1, 0.25, 0.55):
            c.create_line(x - h * 0.3, y + h * k, x + h * 0.3, y + h * k, fill=couleur, width=ep * 0.5)


def dessiner_robot(c, cx, cy, t, angle, tags, contour=ROBOT_BORD, ep=2, joie=False, ombre=SOL_OMBRE):
    """Un petit robot de ménage (aspirateur-robot) vu de dessus.
    Le pare-chocs bleu nuit et les yeux sont à l'AVANT : ils montrent où il va."""
    R = t * 0.39
    a = math.radians(angle or 0)
    dx, dy = math.cos(a), -math.sin(a)          # direction regardée (l'axe y descend)
    px, py = -dy, dx                             # perpendiculaire
    c.create_oval(cx - R * 0.98, cy - R * 0.78, cx + R * 0.98, cy + R * 1.14, fill=ombre,
                  outline="", tags=tags)                                 # ombre
    if angle is not None:                        # deux petites brosses qui dépassent à l'avant
        for s in (-1, 1):
            bx, by = cx + dx * R * 0.62 + px * s * R * 0.72, cy + dy * R * 0.62 + py * s * R * 0.72
            for k in range(3):
                b = a + k * 2.09 + s * 0.4
                c.create_line(bx, by, bx + math.cos(b) * R * 0.36, by - math.sin(b) * R * 0.36,
                              fill="#8A93A6", width=max(1, t / 28), capstyle="round", tags=tags)
    c.create_oval(cx - R, cy - R, cx + R, cy + R, fill=COULEUR_ROBOT, outline=contour, width=ep, tags=tags)
    lx, ly = cx - dx * R * 0.14, cy - dy * R * 0.14                       # le couvercle
    r = R * 0.6
    c.create_oval(lx - r, ly - r, lx + r, ly + r, fill="#3FC1BC", outline="", tags=tags)
    rb = R * 0.15                                                          # le bouton
    c.create_oval(lx - rb, ly - rb, lx + rb, ly + rb, fill=JAUNE if joie else "white",
                  outline=ROBOT_BORD, width=max(1, t / 40), tags=tags)
    if angle is None:
        return
    e = max(2, t * 0.09)                                                   # le pare-chocs avant
    c.create_arc(cx - R + e / 2, cy - R + e / 2, cx + R - e / 2, cy + R - e / 2, start=angle - 62,
                 extent=124, style="arc", outline="#2A2D5E", width=e, tags=tags)
    for s in (-1, 1):                                                      # les yeux (capteurs)
        ox, oy = cx + dx * R * 0.42 + px * s * R * 0.3, cy + dy * R * 0.42 + py * s * R * 0.3
        r = R * 0.19
        c.create_oval(ox - r, oy - r, ox + r, oy + r, fill="white", outline="", tags=tags)
        if joie:
            c.create_line(ox - px * r * 0.6 - dx * r * 0.2, oy - py * r * 0.6 - dy * r * 0.2,
                          ox + dx * r * 0.4, oy + dy * r * 0.4,
                          ox + px * r * 0.6 - dx * r * 0.2, oy + py * r * 0.6 - dy * r * 0.2,
                          fill=ENCRE, width=max(1.5, t / 30), capstyle="round", joinstyle="round", tags=tags)
        else:
            rp = r * 0.58
            qx, qy = ox + dx * r * 0.3, oy + dy * r * 0.3
            c.create_oval(qx - rp, qy - rp, qx + rp, qy + rp, fill=ENCRE, outline="", tags=tags)


# ---------------------------------------------------------------------------
# Widgets maison : bouton arrondi et curseur de vitesse
# ---------------------------------------------------------------------------
class Bouton(tk.Canvas):
    """Un bouton aux coins arrondis, avec une icône dessinée et un état de survol."""

    def __init__(self, parent, texte, commande, icone=None, fond=BLEU, survol=BLEU_FONCE,
                 couleur_texte="white", couleur_icone=None, police=None, hauteur=40,
                 largeur=None, bordure=None, fond_parent=CARTE, echelle=1.0, aide=None):
        self.e = echelle
        super().__init__(parent, height=int(hauteur * echelle), bg=fond_parent,
                         highlightthickness=0, borderwidth=0, cursor="hand2", takefocus=1)
        self.commande = commande
        self.texte, self.icone = texte, icone
        self.fond, self.survol = fond, survol
        self.couleur_texte = couleur_texte
        self.couleur_icone = couleur_icone or couleur_texte
        self.police = police
        self.bordure = bordure
        self.aide = aide
        self.largeur_fixe = largeur
        self._dedans = self._appuye = self._focus = False
        self._ajuster_largeur()
        for evt, f in (("<Enter>", self._entrer), ("<Leave>", self._sortir),
                       ("<ButtonPress-1>", self._presser), ("<ButtonRelease-1>", self._relacher),
                       ("<FocusIn>", self._focus_on), ("<FocusOut>", self._focus_off),
                       ("<space>", self._clavier), ("<Return>", self._clavier),
                       ("<Configure>", lambda _e: self._dessin())):
            self.bind(evt, f)

    def _ajuster_largeur(self):
        h = int(self["height"])
        if self.largeur_fixe:
            self.configure(width=int(self.largeur_fixe * self.e))
            return
        w = tkfont.Font(font=self.police).measure(self.texte) if self.texte else 0
        w += int(28 * self.e)
        if self.icone:
            w += int(h * 0.42) + (int(9 * self.e) if self.texte else 0)
        if self.aide:
            w += tkfont.Font(font=(self.police[0], 9)).measure(self.aide) + int(10 * self.e)
        self.configure(width=w)

    def configurer(self, texte=None, icone=None, fond=None, survol=None, couleur_texte=None):
        if texte is not None:
            self.texte = texte
        if icone is not None:
            self.icone = icone
        if fond is not None:
            self.fond, self.survol = fond, survol or fond
        if couleur_texte is not None:
            self.couleur_texte = self.couleur_icone = couleur_texte
        self._dessin()

    def _dessin(self):
        self.delete("all")
        w, h = int(self["width"]), int(self["height"])
        dec = int(1 * self.e) if self._appuye else 0
        fond = self.survol if (self._dedans or self._appuye) else self.fond
        r = h * 0.32
        m = int(2 * self.e)                                  # place pour l'anneau de focus
        if self.bordure is None:                             # petite ombre portée
            rect_arrondi(self, m, m + int(2 * self.e), w - m, h - m + int(1 * self.e), r,
                         fill=melanger(fond, "#000000", 0.25), outline="")
        rect_arrondi(self, m, m + dec, w - m, h - m - int(2 * self.e) * (self.bordure is None) + dec, r,
                     fill=fond, outline=self.bordure or fond, width=max(1, int(1.5 * self.e)))
        if self._focus:
            rect_arrondi(self, 1, 1, w - 1, h - 1, r + 2, fill="", outline=JAUNE, width=max(2, int(2 * self.e)))
        police = tkfont.Font(font=self.police)
        tw = police.measure(self.texte) if self.texte else 0
        s = h * 0.42
        gap = int(9 * self.e) if (self.texte and self.icone) else 0
        aide_w = 0
        if self.aide:
            aide_police = (self.police[0], 9)
            aide_w = tkfont.Font(font=aide_police).measure(self.aide) + int(10 * self.e)
        total = tw + (s + gap if self.icone else 0) + aide_w
        x = (w - total) / 2
        cy = (h - (int(2 * self.e) if self.bordure is None else 0)) / 2 + dec
        if self.icone:
            icone(self, self.icone, x + s / 2, cy, s, self.couleur_icone)
            x += s + gap
        if self.texte:
            self.create_text(x, cy, text=self.texte, anchor="w", fill=self.couleur_texte, font=self.police)
        if self.aide:
            self.create_text(x + tw + int(10 * self.e), cy, text=self.aide, anchor="w",
                             fill=melanger(self.couleur_texte, fond, 0.3), font=(self.police[0], 9))

    def _entrer(self, _e):
        self._dedans = True
        self._dessin()

    def _sortir(self, _e):
        self._dedans = self._appuye = False
        self._dessin()

    def _presser(self, _e):
        self._appuye = True
        self.focus_set()
        self._dessin()

    def _relacher(self, e):
        etait = self._appuye
        self._appuye = False
        self._dessin()
        if etait and 0 <= e.x < self.winfo_width() and 0 <= e.y < self.winfo_height():
            self.commande()

    def _clavier(self, _e):
        self.commande()
        return "break"

    def _focus_on(self, _e):
        self._focus = True
        self._dessin()

    def _focus_off(self, _e):
        self._focus = False
        self._dessin()


class CurseurVitesse(tk.Canvas):
    """Curseur arrondi : à gauche lent, à droite rapide. Il règle var (le délai en ms)."""

    MINI, MAXI = 50, 2000

    def __init__(self, parent, var, largeur, echelle):
        self.e = echelle
        super().__init__(parent, width=int(largeur * echelle), height=int(30 * echelle), bg=CARTE,
                         highlightthickness=0, cursor="hand2", takefocus=1)
        self.var = var
        self._focus = False
        var.trace_add("write", lambda *_a: self._dessin())
        self.bind("<Configure>", lambda _e: self._dessin())
        self.bind("<ButtonPress-1>", self._souris)
        self.bind("<B1-Motion>", self._souris)
        self.bind("<Left>", lambda _e: self._pas(-0.05))
        self.bind("<Right>", lambda _e: self._pas(0.05))
        self.bind("<FocusIn>", lambda _e: self._set_focus(True))
        self.bind("<FocusOut>", lambda _e: self._set_focus(False))

    def _set_focus(self, v):
        self._focus = v
        self._dessin()

    # position 0..1 <-> délai (échelle logarithmique : plus de précision vers le rapide)
    def _p(self):
        try:
            d = max(self.MINI, min(self.MAXI, float(self.var.get())))
        except (tk.TclError, ValueError):
            d = VITESSE_MS
        return math.log(self.MAXI / d) / math.log(self.MAXI / self.MINI)

    def _regler(self, p):
        p = max(0.0, min(1.0, p))
        self.var.set(int(round(self.MAXI * (self.MINI / self.MAXI) ** p)))

    def _bornes(self):
        r = 10 * self.e
        return r + 2, int(self["width"]) - r - 2

    def _souris(self, e):
        self.focus_set()
        x0, x1 = self._bornes()
        self._regler((e.x - x0) / (x1 - x0))

    def _pas(self, d):
        self._regler(self._p() + d)
        return "break"

    def _dessin(self):
        self.delete("all")
        x0, x1 = self._bornes()
        y = int(self["height"]) / 2
        ep = 8 * self.e
        x = x0 + (x1 - x0) * self._p()
        self.create_line(x0, y, x1, y, width=ep, capstyle="round", fill="#E2E7EF")
        self.create_line(x0, y, x, y, width=ep, capstyle="round", fill=AVANCER)
        r = 10 * self.e
        if self._focus:
            self.create_oval(x - r - 3, y - r - 3, x + r + 3, y + r + 3, outline=JAUNE, width=2 * self.e)
        self.create_oval(x - r, y - r, x + r, y + r, fill="white", outline=AVANCER, width=3 * self.e)


# ---------------------------------------------------------------------------
# L'application
# ---------------------------------------------------------------------------
class Application(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Course et défi — pilote le robot !")
        self.configure(bg=FOND)
        self.e = self.winfo_fpixels("1i") / 96          # 1.0 à 100 %, 1.75 à 175 %...
        # petit écran (1366 x 768...) : tout est un peu plus serré (recalculé dans _dimensions)
        sw, sh = self.winfo_screenwidth() / self.e, self.winfo_screenheight() / self.e
        if os.environ.get("ROBOT_ECRAN"):
            sw, sh = (int(v) for v in os.environ["ROBOT_ECRAN"].split("x"))
        self.compact = sh < 840 or sw < 1440 or os.environ.get("ROBOT_COMPACT") == "1"

        self.f_titre = choisir_police(self, "Bahnschrift SemiBold", "Segoe UI Semibold", "Segoe UI", "Arial")
        self.f_texte = choisir_police(self, "Segoe UI Variable Text", "Segoe UI", "Helvetica", "Arial")
        self.f_gras = choisir_police(self, "Segoe UI Variable Text Semibold", "Segoe UI Semibold",
                                     "Segoe UI", "Arial")
        if self.compact:      # Consolas est plus étroite : les longues lignes tiennent
            f_code = choisir_police(self, "Consolas", "Cascadia Mono", "Courier New", "Courier")
        else:
            f_code = choisir_police(self, "Cascadia Mono", "Consolas", "Courier New", "Courier")
        taille_code = TAILLE_POLICE_CODE
        self.police_code = tkfont.Font(family=f_code, size=taille_code)
        self.police_code_gras = tkfont.Font(family=f_code, size=taille_code, weight="bold")
        self.police_code_ital = tkfont.Font(family=f_code, size=taille_code, slant="italic")

        self.niveau = NIVEAU
        self.session = Session(self.niveau)
        self.a_afficher = []         # les événements à rejouer à l'écran
        self.indice = 0              # prochaine étape à afficher
        self.texte_execute = None    # le programme qui a produit ces événements
        self.en_lecture = False
        self._job = None
        self.etat = None             # état du robot affiché
        self.trace = []              # cases déjà visitées
        self.erreur = False
        self._ligne_marquee = None   # (numéro, "courante" | "erreur")
        self._vis = None             # position affichée du robot (x, y, angle), animée
        self._bloque = False
        self._joie = False
        self._job_anim = None
        self._job_fete = None

        self._style()
        self._construire()
        self._icone_fenetre()
        self.bind("<F5>", lambda _e: self.basculer_lecture())
        self.bind("<F6>", lambda _e: self.etape())
        self._ecrire_programme(self.session.programme_depart())
        self.remettre_au_depart()
        self._centrer()

    def px(self, v):
        return int(round(v * self.e))

    # ------------------------------------------------------------------
    # Construction de l'interface
    # ------------------------------------------------------------------
    def _style(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.layout("Fin.Vertical.TScrollbar",
                     [("Vertical.Scrollbar.trough",
                       {"sticky": "ns", "children": [("Vertical.Scrollbar.thumb",
                                                      {"expand": "1", "sticky": "nswe"})]})])
        style.configure("Fin.Vertical.TScrollbar", troughcolor="#F3F5F9", background="#C9D0DC",
                        bordercolor="#F3F5F9", lightcolor="#C9D0DC", darkcolor="#C9D0DC",
                        arrowsize=self.px(10), gripcount=0)
        style.map("Fin.Vertical.TScrollbar", background=[("active", "#AEB7C6")])

    def _carte(self, parent, **grille):
        cadre = tk.Frame(parent, bg=CARTE, highlightthickness=1, highlightbackground=BORD,
                         highlightcolor=BORD)
        cadre.grid(**grille)
        return cadre

    def _dimensions(self):
        """Taille des cases du plateau et nombre de lignes de code : environ 50 / 50 de la hauteur."""
        sw, sh = self.winfo_screenwidth() / self.e, self.winfo_screenheight() / self.e
        if os.environ.get("ROBOT_ECRAN"):                     # pour tester : ROBOT_ECRAN=1366x768
            sw, sh = (int(v) for v in os.environ["ROBOT_ECRAN"].split("x"))
        self.compact = sh < 840 or sw < 1440 or os.environ.get("ROBOT_COMPACT") == "1"
        n = self.niveau
        dispo = sh - 82 - (60 if self.compact else 76) - 44   # barre des tâches, titre, marges
        moitie = dispo / 2
        t = int((moitie - 34) / n.hauteur)
        t = max(22, min(t, LARGEUR_PLATEAU // n.largeur, HAUTEUR_PLATEAU // n.hauteur))
        self._ecran = (sw, sh)
        return t, 24          # le nombre de lignes est ajusté à la hauteur de l'écran dans _centrer

    def _construire(self):
        P = self.px
        self.var_vitesse = tk.IntVar(value=VITESSE_MS)
        self.var_message = tk.StringVar()
        t, lignes_code = self._dimensions()
        self.t = P(t)

        # ---------------- bandeau du haut ----------------
        haut = tk.Frame(self, bg=NUIT)
        haut.grid(row=0, column=0, sticky="ew")
        d = 46 if self.compact else 54
        logo = tk.Canvas(haut, width=P(d), height=P(d), bg=NUIT, highlightthickness=0)
        logo.grid(row=0, column=0, rowspan=2, padx=(P(18), P(10)), pady=P(8))
        dessiner_robot(logo, P(d / 2), P(d / 2), P(d * 0.98), 90, "logo", contour=ROBOT_BORD,
                       ep=P(1), ombre=NUIT)
        tk.Label(haut, text="ATELIER PYTHON  ·  COURSE ET DÉFI", bg=NUIT, fg=BLEU_GRIS,
                 font=(self.f_titre, 9)).grid(row=0, column=1, sticky="sw", pady=(P(8), 0))
        tk.Label(haut, text="Pilote le robot !", bg=NUIT, fg="white",
                 font=(self.f_titre, 18 if self.compact else 21)).grid(row=1, column=1, sticky="nw",
                                                                       pady=(0, P(6)))
        mission = tk.Frame(haut, bg=NUIT_2)
        mission.grid(row=0, column=2, rowspan=2, sticky="nsew", padx=(P(28), P(16)), pady=P(8))
        haut.columnconfigure(2, weight=1)
        interieur = tk.Frame(mission, bg=NUIT_2)
        interieur.pack(side="left", fill="both", expand=True, padx=P(14), pady=P(5))
        tk.Label(interieur, text=f"MISSION  ·  {self.niveau.nom.upper()}", bg=NUIT_2, fg=BLEU_GRIS,
                 font=(self.f_titre, 9)).pack(anchor="w")
        self.label_consigne = tk.Label(interieur, text=self.niveau.consigne, bg=NUIT_2, fg="white",
                                       font=(self.f_texte, 12), justify="left", anchor="w")
        self.label_consigne.pack(anchor="w", fill="x")
        interieur.bind("<Configure>",
                       lambda e: self.label_consigne.configure(wraplength=max(100, e.width - 4)))

        corps = tk.Frame(self, bg=FOND)
        corps.grid(row=1, column=0, sticky="nsew", padx=P(14), pady=P(10))
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        corps.columnconfigure(0, weight=1)

        # ---------------- en haut : l'exécution ----------------
        jeu = self._carte(corps, row=0, column=0, sticky="nsew")
        n = self.niveau
        self.marge = P(20)
        lc = self.marge + n.largeur * self.t + P(10)
        hc = self.marge + n.hauteur * self.t + P(12)
        self.canvas = tk.Canvas(jeu, width=lc, height=hc, bg=CARTE, highlightthickness=0)
        self.canvas.grid(row=0, column=0, rowspan=2, padx=(P(12), P(6)), pady=P(8), sticky="n")

        commandes = tk.Frame(jeu, bg=CARTE)
        commandes.grid(row=0, column=1, sticky="new", padx=P(12), pady=(P(14), 0))
        jeu.columnconfigure(1, weight=1)
        boutons = tk.Frame(commandes, bg=CARTE)
        boutons.pack(fill="x")
        self.bouton_lecture = Bouton(boutons, "Lecture", self.basculer_lecture, icone="lecture",
                                     fond=VERT, survol=VERT_FONCE, police=(self.f_titre, 14),
                                     hauteur=48, largeur=170, aide="F5", echelle=self.e)
        self.bouton_lecture.pack(side="left")
        Bouton(boutons, "Étape", self.etape, icone="etape", fond=BLEU, survol=BLEU_FONCE,
               police=(self.f_titre, 13), hauteur=48, aide="F6",
               echelle=self.e).pack(side="left", padx=P(10))
        Bouton(boutons, "Remettre au départ", self.remettre_au_depart, icone="depart", fond=CARTE,
               survol="#E8ECF3", couleur_texte=ENCRE, couleur_icone=ENCRE, police=(self.f_gras, 11),
               hauteur=48, bordure="#C9D0DC", echelle=self.e).pack(side="left")
        vitesse = tk.Frame(commandes, bg=CARTE)
        vitesse.pack(anchor="w", pady=(P(8), P(10)))
        tk.Label(vitesse, text="Vitesse :  lent", bg=CARTE, fg=ENCRE_DOUCE,
                 font=(self.f_texte, 10)).pack(side="left")
        CurseurVitesse(vitesse, self.var_vitesse, 190, self.e).pack(side="left", padx=P(6))
        tk.Label(vitesse, text="rapide", bg=CARTE, fg=ENCRE_DOUCE,
                 font=(self.f_texte, 10)).pack(side="left")
        self._bandeau(commandes).pack(fill="x")

        self._aide_rotation(jeu).grid(row=0, column=2, sticky="n", padx=(P(4), P(16)), pady=(P(12), 0))

        # ---------------- en dessous : le code, sur toute la largeur ----------------
        prog = self._carte(corps, row=1, column=0, sticky="nsew", pady=(P(10), 0))
        corps.rowconfigure(1, weight=1)
        tete = tk.Frame(prog, bg=CARTE)
        tete.pack(fill="x", padx=P(14), pady=P(6))
        tk.Label(tete, text="Ton programme", bg=CARTE, fg=ENCRE,
                 font=(self.f_titre, 14)).pack(side="left", padx=(0, P(6)))
        tk.Label(tete, text="(en Python)", bg=CARTE, fg=ENCRE_DOUCE,
                 font=(self.f_texte, 10)).pack(side="left", pady=(P(3), 0))
        Bouton(tete, "Remettre le code de départ", self.code_de_depart, icone="annuler",
               fond=CARTE, survol="#E8ECF3", couleur_texte=ENCRE_DOUCE, police=(self.f_texte, 10),
               hauteur=32, bordure=BORD, echelle=self.e).pack(side="right")
        for nom in ("monde.py", "geometry.py", "robot.py"):
            Bouton(tete, nom, lambda n=nom: self.voir_fichier(n), icone="fichier", fond=CARTE,
                   survol="#E2E7EF", couleur_texte=ENCRE, couleur_icone=ENCRE_DOUCE,
                   police=(self.police_code.actual("family"), 10), hauteur=30, bordure="#C9D0DC",
                   echelle=self.e).pack(side="right", padx=P(3))
        tk.Label(tete, text="Voir le code des classes :", bg=CARTE, fg=ENCRE_DOUCE,
                 font=(self.f_texte, 10)).pack(side="right", padx=(P(6), P(4)))

        cadre = tk.Frame(prog, bg="#FFFFFF", highlightthickness=0)
        cadre.pack(fill="both", expand=True)
        tk.Frame(cadre, bg=BORD, height=1).pack(side="top", fill="x")
        options = dict(font=self.police_code, borderwidth=0, highlightthickness=0,
                       spacing1=P(1), spacing3=P(1), pady=P(6))
        self.numeros = tk.Text(cadre, width=4, height=1, state="disabled", takefocus=0, background="#F3F5F9",
                               foreground="#687083", cursor="arrow", padx=P(4), **options)
        self.barre = ttk.Scrollbar(cadre, orient="vertical", command=self._defiler,
                                   style="Fin.Vertical.TScrollbar")
        self.texte_prog = tk.Text(cadre, height=lignes_code, width=66, wrap="none",
                                  undo=True, maxundo=-1, yscrollcommand=self._defilement,
                                  background="#FFFFFF", foreground=ENCRE, insertbackground=AVANCER,
                                  insertwidth=P(3), insertofftime=450, insertontime=650,
                                  selectbackground="#CFE0FF", selectforeground=ENCRE,
                                  inactiveselectbackground="#E3ECFF", padx=P(12), **options)
        self.numeros.pack(side="left", fill="y")
        self.texte_prog.pack(side="left", fill="both", expand=True)
        self.barre.pack(side="left", fill="y")
        self.numeros.tag_configure("droite", justify="right")
        self.numeros.tag_configure("num_courante", background="#D5DBE5", foreground=ENCRE,
                                   font=self.police_code_gras)
        self.numeros.tag_configure("num_erreur", background=ROUGE, foreground="white",
                                   font=self.police_code_gras)
        tp = self.texte_prog
        tp.tag_configure("courante", background=GRIS_CLAIR)
        tp.tag_configure("erreur", background="#FFE0DC")
        tp.tag_configure("commentaire", foreground="#5E7A66", font=self.police_code_ital)
        tp.tag_configure("chaine", foreground="#0E7C79")
        tp.tag_configure("doc", foreground="#5E7A66", font=self.police_code_ital)
        tp.tag_configure("avancer", foreground=AVANCER_TXT, font=self.police_code_gras)
        tp.tag_configure("gauche", foreground=GAUCHE_TXT, font=self.police_code_gras)
        tp.tag_configure("droite", foreground=DROITE_TXT, font=self.police_code_gras)
        tp.tag_configure("boucle", foreground=BOUCLE_TXT, font=self.police_code_gras)
        tp.tag_configure("mot", foreground=BOUCLE_TXT, font=self.police_code_gras)
        tp.tag_configure("objet", foreground=ENCRE, font=self.police_code_gras)
        tp.tag_configure("nombre", foreground="#B45309")
        tp.tag_raise("sel")
        tp.bind("<KeyRelease>", self._apres_frappe)
        tp.bind("<<Paste>>", lambda _e: self.after_idle(self._apres_frappe))
        tp.bind("<<Cut>>", lambda _e: self.after_idle(self._apres_frappe))
        tp.bind("<<Undo>>", lambda _e: self.after_idle(self._apres_frappe))
        tp.bind("<<Redo>>", lambda _e: self.after_idle(self._apres_frappe))
        tp.bind("<Tab>", self._tabulation)
        tp.bind("<Return>", self._retour_ligne)

        self._dessiner_decor()

    def _aide_rotation(self, parent):
        """À côté du plateau : comment tourner (flèches courbes), puis la légende."""
        P = self.px
        cadre = tk.Frame(parent, bg=CARTE)
        tk.Label(cadre, text="Pour faire tourner le robot :", bg=CARTE, fg=ENCRE,
                 font=(self.f_titre, 12)).pack(anchor="w", pady=(0, P(4)))
        for sens, nom, code, coul, txt, fond in (
                (1, "sens trigo (à gauche)", "robot.tourner_sens_trigo()", GAUCHE, GAUCHE_TXT, GAUCHE_FOND),
                (-1, "sens anti-trigo (à droite)", "robot.tourner_sens_anti_trigo()", DROITE, DROITE_TXT,
                 DROITE_FOND)):
            ligne = tk.Frame(cadre, bg=fond, highlightthickness=1, highlightbackground=melanger(fond, coul, 0.35))
            ligne.pack(fill="x", pady=P(3))
            d = P(52)
            c = tk.Canvas(ligne, width=d, height=d, bg=fond, highlightthickness=0)
            c.pack(side="left", padx=(P(6), P(8)), pady=P(4))
            dessiner_robot(c, d / 2, d / 2, d * 0.62, 90, "r", ep=1, ombre=fond)
            ep = max(3, d / 13)
            if sens > 0:
                _fleche_arc(c, d / 2, d / 2, d * 0.4, -30, 250, coul, ep)
            else:
                _fleche_arc(c, d / 2, d / 2, d * 0.4, 210, -250, coul, ep)
            textes = tk.Frame(ligne, bg=fond)
            textes.pack(side="left", padx=(0, P(10)))
            tk.Label(textes, text=("↺ " if sens > 0 else "↻ ") + nom, bg=fond, fg=txt,
                     font=(self.f_gras, 12)).pack(anchor="w")
            tk.Label(textes, text="→ " + code, bg=fond, fg=txt,
                     font=(self.police_code.actual("family"), 11, "bold")).pack(anchor="w")
        cadre_leg = tk.Frame(cadre, bg=CARTE)
        cadre_leg.pack(anchor="w", pady=(P(8), 0))
        c = tk.Canvas(cadre_leg, width=P(250), height=P(24), bg=CARTE, highlightthickness=0)
        c.pack()
        f = (self.f_texte, 10)
        y, s, x = P(12), P(14), P(2)
        rect_arrondi(c, x, y - s / 2, x + s, y + s / 2, P(3), fill="#D8F3E7", outline="#3BAA7C", dash=(2, 2))
        c.create_text(x + s + P(5), y, text="Départ", anchor="w", font=f, fill=ENCRE_DOUCE)
        x += P(80)
        r = s * 0.6
        c.create_polygon(x + r, y - r, x + 2 * r, y, x + r, y + r, x, y, fill=COULEUR_TRESOR, outline=TRESOR_BORD)
        c.create_text(x + 2 * r + P(5), y, text="Trésor", anchor="w", font=f, fill=ENCRE_DOUCE)
        x += P(80)
        c.create_rectangle(x, y - s / 2, x + s, y + s / 2, fill=COULEUR_MUR, outline=MUR_BAS)
        c.create_text(x + s + P(5), y, text="Mur", anchor="w", font=f, fill=ENCRE_DOUCE)
        return cadre

    def _bandeau(self, parent):
        """Le bandeau de message (mission, lecture, erreur, victoire)."""
        P = self.px
        self.bandeau = tk.Frame(parent, highlightthickness=1)
        self.icone_bandeau = tk.Canvas(self.bandeau, width=P(40), height=P(40), highlightthickness=0)
        self.icone_bandeau.pack(side="left", padx=(P(12), P(10)), pady=P(9), anchor="n")
        textes = tk.Frame(self.bandeau)
        textes.pack(side="left", fill="both", expand=True, pady=(P(7), P(8)), padx=(0, P(12)))
        self.titre_bandeau = tk.Label(textes, font=(self.f_titre, 13), anchor="w", justify="left")
        self.titre_bandeau.pack(fill="x")
        self.texte_bandeau = tk.Label(textes, textvariable=self.var_message, font=(self.f_texte, 11),
                                      anchor="w", justify="left", wraplength=P(380))
        self.texte_bandeau.pack(fill="x")
        textes.bind("<Configure>", lambda e: self.texte_bandeau.configure(wraplength=max(P(200), e.width - 4)))
        self._cadres_bandeau = (self.bandeau, textes)
        return self.bandeau

    # couleurs du bandeau : fond, bord, couleur de l'icône, couleur du titre
    STYLES_BANDEAU = {
        "info": ("#EEF3FF", "#C9D7FB", AVANCER, "#1D3F8F"),
        "lecture": ("#EEF3FF", "#C9D7FB", VERT, "#1D3F8F"),
        "erreur": ("#FFEDEA", "#F4B4AB", ROUGE, "#A11F1F"),
        "succes": ("#E3F7EA", "#9FDDB5", VERT, "#0F5F2E"),
        "rate": ("#FFF5DC", "#F1D38A", AMBRE, "#7A4B00"),
    }

    def _annoncer(self, genre, titre, texte=None):
        """Change le bandeau de message. texte=None : le message ne change pas."""
        if texte is not None:
            self.var_message.set(texte)
        fond, bord, coul, coul_titre = self.STYLES_BANDEAU[genre]
        self.bandeau.configure(bg=fond, highlightbackground=bord, highlightcolor=bord)
        for cadre in self._cadres_bandeau:
            cadre.configure(bg=fond)
        self.titre_bandeau.configure(text=titre, bg=fond, fg=coul_titre)
        self.texte_bandeau.configure(bg=fond, fg=ENCRE)
        c = self.icone_bandeau
        c.configure(bg=fond)
        c.delete("all")
        d = int(c["width"])
        c.create_oval(1, 1, d - 1, d - 1, fill=coul, outline="")
        m = d / 2
        if genre == "erreur":
            c.create_polygon(m, d * 0.22, d * 0.8, d * 0.76, d * 0.2, d * 0.76, fill="white", outline="white",
                             joinstyle="round", width=2)
            c.create_text(m, d * 0.58, text="!", fill=ROUGE, font=(self.f_titre, 12))
        elif genre == "succes":
            etoile(c, m, m * 1.04, d * 0.32, d * 0.14, fill="white", outline="")
        elif genre == "lecture":
            icone(c, "lecture", m + d * 0.03, m, d * 0.46, "white")
        elif genre == "rate":
            c.create_text(m, m, text="?", fill="white", font=(self.f_titre, 15))
        else:                                   # info : un petit drapeau d'arrivée
            c.create_line(d * 0.36, d * 0.25, d * 0.36, d * 0.78, fill="white", width=max(2, d / 14))
            c.create_polygon(d * 0.38, d * 0.25, d * 0.72, d * 0.36, d * 0.38, d * 0.48, fill=JAUNE,
                             outline="")

    def _icone_fenetre(self):
        """Petite icône de fenêtre (un robot), dessinée pixel par pixel."""
        try:
            img = tk.PhotoImage(width=32, height=32)
            img.put(COULEUR_ROBOT, to=(3, 3, 29, 29))
            img.put(ROBOT_CLAIR, to=(6, 6, 26, 10))
            img.put("white", to=(8, 12, 14, 19))
            img.put("white", to=(18, 12, 24, 19))
            img.put(ENCRE, to=(11, 14, 14, 18))
            img.put(ENCRE, to=(21, 14, 24, 18))
            img.put(JAUNE, to=(12, 23, 20, 26))
            self._img_icone = img
            self.iconphoto(True, img)
        except tk.TclError:
            pass

    def _centrer(self):
        self.update_idletasks()
        cible = (self._ecran[1] - 82) * self.e        # hauteur utile (sans barre des tâches ni titre)
        while self.winfo_reqheight() > cible and int(self.texte_prog["height"]) > 6:
            self.texte_prog.configure(height=int(self.texte_prog["height"]) - 1)
            self.update_idletasks()
        w, h = self.winfo_reqwidth(), self.winfo_reqheight()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        x = max(0, (sw - w) // 2)
        y = max(0, (sh - h) // 2 - self.px(24))
        self.geometry(f"+{x}+{y}")
        self.minsize(min(w, sw), min(h, sh - self.px(60)))

    def destroy(self):
        for job in (self._job, self._job_anim, self._job_fete):
            if job is not None:
                try:
                    self.after_cancel(job)
                except tk.TclError:
                    pass
        self._job = self._job_anim = self._job_fete = None
        super().destroy()

    # ------------------------------------------------------------------
    # L'éditeur de programme
    # ------------------------------------------------------------------
    def _defiler(self, *args):
        self.texte_prog.yview(*args)

    def _defilement(self, debut, fin):
        """Le texte a défilé : on met à jour la barre et la colonne des numéros."""
        self.barre.set(debut, fin)
        self.numeros.yview_moveto(debut)

    def _texte(self):
        return self.texte_prog.get("1.0", "end-1c")

    def _ecrire_programme(self, texte):
        self.texte_prog.delete("1.0", "end")
        self.texte_prog.insert("1.0", texte)
        self.texte_prog.edit_reset()           # Ctrl+Z ne doit pas revenir avant le départ
        self._apres_frappe()

    def _apres_frappe(self, _event=None):
        """Met à jour les numéros de ligne et les couleurs du code."""
        nombre = int(self.texte_prog.index("end-1c").split(".")[0])
        self.numeros.configure(state="normal")
        self.numeros.delete("1.0", "end")
        self.numeros.insert("1.0", "\n".join(f"{i} " for i in range(1, nombre + 1)), "droite")
        if self._ligne_marquee and 1 <= self._ligne_marquee[0] <= nombre:
            n, tag = self._ligne_marquee
            self.numeros.tag_add("num_" + tag, f"{n}.0", f"{n}.end")
        self.numeros.configure(state="disabled")
        self.numeros.yview_moveto(self.texte_prog.yview()[0])
        colorer(self.texte_prog, self._texte())

    def _tabulation(self, _event):
        """La touche Tab écrit 4 espaces (comme le code de départ)."""
        self.texte_prog.insert("insert", "    ")
        return "break"

    def _retour_ligne(self, _event):
        """Entrée : la nouvelle ligne garde le décalage (et ajoute 4 espaces après un « : »)."""
        avant = self.texte_prog.get("insert linestart", "insert")
        decalage = avant[:len(avant) - len(avant.lstrip(" "))]
        if avant.rstrip().endswith(":"):
            decalage += "    "
        self.texte_prog.insert("insert", "\n" + decalage)
        self.texte_prog.see("insert")
        self._apres_frappe()
        return "break"

    def _surligner(self, ligne, tag):
        """Surligne une ligne du programme (et la fait apparaître si besoin)."""
        self.texte_prog.tag_remove("courante", "1.0", "end")
        self.texte_prog.tag_remove("erreur", "1.0", "end")
        self._ligne_marquee = (ligne, tag) if ligne else None
        if ligne:
            self.texte_prog.tag_add(tag, f"{ligne}.0", f"{ligne + 1}.0")
            self.texte_prog.see(f"{ligne}.0")
        self.numeros.tag_remove("num_courante", "1.0", "end")
        self.numeros.tag_remove("num_erreur", "1.0", "end")
        if ligne:
            self.numeros.tag_add("num_" + tag, f"{ligne}.0", f"{ligne}.end")

    def code_de_depart(self):
        if messagebox.askyesno("Code de départ", "Remplacer ton programme par le code de départ ?"):
            self._ecrire_programme(self.session.programme_depart())
            self.remettre_au_depart()

    # ------------------------------------------------------------------
    # Lecture de l'exécution
    # ------------------------------------------------------------------
    def remettre_au_depart(self):
        """Le robot retourne au départ. Le programme écrit est conservé."""
        self.arreter_lecture()
        self._arreter_fete()
        self.session.reinitialiser()
        self.a_afficher = []
        self.indice = 0
        self.texte_execute = None
        self.etat = None
        self.trace = []
        self.erreur = False
        self._vis = None
        self._joie = False
        self._surligner(None, "courante")
        self._annoncer("info", "À toi de jouer !", MESSAGE_OBJECTIF)
        self._dessiner()

    def _pret_a_lire(self):
        """Vrai s'il reste des étapes à montrer pour le programme actuellement écrit."""
        return self.indice < len(self.a_afficher) and self._texte() == self.texte_execute

    def _preparer(self):
        """Exécute le programme écrit depuis le départ. Renvoie False s'il n'y a rien à lire."""
        texte = self._texte()
        self.remettre_au_depart()
        self.a_afficher = self.session.executer(texte) if texte.strip() else []
        self.texte_execute = texte
        if not self.a_afficher:
            self._annoncer("rate", "Programme vide",
                           "Ton programme ne contient aucune instruction : écris du code !")
            return False
        return True

    def basculer_lecture(self):
        if self.en_lecture:
            self.arreter_lecture()
            if self.indice < len(self.a_afficher):
                self._annoncer("lecture", "En pause : F5 pour continuer, F6 pour avancer d'une étape")
            return
        if not self._pret_a_lire() and not self._preparer():
            return
        self._lancer_lecture()

    def etape(self):
        self.arreter_lecture()
        if not self._pret_a_lire() and not self._preparer():
            return
        self._montrer_suivant()
        if self.indice >= len(self.a_afficher):
            self._fin_lecture()

    def _lancer_lecture(self):
        if self.en_lecture:
            return
        self.en_lecture = True
        self.bouton_lecture.configurer(texte="Pause", icone="pause", fond=AMBRE, survol=AMBRE_FONCE,
                                       couleur_texte=ENCRE)
        self._boucle()

    def arreter_lecture(self):
        self.en_lecture = False
        self.bouton_lecture.configurer(texte="Lecture", icone="lecture", fond=VERT, survol=VERT_FONCE,
                                       couleur_texte="white")
        if self._job is not None:
            self.after_cancel(self._job)
            self._job = None

    def _boucle(self):
        self._job = None
        if not self.en_lecture:
            return
        if self.indice < len(self.a_afficher):
            self._montrer_suivant()
        if self.indice < len(self.a_afficher):
            self._job = self.after(self.var_vitesse.get(), self._boucle)
        else:
            self._fin_lecture()

    def _montrer_suivant(self):
        evenement = self.a_afficher[self.indice]
        self.indice += 1
        self._afficher(evenement)

    def _nombre_de_lignes(self):
        """Lignes de code utiles du programme (sans les lignes vides ni les commentaires)."""
        return sum(1 for l in (self.texte_execute or "").splitlines()
                   if l.strip() and not l.strip().startswith("#"))

    def _fin_lecture(self):
        self.arreter_lecture()
        if self.erreur:
            return                      # le message d'erreur reste affiché
        if self.session.est_au_tresor():
            n = self._nombre_de_lignes()
            self._annoncer("succes", "Bravo, mission réussie !",
                           f"Bravo, le robot a atteint le trésor ! Ton programme fait {n} lignes : "
                           "peux-tu faire plus court avec une boucle ?")
            self._feter()
        else:
            self._annoncer("rate", "Presque !",
                           "Le robot n'est pas sur le trésor. Modifie ton programme et relance !")

    def _afficher(self, ev):
        if ev.etat is not None:
            self.etat = ev.etat
            self._noter_position(ev.etat)
        if ev.genre == "erreur":
            self.erreur = True
            titre = f"Oups ! Erreur à la ligne {ev.ligne}" if ev.ligne else "Oups ! Une erreur"
            self._annoncer("erreur", titre, ev.message)
            self._surligner(ev.ligne, "erreur")
        else:
            self._surligner(ev.ligne, "courante")
            code = self.texte_prog.get(f"{ev.ligne}.0", f"{ev.ligne}.end").strip()
            if len(code) > 46:
                code = code[:45] + "…"
            self._annoncer("lecture", f"Ligne {ev.ligne} :  {code}",
                           "Regarde le robot… et la ligne surlignée en gris dans ton programme.")
        self._dessiner(bloque=ev.bloque)

    def _noter_position(self, etat):
        if etat["x"] is not None and etat["y"] is not None:
            case = (etat["x"], etat["y"])
            if not self.trace or self.trace[-1] != case:
                self.trace.append(case)

    # ------------------------------------------------------------------
    # Plateau
    # ------------------------------------------------------------------
    def _centre(self, x, y):
        return self.marge + x * self.t + self.t / 2, self.marge + y * self.t + self.t / 2

    def _dessiner_decor(self):
        """Ce qui ne bouge jamais : sol, murs, départ, trésor (dessiné une seule fois)."""
        c, n, t, P = self.canvas, self.niveau, self.t, self.px
        ox = oy = self.marge
        L, H = n.largeur * t, n.hauteur * t
        c.delete("decor")
        rect_arrondi(c, ox + P(2), oy + P(5), ox + L + P(5), oy + H + P(8), P(10),
                     fill="#D9DEE8", outline="", tags="decor")                     # ombre du plateau
        rect_arrondi(c, ox - P(3), oy - P(3), ox + L + P(3), oy + H + P(3), P(10),
                     fill=MUR_BAS, outline="", tags="decor")
        for y in range(n.hauteur):
            for x in range(n.largeur):
                x0, y0 = ox + x * t, oy + y * t
                if (x, y) in n.murs:
                    continue
                sol = SOL_1 if (x + y) % 2 == 0 else SOL_2
                c.create_rectangle(x0, y0, x0 + t, y0 + t, fill=sol, outline="", tags="decor")
                if (x, y - 1) in n.murs:                # ombre douce sous le mur du dessus
                    c.create_rectangle(x0, y0, x0 + t, y0 + t * 0.14, fill=SOL_OMBRE, outline="",
                                       tags="decor")
                if (x - 1, y) in n.murs:
                    c.create_rectangle(x0, y0, x0 + t * 0.08, y0 + t, fill=melanger(SOL_OMBRE, sol, 0.4),
                                       outline="", tags="decor")
        for (x, y) in n.murs:                            # des blocs avec un peu de relief
            x0, y0 = ox + x * t, oy + y * t
            c.create_rectangle(x0, y0, x0 + t, y0 + t, fill=COULEUR_MUR, outline="", tags="decor")
            if (x, y - 1) not in n.murs:
                c.create_rectangle(x0, y0, x0 + t, y0 + max(2, t * 0.16), fill=MUR_HAUT, outline="",
                                   tags="decor")
            if (x, y + 1) not in n.murs and y + 1 < n.hauteur:
                c.create_rectangle(x0, y0 + t * 0.86, x0 + t, y0 + t, fill=MUR_BAS, outline="",
                                   tags="decor")
        # coordonnées des colonnes (x) et des lignes (y)
        pc = (self.f_texte, 8)
        for x in range(n.largeur):
            c.create_text(ox + x * t + t / 2, oy - P(11), text=str(x), font=pc, fill="#8A93A6",
                          tags="decor")
        for y in range(n.hauteur):
            c.create_text(ox - P(11), oy + y * t + t / 2, text=str(y), font=pc, fill="#8A93A6",
                          tags="decor")
        # case de départ
        dx0, dy0 = n.depart
        x0, y0 = ox + dx0 * t, oy + dy0 * t
        rect_arrondi(c, x0 + t * 0.07, y0 + t * 0.07, x0 + t * 0.93, y0 + t * 0.93, t * 0.16,
                     fill="#D8F3E7", outline="#3BAA7C", dash=(4, 3), width=P(2), tags="decor")
        # le trésor : un losange jaune à facettes
        tx, ty = self._centre(*n.tresor)
        r = t * 0.36
        c.create_oval(tx - r * 1.25, ty - r * 1.25, tx + r * 1.25, ty + r * 1.25, fill="#FFF1C4",
                      outline="", tags=("decor", "halo"))
        c.create_polygon(tx, ty - r, tx + r, ty, tx, ty + r, tx - r, ty, fill=COULEUR_TRESOR,
                         outline=TRESOR_BORD, width=P(2), joinstyle="round", tags="decor")
        c.create_polygon(tx, ty - r * 0.78, tx + r * 0.5, ty - r * 0.05, tx, ty - r * 0.05,
                         fill=TRESOR_OMBRE, outline="", tags="decor")
        c.create_polygon(tx, ty - r * 0.78, tx - r * 0.5, ty - r * 0.05, tx, ty - r * 0.05,
                         fill=TRESOR_CLAIR, outline="", tags="decor")
        etoile(c, tx + r * 0.55, ty - r * 0.6, r * 0.28, r * 0.08, branches=4, angle=0,
               fill="white", outline="", tags="decor")

    def _dessiner(self, bloque=False):
        """Met à jour le robot (avec une petite animation si la lecture n'est pas trop rapide)."""
        self._bloque = bloque
        if self._job_anim is not None:
            self.after_cancel(self._job_anim)
            self._job_anim = None
        e = self.etat
        if e is None or e["x"] is None or e["y"] is None:
            self._vis = None
            self._dessiner_dyn()
            return
        angle = None if e["valeur"] is None else e["valeur"] * 90
        cible = (e["x"], e["y"], angle)
        duree = min(260, int(self.var_vitesse.get() * 0.6))
        depart = self._vis
        if depart is None or duree < 60 or depart == cible:
            self._vis = cible
            self._dessiner_dyn()
            return
        a0, a1 = depart[2], angle
        if a0 is not None and a1 is not None:
            a1 = a0 + ((a1 - a0 + 180) % 360) - 180          # tourner par le plus court
        self._animer(time.perf_counter(), (depart[0], depart[1], a0), (cible[0], cible[1], a1), duree)

    def _animer(self, debut, depart, cible, duree):
        p = min(1.0, (time.perf_counter() - debut) * 1000 / duree)
        q = 1 - (1 - p) ** 3                                   # ralentit à l'arrivée
        ang = None
        if cible[2] is not None:
            ang = cible[2] if depart[2] is None else depart[2] + (cible[2] - depart[2]) * q
        self._vis = (depart[0] + (cible[0] - depart[0]) * q, depart[1] + (cible[1] - depart[1]) * q, ang)
        self._dessiner_dyn(fini=p >= 1)
        if p < 1:
            self._job_anim = self.after(16, self._animer, debut, depart, cible, duree)
        else:
            self._job_anim = None

    def _dessiner_dyn(self, fini=True):
        """Ce qui change : le chemin parcouru, le robot, le « bloqué ! »."""
        c, t, P = self.canvas, self.t, self.px
        c.delete("dyn")
        # chemin parcouru
        for case in self.trace:                  # de petits points sur les cases visitées
            px_, py_ = self._centre(*case)
            r = max(2, t * 0.07)
            c.create_oval(px_ - r, py_ - r, px_ + r, py_ + r, fill=COULEUR_TRACE, outline="", tags="dyn")
        c.tag_raise("dyn")
        c.tag_raise("fete")

        if self._vis is None:                    # pas encore de robot : son fantôme
            gx, gy = self._centre(*self.niveau.depart)
            m = t * 0.31
            m = t * 0.38
            c.create_oval(gx - m, gy - m, gx + m, gy + m, fill="#EFFBFA",
                          outline=COULEUR_ROBOT, dash=(4, 3), width=P(2), tags="dyn")
            c.create_text(gx, gy - t * 0.02, text="?", font=(self.f_titre, max(9, int(t / self.e * 0.3))),
                          fill=COULEUR_ROBOT, tags="dyn")
            return
        fx, fy, angle = self._vis
        rx, ry = self._centre(fx, fy)
        bloque = self._bloque and fini
        if bloque and angle is not None:         # le robot « cogne » le mur
            a = math.radians(angle)
            rx += math.cos(a) * t * 0.1
            ry -= math.sin(a) * t * 0.1
        dessiner_robot(c, rx, ry, t, angle, "dyn", contour=ROUGE if bloque else ROBOT_BORD,
                       ep=P(3) if bloque else P(2), joie=self._joie)
        if self._joie:                           # le trésor est gagné : il brille au-dessus du robot
            sx, sy = rx, ry - t * 0.6
            r = t * 0.2
            c.create_oval(sx - r * 1.3, sy - r * 1.3, sx + r * 1.3, sy + r * 1.3, fill="#FFF1C4",
                          outline=JAUNE, width=P(2), tags="dyn")
            c.create_polygon(sx, sy - r, sx + r, sy, sx, sy + r, sx - r, sy, fill=COULEUR_TRESOR,
                             outline=TRESOR_BORD, width=P(2), tags="dyn")
        if bloque:
            if angle is not None:
                a = math.radians(angle)
                ix, iy = rx + math.cos(a) * t * 0.5, ry - math.sin(a) * t * 0.5
                etoile(c, ix, iy, t * 0.2, t * 0.09, branches=7, fill="#FF6B4A", outline=ROUGE,
                       width=P(1), tags="dyn")
            pb = (self.f_titre, 10)
            bw = tkfont.Font(font=pb).measure("Bloqué !") + P(14)
            bh = P(22)
            bx = min(max(rx, bw / 2 + 2), int(c["width"]) - bw / 2 - 2)
            by = ry - t * 0.5 - bh / 2 - P(4)
            if by - bh / 2 < 0:
                by = ry + t * 0.5 + bh / 2 + P(4)
            rect_arrondi(c, bx - bw / 2, by - bh / 2, bx + bw / 2, by + bh / 2, bh * 0.45, fill=ROUGE,
                         outline="", tags="dyn")
            c.create_text(bx, by, text="Bloqué !", fill="white", font=pb, tags="dyn")

    # --- la fête à l'arrivée au trésor ---------------------------------
    def _feter(self):
        self._arreter_fete()
        self._joie = True
        self._dessiner_dyn()
        tx, ty = self._centre(*self.niveau.tresor)
        t = self.t
        self._confettis = []
        for _ in range(70):
            a = random.uniform(math.pi * 0.15, math.pi * 0.85)
            v = random.uniform(0.10, 0.24) * t
            self._confettis.append([tx, ty, math.cos(a) * v * random.choice((-1, 1)), -math.sin(a) * v,
                                    random.choice(CONFETTIS), random.uniform(0.07, 0.13) * t,
                                    random.uniform(0, math.pi)])
        self._image_fete = 0
        self._fete()

    def _fete(self):
        c, t = self.canvas, self.t
        c.delete("fete")
        k = self._image_fete
        self._image_fete += 1
        tx, ty = self._centre(*self.niveau.tresor)
        if k < 30:                                         # anneau d'étoiles qui s'ouvre
            p = k / 30
            couleur = melanger(JAUNE, SOL_1, p ** 2)
            for i in range(8):
                a = i * math.pi / 4 + p
                d = t * (0.4 + 1.1 * p)
                etoile(c, tx + math.cos(a) * d, ty + math.sin(a) * d, t * 0.16 * (1 - p * 0.5),
                       t * 0.06, fill=couleur, outline="", tags="fete")
        for cf in self._confettis:                         # confettis : vitesse + gravité
            cf[0] += cf[2]
            cf[1] += cf[3]
            cf[3] += t * 0.012
            cf[2] *= 0.985
            cf[6] += 0.25
            x, y, s, a = cf[0], cf[1], cf[5], cf[6]
            dx, dy = math.cos(a) * s, abs(math.sin(a)) * s * 0.5 + 1
            c.create_polygon(x - dx, y - dy, x + dx, y - dy, x + dx, y + dy, x - dx, y + dy,
                             fill=cf[4], outline="", tags="fete")
        c.tag_raise("fete")
        if k < 75:
            self._job_fete = self.after(28, self._fete)
        else:
            c.delete("fete")
            self._job_fete = None

    def _arreter_fete(self):
        if getattr(self, "_job_fete", None) is not None:
            self.after_cancel(self._job_fete)
        self._job_fete = None
        self.canvas.delete("fete")

    # ------------------------------------------------------------------
    # Fichiers
    # ------------------------------------------------------------------
    def voir_fichier(self, nom):
        """Ouvre le fichier complet dans une fenêtre pour expliquer la classe en entier."""
        P = self.px
        fenetre = tk.Toplevel(self)
        fenetre.title(nom)
        fenetre.configure(bg=NUIT)
        tete = tk.Frame(fenetre, bg=NUIT)
        tete.pack(fill="x")
        tk.Label(tete, text="LE CODE DE LA CLASSE", bg=NUIT, fg=BLEU_GRIS,
                 font=(self.f_titre, 9)).pack(anchor="w", padx=P(18), pady=(P(10), 0))
        tk.Label(tete, text=nom, bg=NUIT, fg="white", font=(self.police_code.actual("family"), 16, "bold")
                 ).pack(anchor="w", padx=P(18), pady=(0, P(10)))
        cadre = tk.Frame(fenetre, bg="#FFFFFF")
        cadre.pack(fill="both", expand=True)
        lignes_max = max(16, min(38, int(self.winfo_screenheight() / self.e / 24) - 8))
        texte = tk.Text(cadre, width=96, height=lignes_max, font=self.police_code, wrap="none",
                        background="#FFFFFF", foreground=ENCRE, borderwidth=0, highlightthickness=0,
                        padx=P(16), pady=P(10), spacing1=P(1), spacing3=P(1),
                        selectbackground="#CFE0FF", selectforeground=ENCRE)
        barre = ttk.Scrollbar(cadre, orient="vertical", command=texte.yview, style="Fin.Vertical.TScrollbar")
        texte.configure(yscrollcommand=barre.set)
        texte.pack(side="left", fill="both", expand=True)
        barre.pack(side="left", fill="y")
        for tag, opts in (("commentaire", dict(foreground="#5E7A66", font=self.police_code_ital)),
                          ("doc", dict(foreground="#5E7A66", font=self.police_code_ital)),
                          ("chaine", dict(foreground="#0E7C79")),
                          ("avancer", dict(foreground=AVANCER_TXT, font=self.police_code_gras)),
                          ("gauche", dict(foreground=GAUCHE_TXT, font=self.police_code_gras)),
                          ("droite", dict(foreground=DROITE_TXT, font=self.police_code_gras)),
                          ("boucle", dict(foreground=BOUCLE_TXT, font=self.police_code_gras)),
                          ("mot", dict(foreground=BOUCLE_TXT, font=self.police_code_gras)),
                          ("objet", dict(foreground=ENCRE, font=self.police_code_gras)),
                          ("nombre", dict(foreground="#B45309"))):
            texte.tag_configure(tag, **opts)
        with open(os.path.join(DOSSIER, nom), encoding="utf-8") as f:
            contenu = f.read()
        texte.insert("1.0", contenu)
        colorer(texte, contenu)
        texte.configure(state="disabled")


def colorer(widget, texte):
    """Colore les mots du code : commandes du robot, boucles, commentaires..."""
    for tag in ("commentaire", "chaine", "doc", "avancer", "gauche", "droite", "boucle", "mot",
                "objet", "nombre"):
        widget.tag_remove(tag, "1.0", "end")
    for m in MOTIF_CODE.finditer(texte):
        tag = m.lastgroup
        if tag == "comm":
            tag = "commentaire"
        widget.tag_add(tag, f"1.0+{m.start()}c", f"1.0+{m.end()}c")


if __name__ == "__main__":
    Application().mainloop()

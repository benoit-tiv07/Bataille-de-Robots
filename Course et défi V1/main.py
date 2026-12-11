import inspect
import linecache
import os
import textwrap
import tkinter as tk
from tkinter import ttk, font as tkfont

from geometry import DIRECTIONS, NOMS
from niveaux import NIVEAUX, niveau_aleatoire
from debogueur import Session, PROGRAMME, filtrer, compter_actions
from explications import expliquer

# ---------------------------------------------------------------------------
# RÉGLAGES FACILES À MODIFIER EN DIRECT
# ---------------------------------------------------------------------------
LARGEUR_PLATEAU = 560      # taille du plateau en pixels
HAUTEUR_PLATEAU = 392
VITESSE_MS = 600           # délai entre deux étapes de la lecture (curseur modifiable)
TAILLE_POLICE_CODE = 11    # taille de la police du code (augmente-la pour un projecteur !)
# ---------------------------------------------------------------------------

DOSSIER = os.path.dirname(os.path.abspath(__file__))
MODES_DETAIL = {"Détail complet (chaque ligne des méthodes)": "complet",
                "Détail la 1re fois seulement": "premiere",
                "Programme seulement (rapide)": "programme"}
NIVEAU_HASARD = "🎲 Niveau au hasard"

COULEUR_FOND = "#fafafa"
COULEUR_MUR = "#4a4a52"
COULEUR_ROBOT = "#3498db"
COULEUR_TRESOR = "#f1c40f"
COULEUR_TRACE = "#9ec9ee"


class Application(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Course et défi — pilote le robot !")
        self.police_code = tkfont.nametofont("TkFixedFont").copy()
        self.police_code.configure(size=TAILLE_POLICE_CODE)

        self.niveau = NIVEAUX[0]
        self.session = Session(self.niveau)
        self.commandes = []          # le programme : [(action, nombre de répétitions), ...]
        self.evenements = []         # tous les événements calculés
        self.a_afficher = []         # ceux qu'on rejoue à l'écran
        self.indice = 0              # prochaine étape à afficher
        self.deja_vus = set()        # méthodes déjà montrées en détail
        self.en_lecture = False
        self._job = None
        self.etat = None             # état du robot affiché
        self.etat_precedent = None
        self.trace = []              # cases déjà visitées
        self.actions = 0             # nombre d'actions (avancer / tourner) exécutées
        self.ligne_prog = None       # ligne du programme surlignée
        self.succes = False
        self.score_enregistre = False
        self.scores = {}
        self.cache_blocs = {}

        self._construire()
        self.charger_niveau(self.niveau)

    # ------------------------------------------------------------------
    # Construction de l'interface
    # ------------------------------------------------------------------
    def _construire(self):
        self.var_niveau = tk.StringVar()
        self.var_equipe = tk.StringVar(value="Équipe 1")
        self.var_direct = tk.BooleanVar(value=False)
        self.var_detail = tk.StringVar(value=list(MODES_DETAIL)[1])
        self.var_n = tk.IntVar(value=1)
        self.var_vitesse = tk.IntVar(value=VITESSE_MS)
        self.var_consigne = tk.StringVar()
        self.var_message = tk.StringVar()
        self.var_titre_code = tk.StringVar()
        self.var_explication = tk.StringVar()
        self.var_objet = tk.StringVar()

        # --- barre du haut
        haut = ttk.Frame(self, padding=(8, 6))
        haut.grid(row=0, column=0, columnspan=2, sticky="ew")
        ttk.Label(haut, text="Niveau :").pack(side="left")
        noms = [n.nom for n in NIVEAUX] + [NIVEAU_HASARD]
        self.combo_niveau = ttk.Combobox(haut, textvariable=self.var_niveau, state="readonly",
                                         values=noms, width=22)
        self.combo_niveau.pack(side="left", padx=(4, 8))
        self.combo_niveau.bind("<<ComboboxSelected>>", self._choisir_niveau)
        ttk.Button(haut, text="🎲 Nouveau niveau", command=self.nouveau_hasard).pack(side="left", padx=4)
        ttk.Label(haut, text="  Équipe :").pack(side="left")
        ttk.Entry(haut, textvariable=self.var_equipe, width=16).pack(side="left", padx=(4, 8))
        ttk.Checkbutton(haut, text="Mode direct (chaque commande s'exécute tout de suite)",
                        variable=self.var_direct, command=self._changer_mode).pack(side="left", padx=8)

        ttk.Label(self, textvariable=self.var_consigne, font=("Helvetica", 12, "bold"),
                  wraplength=1100, justify="left").grid(row=1, column=0, columnspan=2,
                                                        sticky="w", padx=10)

        # --- colonne de gauche : plateau, commandes, programme
        gauche = ttk.Frame(self, padding=(8, 4))
        gauche.grid(row=2, column=0, sticky="n")
        self.canvas = tk.Canvas(gauche, width=LARGEUR_PLATEAU, height=HAUTEUR_PLATEAU,
                                bg=COULEUR_FOND, highlightthickness=1, highlightbackground="#999")
        self.canvas.pack()
        ttk.Label(gauche, textvariable=self.var_message, wraplength=LARGEUR_PLATEAU,
                  justify="left").pack(anchor="w", pady=(4, 2))

        commandes = ttk.LabelFrame(gauche, text="1. Construis ton programme", padding=6)
        commandes.pack(fill="x", pady=4)
        ttk.Button(commandes, text="➡ Avancer",
                   command=lambda: self.ajouter_commande("avancer")).grid(row=0, column=0, padx=2, sticky="ew")
        ttk.Button(commandes, text="↺ Tourner à gauche (trigo)",
                   command=lambda: self.ajouter_commande("tourner_sens_trigo")).grid(row=0, column=1, padx=2, sticky="ew")
        ttk.Button(commandes, text="↻ Tourner à droite (anti-trigo)",
                   command=lambda: self.ajouter_commande("tourner_sens_anti_trigo")).grid(row=0, column=2, padx=2, sticky="ew")
        ttk.Label(commandes, text="Répéter :").grid(row=1, column=0, sticky="e", pady=(4, 0))
        ttk.Spinbox(commandes, from_=1, to=30, width=4, textvariable=self.var_n
                    ).grid(row=1, column=1, sticky="w", padx=4, pady=(4, 0))
        boutons = ttk.Frame(commandes)
        boutons.grid(row=1, column=2, sticky="e", pady=(4, 0))
        ttk.Button(boutons, text="⌫ Annuler", command=self.annuler).pack(side="left", padx=2)
        ttk.Button(boutons, text="🧹 Tout effacer", command=self.tout_effacer).pack(side="left", padx=2)

        prog = ttk.LabelFrame(gauche, text="Ton programme (en Python)", padding=4)
        prog.pack(fill="x", pady=4)
        self.texte_prog = tk.Text(prog, height=7, width=62, font=self.police_code,
                                  state="disabled", wrap="none")
        self.texte_prog.pack(fill="x")
        self._preparer_tags(self.texte_prog)

        # --- colonne de droite : code, explication, objet, lecture, scores
        droite = ttk.Frame(self, padding=(8, 4))
        droite.grid(row=2, column=1, sticky="n")

        code = ttk.LabelFrame(droite, text="2. Le code qui s'exécute", padding=4)
        code.pack(fill="x")
        ttk.Label(code, textvariable=self.var_titre_code, font=("Helvetica", 10, "bold")).pack(anchor="w")
        self.texte_code = tk.Text(code, height=13, width=80, font=self.police_code,
                                  state="disabled", wrap="none")
        self.texte_code.pack(fill="x")
        self._preparer_tags(self.texte_code)

        explication = ttk.LabelFrame(droite, text="💡 Explication", padding=6)
        explication.pack(fill="x", pady=4)
        tk.Label(explication, textvariable=self.var_explication, wraplength=600,
                 justify="left", anchor="nw", height=5,
                 font=("Helvetica", 11)).pack(fill="x")

        objet = ttk.LabelFrame(droite, text="📦 L'objet robot en mémoire", padding=6)
        objet.pack(fill="x")
        ttk.Label(objet, textvariable=self.var_objet, font=self.police_code,
                  justify="left").pack(anchor="w")

        lecture = ttk.LabelFrame(droite, text="3. Lecture", padding=6)
        lecture.pack(fill="x", pady=4)
        self.bouton_lecture = ttk.Button(lecture, text="▶ Lecture", command=self.basculer_lecture)
        self.bouton_lecture.grid(row=0, column=0, padx=2, sticky="ew")
        ttk.Button(lecture, text="⏭ Étape suivante", command=self.etape).grid(row=0, column=1, padx=2, sticky="ew")
        ttk.Button(lecture, text="↺ Remettre au départ",
                   command=self.remettre_au_depart).grid(row=0, column=2, padx=2, sticky="ew")
        ttk.Combobox(lecture, textvariable=self.var_detail, state="readonly", values=list(MODES_DETAIL),
                     width=40).grid(row=1, column=0, columnspan=3, sticky="ew", pady=(4, 0), padx=2)
        tk.Scale(lecture, from_=50, to=2000, orient="horizontal", variable=self.var_vitesse,
                 label="Délai entre deux étapes (ms)", length=420
                 ).grid(row=2, column=0, columnspan=3, sticky="ew", padx=2)

        bas = ttk.LabelFrame(droite, text="🏆 Scores (moins d'actions = mieux)", padding=4)
        bas.pack(fill="x")
        self.tableau = ttk.Treeview(bas, columns=("rang", "equipe", "actions", "commandes"),
                                    show="headings", height=4)
        for col, titre, largeur in [("rang", "", 40), ("equipe", "Équipe", 200),
                                    ("actions", "Actions", 90), ("commandes", "Commandes", 100)]:
            self.tableau.heading(col, text=titre)
            self.tableau.column(col, width=largeur, anchor="center", stretch=False)
        self.tableau.pack(side="left")
        cote = ttk.Frame(bas)
        cote.pack(side="left", padx=8, anchor="n")
        self.bouton_score = ttk.Button(cote, text="🏁 Enregistrer\nle score", command=self.enregistrer_score)
        self.bouton_score.pack(fill="x")
        for nom in ("robot.py", "geometry.py", "monde.py"):
            ttk.Button(cote, text=f"📄 {nom}",
                       command=lambda n=nom: self.voir_fichier(n)).pack(fill="x", pady=1)

    def _preparer_tags(self, texte):
        texte.tag_configure("courante", background="#fff3a0")
        texte.tag_configure("commentaire", foreground="#2e8b57")
        texte.tag_configure("doc", foreground="#7a7a7a")

    # ------------------------------------------------------------------
    # Niveaux
    # ------------------------------------------------------------------
    def _choisir_niveau(self, _event=None):
        nom = self.var_niveau.get()
        if nom == NIVEAU_HASARD:
            self.charger_niveau(niveau_aleatoire())
            return
        for niveau in NIVEAUX:
            if niveau.nom == nom:
                self.charger_niveau(niveau)
                return

    def nouveau_hasard(self):
        self.charger_niveau(niveau_aleatoire())

    def charger_niveau(self, niveau):
        self.arreter_lecture()
        self.niveau = niveau
        self.session = Session(niveau)
        self.commandes = []
        self.var_niveau.set(niveau.nom)
        self.var_consigne.set(f"{niveau.nom} — {niveau.consigne}")
        self._vider_lecture()
        self.var_explication.set("👋 Construis ton programme avec les boutons à gauche, puis clique sur "
                                 "« ▶ Lecture » : on verra le robot bouger ET le code Python qui s'exécute.")
        self._rafraichir()

    def _changer_mode(self):
        self.tout_effacer()
        if self.var_direct.get():
            self.var_explication.set("⚡ Mode direct : chaque bouton fait bouger le robot immédiatement.")

    # ------------------------------------------------------------------
    # Le programme de l'équipe
    # ------------------------------------------------------------------
    def _nom_equipe(self):
        return self.var_equipe.get().strip() or "Équipe"

    def _lire_n(self):
        try:
            n = int(self.var_n.get())
        except (ValueError, tk.TclError):
            n = 1
        return max(1, min(30, n))

    def ajouter_commande(self, action):
        self.commandes.append((action, self._lire_n()))
        if self.var_direct.get():
            self.session.changer_nom(self._nom_equipe())
            self._charger_evenements(self.session.executer(self.commandes))
            self.ligne_prog = None
            self._maj_programme()
            self._lancer_lecture()
        else:
            self.remettre_au_depart()

    def annuler(self):
        if not self.commandes:
            return
        self.commandes.pop()
        if self.var_direct.get():
            self._rejouer_sans_animation()
        else:
            self.remettre_au_depart()

    def tout_effacer(self):
        self.commandes = []
        self.remettre_au_depart()

    def _rejouer_sans_animation(self):
        """Mode direct : après une annulation, on recalcule la position du robot sans animation."""
        self.arreter_lecture()
        self.session.reinitialiser(self._nom_equipe())
        evenements = self.session.executer(self.commandes) if self.commandes else []
        self._vider_lecture()
        self.evenements = evenements
        self.actions = compter_actions(evenements)
        for ev in evenements:
            self._noter_position(ev.etat)
        if evenements:
            self.etat = evenements[-1].etat
        self.var_explication.set("⌫ Dernière commande annulée : le robot est revenu en arrière.")
        self._rafraichir()

    def remettre_au_depart(self):
        """Le robot retourne au départ. Le programme est conservé (sauf en mode direct)."""
        self.arreter_lecture()
        if self.var_direct.get():
            self.commandes = []
        self.session.reinitialiser(self._nom_equipe())
        self._vider_lecture()
        self._rafraichir()

    def _vider_lecture(self):
        self.evenements = []
        self.a_afficher = []
        self.indice = 0
        self.deja_vus = set()
        self.etat = None
        self.etat_precedent = None
        self.trace = []
        self.actions = 0
        self.ligne_prog = None
        self.succes = False
        self.score_enregistre = False
        self.bouton_score.state(["disabled"])
        self.var_message.set(f"Objectif : atteindre le trésor. Minimum possible : {self.niveau.minimum} actions "
                             "(une action = un « avancer » ou un « tourner »).")

    # ------------------------------------------------------------------
    # Lecture de l'exécution
    # ------------------------------------------------------------------
    def _charger_evenements(self, evenements):
        self.evenements += evenements
        self.actions += compter_actions(evenements)
        mode = MODES_DETAIL.get(self.var_detail.get(), "premiere")
        liste = filtrer(evenements, mode, self.deja_vus)
        if self.var_direct.get():
            liste = [e for e in liste if e.genre != "fin"]
        self.a_afficher += liste

    def _preparer_batch(self):
        """Exécute tout le programme depuis le départ. Renvoie False s'il est vide."""
        if not self.commandes:
            self.var_message.set("Ajoute au moins une commande à ton programme !")
            return False
        self.remettre_au_depart()
        self._charger_evenements(self.session.executer(self.commandes))
        return True

    def basculer_lecture(self):
        if self.en_lecture:
            self.arreter_lecture()
            return
        if not self.var_direct.get() and self.indice >= len(self.a_afficher):
            if not self._preparer_batch():
                return
        self._lancer_lecture()

    def etape(self):
        self.arreter_lecture()
        if not self.var_direct.get() and self.indice >= len(self.a_afficher):
            if not self._preparer_batch():
                return
        if self.indice < len(self.a_afficher):
            self._montrer_suivant()
            if self.indice >= len(self.a_afficher):
                self._fin_lecture()

    def _lancer_lecture(self):
        if self.en_lecture:
            return
        self.en_lecture = True
        self.bouton_lecture.configure(text="⏸ Pause")
        self._boucle()

    def arreter_lecture(self):
        self.en_lecture = False
        self.bouton_lecture.configure(text="▶ Lecture")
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

    def _fin_lecture(self):
        self.arreter_lecture()
        if self.session.est_au_tresor():
            if not self.succes:
                self.succes = True
                self.var_message.set(f"🏆 Trésor atteint en {self.actions} actions et {len(self.commandes)} "
                                     f"commande(s) ! (minimum possible : {self.niveau.minimum} actions)")
                if not self.score_enregistre:
                    self.bouton_score.state(["!disabled"])
        elif self.a_afficher and not self.var_direct.get():
            self.var_message.set("Le robot n'est pas sur le trésor. Modifie ton programme et relance !")

    # ------------------------------------------------------------------
    # Affichage d'une étape
    # ------------------------------------------------------------------
    def _afficher(self, ev):
        self.etat_precedent = self.etat
        self.etat = ev.etat
        self._noter_position(ev.etat)

        lignes_prog = self.session.lignes(self.commandes)
        texte_ligne = ""
        if ev.fichier == PROGRAMME and ev.genre == "ligne" and 0 < ev.ligne <= len(lignes_prog):
            self.ligne_prog = ev.ligne
            texte_ligne = lignes_prog[ev.ligne - 1]

        self._maj_programme()
        self._maj_code(ev)
        self.var_explication.set(expliquer(ev, texte_ligne))
        self._maj_objet()
        self._dessiner(bloque=ev.bloque and ev.genre in ("retour", "ligne"))

    def _noter_position(self, etat):
        if etat is not None and etat["x"] is not None and etat["y"] is not None:
            case = (etat["x"], etat["y"])
            if not self.trace or self.trace[-1] != case:
                self.trace.append(case)

    def _rafraichir(self):
        self._maj_programme()
        self._maj_code(None)
        self._maj_objet()
        self._maj_scores()
        self._dessiner()

    def _ecrire(self, widget, lignes, numero_depart, ligne_courante):
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        en_doc = False
        for i, ligne in enumerate(lignes):
            prefixe = f"{numero_depart + i:>3} │ "
            widget.insert("end", prefixe + ligne + ("\n" if i < len(lignes) - 1 else ""))
            n = i + 1
            s = ligne.strip()
            est_doc = en_doc
            if '"""' in s:
                if s.startswith('"""') and s.count('"""') < 2:
                    en_doc = not en_doc
                elif not s.startswith('"""'):
                    en_doc = not en_doc
                est_doc = True
            if est_doc:
                widget.tag_add("doc", f"{n}.0", f"{n}.end")
            elif "#" in ligne:
                widget.tag_add("commentaire", f"{n}.{len(prefixe) + ligne.index('#')}", f"{n}.end")
            if ligne_courante is not None and numero_depart + i == ligne_courante:
                widget.tag_add("courante", f"{n}.0", f"{n}.end")
        widget.configure(state="disabled")

    def _maj_programme(self):
        self.session.changer_nom(self._nom_equipe())
        lignes = self.session.lignes(self.commandes)
        self._ecrire(self.texte_prog, lignes, 1, self.ligne_prog)

    def _bloc(self, chemin, premiere):
        cle = (chemin, premiere)
        if cle not in self.cache_blocs:
            lignes = linecache.getlines(chemin)
            bloc = inspect.getblock(lignes[premiere - 1:])
            self.cache_blocs[cle] = textwrap.dedent("".join(bloc)).splitlines()
        return self.cache_blocs[cle]

    def _maj_code(self, ev):
        if ev is None or ev.fichier == PROGRAMME:
            self.var_titre_code.set("(aucune méthode en cours : on est dans le programme principal)")
            self._ecrire(self.texte_code, [], 1, None)
            return
        self.var_titre_code.set(f"📄 {ev.fichier} — méthode {ev.qualname}()")
        self._ecrire(self.texte_code, self._bloc(ev.chemin, ev.premiere), ev.premiere, ev.ligne)

    def _maj_objet(self):
        e, p = self.etat, self.etat_precedent

        def change(cle):
            if e is not None and p is not None and e.get(cle) != p.get(cle):
                return "   ← modifié !"
            return ""

        if e is None:
            self.var_objet.set("robot = (pas encore créé)\n\nL'objet n'existe pas encore :\n"
                               "il sera fabriqué par la première ligne du programme.")
            return
        x = "?" if e["x"] is None else e["x"]
        y = "?" if e["y"] is None else e["y"]
        v = e["valeur"]
        orientation = "?" if v is None else f"{v}  ({NOMS[v]})"
        nom = "?" if e["nom"] is None else f'"{e["nom"]}"'
        self.var_objet.set(
            "robot  →  objet de la classe Robot\n"
            f"├ _nom          = {nom}{change('nom')}\n"
            f"├ _position     →  Position(_x = {x}, _y = {y}){change('x') or change('y')}\n"
            f"└ _orientation  →  Orientation(_valeur = {orientation}){change('valeur')}")

    # ------------------------------------------------------------------
    # Plateau
    # ------------------------------------------------------------------
    def _dessiner(self, bloque=False):
        c = self.canvas
        n = self.niveau
        t = min(LARGEUR_PLATEAU // n.largeur, HAUTEUR_PLATEAU // n.hauteur)
        ox = (LARGEUR_PLATEAU - t * n.largeur) // 2
        oy = (HAUTEUR_PLATEAU - t * n.hauteur) // 2
        c.delete("all")

        def centre(x, y):
            return ox + x * t + t / 2, oy + y * t + t / 2

        for i in range(n.largeur + 1):
            c.create_line(ox + i * t, oy, ox + i * t, oy + n.hauteur * t, fill="#dddddd")
        for j in range(n.hauteur + 1):
            c.create_line(ox, oy + j * t, ox + n.largeur * t, oy + j * t, fill="#dddddd")

        for (x, y) in n.murs:
            c.create_rectangle(ox + x * t, oy + y * t, ox + (x + 1) * t, oy + (y + 1) * t,
                               fill=COULEUR_MUR, outline="#2c2c32")

        # case de départ (pointillés) et trésor (losange)
        dx0, dy0 = n.depart
        c.create_rectangle(ox + dx0 * t + 3, oy + dy0 * t + 3, ox + (dx0 + 1) * t - 3, oy + (dy0 + 1) * t - 3,
                           outline="#888888", dash=(3, 3))
        tx, ty = centre(*n.tresor)
        r = t * 0.38
        c.create_polygon(tx, ty - r, tx + r, ty, tx, ty + r, tx - r, ty,
                         fill=COULEUR_TRESOR, outline="#b7950b", width=2)

        # chemin parcouru
        for (x, y) in self.trace:
            px, py = centre(x, y)
            c.create_oval(px - 4, py - 4, px + 4, py + 4, fill=COULEUR_TRACE, outline="")

        # le robot (ou son fantôme tant qu'il n'est pas créé)
        e = self.etat
        if e is None or e["x"] is None or e["y"] is None:
            gx, gy = centre(*n.depart)
            m = t * 0.3
            c.create_rectangle(gx - m, gy - m, gx + m, gy + m, outline=COULEUR_ROBOT, dash=(3, 3), width=2)
            c.create_text(gx, gy, text="?", font=("Helvetica", int(t * 0.4)), fill=COULEUR_ROBOT)
            return
        rx, ry = centre(e["x"], e["y"])
        m = t * 0.3
        couleur_bord = "#e74c3c" if bloque else "black"
        c.create_rectangle(rx - m, ry - m, rx + m, ry + m, fill=COULEUR_ROBOT, outline=couleur_bord,
                           width=4 if bloque else 2)
        if e["valeur"] is not None:
            dx, dy = DIRECTIONS[e["valeur"]]
            c.create_line(rx, ry, rx + dx * t * 0.42, ry + dy * t * 0.42, width=4, arrow=tk.LAST, fill="white")
        if bloque:
            c.create_text(rx, ry - t * 0.55, text="💥 bloqué !", fill="#e74c3c",
                          font=("Helvetica", 11, "bold"))

    # ------------------------------------------------------------------
    # Scores et fichiers
    # ------------------------------------------------------------------
    def enregistrer_score(self):
        if not self.succes or self.score_enregistre:
            return
        liste = self.scores.setdefault(self.niveau.nom, [])
        liste.append((self._nom_equipe(), self.actions, len(self.commandes)))
        liste.sort(key=lambda s: (s[1], s[2]))
        self.score_enregistre = True
        self.bouton_score.state(["disabled"])
        self._maj_scores()

    def _maj_scores(self):
        self.tableau.delete(*self.tableau.get_children())
        medailles = ["🥇", "🥈", "🥉"]
        for rang, (equipe, actions, commandes) in enumerate(self.scores.get(self.niveau.nom, [])[:8]):
            self.tableau.insert("", "end", values=(medailles[rang] if rang < 3 else str(rang + 1),
                                                   equipe, actions, commandes))

    def voir_fichier(self, nom):
        """Ouvre le fichier complet dans une fenêtre pour expliquer la classe en entier."""
        fenetre = tk.Toplevel(self)
        fenetre.title(nom)
        texte = tk.Text(fenetre, width=100, height=38, font=self.police_code, wrap="none")
        texte.pack(fill="both", expand=True)
        with open(os.path.join(DOSSIER, nom), encoding="utf-8") as f:
            texte.insert("1.0", f.read())
        texte.configure(state="disabled")


if __name__ == "__main__":
    Application().mainloop()

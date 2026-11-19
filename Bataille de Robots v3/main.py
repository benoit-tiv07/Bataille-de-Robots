import tkinter as tk
from tkinter import ttk, messagebox

from geometry import Position
from arme import ARMES_DISPONIBLES, creer_arme
from cartes import CARTES
from monde import Monde
from robots import RobotFou, RobotObstine

# ---------------------------------------------------------------------------
# RÉGLAGES FACILES À MODIFIER EN DIRECT AVEC LE PUBLIC
# ---------------------------------------------------------------------------
LARGEUR = 20            # nombre de cases en largeur (les cartes font 20 x 14)
HAUTEUR = 14            # nombre de cases en hauteur
TAILLE_CASE = 40        # taille d'une case en pixels
VITESSE_MS = 600        # délai entre le tour de deux robots (curseur modifiable)
NB_ROBOTS_DEPART = 0    # robots placés au lancement (0 = on les place à la main)
CARTE_DEPART = "Piliers"
MANCHES_SANS_TIR_MAX = 30   # sans aucun tir pendant ce nombre de manches : match nul
# ---------------------------------------------------------------------------

ORIENTATIONS_OBSTINE = ["Est", "Nord", "Ouest", "Sud"]
COULEUR_MUR = "#4a4a52"


class Application(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Bataille de robots")
        self.resizable(False, False)

        self.monde = Monde("Arène", HAUTEUR, LARGEUR)
        self.phase = "config"          # "config" -> "jeu" -> "fin"
        self.selection = None          # robot sélectionné (configuration)
        self.robot_actif = None        # robot qui vient de jouer
        self.en_marche = False         # mode automatique
        self.tirs = []
        self._mort_subite_annoncee = False
        self._job = None
        self._peinture = None          # "ajouter" / "effacer" pendant un glissé

        self._construire_interface()
        self.charger_carte(silencieux=True)
        if NB_ROBOTS_DEPART:
            self.monde.peuple(NB_ROBOTS_DEPART)
        self.log("🛠 Configure ta bataille : carte, murs, robots... "
                 "puis clique sur « Lancer la bataille ».")
        self._afficher_cadre()
        self.rafraichir()

    # ------------------------------------------------------------------
    # Construction de l'interface
    # ------------------------------------------------------------------
    def _construire_interface(self):
        self.canvas = tk.Canvas(self, width=LARGEUR * TAILLE_CASE,
                                height=HAUTEUR * TAILLE_CASE,
                                bg="white", highlightthickness=1,
                                highlightbackground="#999")
        self.canvas.grid(row=0, column=0, rowspan=2, padx=8, pady=8)
        self.canvas.bind("<Button-1>", self.clic)
        self.canvas.bind("<B1-Motion>", self.glisser)
        self.canvas.bind("<ButtonRelease-1>", self.relacher)

        self.panneau = ttk.Frame(self, padding=(0, 8, 8, 0))
        self.panneau.grid(row=0, column=1, sticky="n")
        self.cadre_config = ttk.Frame(self.panneau)
        self.cadre_jeu = ttk.Frame(self.panneau)
        self._construire_config(self.cadre_config)
        self._construire_jeu(self.cadre_jeu)

        journal = ttk.LabelFrame(self, text="Journal", padding=4)
        journal.grid(row=1, column=1, sticky="nsew", padx=(0, 8), pady=(0, 8))
        self.texte_log = tk.Text(journal, height=8, width=52, state="disabled",
                                 wrap="word")
        barre = ttk.Scrollbar(journal, command=self.texte_log.yview)
        self.texte_log.configure(yscrollcommand=barre.set)
        self.texte_log.pack(side="left", fill="both", expand=True)
        barre.pack(side="right", fill="y")

    def _construire_config(self, parent):
        # --- Carte
        carte = ttk.LabelFrame(parent, text="1. La carte", padding=6)
        carte.pack(fill="x", pady=(0, 5))
        self.var_carte = tk.StringVar(
            value=CARTE_DEPART if CARTE_DEPART in CARTES else list(CARTES)[0])
        combo = ttk.Combobox(carte, textvariable=self.var_carte, state="readonly",
                             values=list(CARTES))
        combo.grid(row=0, column=0, columnspan=2, sticky="ew", pady=2)
        combo.bind("<<ComboboxSelected>>", lambda e: self.charger_carte())
        ttk.Button(carte, text="🎲 Murs au hasard", command=self.murs_hasard
                   ).grid(row=1, column=0, sticky="ew", padx=2)
        ttk.Button(carte, text="Effacer les murs", command=self.effacer_murs
                   ).grid(row=1, column=1, sticky="ew", padx=2)
        carte.columnconfigure((0, 1), weight=1)

        # --- Mode de clic
        mode = ttk.LabelFrame(parent, text="Que fait un clic sur la grille ?", padding=6)
        mode.pack(fill="x", pady=5)
        self.var_mode = tk.StringVar(value="robot")
        ttk.Radiobutton(mode, text="Placer / sélectionner un robot",
                        variable=self.var_mode, value="robot").pack(anchor="w")
        ttk.Radiobutton(mode, text="Dessiner / effacer des murs (on peut glisser)",
                        variable=self.var_mode, value="mur").pack(anchor="w")

        # --- Nouveau robot
        nouv = ttk.LabelFrame(parent, text="2. Nouveau robot", padding=6)
        nouv.pack(fill="x", pady=5)
        ttk.Label(nouv, text="Nom :").grid(row=0, column=0, sticky="w")
        self.var_nom = tk.StringVar()
        ttk.Entry(nouv, textvariable=self.var_nom, width=18
                  ).grid(row=0, column=1, columnspan=2, sticky="ew")
        self.var_type = tk.StringVar(value="fou")
        ttk.Radiobutton(nouv, text="● Fou (150 PV)", variable=self.var_type,
                        value="fou").grid(row=1, column=0, columnspan=2, sticky="w")
        ttk.Radiobutton(nouv, text="■ Obstiné (100 PV)", variable=self.var_type,
                        value="obstine").grid(row=2, column=0, columnspan=2, sticky="w")
        ttk.Label(nouv, text="Arme :").grid(row=3, column=0, sticky="w")
        self.var_arme = tk.StringVar(value=list(ARMES_DISPONIBLES)[0])
        ttk.Combobox(nouv, textvariable=self.var_arme, state="readonly",
                     values=list(ARMES_DISPONIBLES), width=18
                     ).grid(row=3, column=1, columnspan=2, sticky="ew")
        ttk.Label(nouv, text="Direction (obstiné) :").grid(row=4, column=0, sticky="w")
        self.var_orientation = tk.StringVar(value=ORIENTATIONS_OBSTINE[0])
        ttk.Combobox(nouv, textvariable=self.var_orientation, state="readonly",
                     values=ORIENTATIONS_OBSTINE, width=8
                     ).grid(row=4, column=1, sticky="w")
        self.var_nb_peuple = tk.IntVar(value=4)
        ttk.Spinbox(nouv, from_=1, to=30, width=4, textvariable=self.var_nb_peuple
                    ).grid(row=5, column=0, sticky="e", pady=(6, 0))
        ttk.Button(nouv, text="Ajouter au hasard", command=self.peupler
                   ).grid(row=5, column=1, sticky="ew", padx=2, pady=(6, 0))
        ttk.Button(nouv, text="Tout effacer", command=self.tout_effacer
                   ).grid(row=5, column=2, sticky="ew", padx=2, pady=(6, 0))

        # --- Robot sélectionné
        sel = ttk.LabelFrame(parent, text="Robot sélectionné", padding=6)
        sel.pack(fill="x", pady=5)
        self.label_info = ttk.Label(sel, text="", justify="left", width=44)
        self.label_info.grid(row=0, column=0, columnspan=2, sticky="w")
        ttk.Button(sel, text="↺ Tourner (trigo)",
                   command=lambda: self.tourner(True)
                   ).grid(row=1, column=0, sticky="ew", padx=2, pady=2)
        ttk.Button(sel, text="↻ Tourner (anti-trigo)",
                   command=lambda: self.tourner(False)
                   ).grid(row=1, column=1, sticky="ew", padx=2, pady=2)
        self.var_arme_sel = tk.StringVar()
        self.combo_arme_sel = ttk.Combobox(sel, textvariable=self.var_arme_sel,
                                           state="readonly",
                                           values=list(ARMES_DISPONIBLES))
        self.combo_arme_sel.grid(row=2, column=0, sticky="ew", padx=2, pady=2)
        self.combo_arme_sel.bind("<<ComboboxSelected>>", self.changer_arme)
        ttk.Button(sel, text="Retirer ce robot", command=self.retirer_selection
                   ).grid(row=2, column=1, sticky="ew", padx=2, pady=2)
        sel.columnconfigure((0, 1), weight=1)

        # --- Lancement
        ttk.Button(parent, text="⚔  Lancer la bataille", command=self.lancer_bataille
                   ).pack(fill="x", pady=(8, 0), ipady=6)

    def _construire_jeu(self, parent):
        haut = ttk.LabelFrame(parent, text="Bataille", padding=6)
        haut.pack(fill="x", pady=(0, 5))
        self.label_manche = ttk.Label(haut, text="", font=("Arial", 12, "bold"))
        self.label_manche.grid(row=0, column=0, columnspan=2, sticky="w")
        self.label_acteur = ttk.Label(haut, text="", justify="left", width=46)
        self.label_acteur.grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 4))
        self.bouton_marche = ttk.Button(haut, text="▶ Automatique",
                                        command=self.basculer_marche)
        self.bouton_marche.grid(row=2, column=0, sticky="ew", padx=2)
        self.bouton_tour = ttk.Button(haut, text="⏭ Robot suivant",
                                      command=self.un_tour_manuel)
        self.bouton_tour.grid(row=2, column=1, sticky="ew", padx=2)
        self.var_vitesse = tk.IntVar(value=VITESSE_MS)
        tk.Scale(haut, from_=50, to=1500, orient="horizontal",
                 variable=self.var_vitesse, label="Délai entre deux robots (ms)"
                 ).grid(row=3, column=0, columnspan=2, sticky="ew", pady=4)
        haut.columnconfigure((0, 1), weight=1)

        classement = ttk.LabelFrame(parent, text="Les robots (ordre de passage)", padding=4)
        classement.pack(fill="x", pady=5)
        self.tableau = ttk.Treeview(classement, columns=("tour", "nom", "type", "pv", "arme"),
                                    show="headings", height=10)
        for col, titre, largeur in [("tour", "", 24), ("nom", "Nom", 90),
                                    ("type", "Type", 70), ("pv", "PV", 70),
                                    ("arme", "Arme", 100)]:
            self.tableau.heading(col, text=titre)
            self.tableau.column(col, width=largeur, anchor="center", stretch=False)
        self.tableau.pack(fill="x")

        bas = ttk.Frame(parent)
        bas.pack(fill="x", pady=(5, 0))
        ttk.Button(bas, text="🔁 Rejouer (mêmes robots)", command=self.rejouer
                   ).pack(side="left", expand=True, fill="x", padx=2)
        ttk.Button(bas, text="↩ Retour à la configuration", command=self.retour_config
                   ).pack(side="left", expand=True, fill="x", padx=2)

    def _afficher_cadre(self):
        self.cadre_config.pack_forget()
        self.cadre_jeu.pack_forget()
        if self.phase == "config":
            self.cadre_config.pack(fill="x")
        else:
            self.cadre_jeu.pack(fill="x")
        etat = ["!disabled"] if self.phase == "jeu" else ["disabled"]
        self.bouton_marche.state(etat)
        self.bouton_tour.state(etat)
        self.canvas.configure(cursor="hand2" if self.phase == "config" else "")

    # ------------------------------------------------------------------
    # Journal
    # ------------------------------------------------------------------
    def log(self, message):
        self.texte_log.configure(state="normal")
        self.texte_log.insert("end", message + "\n")
        self.texte_log.see("end")
        self.texte_log.configure(state="disabled")

    # ------------------------------------------------------------------
    # Phase 1 : configuration
    # ------------------------------------------------------------------
    def _case(self, event):
        x, y = event.x // TAILLE_CASE, event.y // TAILLE_CASE
        if 0 <= x < LARGEUR and 0 <= y < HAUTEUR:
            return x, y
        return None

    def clic(self, event):
        if self.phase != "config":
            return
        case = self._case(event)
        if case is None:
            return
        x, y = case
        if self.var_mode.get() == "mur":
            self._peinture = "effacer" if self.monde.est_mur(x, y) else "ajouter"
            self._peindre(x, y)
            return
        if self.monde.est_mur(x, y):
            return
        robot = self.monde.robot_en(x, y)
        if robot is not None:
            self.selection = robot
        else:
            self.ajouter_robot(x, y)
        self.rafraichir()

    def glisser(self, event):
        if self.phase == "config" and self._peinture:
            case = self._case(event)
            if case is not None:
                self._peindre(*case)

    def relacher(self, _event):
        self._peinture = None

    def _peindre(self, x, y):
        if self._peinture == "ajouter":
            self.monde.ajoute_mur(x, y)
        else:
            self.monde.enleve_mur(x, y)
        self.rafraichir()

    def charger_carte(self, silencieux=False):
        nom = self.var_carte.get()
        deplaces = self.monde.charger_carte(CARTES[nom])
        if not silencieux:
            self.log(f"🗺 Carte « {nom} » chargée."
                     + (f" {deplaces} robot(s) déplacé(s) hors des murs." if deplaces else ""))
        self.rafraichir()

    def murs_hasard(self):
        self.monde.murs_aleatoires()
        self.log("🎲 Murs placés au hasard.")
        self.rafraichir()

    def effacer_murs(self):
        self.monde.effacer_murs()
        self.log("Tous les murs sont effacés.")
        self.rafraichir()

    def ajouter_robot(self, x, y):
        nom = self.var_nom.get().strip() or f"Robot{self.monde.prochain_numero()}"
        arme = creer_arme(self.var_arme.get())
        if self.var_type.get() == "fou":
            robot = RobotFou(self.monde, nom, Position(x, y), [arme])
        else:
            o = ORIENTATIONS_OBSTINE.index(self.var_orientation.get())
            robot = RobotObstine(self.monde, nom, Position(x, y), o, [arme])
        self.selection = robot
        self.var_nom.set("")
        self.log(f"➕ {nom} rejoint l'arène avec : {arme}")

    def peupler(self):
        n = self.var_nb_peuple.get()
        self.monde.peuple(n)
        self.log(f"➕ {n} robots ajoutés au hasard.")
        self.rafraichir()

    def tout_effacer(self):
        self.monde.nettoyer()
        self.selection = None
        self.log("🗑 Plus aucun robot dans l'arène.")
        self.rafraichir()

    def tourner(self, trigo):
        r = self.selection
        if isinstance(r, RobotObstine):
            if trigo:
                r.tourner_sens_trigo()
            else:
                r.tourner_sens_anti_trigo()
            self.rafraichir()
        elif r is not None:
            self.log("Un robot fou choisit sa direction tout seul : impossible de le diriger !")

    def changer_arme(self, _event=None):
        if self.selection is not None:
            arme = creer_arme(self.var_arme_sel.get())
            self.selection.equiper(arme)
            self.log(f"🔫 {self.selection.get_nom()} s'équipe : {arme}")
            self.rafraichir()

    def retirer_selection(self):
        if self.selection is not None:
            self.monde.enleve(self.selection)
            self.log(f"➖ {self.selection.get_nom()} quitte l'arène.")
            self.selection = None
            self.rafraichir()

    # ------------------------------------------------------------------
    # Passage configuration <-> jeu
    # ------------------------------------------------------------------
    def lancer_bataille(self):
        if len(self.monde.get_vivants()) < 2:
            messagebox.showinfo("Bataille de robots",
                                "Il faut au moins deux robots pour se battre !")
            return
        self.arreter()
        for r in self.monde.get_robots():
            r.memoriser_depart()
        self.monde.active_robots()
        self.monde.demarrer_partie()
        self._mort_subite_annoncee = False
        self.selection = None
        self.robot_actif = None
        self.tirs = []
        self.phase = "jeu"
        self._afficher_cadre()
        self.log("⚔ La bataille commence ! Les robots jouent un par un.")
        self.rafraichir()

    def retour_config(self):
        self.arreter()
        self.monde.retour_au_depart()
        self.phase = "config"
        self.robot_actif = None
        self.tirs = []
        self._afficher_cadre()
        self.log("↩ Retour à la configuration : les robots sont revenus à leur place.")
        self.rafraichir()

    def rejouer(self):
        self.retour_config()
        self.lancer_bataille()

    # ------------------------------------------------------------------
    # Phase 2 : la bataille, un robot à la fois
    # ------------------------------------------------------------------
    def basculer_marche(self):
        if self.phase != "jeu":
            return
        if self.en_marche:
            self.arreter()
        else:
            self.en_marche = True
            self.bouton_marche.configure(text="⏸ Pause")
            self.boucle()

    def arreter(self):
        self.en_marche = False
        self.bouton_marche.configure(text="▶ Automatique")
        if self._job is not None:
            self.after_cancel(self._job)
            self._job = None

    def boucle(self):
        if not self.en_marche:
            return
        self.un_tour()
        if self.en_marche:
            self._job = self.after(self.var_vitesse.get(), self.boucle)

    def un_tour_manuel(self):
        if self.phase == "jeu" and not self.en_marche:
            self.un_tour()

    def un_tour(self):
        """Fait jouer UN robot : il choisit son mouvement, puis il tire si possible."""
        resultat = self.monde.jouer_tour()
        if resultat is None:
            self._fin("Plus personne ne peut jouer : match nul.")
            return
        robot = resultat.robot
        self.robot_actif = robot
        self.tirs = []
        self.log(f"▶ Manche {self.monde.get_manche()} — {robot.get_nom()} {resultat.action}")
        if resultat.cible is not None:
            cible = resultat.cible
            arme = robot.get_arme()
            self.tirs = [(resultat.depart, resultat.arrivee)]
            self.log(f"     💥 {arme.get_nom()} : touche {cible.get_nom()} "
                     f"(-{arme.get_puissance()} PV → {cible.get_points_de_vie()} PV)")
            if not cible.vivant():
                self.log(f"     💀 {cible.get_nom()} est éliminé !")
        if self.monde.est_mort_subite() and not self._mort_subite_annoncee:
            self._mort_subite_annoncee = True
            self.log("⚠ MORT SUBITE : plus personne ne fuit, tout le monde fonce !")
        self.rafraichir()
        self._verifier_fin()

    def _verifier_fin(self):
        vivants = self.monde.get_vivants()
        if len(vivants) <= 1:
            if vivants:
                self._fin(f"🏆 {vivants[0].get_nom()} remporte la bataille !")
            else:
                self._fin("Match nul : tous les robots sont éliminés.")
        elif self.monde.get_tours_sans_tir() > MANCHES_SANS_TIR_MAX * len(vivants):
            self._fin("Personne ne se touche plus depuis longtemps : match nul.")

    def _fin(self, message):
        self.arreter()
        self.phase = "fin"
        self._afficher_cadre()
        self.log(message)
        self.rafraichir()
        messagebox.showinfo("Fin de la bataille", message)

    # ------------------------------------------------------------------
    # Affichage
    # ------------------------------------------------------------------
    def rafraichir(self):
        self.dessiner()
        if self.phase == "config":
            self._maj_info()
        else:
            self._maj_jeu()

    def _maj_info(self):
        r = self.selection
        if r is not None and r not in self.monde.get_robots():
            self.selection = r = None
        if r is None:
            self.label_info.configure(text="Clique sur un robot pour le sélectionner.")
            return
        genre = "Fou" if isinstance(r, RobotFou) else "Obstiné"
        self.label_info.configure(
            text=(f"{r.get_nom()} — robot {genre}\n"
                  f"PV : {r.get_points_de_vie()}/{r.get_points_de_vie_max()}\n"
                  f"Arme : {r.get_arme()}\n"
                  f"Direction : {r.get_orientation().nom()}"))
        self.var_arme_sel.set(r.get_arme().get_nom())

    def _maj_jeu(self):
        vivants = len(self.monde.get_vivants())
        self.label_manche.configure(
            text=f"Manche {self.monde.get_manche()} — {vivants} robot(s) en vie")
        r = self.robot_actif
        if r is None:
            self.label_acteur.configure(text="Prêt ! Le premier robot va jouer.")
        else:
            self.label_acteur.configure(
                text=f"Vient de jouer : {r.get_nom()}\n{r.get_arme()}")
        self.tableau.delete(*self.tableau.get_children())
        for i, r in enumerate(self.monde.get_robots()):
            genre = "Fou" if isinstance(r, RobotFou) else "Obstiné"
            pv = (f"{r.get_points_de_vie()}/{r.get_points_de_vie_max()}"
                  if r.vivant() else "💀")
            marque = "▶" if r is self.robot_actif else ""
            tag = f"r{i}"
            self.tableau.tag_configure(tag, foreground=r.get_couleur())
            self.tableau.insert("", "end", tags=(tag,),
                                values=(marque, r.get_nom(), genre, pv,
                                        r.get_arme().get_nom()))

    def dessiner(self):
        c = self.canvas
        t = TAILLE_CASE
        c.delete("all")

        # grille
        for i in range(LARGEUR + 1):
            c.create_line(i * t, 0, i * t, HAUTEUR * t, fill="#e6e6e6")
        for j in range(HAUTEUR + 1):
            c.create_line(0, j * t, LARGEUR * t, j * t, fill="#e6e6e6")

        # murs
        for (x, y) in self.monde.get_murs():
            c.create_rectangle(x * t, y * t, (x + 1) * t, (y + 1) * t,
                               fill=COULEUR_MUR, outline="#2c2c32")
            c.create_line(x * t + 3, y * t + 3, (x + 1) * t - 3, y * t + 3,
                          fill="#6b6b75", width=2)

        for r in self.monde.get_robots():
            p = r.get_position()
            x0, y0 = p.get_x() * t, p.get_y() * t
            cx, cy = x0 + t / 2, y0 + t / 2

            if not r.vivant():
                c.create_text(cx, cy, text="✖", fill="#aaaaaa",
                              font=("Arial", int(t * 0.5)))
                continue

            if r is self.selection and self.phase == "config":
                c.create_rectangle(x0 + 1, y0 + 1, x0 + t - 1, y0 + t - 1,
                                   outline="#f1c40f", width=3)
            if r is self.robot_actif and self.phase != "config":
                c.create_rectangle(x0 + 1, y0 + 1, x0 + t - 1, y0 + t - 1,
                                   outline="#2980b9", width=4)

            m = t * 0.18
            if isinstance(r, RobotFou):
                c.create_oval(x0 + m, y0 + m, x0 + t - m, y0 + t - m,
                              fill=r.get_couleur(), outline="black")
            else:
                c.create_rectangle(x0 + m, y0 + m, x0 + t - m, y0 + t - m,
                                   fill=r.get_couleur(), outline="black")

            # flèche d'orientation
            dx, dy = r.get_orientation().vecteur()
            c.create_line(cx, cy, cx + dx * t * 0.4, cy + dy * t * 0.4,
                          width=3, arrow=tk.LAST, fill="black")

            # barre de points de vie
            ratio = r.get_points_de_vie() / r.get_points_de_vie_max()
            couleur_pv = "#2ecc71" if ratio > 0.5 else "#f39c12" if ratio > 0.25 else "#e74c3c"
            c.create_rectangle(x0 + 3, y0 + 2, x0 + t - 3, y0 + 6, fill="#cccccc", outline="")
            c.create_rectangle(x0 + 3, y0 + 2, x0 + 3 + (t - 6) * ratio, y0 + 6,
                               fill=couleur_pv, outline="")

            # nom
            c.create_text(cx, y0 + t - 6, text=r.get_nom()[:8],
                          font=("Arial", max(7, t // 6)))

        # tir du dernier robot
        for (ax, ay), (bx, by) in self.tirs:
            c.create_line((ax + .5) * t, (ay + .5) * t, (bx + .5) * t, (by + .5) * t,
                          fill="#e74c3c", width=3, dash=(4, 2))


if __name__ == "__main__":
    Application().mainloop()

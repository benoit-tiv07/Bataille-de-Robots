import tkinter as tk
from tkinter import ttk, messagebox

from geometry import Position
from arme import ARMES_DISPONIBLES, creer_arme
from monde import Monde
from robots import RobotFou, RobotObstine

# ---------------------------------------------------------------------------
# RÉGLAGES FACILES À MODIFIER EN DIRECT AVEC LE PUBLIC
# ---------------------------------------------------------------------------
LARGEUR = 20           # nombre de cases en largeur
HAUTEUR = 14           # nombre de cases en hauteur
TAILLE_CASE = 40       # taille d'une case en pixels
VITESSE_MS = 400       # délai entre deux pas (modifiable avec le curseur)
NB_ROBOTS_DEPART = 6   # robots placés au lancement
# ---------------------------------------------------------------------------

ORIENTATIONS_OBSTINE = ["Est", "Nord", "Ouest", "Sud"]


class Application(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Bataille de robots")
        self.resizable(False, False)

        self.monde = Monde("Arène", HAUTEUR, LARGEUR)
        self.selection = None
        self.en_marche = False
        self.tirs = []
        self._job = None

        self._construire_interface()
        self.monde.peuple(NB_ROBOTS_DEPART)
        self.monde.active_robots()
        self.log("Clique sur une case vide pour y placer un robot, "
                 "sur un robot pour le sélectionner.")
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

        panneau = ttk.Frame(self, padding=(0, 8, 8, 0))
        panneau.grid(row=0, column=1, sticky="n")

        # --- Commandes de la partie
        cmd = ttk.LabelFrame(panneau, text="Partie", padding=6)
        cmd.pack(fill="x", pady=(0, 6))
        self.bouton_marche = ttk.Button(cmd, text="▶ Démarrer",
                                        command=self.basculer_marche)
        self.bouton_marche.grid(row=0, column=0, padx=2, sticky="ew")
        ttk.Button(cmd, text="⏭ Un pas", command=self.un_pas_manuel
                   ).grid(row=0, column=1, padx=2, sticky="ew")
        ttk.Button(cmd, text="🗑 Tout effacer", command=self.tout_effacer
                   ).grid(row=0, column=2, padx=2, sticky="ew")

        self.var_vitesse = tk.IntVar(value=VITESSE_MS)
        tk.Scale(cmd, from_=50, to=1000, orient="horizontal",
                 variable=self.var_vitesse, label="Délai entre deux pas (ms)"
                 ).grid(row=1, column=0, columnspan=3, sticky="ew", pady=4)

        self.var_nb_peuple = tk.IntVar(value=4)
        ttk.Spinbox(cmd, from_=1, to=30, width=4, textvariable=self.var_nb_peuple
                    ).grid(row=2, column=0, sticky="e", padx=2)
        ttk.Button(cmd, text="Ajouter au hasard", command=self.peupler
                   ).grid(row=2, column=1, columnspan=2, sticky="ew", padx=2)

        # --- Nouveau robot
        nouv = ttk.LabelFrame(panneau, text="Nouveau robot (clic sur la grille)",
                              padding=6)
        nouv.pack(fill="x", pady=6)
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
                     values=self._liste_armes(), width=18
                     ).grid(row=3, column=1, columnspan=2, sticky="ew")

        ttk.Label(nouv, text="Direction (obstiné) :").grid(row=4, column=0, sticky="w")
        self.var_orientation = tk.StringVar(value=ORIENTATIONS_OBSTINE[0])
        ttk.Combobox(nouv, textvariable=self.var_orientation, state="readonly",
                     values=ORIENTATIONS_OBSTINE, width=8
                     ).grid(row=4, column=1, sticky="w")

        # --- Robot sélectionné
        sel = ttk.LabelFrame(panneau, text="Robot sélectionné", padding=6)
        sel.pack(fill="x", pady=6)
        self.label_info = ttk.Label(sel, text="", justify="left", width=40)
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
                                           values=self._liste_armes())
        self.combo_arme_sel.grid(row=2, column=0, sticky="ew", padx=2, pady=2)
        self.combo_arme_sel.bind("<<ComboboxSelected>>", self.changer_arme)
        ttk.Button(sel, text="Retirer ce robot", command=self.retirer_selection
                   ).grid(row=2, column=1, sticky="ew", padx=2, pady=2)

        # --- Journal des combats
        journal = ttk.LabelFrame(self, text="Journal", padding=4)
        journal.grid(row=1, column=1, sticky="nsew", padx=(0, 8), pady=(0, 8))
        self.texte_log = tk.Text(journal, height=9, width=48, state="disabled",
                                 wrap="word")
        barre = ttk.Scrollbar(journal, command=self.texte_log.yview)
        self.texte_log.configure(yscrollcommand=barre.set)
        self.texte_log.pack(side="left", fill="both", expand=True)
        barre.pack(side="right", fill="y")

    @staticmethod
    def _liste_armes():
        return list(ARMES_DISPONIBLES)

    # ------------------------------------------------------------------
    # Journal
    # ------------------------------------------------------------------
    def log(self, message):
        self.texte_log.configure(state="normal")
        self.texte_log.insert("end", message + "\n")
        self.texte_log.see("end")
        self.texte_log.configure(state="disabled")

    # ------------------------------------------------------------------
    # Actions de l'utilisateur
    # ------------------------------------------------------------------
    def clic(self, event):
        x, y = event.x // TAILLE_CASE, event.y // TAILLE_CASE
        if not (0 <= x < LARGEUR and 0 <= y < HAUTEUR):
            return
        robot = self.monde.robot_en(x, y)
        if robot is not None:
            self.selection = robot
        else:
            self.ajouter_robot(x, y)
        self.rafraichir()

    def ajouter_robot(self, x, y):
        nom = self.var_nom.get().strip() or f"Robot{self.monde.prochain_numero()}"
        arme = creer_arme(self.var_arme.get())
        if self.var_type.get() == "fou":
            robot = RobotFou(self.monde, nom, Position(x, y), [arme])
        else:
            o = ORIENTATIONS_OBSTINE.index(self.var_orientation.get())
            robot = RobotObstine(self.monde, nom, Position(x, y), o, [arme])
        robot.start()
        self.selection = robot
        self.var_nom.set("")
        self.log(f"➕ {nom} rejoint l'arène avec : {arme}")

    def peupler(self):
        self.monde.peuple(self.var_nb_peuple.get())
        self.monde.active_robots()
        self.log(f"➕ {self.var_nb_peuple.get()} robots ajoutés au hasard.")
        self.rafraichir()

    def tout_effacer(self):
        self.arreter()
        self.monde.nettoyer()
        self.selection = None
        self.tirs = []
        self.log("🗑 L'arène est vide.")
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
            self.log("Un robot fou choisit sa direction au hasard : impossible de le diriger !")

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
    # Déroulement de la partie
    # ------------------------------------------------------------------
    def basculer_marche(self):
        if self.en_marche:
            self.arreter()
            return
        if len(self.monde.get_vivants()) < 2:
            messagebox.showinfo("Bataille de robots",
                                "Il faut au moins deux robots vivants pour se battre !")
            return
        self.en_marche = True
        self.bouton_marche.configure(text="⏸ Pause")
        self.boucle()

    def arreter(self):
        self.en_marche = False
        self.bouton_marche.configure(text="▶ Démarrer")
        if self._job is not None:
            self.after_cancel(self._job)
            self._job = None

    def boucle(self):
        if not self.en_marche:
            return
        self.un_pas()
        if self.en_marche:
            self._job = self.after(self.var_vitesse.get(), self.boucle)

    def un_pas_manuel(self):
        if not self.en_marche:
            self.un_pas()

    def un_pas(self):
        evenements = self.monde.tour()
        self.tirs = [(depart, arrivee) for _, _, depart, arrivee in evenements]
        for attaquant, cible, _, _ in evenements:
            arme = attaquant.get_arme()
            self.log(f"💥 {attaquant.get_nom()} touche {cible.get_nom()} "
                     f"({arme.get_nom()}, -{arme.get_puissance()} PV) "
                     f"→ {cible.get_points_de_vie()} PV")
            if not cible.vivant():
                self.log(f"💀 {cible.get_nom()} est éliminé !")
        self.rafraichir()
        self._verifier_fin()

    def _verifier_fin(self):
        vivants = self.monde.get_vivants()
        if self.monde.nb_robots() >= 2 and len(vivants) <= 1:
            self.arreter()
            if vivants:
                message = f"🏆 {vivants[0].get_nom()} remporte la bataille !"
            else:
                message = "Match nul : tous les robots sont éliminés."
            self.log(message)
            messagebox.showinfo("Fin de la bataille", message)

    # ------------------------------------------------------------------
    # Affichage
    # ------------------------------------------------------------------
    def rafraichir(self):
        self.dessiner()
        self._maj_info()

    def _maj_info(self):
        r = self.selection
        if r is not None and r not in self.monde.get_robots():
            self.selection = r = None
        if r is None:
            self.label_info.configure(text="Clique sur un robot pour le sélectionner.")
            return
        genre = "Fou" if isinstance(r, RobotFou) else "Obstiné"
        etat = (f"PV : {r.get_points_de_vie()}/{r.get_points_de_vie_max()}"
                if r.vivant() else "ÉLIMINÉ")
        self.label_info.configure(
            text=(f"{r.get_nom()} — robot {genre}\n{etat}\n"
                  f"Arme : {r.get_arme()}\n"
                  f"Direction : {r.get_orientation().nom()}"))
        self.var_arme_sel.set(r.get_arme().get_nom())

    def dessiner(self):
        c = self.canvas
        t = TAILLE_CASE
        c.delete("all")

        # grille
        for i in range(LARGEUR + 1):
            c.create_line(i * t, 0, i * t, HAUTEUR * t, fill="#e6e6e6")
        for j in range(HAUTEUR + 1):
            c.create_line(0, j * t, LARGEUR * t, j * t, fill="#e6e6e6")

        for r in self.monde.get_robots():
            p = r.get_position()
            x0, y0 = p.get_x() * t, p.get_y() * t
            cx, cy = x0 + t / 2, y0 + t / 2

            if not r.vivant():
                c.create_text(cx, cy, text="✖", fill="#aaaaaa",
                              font=("Arial", int(t * 0.5)))
                continue

            if r is self.selection:
                c.create_rectangle(x0 + 1, y0 + 1, x0 + t - 1, y0 + t - 1,
                                   outline="#f1c40f", width=3)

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

        # tirs du dernier pas
        for (ax, ay), (bx, by) in self.tirs:
            c.create_line((ax + .5) * t, (ay + .5) * t, (bx + .5) * t, (by + .5) * t,
                          fill="#e74c3c", width=3, dash=(4, 2))


if __name__ == "__main__":
    Application().mainloop()

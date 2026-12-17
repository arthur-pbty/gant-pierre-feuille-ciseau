# Pierre, feuille, ciseau contre l'ordinateur, dans le navigateur : http://127.0.0.1:5052
# Lancer d'abord monitor.py dans un autre terminal, puis : python jeu.py
import json
import logging
import os
import random
import socket
import threading
import time
import webbrowser
from statistics import median

from flask import Flask, Response, jsonify, send_from_directory

from pierre_feuille_ciseau import DOSSIER, GESTES, doigts, modele, reconnaitre
from smart_glove import GloveClient

PORT = 5052
WEB = os.path.join(DOSSIER, "smart_glove", "web")       # la main 3D et le style du moniteur
BAT = {"PIERRE": "FEUILLE", "FEUILLE": "CISEAU", "CISEAU": "PIERRE"}    # BAT[x] : le geste qui bat x
POING = 0.7             # flexion moyenne au-dessus de laquelle la main est un poing
MESURES_POING = 12      # poing tenu aussi longtemps (0,5 s) : la manche commence
BATTEMENT = 0.6         # secondes entre 1, 2, 3 et JOUE
MARGE = 0.35            # on accepte un geste commence un peu avant JOUE
OUVERTURE = 0.15        # l'index et le majeur se sont ouverts d'autant : le geste commence
RAPPORT_CISEAU = 0.55   # annulaire et auriculaire s'ouvrent nettement moins : ciseau
DELAI_PIERRE = 0.6      # toujours ferme aussi longtemps apres JOUE : pierre
VERROU = 0.16           # ton geste est fige aussi vite apres le debut ; l'ordinateur ne montre son coup qu'ensuite
VERROU_MAX = 0.5        # limite pour un geste lent, pas encore reconnaissable
SURVEILLANCE = 1.2      # secondes pendant lesquelles on signale un geste change apres coup
MESURES_SIGNE = 5       # doigt d'honneur, pistolet ou rock tenu aussi longtemps (0,2 s) : animation
DUREES = {"explosion": 5.0, "contre": 5.8, "pistolet": 3.2, "rock": 8.0}     # secondes
PAUSE = 2.8             # secondes d'affichage du resultat


def signe(main):
    """Reconnait "honneur" (majeur seul), "pistolet" (index seul), "rock" (index et auriculaire), ou None."""
    index, majeur, annulaire, auriculaire = main
    if majeur < 0.4 and index - majeur > 0.45 and annulaire - majeur > 0.25 and auriculaire - majeur > 0.35:
        return "honneur"        # l'annulaire peut se relever un peu : il suit souvent le majeur
    if index < 0.4 and majeur - index > 0.4 and annulaire - index > 0.4 and auriculaire - index > 0.4:
        return "pistolet"
    if index < 0.4 and auriculaire < 0.45 and majeur - max(index, auriculaire) > 0.35 and annulaire - max(index, auriculaire) > 0.2:
        return "rock"           # l'annulaire suit un peu l'auriculaire : on lui en demande moins
    return None


class Partie:
    """Les regles du jeu. mesure() recoit chaque mesure du gant ; vue() donne l'etat a afficher."""

    def __init__(self, modeles):
        self.modeles = modeles
        self.mode = "triche"
        self.main = [0.0] * 4
        self.remise_a_zero()

    def remise_a_zero(self):
        self.score = {"toi": 0, "ordi": 0, "egalite": 0}
        self.devines = self.manches = self.honneurs = self.tirs = self.rocks = 0
        self.signe, self.tenu = None, 0                      # signe en cours et mesures de suite
        self.effet, self.numero = None, getattr(self, "numero", 0)      # animation, et son numero d'ordre
        self.attendre()

    def attendre(self):
        self.phase, self.debut, self.temps = "attente", None, 0
        self.ordi = self.vrai = self.devine = self.gagnant = self.avance = None
        self.message = self.note = ""
        self.poings, self.suite = [], []

    def terminer(self, heure, message="", gagnant=None):
        self.phase, self.debut = "resultat", heure
        self.message, self.gagnant = message, gagnant

    def mesure(self, state):
        self.main = main = doigts(state)
        heure = state["time"]
        vu = signe(main)
        self.tenu = self.tenu + 1 if vu == self.signe else 1
        self.signe = vu
        if vu and self.tenu == MESURES_SIGNE and (self.phase != "effet" or vu == self.effet == "pistolet"):
            self.lancer(vu, heure)
        getattr(self, "phase_" + self.phase)(main, heure)

    def phase_attente(self, main, heure):
        ferme = min(main) > POING - 0.1 and sum(main) / 4 > POING
        self.poings = self.poings + [main] if ferme else []
        if len(self.poings) >= MESURES_POING:
            self.phase, self.debut, self.temps = "compte", heure, 1
            self.choix = random.choice(list(GESTES))         # ne sert qu'en mode honnete

    def phase_compte(self, main, heure):
        ecoule = heure - self.debut
        self.temps = min(4, int(ecoule / BATTEMENT) + 1)     # 1, 2, 3, puis 4 = JOUE
        joue = 3 * BATTEMENT
        poing = [median(c) for c in zip(*self.poings)]
        ouverture = [p - m for p, m in zip(poing, main)]
        avant, arriere = (ouverture[0] + ouverture[1]) / 2, (ouverture[2] + ouverture[3]) / 2
        if max(avant, arriere) > OUVERTURE:
            if ecoule < joue - MARGE:
                self.terminer(heure, "Trop tôt ! Attends « JOUE ».")
            elif avant > OUVERTURE:
                self.prevoir("CISEAU" if arriere < RAPPORT_CISEAU * avant else "FEUILLE", heure)
        elif ecoule > joue + DELAI_PIERRE:
            self.prevoir("PIERRE", heure)
        elif ecoule < joue - MARGE:
            self.poings = (self.poings + [main])[-MESURES_POING:]

    def prevoir(self, geste, heure):
        self.devine, self.debut, self.phase, self.temps = geste, heure, "prevu", 4
        self.ordi = BAT[geste] if self.mode == "triche" else self.choix
        self.suite = []
        if geste == "PIERRE":                                # toujours ferme a la fin du delai : c'est pierre, point
            self.compter("PIERRE", heure)

    def phase_prevu(self, main, heure):
        """La main s'est ouverte : on fige le geste des qu'il est reconnaissable."""
        self.suite.append((heure, main))
        ecoule = heure - self.debut
        if ecoule < VERROU:
            return
        vrai = reconnaitre(main, self.modeles)
        if vrai in ("?", "PIERRE") and ecoule < VERROU_MAX:  # geste lent, pas encore fini
            return
        if vrai == "?":
            return self.terminer(heure, "Geste pas clair, manche annulée.")
        if vrai == "PIERRE":                                 # main ouverte puis refermee : le geste commence compte
            vrai, self.note = self.devine, "Main refermée après coup : c'est ton premier geste qui compte."
        elif vrai == self.devine:                            # quand la main a-t-elle atteint sa position finale ?
            fini = next(h for h, m in self.suite if max(abs(a - b) for a, b in zip(m, main)) <= 0.1)
            self.avance = round(fini - self.debut, 2)
        self.compter(vrai, heure)

    def compter(self, vrai, heure):
        self.vrai = vrai
        self.manches += 1
        self.devines += vrai == self.devine
        gagnant = "egalite" if vrai == self.ordi else "ordi" if BAT[vrai] == self.ordi else "toi"
        self.score[gagnant] += 1
        self.suite = []
        self.terminer(heure, gagnant=gagnant)

    def phase_resultat(self, main, heure):
        ecoule = heure - self.debut
        if self.vrai and not self.note and ecoule < SURVEILLANCE:    # le score est deja fixe : on le signale seulement
            geste = reconnaitre(main, self.modeles)
            self.suite = self.suite + [geste] if geste not in ("?", self.vrai) else []
            if len(self.suite) >= 5:
                self.note = "Geste changé après coup : %s compte quand même." % self.vrai.lower()
        if ecoule > PAUSE:
            self.attendre()

    def lancer(self, vu, heure):
        self.attendre()
        if vu == "honneur":
            self.honneurs += 1
            self.effet = "contre" if self.mode == "triche" else "explosion"
        else:
            self.tirs += vu == "pistolet"
            self.rocks += vu == "rock"
            self.effet = vu
        self.phase, self.debut, self.numero = "effet", heure, self.numero + 1

    def phase_effet(self, main, heure):
        if heure - self.debut > DUREES[self.effet]:
            self.attendre()

    def vue(self):
        # Le coup de l'ordinateur n'est envoye a la page qu'une fois ton geste compte : rien a voir avant.
        montre = self.phase == "resultat" and self.vrai is not None
        return {"phase": self.phase, "temps": self.temps, "main": self.main, "ordi": self.ordi if montre else None, "vrai": self.vrai,
                "devine": self.devine if montre else None, "gagnant": self.gagnant, "avance": self.avance, "message": self.message, "note": self.note,
                "mode": self.mode, "score": self.score, "devines": self.devines, "honneurs": self.honneurs,
                "tirs": self.tirs, "rocks": self.rocks, "effet": self.effet, "numero": self.numero, "manches": self.manches}


def lire_gant(partie, etat, verrou):
    gant = GloveClient()
    while True:
        try:
            state = gant.read(timeout=1.5)
        except TimeoutError:
            with verrou:
                etat["connecte"] = False
                partie.attendre()
            continue
        with verrou:
            etat["connecte"] = True
            etat["gant"] = {k: state[k] for k in ("quaternion", "rate", "flex") if k in state}
            partie.mesure(state)


def creer_app(partie, etat, verrou):
    app = Flask(__name__, static_folder=None)
    logging.getLogger("werkzeug").setLevel(logging.WARNING)

    def vue():
        with verrou:
            return json.dumps({"connecte": etat["connecte"], "gant": etat["gant"], **partie.vue()})

    @app.route("/")
    def page():
        return send_from_directory(DOSSIER, "jeu.html")

    @app.route("/web/<path:nom>")
    def web(nom):
        return send_from_directory(WEB, nom)

    @app.route("/flux")
    def flux():
        def evenements():
            while True:
                yield "data: %s\n\n" % vue()
                time.sleep(1 / 30)
        return Response(evenements(), mimetype="text/event-stream", headers={"Cache-Control": "no-cache"})

    @app.route("/mode/<nom>", methods=["POST"])
    def mode(nom):
        if nom not in ("triche", "honnete"):
            return jsonify(ok=False), 404
        with verrou:
            partie.mode = nom
            partie.remise_a_zero()
        return jsonify(ok=True)

    @app.route("/zero", methods=["POST"])
    def zero():
        with verrou:
            partie.remise_a_zero()
        return jsonify(ok=True)

    return app


def main():
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", PORT)) == 0:
            print("Le jeu tourne deja dans une autre fenetre : http://127.0.0.1:%d" % PORT)
            return
    manquants = [f for f in GESTES.values() if not os.path.exists(os.path.join(DOSSIER, f))]
    if manquants:
        print("Il manque les enregistrements : " + ", ".join(manquants))
        return
    partie = Partie({nom: modele(f) for nom, f in GESTES.items()})
    etat, verrou = {"connecte": False, "gant": None}, threading.Lock()
    threading.Thread(target=lire_gant, args=(partie, etat, verrou), daemon=True).start()
    adresse = "http://127.0.0.1:%d" % PORT
    print("Jeu : %s   (Ctrl + C pour arreter)" % adresse)
    threading.Timer(1.0, webbrowser.open, [adresse]).start()
    creer_app(partie, etat, verrou).run(host="127.0.0.1", port=PORT, threaded=True)


if __name__ == "__main__":
    main()

# Reconnait en direct pierre, feuille ou ciseau avec le gant.
# Lancer d'abord monitor.py dans un autre terminal, puis : python pierre_feuille_ciseau.py
import math
import os
from statistics import median

from smart_glove import GloveClient, load_recording

DOSSIER = os.path.dirname(os.path.abspath(__file__))
DOIGTS = ["index", "middle", "ring", "little"]
GESTES = {"PIERRE": "pierre.jsonl", "FEUILLE": "feuille.jsonl", "CISEAU": "ciseau.jsonl"}
DISTANCE_MAX = 0.28     # au-dela, la main ne ressemble a aucun des trois gestes
STABLE = 5              # mesures identiques de suite avant d'afficher (5 / 25 = 0,2 s)


def doigts(state):
    """Flexion des quatre doigts, limitee entre 0 (a plat) et 1 (plie)."""
    return [max(0.0, min(1.0, state["flex"][d])) for d in DOIGTS]


def modele(fichier):
    """Position typique d'un geste : la mediane de chaque doigt dans l'enregistrement."""
    mesures = [doigts(s) for s in load_recording(os.path.join(DOSSIER, fichier))]
    return [median(colonne) for colonne in zip(*mesures)]


def reconnaitre(main, modeles):
    """Renvoie le geste le plus proche, ou "?" si aucun ne ressemble assez."""
    def distance(nom):
        ecarts = [(a - b) ** 2 for a, b in zip(main, modeles[nom])]
        return math.sqrt(sum(ecarts) / len(ecarts))
    nom = min(modeles, key=distance)
    return nom if distance(nom) <= DISTANCE_MAX else "?"


def main():
    modeles = {nom: modele(fichier) for nom, fichier in GESTES.items()}
    gant = GloveClient()
    print("Fais pierre, feuille ou ciseau (Ctrl + C pour arreter)", flush=True)
    candidat, compte, affiche = None, 0, None
    while True:
        position = doigts(gant.latest())
        geste = reconnaitre(position, modeles)
        compte = compte + 1 if geste == candidat else 1
        candidat = geste
        if compte >= STABLE and geste != affiche:
            affiche = geste
            print("%-8s  index %.2f  majeur %.2f  annulaire %.2f  auriculaire %.2f"
                  % (geste, *position), flush=True)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Fin.")
    except TimeoutError:
        print("Aucune donnee du gant : verifie que monitor.py tourne et que le gant est branche.")

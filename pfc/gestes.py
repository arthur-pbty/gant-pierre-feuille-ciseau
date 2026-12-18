"""Reconnaissance de pierre, feuille ou ciseau a partir des doigts du gant.

Utilise comme module par jeu.py et anticiper.py. Lance seul, affiche le geste en direct :
    python monitor.py            (dans un autre terminal)
    python -m pfc.gestes
"""
import math
import os
from statistics import median

from smart_glove import GloveClient, load_recording

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DONNEES = os.path.join(RACINE, "donnees")             # enregistrements de reference des gestes
DOIGTS = ["index", "middle", "ring", "little"]
GESTES = {"PIERRE": "pierre.jsonl", "FEUILLE": "feuille.jsonl", "CISEAU": "ciseau.jsonl"}
BAT = {"PIERRE": "FEUILLE", "FEUILLE": "CISEAU", "CISEAU": "PIERRE"}    # BAT[x] : le geste qui bat x
POING = 0.7             # flexion moyenne au-dessus de laquelle la main est un poing
OUVERTURE = 0.15        # l'index et le majeur se sont ouverts d'autant : le geste commence
RAPPORT_CISEAU = 0.55   # annulaire et auriculaire s'ouvrent nettement moins : ciseau
DISTANCE_MAX = 0.28     # au-dela, la main ne ressemble a aucun des trois gestes
STABLE = 5              # mesures identiques de suite avant d'afficher (5 / 25 = 0,2 s)


def doigts(state):
    """Flexion des quatre doigts, limitee entre 0 (a plat) et 1 (plie)."""
    return [max(0.0, min(1.0, state["flex"][d])) for d in DOIGTS]


def modele(fichier):
    """Position typique d'un geste : la mediane de chaque doigt dans l'enregistrement."""
    mesures = [doigts(s) for s in load_recording(os.path.join(DONNEES, fichier))]
    return [median(colonne) for colonne in zip(*mesures)]


def modeles():
    """Les trois modeles, charges depuis donnees/."""
    return {nom: modele(fichier) for nom, fichier in GESTES.items()}


def est_poing(main):
    return min(main) > POING - 0.1 and sum(main) / 4 > POING


def ouverture(poing, main):
    """De combien la main s'est ouverte depuis le poing : (index + majeur, annulaire + auriculaire), en moyenne."""
    ecarts = [p - m for p, m in zip(poing, main)]
    return (ecarts[0] + ecarts[1]) / 2, (ecarts[2] + ecarts[3]) / 2


def feuille_ou_ciseau(avant, arriere):
    """Main qui s'ouvre : si annulaire et auriculaire suivent nettement moins, c'est ciseau."""
    return "CISEAU" if arriere < RAPPORT_CISEAU * avant else "FEUILLE"


def reconnaitre(main, modeles):
    """Renvoie le geste le plus proche, ou "?" si aucun ne ressemble assez."""
    def distance(nom):
        ecarts = [(a - b) ** 2 for a, b in zip(main, modeles[nom])]
        return math.sqrt(sum(ecarts) / len(ecarts))
    nom = min(modeles, key=distance)
    return nom if distance(nom) <= DISTANCE_MAX else "?"


def main():
    references = modeles()
    gant = GloveClient()
    print("Fais pierre, feuille ou ciseau (Ctrl + C pour arreter)", flush=True)
    candidat, compte, affiche = None, 0, None
    while True:
        position = doigts(gant.latest())
        geste = reconnaitre(position, references)
        compte = compte + 1 if geste == candidat else 1
        candidat = geste
        if compte >= STABLE and geste != affiche:
            affiche = geste
            index, majeur, annulaire, auriculaire = position
            print(f"{geste:8s}  index {index:.2f}  majeur {majeur:.2f}  annulaire {annulaire:.2f}  "
                  f"auriculaire {auriculaire:.2f}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Fin.")
    except TimeoutError:
        print("Aucune donnee du gant : verifie que monitor.py tourne et que le gant est branche.")

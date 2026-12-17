# Devine pierre, feuille ou ciseau des le debut du geste, et joue le coup qui le bat.
# Lancer d'abord monitor.py dans un autre terminal, puis : python anticiper.py
# Pour jouer : poing ferme, secoue le poing (1, 2, 3), puis fais ton geste et garde-le.
import math
from collections import deque

from pierre_feuille_ciseau import GESTES, doigts, modele, reconnaitre
from smart_glove import GloveClient

BAT = {"PIERRE": "FEUILLE", "FEUILLE": "CISEAU", "CISEAU": "PIERRE"}
POING = 0.7             # flexion moyenne au-dessus de laquelle la main est un poing
SECOUSSE = 80           # degres par seconde : le poing est secoue
OUVERTURE = 0.15        # l'index et le majeur se sont ouverts d'autant : le geste commence
RAPPORT_CISEAU = 0.55   # annulaire et auriculaire s'ouvrent nettement moins : ciseau
CALME = 25              # degres par seconde : le poing ne bouge plus
MESURES_CALMES = 4      # poing immobile aussi longtemps sans s'ouvrir : pierre (0,16 s)
VERIFICATION = 0.6      # secondes avant de regarder le vrai geste


class Anticipation:
    def __init__(self, modeles):
        self.modeles = modeles
        self.vitesses = deque(maxlen=10)
        self.poing = None           # position du poing pendant les secousses
        self.calmes = 0
        self.prevu = None           # (geste devine, heure)

    def mesure(self, state):
        """Traite une mesure. Renvoie None, ("pret",), ("prevu", geste) ou ("reel", devine, vrai)."""
        main, heure = doigts(state), state["time"]
        vitesse = math.sqrt(sum(v * v for v in state["gyro"]))
        self.vitesses.append(vitesse)

        if self.prevu:                                  # geste devine : on verifie un peu apres
            devine, debut = self.prevu
            if heure - debut < VERIFICATION:
                return None
            self.prevu, self.poing = None, None
            self.vitesses.clear()
            return "reel", devine, reconnaitre(main, self.modeles)

        if self.poing is None:                          # on attend un poing qu'on secoue
            if min(main) > POING - 0.1 and sum(main) / 4 > POING \
                    and sum(v > SECOUSSE for v in self.vitesses) >= 4:
                self.poing, self.calmes = main, 0
                return ("pret",)
            return None

        ouverture = [p - m for p, m in zip(self.poing, main)]
        avant, arriere = (ouverture[0] + ouverture[1]) / 2, (ouverture[2] + ouverture[3]) / 2
        if avant > OUVERTURE:
            return self.deviner("CISEAU" if arriere < RAPPORT_CISEAU * avant else "FEUILLE", heure)
        self.calmes = self.calmes + 1 if vitesse < CALME else 0
        if self.calmes >= MESURES_CALMES:
            return self.deviner("PIERRE", heure)
        return None

    def deviner(self, geste, heure):
        self.prevu = (geste, heure)
        return "prevu", geste


def main():
    anticipation = Anticipation({nom: modele(fichier) for nom, fichier in GESTES.items()})
    gant = GloveClient()
    bons = total = 0
    print("Ferme le poing, secoue-le, puis joue (Ctrl + C pour arreter)", flush=True)
    while True:
        resultat = anticipation.mesure(gant.read())
        if not resultat:
            continue
        if resultat[0] == "pret":
            print("\nJe te regarde...", flush=True)
        elif resultat[0] == "prevu":
            print("Tu vas faire %s, je joue %s !" % (resultat[1], BAT[resultat[1]]), flush=True)
        else:
            _, devine, vrai = resultat
            if vrai == "?":
                print("Geste pas clair, manche annulee.", flush=True)
                continue
            total += 1
            bons += devine == vrai
            print("Ton geste : %s -> %s   (%d sur %d)"
                  % (vrai, "devine" if devine == vrai else "rate", bons, total), flush=True)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Fin.")
    except TimeoutError:
        print("Aucune donnee du gant : verifie que monitor.py tourne et que le gant est branche.")

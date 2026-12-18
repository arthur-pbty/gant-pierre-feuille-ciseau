"""Fabriquer des mesures du gant sans gant, pour les tests."""
from pfc.gestes import DOIGTS

PERIODE = 1 / 25        # le gant envoie 25 mesures par seconde


def mesure(heure, main):
    """Une mesure du gant telle que GloveClient la renvoie (seuls les champs utilises par le jeu)."""
    return {"time": heure, "flex": dict(zip(DOIGTS, main)), "gyro": [0.0, 0.0, 0.0]}


def transition(depart, arrivee, duree):
    """Positions de la main entre deux poses, une par mesure."""
    n = max(1, round(duree / PERIODE))
    return [[a + (b - a) * (i + 1) / n for a, b in zip(depart, arrivee)] for i in range(n)]


def tenir(pose, duree):
    return [list(pose)] * max(1, round(duree / PERIODE))


def jouer(cible, positions, debut=0.0):
    """Envoie les positions a cible.mesure() a 25 Hz. Renvoie l'heure de la mesure suivante."""
    heure = debut
    resultats = []
    for main in positions:
        resultats.append(cible.mesure(mesure(heure, main)))
        heure += PERIODE
    return heure, resultats

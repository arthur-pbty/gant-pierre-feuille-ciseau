"""Mesure la qualite de l'anticipation en rejouant des parties enregistrees.

Enregistrer une partie (le moniteur et le jeu tournent, on joue pendant ce temps) :
    python exemples/example_record.py donnees/parties/partie1.jsonl 120

Puis :
    python -m pfc.evaluer                        (toutes les parties de donnees/parties/)
    python -m pfc.evaluer ma_partie.jsonl ...
"""
import glob
import os
import sys
from statistics import mean, median

from smart_glove import load_recording

from .gestes import DONNEES, modeles
from .jeu import Partie


def manches(fichier, references):
    """Rejoue un enregistrement dans le jeu (mode triche) et renvoie chaque manche comptee."""
    partie, resultat = Partie(references), []
    for state in load_recording(fichier):
        avant = partie.manches
        partie.mesure(state)
        if partie.manches > avant:
            resultat.append({"devine": partie.devine, "vrai": partie.vrai, "avance": partie.avance})
    return resultat


def main(fichiers):
    if not fichiers:
        print("Aucune partie enregistree. Voir : python -m pfc.evaluer --help")
        return 1
    references, toutes = modeles(), []
    for fichier in fichiers:
        liste = manches(fichier, references)
        toutes += liste
        bons = sum(m["devine"] == m["vrai"] for m in liste)
        print(f"{os.path.basename(fichier):30s} {len(liste):3d} manches, {bons} devinees")
    if not toutes:
        print("Aucune manche complete dans ces enregistrements.")
        return 1
    bons = [m for m in toutes if m["devine"] == m["vrai"]]
    avances = [m["avance"] for m in bons if m["avance"]]
    print(f"\nTotal : {len(toutes)} manches, geste devine {len(bons)} fois ({100 * len(bons) / len(toutes):.0f} %)")
    for geste in ("PIERRE", "FEUILLE", "CISEAU"):
        liste = [m for m in toutes if m["vrai"] == geste]
        if liste:
            ok = sum(m["devine"] == geste for m in liste)
            print(f"  {geste.lower():8s} {ok}/{len(liste)}")
    if avances:
        print(f"Avance sur la fin du geste (feuille et ciseau) : {mean(avances):.2f} s en moyenne, "
              f"{median(avances):.2f} s en mediane")
    return 0


if __name__ == "__main__":
    if "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__)
        sys.exit(0)
    sys.exit(main(sys.argv[1:] or sorted(glob.glob(os.path.join(DONNEES, "parties", "*.jsonl")))))

import sys

from .jeu import main

main(ouvrir="--no-browser" not in sys.argv)

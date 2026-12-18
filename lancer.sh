#!/usr/bin/env bash
# Lance le moniteur du gant et le jeu pierre-feuille-ciseau, puis ouvre le navigateur.
#   ./lancer.sh              avec le gant branche en USB
#   ./lancer.sh --simulate   sans gant (donnees inventees)
#   ./lancer.sh --port /dev/ttyACM0
# Les options sont transmises a monitor.py. Ctrl + C arrete tout.
set -euo pipefail
cd "$(dirname "$0")"

PY=.venv/bin/python
if ! "$PY" -c "import pfc, flask, zmq, serial" 2>/dev/null; then
    echo "Installation dans .venv (une seule fois)..."
    [ -x "$PY" ] || python3 -m venv .venv
    "$PY" -m pip install --quiet -e .
fi

"$PY" monitor.py "$@" &
MONITEUR=$!
trap 'kill $MONITEUR 2>/dev/null' EXIT

sleep 1
if ! kill -0 "$MONITEUR" 2>/dev/null; then
    echo "Le moniteur n'a pas demarre (gant branche ? essayez ./lancer.sh --simulate)."
    exit 1
fi
echo "Moniteur : http://127.0.0.1:5050"
"$PY" -m pfc

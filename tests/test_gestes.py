import os

import pytest
from outils import mesure

from pfc.gestes import DONNEES, GESTES, doigts, est_poing, feuille_ou_ciseau, ouverture, reconnaitre
from smart_glove import load_recording


@pytest.mark.parametrize("geste", GESTES)
def test_chaque_enregistrement_de_reference_est_reconnu(references, geste):
    mesures = load_recording(os.path.join(DONNEES, GESTES[geste]))
    reconnus = [reconnaitre(doigts(s), references) for s in mesures]
    assert reconnus.count(geste) / len(reconnus) > 0.95


def test_une_main_qui_ne_ressemble_a_rien_est_inconnue(references):
    assert reconnaitre([1, 0, 1, 0], references) == "?"


def test_doigts_limites_entre_0_et_1():
    assert doigts(mesure(0, [-0.2, 0.5, 1.3, 1.0])) == [0.0, 0.5, 1.0, 1.0]


def test_poing(references):
    assert est_poing(references["PIERRE"])
    assert not est_poing(references["FEUILLE"])
    assert not est_poing(references["CISEAU"])


@pytest.mark.parametrize("geste", ["FEUILLE", "CISEAU"])
def test_le_debut_du_geste_suffit_a_le_deviner(references, geste):
    """Un quart du chemin entre le poing et le geste final suffit pour savoir ce que ce sera."""
    poing, final = references["PIERRE"], references[geste]
    debut = [p + (f - p) * 0.25 for p, f in zip(poing, final)]
    assert feuille_ou_ciseau(*ouverture(poing, debut)) == geste

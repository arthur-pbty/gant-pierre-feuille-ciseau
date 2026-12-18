"""Manches completes simulees : poing tenu, compte 1-2-3, puis geste."""
import pytest
from outils import jouer, tenir, transition

from pfc.gestes import BAT
from pfc.jeu import BATTEMENT, Partie, signe

ROCK = [0.0, 1.0, 1.0, 0.0]


@pytest.fixture
def partie(references):
    return Partie(references)


def manche(partie, references, geste, ouvre_apres=3 * BATTEMENT + 0.05, duree_geste=0.3):
    """Poing tenu jusqu'au compte, puis on ouvre la main vers `geste` un peu apres JOUE."""
    poing = references["PIERRE"]
    heure, _ = jouer(partie, tenir(poing, 0.6))                     # le poing lance la manche
    assert partie.phase == "compte"
    heure, _ = jouer(partie, tenir(poing, ouvre_apres), heure)
    heure, _ = jouer(partie, transition(poing, references[geste], duree_geste) + tenir(references[geste], 1.0), heure)
    return heure


@pytest.mark.parametrize("geste", ["PIERRE", "FEUILLE", "CISEAU"])
def test_en_mode_triche_l_ordinateur_devine_et_gagne(partie, references, geste):
    manche(partie, references, geste)
    assert partie.phase == "resultat"
    assert partie.devine == partie.vrai == geste
    assert partie.ordi == BAT[geste]
    assert partie.score == {"toi": 0, "ordi": 1, "egalite": 0}


def test_le_coup_de_l_ordinateur_reste_cache_jusqu_au_resultat(partie, references):
    poing = references["PIERRE"]
    heure, _ = jouer(partie, tenir(poing, 0.6 + 3 * BATTEMENT + 0.05))
    jouer(partie, transition(poing, references["FEUILLE"], 0.3)[:3], heure)    # geste a peine commence
    assert partie.phase == "prevu"
    assert partie.vue()["ordi"] is None


def test_ouvrir_la_main_avant_joue_annule_la_manche(partie, references):
    manche(partie, references, "FEUILLE", ouvre_apres=BATTEMENT)
    assert partie.manches == 0
    assert "tôt" in partie.message


def test_en_mode_honnete_l_ordinateur_joue_au_hasard(partie, references, monkeypatch):
    monkeypatch.setattr("random.choice", lambda choix: "FEUILLE")
    partie.mode = "honnete"
    manche(partie, references, "CISEAU")
    assert partie.ordi == "FEUILLE"
    assert partie.gagnant == "toi"


def test_la_partie_continue_apres_le_resultat(partie, references):
    heure = manche(partie, references, "FEUILLE")
    jouer(partie, tenir(references["FEUILLE"], 3.0), heure)
    assert partie.phase == "attente"
    assert partie.manches == 1


def test_signe_rock():
    assert signe(ROCK) == "rock"
    assert signe([0, 0, 0, 0]) is None
    assert signe([1, 1, 1, 1]) is None


def test_le_signe_rock_lance_le_concert_sans_toucher_au_score(partie):
    jouer(partie, tenir(ROCK, 0.3))
    assert partie.phase == "effet"
    assert partie.effet == "rock"
    assert partie.rocks == 1
    assert partie.manches == 0


def test_le_concert_dure_tant_que_le_signe_est_tenu(partie, references):
    heure, _ = jouer(partie, tenir(ROCK, 20.0))
    assert partie.phase == "effet"
    jouer(partie, tenir(references["FEUILLE"], 0.3), heure)
    assert partie.phase == "attente"
    assert partie.rocks == 1


def test_le_concert_tolere_une_main_un_peu_relachee(partie):
    heure, _ = jouer(partie, tenir(ROCK, 1.0))
    jouer(partie, tenir([0.45, 0.85, 0.7, 0.5], 1.0), heure)        # ne lancerait pas le concert, mais le garde
    assert signe([0.45, 0.85, 0.7, 0.5]) is None
    assert partie.phase == "effet"


def test_une_main_qui_bouge_a_peine_n_arrete_pas_le_concert(partie, references):
    heure, _ = jouer(partie, tenir(ROCK, 1.0))
    heure, _ = jouer(partie, tenir(references["FEUILLE"], 0.12), heure)   # 3 mesures seulement
    jouer(partie, tenir(ROCK, 1.0), heure)
    assert partie.phase == "effet"
    assert partie.rocks == 1


def test_remise_a_zero(partie, references):
    manche(partie, references, "FEUILLE")
    partie.remise_a_zero()
    assert partie.score == {"toi": 0, "ordi": 0, "egalite": 0}
    assert partie.manches == 0

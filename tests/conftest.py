import pytest

from pfc.gestes import modeles


@pytest.fixture(scope="session")
def references():
    """Les trois modeles (pierre, feuille, ciseau), tires des vrais enregistrements de donnees/."""
    return modeles()

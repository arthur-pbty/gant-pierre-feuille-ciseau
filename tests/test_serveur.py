"""Route de calibration du jeu : elle transmet la commande au moniteur."""
import io
import json
import threading
import urllib.error

import pytest

from pfc.jeu import Partie, creer_app


@pytest.fixture
def client(references):
    return creer_app(Partie(references), {"connecte": False, "gant": None}, threading.Lock()).test_client()


def test_calibrer_transmet_au_moniteur(client, monkeypatch):
    appels = []

    def urlopen(requete, timeout):
        appels.append((requete.full_url, requete.method))
        return io.BytesIO(json.dumps({"ok": True}).encode())

    monkeypatch.setattr("urllib.request.urlopen", urlopen)
    reponse = client.post("/calibrer/fist")
    assert reponse.status_code == 200
    assert reponse.json["message"] == "Poing enregistré."
    assert appels == [("http://127.0.0.1:5050/api/command/fist", "POST")]


def test_calibrer_sans_moniteur(client, monkeypatch):
    def urlopen(requete, timeout):
        raise urllib.error.URLError("connexion refusee")

    monkeypatch.setattr("urllib.request.urlopen", urlopen)
    reponse = client.post("/calibrer/flat")
    assert reponse.status_code == 502
    assert "moniteur" in reponse.json["message"]


def test_calibrer_refuse_une_commande_inconnue(client):
    assert client.post("/calibrer/reset").status_code == 404

import json
from types import SimpleNamespace
from unittest.mock import Mock

import httpx
import pytest
from chromadb.errors import NotFoundError
from starlette.testclient import TestClient

from app.main import app, get_model_factory, get_retriever

CROSS = "Croise les ATI, les sièges et le budget engagé à Marrakech en août 2025 pour le marché France."
DOC = "Comment calcule-t-on la durée moyenne de séjour (DMS) ?"
EXCERPT = {
    "fichier": "formules.md", "section": "DMS", "fragment": "formules.md#dms",
    "texte": "DMS\n\nLa DMS divise la somme des nuitées par la somme des arrivées.",
    "distance_cosinus": 0.2, "retenu": True,
}


def draft(messages):
    payload = json.loads(messages[1][1])
    if "extraits" in payload:
        return SimpleNamespace(content=json.dumps({
            "reponse": EXCERPT["texte"].split("\n\n")[1], "fragments": [EXCERPT["fragment"]],
        }))
    order = list(reversed(payload["phrases"]))
    return SimpleNamespace(content=json.dumps({
        "titre": payload["titre"], "ordre": order,
        "lignes": [payload["phrases"][key] for key in order],
    }))


@pytest.fixture
def api():
    model = Mock()
    model.invoke.side_effect = draft
    retriever = Mock(return_value=[EXCERPT])
    app.dependency_overrides[get_model_factory] = lambda: lambda schema: model
    app.dependency_overrides[get_retriever] = lambda: retriever
    try:
        with TestClient(app) as client:
            yield client, model, retriever
    finally:
        app.dependency_overrides.clear()


def test_web_is_served(api):
    client, _, _ = api
    assert "Assistant d’analyse touristique" in client.get("/").text
    assert 'fetch("/chat"' in client.get("/static/chat.js").text
    assert client.get("/static/chat.css").status_code == 200


@pytest.mark.parametrize("question", [DOC, "Donne la formule de la DMS."])
def test_documentary_with_citation(api, question):
    client, model, retriever = api
    result = client.post("/chat", json={"question": question}).json()
    assert result["route"] == "documentaire"
    assert result["statut"] == "ok"
    assert result["redaction"] == "modele"
    assert result["citations"] == [{"fichier": "formules.md", "section": "DMS", "fragment": "formules.md#dms"}]
    assert result["donnees"] is None
    retriever.assert_called_once_with(question)
    model.invoke.assert_called_once()


def test_documentary_refusal_when_no_proof(api):
    client, model, retriever = api
    retriever.return_value = [{**EXCERPT, "retenu": False, "distance_cosinus": 0.9}]
    result = client.post("/chat", json={"question": "Quelle est la capitale de Neptune ?"}).json()
    assert (result["statut"], result["citations"]) == ("refus", [])
    model.invoke.assert_not_called()


def test_documentary_replaces_number_written_in_letters(api):
    client, model, _ = api
    model.invoke.side_effect = None
    model.invoke.return_value = SimpleNamespace(content=json.dumps({
        "reponse": "La DMS est de vingt nuitées.", "fragments": [EXCERPT["fragment"]],
    }))
    result = client.post("/chat", json={"question": DOC}).json()
    assert result["statut_redaction"] == "repli"
    assert result["reponse"] == EXCERPT["texte"].split("\n\n")[1]


def test_intermodules_and_summary_with_real_qvds(api):
    client, _, retriever = api
    response = client.post("/chat", json={"question": CROSS, "format": "note"})
    assert response.status_code == 200
    result = response.json()
    assert result["route"] == "chiffree"
    assert result["statut"] == "ok"
    assert result["redaction"] == "modele"
    assert result["reponse"].startswith("Note de synthèse")
    indicators = result["donnees"]["indicateurs"]
    assert [indicators[key]["valeur"] for key in ("ati", "sieges", "budget_engage")] == [1261, 3003, 340416]
    evidence = indicators["budget_par_arrivee"]
    assert evidence["valeur"] == pytest.approx(340416 / 1261)
    assert evidence["formule"] == "somme(budget_engage_mad) / somme(ati)"
    assert evidence["filtres"]["marche"] == "France"
    assert {"performance.qvd", "finance.qvd"} == {source["fichier"].split("/")[-1] for source in evidence["sources"]}
    retriever.assert_not_called()


def test_numeric_invention_is_replaced(api):
    client, model, _ = api
    model.invoke.side_effect = None
    model.invoke.return_value = SimpleNamespace(content=json.dumps({
        "titre": "resultats", "ordre": ["ati"], "lignes": ["Il y a un million d’arrivées."],
    }))
    result = client.post("/chat", json={"question": "Combien d’ATI à Marrakech en août 2025 pour la France ?"}).json()
    assert result["statut_redaction"] == "repli"
    assert result["reponse"] == "Résultats\nArrivées internationales — 1261 arrivées."


@pytest.mark.parametrize("question", [
    "Combien d’arrivées à Marrakech ?",
    "Quel est le budget engagé à Rabat en 2025 ?",
    "Donne les sièges en 2025 pour le marché Canada.",
    "Donne les ATI à Fès et Marrakech en janvier 2025.",
    "Croissance des ATI en 2025 à Fès.",
    "Donne les ATI en 2025-15 à Fès.",
    "Donne les ATI en janvier 2025 et mars 2025 à Fès.",
    "Combien d’ATI et de nuitées à Fès en janvier 2025 ?",
    "Donne les ATI à Fès hors France en 2025.",
])
def test_ambiguous_numeric_question_does_not_guess(api, question):
    client, model, retriever = api
    result = client.post("/chat", json={"question": question}).json()
    assert result["statut"] == "clarification"
    assert result["donnees"] is None
    model.invoke.assert_not_called()
    retriever.assert_not_called()


@pytest.mark.parametrize("extras", [
    {"indicateur": "inconnu"}, {"destination": "Rabat"}, {"marche": "Canada"},
    {"periode": {"debut": "2025-02", "fin": "2025-01"}},
    {"periode": {"debut": "2025-00", "fin": "2025-01"}},
    {"reference": {"debut": "2024-01", "fin": "2024-01"}},
    {"indicateur": "croissance"},
])
def test_invalid_structured_filters(api, extras):
    client, model, _ = api
    filters = {"indicateur": "ati", "periode": {"debut": "2025-01", "fin": "2025-01"}} | extras
    assert client.post("/chat", json={"question": "Explique", "filtres": filters}).status_code == 422
    model.invoke.assert_not_called()


def test_outside_data_returns_absence(api):
    client, model, _ = api
    result = client.post("/chat", json={
        "question": "Totaux", "filtres": {
            "indicateur": "ati", "periode": {"debut": "2023-01", "fin": "2023-01"},
        },
    }).json()
    assert result["statut"] == "sans_donnees"
    assert result["donnees"]["indicateurs"]["ati"]["valeur"] is None
    model.invoke.assert_not_called()


def test_timeout_keeps_numeric_proofs_and_signals_documentary_failure(api):
    client, model, retriever = api
    model.invoke.side_effect = httpx.ReadTimeout("timeout")
    numeric = client.post("/chat", json={"question": CROSS})
    assert numeric.status_code == 200
    assert numeric.json()["statut_redaction"] == "delai_fournisseur"
    assert numeric.json()["donnees"]["indicateurs"]["ati"]["valeur"] == 1261
    documentary = client.post("/chat", json={"question": DOC})
    assert documentary.status_code == 504
    assert documentary.json()["statut"] == "delai_fournisseur"
    assert documentary.json()["extraits"][0]["fragment"] == EXCERPT["fragment"]
    retriever.side_effect = httpx.ConnectError("disconnected")
    assert client.post("/chat", json={"question": DOC}).status_code == 503


def test_unavailable_sources(api, monkeypatch):
    client, model, retriever = api
    retriever.side_effect = NotFoundError("index absent")
    documentary = client.post("/chat", json={"question": DOC})
    assert documentary.status_code == 503
    assert documentary.json()["statut"] == "sources_indisponibles"

    def missing_qvd(*args):
        raise FileNotFoundError("QVD absent")

    monkeypatch.setattr("app.chat.analyze", missing_qvd)
    numeric = client.post("/chat", json={"question": CROSS})
    assert numeric.status_code == 503
    assert numeric.json()["statut"] == "sources_indisponibles"
    model.invoke.assert_not_called()


def test_growth_has_reference_and_darija_question_is_supported(api):
    client, _, _ = api
    growth = client.post("/chat", json={
        "question": "Quelle est la croissance des ATI à Marrakech en août 2025 pour le marché France par rapport à août 2024 ?",
    }).json()
    evidence = growth["donnees"]["indicateurs"]["croissance"]
    assert evidence["filtres"]["reference"]["debut"] == "2024-08"
    assert evidence["valeur"] == pytest.approx(-36.82364729458918)
    darija = client.post("/chat", json={"question": "Ch7al les ATI à Fès en janvier 2025 ?"}).json()
    assert darija["statut"] == "ok"
    assert darija["donnees"]["indicateurs"]["ati"]["filtres"]["destination"] == "Fès"


@pytest.mark.parametrize("mode", ["documentaire", "analyse", None])
def test_growth_uses_same_qvd_proof_for_full_name_and_ati(api, mode):
    client, _, retriever = api
    questions = [
        "Quelle est la croissance des arrivées touristiques internationales à Fès en janvier 2025 par rapport à janvier 2024 ?",
        "Croissance des ATI à Fès en 2025-01 par rapport à 2024-01",
        "Croissance des ATI à Fès en janvier 2025 par rapport à janvier 2024",
        "Croissance des arrivées touristiques internationales à Fès en 2025-01 par rapport à 2024-01",
    ]
    checked = []
    for question in questions:
        response = client.post("/chat", json={"question": question, "parcours": mode})
        assert response.status_code == 200
        result = response.json()
        assert (result["route"], result["statut"]) == ("chiffree", "ok")
        checked.append(result["donnees"]["indicateurs"]["croissance"])

    proof = checked[0]
    assert all(item == proof for item in checked)
    assert proof["valeur"] == pytest.approx(5.968649517684887)
    assert proof["filtres"] == {
        "debut": "2025-01", "fin": "2025-01", "destination": "Fès", "marche": None,
        "reference": {"debut": "2024-01", "fin": "2024-01", "destination": "Fès", "marche": None},
    }
    assert len(proof["sources"]) == 1
    assert proof["sources"][0]["fichier"].endswith("/performance.qvd")
    assert proof["sources"][0]["champs"] == ["mois", "destination", "marche", "ati"]
    retriever.assert_not_called()


@pytest.mark.parametrize("mode", ["documentaire", None])
def test_growth_formula_stays_documentary(api, mode):
    client, _, retriever = api
    question = "Comment calcule-t-on la croissance des ATI ?"
    result = client.post("/chat", json={"question": question, "parcours": mode}).json()
    assert result["route"] == "documentaire"
    assert result["donnees"] is None
    retriever.assert_called_once_with(question)


@pytest.mark.parametrize("lang", ["fr", "en"])
def test_english_tourist_arrivals_from_documentary_screen(api, lang):
    client, model, retriever = api
    result = client.post("/chat", json={
        "question": "How many international tourist arrivals were recorded in Agadir in July 2025?",
        "parcours": "documentaire", "langue": lang,
    }).json()
    assert (result["route"], result["statut"], result["langue"]) == ("chiffree", "ok", "en")
    assert "International arrivals" in result["reponse"]
    indicator = result["donnees"]["indicateurs"]["ati"]
    assert indicator["valeur"] == 7065
    assert indicator["filtres"] == {
        "debut": "2025-07", "fin": "2025-07", "destination": "Agadir", "marche": None, "reference": None,
    }
    assert len(indicator["sources"]) == 1
    assert indicator["sources"][0]["fichier"].endswith("/performance.qvd")
    assert indicator["sources"][0]["champs"] == ["mois", "destination", "marche", "ati"]
    retriever.assert_not_called()
    model.invoke.assert_not_called()


def test_documentary_screen_distinguishes_missing_period_from_no_data(api):
    client, model, retriever = api
    clarify = client.post("/chat", json={
        "question": "Combien de nuitées à Agadir ?", "parcours": "documentaire",
    }).json()
    assert (clarify["route"], clarify["statut"]) == ("chiffree", "clarification")
    assert clarify["reponse"].count("Quelle période") == 1
    assert clarify["donnees"] is None
    absent = client.post("/chat", json={
        "question": "Combien d’ATI à Agadir en janvier 2027 ?", "parcours": "documentaire",
    }).json()
    assert (absent["route"], absent["statut"]) == ("chiffree", "sans_donnees")
    assert absent["donnees"]["indicateurs"]["ati"]["statut"] == "aucune_ligne"
    assert absent["donnees"]["indicateurs"]["ati"]["valeur"] is None
    retriever.assert_not_called()
    model.invoke.assert_not_called()

import pytest
from fastapi.testclient import TestClient

from app.localisation import TEXT
from app.main import app, get_model_factory, get_retriever

PAYLOAD = {
    "question": "Analyse intermodules",
    "filtres": {
        "indicateur": "croise",
        "periode": {"debut": "2025-08", "fin": "2025-08"},
        "destination": "Marrakech", "marche": "France",
    },
    "langue": "en",  # le rendu chiffré localisé est déterministe
}


@pytest.mark.parametrize("lang", TEXT)
def test_multilingual_document_and_numeric(lang):
    def retrieve(question):
        assert question == TEXT["fr"]["doc_query"]
        return [{
            "fichier": "formules.md", "fragment": "formules.md#dms", "section": "Calcul de la DMS",
            "texte": "La DMS divise le total des nuitées par le total des arrivées.",
            "distance_cosinus": 0.18, "retenu": True,
        }]

    app.dependency_overrides[get_retriever] = lambda: retrieve
    app.dependency_overrides[get_model_factory] = lambda: None
    try:
        client = TestClient(app)
        doc = client.post("/chat", json={"question": TEXT[lang]["doc_query"],
                                        "langue": lang, "parcours": "documentaire"}).json()
        assert doc["statut"] == "ok"
        assert doc["citations"][0]["fragment"] == "formules.md#dms"
        assert "nuitées" in doc["extraits"][0]["texte"]
        assert doc["traduction"] == ("traduite" if lang != "fr" else None)
        consumer = client.post("/chat", json={"question": TEXT[lang]["numeric_query"],
                                             "langue": lang, "parcours": "analyse"}).json()
        assert consumer["statut"] == "ok"
        assert consumer["donnees"]["indicateurs"]["ati"]["valeur"] == 1261
        assert TEXT[lang]["ati"] in consumer["reponse"]
    finally:
        app.dependency_overrides.pop(get_retriever)
        app.dependency_overrides.pop(get_model_factory)


def test_same_qvds_comparison_note_and_pdf():
    client = TestClient(app)
    payload = {**PAYLOAD, "periode_reference": {"debut": "2024-08", "fin": "2024-08"}}
    analysis = client.post("/chat", json={**payload, "parcours": "analyse"}).json()
    report = client.post("/chat", json={**payload, "parcours": "rapport"}).json()
    assert report["donnees"] == analysis["donnees"]
    assert report["comparaison"] == analysis["comparaison"]
    ati = report["comparaison"]["reference"]["indicateurs"]["ati"]["valeur"]
    assert ati == 1996
    assert report["comparaison"]["ecarts"]["ati"]["absolu"] == 1261 - ati
    assert len(report["note"]["faits_saillants"]) == 3
    assert any("load factor" in item["texte"] for item in report["note"]["lecture"])
    assert report["note"]["resume"]["preuves"] == ["ati", "sieges", "budget_engage"]
    response = client.post("/rapport.pdf", json={**payload, "langue": "ar"})
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF-")


def test_localized_clarification_and_refusal():
    client = TestClient(app)
    missing = client.post("/chat", json={"question": "How many international arrivals?",
                                         "langue": "en", "parcours": "analyse"}).json()
    assert missing["statut"] == "clarification"
    assert missing["reponse"] == TEXT["en"]["selection_help"]
    app.dependency_overrides[get_retriever] = lambda: lambda question: []
    try:
        result = client.post("/chat", json={"question": "¿Cuál es la capital de Neptuno?",
                                             "langue": "es", "parcours": "documentaire"}).json()
        assert result["statut"] == "refus"
        assert result["reponse"] == TEXT["es"]["refus"]
    finally:
        app.dependency_overrides.pop(get_retriever)


def test_pdf_rejects_no_selection_and_unknown_destination():
    client = TestClient(app)
    assert client.post("/rapport.pdf", json={"question": "Une note"}).status_code == 422
    payload = {**PAYLOAD, "filtres": {**PAYLOAD["filtres"], "destination": "Rabat"}}
    assert client.post("/rapport.pdf", json=payload).status_code == 422

import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from app.chat import ChatRequest, chat
from app.localisation import TEXT, effective_language
from app.main import app, get_model_factory, get_retriever

PAYLOAD = {
    "question": "Analyse intermodules",
    "filtres": {
        "indicateur": "croise",
        "periode": {"debut": "2025-08", "fin": "2025-08"},
        "destination": "Marrakech",
        "marche": "France",
    },
    "langue": "en",  # le rendu chiffré localisé est déterministe
}


@pytest.mark.parametrize("lang", TEXT)
def test_multilingual_document_and_numeric(lang):
    def retrieve(question):
        assert question == TEXT["fr"]["doc_query"]
        return [
            {
                "fichier": "formules.md",
                "fragment": "formules.md#dms",
                "section": "Calcul de la DMS",
                "texte": "La DMS divise le total des nuitées par le total des arrivées.",
                "distance_cosinus": 0.18,
                "retenu": True,
            }
        ]

    app.dependency_overrides[get_retriever] = lambda: retrieve
    app.dependency_overrides[get_model_factory] = lambda: None
    try:
        client = TestClient(app)
        doc = client.post(
            "/chat",
            json={"question": TEXT[lang]["doc_query"], "langue": lang, "parcours": "documentaire"},
        ).json()
        assert doc["statut"] == "ok"
        assert doc["citations"][0]["fragment"] == "formules.md#dms"
        assert "nuitées" in doc["extraits"][0]["texte"]
        assert doc["traduction"] == ("traduite" if lang != "fr" else None)
        consumer = client.post(
            "/chat",
            json={"question": TEXT[lang]["numeric_query"], "langue": lang, "parcours": "analyse"},
        ).json()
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
    missing = client.post(
        "/chat",
        json={
            "question": "How many international arrivals?",
            "langue": "en",
            "parcours": "analyse",
        },
    ).json()
    assert missing["statut"] == "clarification"
    assert missing["reponse"] == TEXT["en"]["selection_help"]
    app.dependency_overrides[get_retriever] = lambda: lambda question: []
    try:
        result = client.post(
            "/chat",
            json={
                "question": "¿Cuál es la capital de Neptuno?",
                "langue": "es",
                "parcours": "documentaire",
            },
        ).json()
        assert result["statut"] == "refus"
        assert result["reponse"] == TEXT["es"]["refus"]
    finally:
        app.dependency_overrides.pop(get_retriever)


def test_pdf_rejects_no_selection_and_unknown_destination():
    client = TestClient(app)
    assert client.post("/rapport.pdf", json={"question": "Une note"}).status_code == 422
    payload = {**PAYLOAD, "filtres": {**PAYLOAD["filtres"], "destination": "Rabat"}}
    assert client.post("/rapport.pdf", json=payload).status_code == 422


@pytest.mark.parametrize("lang", TEXT)
def test_free_text_overrides_interface_but_filters_keep_it(lang):
    ui = "es" if lang == "fr" else "fr"
    question = TEXT[lang]["numeric_query"]
    result = chat(ChatRequest(question=question, langue=ui, parcours="analyse"), model_factory=None)
    assert (result.langue, result.statut, result.redaction) == (lang, "ok", "deterministe")
    assert TEXT[lang]["ati"] in result.reponse and TEXT[lang]["unit_ati"] in result.reponse
    form = chat(
        ChatRequest(**{**PAYLOAD, "question": question, "langue": ui, "parcours": "rapport"}), None
    )
    assert form.langue == ui
    assert TEXT[ui]["executive"] in form.reponse


@pytest.mark.parametrize(
    "lang,question",
    [
        ("fr", "Quelle est la formule de la DMS ?"),
        ("en", "What is the formula for the average length of stay?"),
        ("es", "¿Cómo se calcula la estancia media?"),
        ("ar", "كيف نحسب متوسط مدة الإقامة؟"),
        ("ary", "كيفاش كنحسبو متوسط مدة الإقامة؟"),
        ("tr", "Ortalama kalış süresi nasıl hesaplanır?"),
    ],
)
def test_detected_language_for_refusal_and_timeout(lang, question):
    def timeout(_):
        raise TimeoutError()

    request = ChatRequest(
        question=question, parcours="documentaire", langue="en" if lang == "fr" else "fr"
    )
    for retrieve, status in [(lambda _: [], "refus"), (timeout, "delai_fournisseur")]:
        result = chat(request, None, retrieve)
        assert (result.langue, result.statut) == (lang, status)
        assert result.reponse == TEXT[lang][status]


@pytest.mark.parametrize(
    "lang,question",
    [
        ("en", "How many nights in Agadir?"),
        ("es", "¿Cuántas pernoctaciones en Agadir?"),
        ("tr", "Kaç geceleme?"),
        ("ar", "كم عدد الليالي؟"),
        ("ary", "شحال من ليلة؟"),
    ],
)
def test_detected_language_for_missing_period(lang, question):
    result = (
        TestClient(app).post("/chat", json={"question": question, "parcours": "analyse"}).json()
    )
    assert (result["langue"], result["statut"]) == (lang, "clarification")
    assert result["reponse"] == TEXT[lang]["selection_help"]


def test_free_text_pdf_uses_question_language_before_validation():
    client = TestClient(app)
    result = client.post(
        "/rapport.pdf",
        json={
            "langue": "tr",
            "question": "Muéstrame las llegadas internacionales en Marrakech en agosto de 2025.",
        },
    )
    assert result.status_code == 200
    assert "rapport-onmt-es.pdf" in result.headers["content-disposition"]
    absent = client.post("/rapport.pdf", json={"question": "Show arrivals in 2027."})
    assert absent.status_code == 422
    assert absent.json()["detail"] == TEXT["en"]["sans_donnees"]


@pytest.mark.parametrize(
    "translation",
    [
        "La DMS divise la somme des nuitées par la somme des arrivées.",
        "Average length of stay is 42 nights.",
        "",
    ],
)
def test_failed_translation_never_displays_french_as_the_answer(translation):
    original = "La DMS divise la somme des nuitées par la somme des arrivées."
    source = {
        "fragment": "formules.md#dms",
        "fichier": "formules.md",
        "section": "Calcul",
        "texte": original,
        "distance_cosinus": 0.2,
        "retenu": True,
    }
    model = Mock()
    model.invoke.side_effect = [
        SimpleNamespace(
            content=json.dumps({"reponse": original, "fragments": [source["fragment"]]})
        ),
        SimpleNamespace(content=json.dumps({"texte": translation})),
    ]
    result = chat(
        ChatRequest(question="How are nights weighted in the DMS?", langue="es"),
        lambda _: model,
        lambda _: [source],
    )
    assert "English" in model.invoke.call_args.args[0][0][1]
    assert result.langue == "en" and result.traduction == "indisponible"
    assert result.reponse == TEXT["en"]["translation_unavailable"]
    assert result.reponse_originale == original
    assert result.citations[0].fragment == source["fragment"]


@pytest.mark.parametrize("ui", TEXT)
def test_neutral_abbreviations_keep_ui_and_filter_terms_do_not_override_question(ui):
    assert effective_language("ATI Marrakech 2025-08", ui) == ui
    assert effective_language("Show arrivals in Marrakech in August 2025 for France.", ui) == "en"
    assert effective_language("Muéstrame las llegadas en agosto de 2025.", ui) == "es"


@pytest.mark.parametrize(
    "lang,question",
    [
        ("en", "How do you calculate DMS?"),
        ("es", "¿Cómo se calcula la DMS?"),
    ],
)
def test_short_dms_requests_need_a_retained_dms_source(lang, question):
    source = {
        "fragment": "formules.md#dms",
        "fichier": "formules.md",
        "section": "Calcul",
        "texte": "Durée moyenne de séjour",
        "distance_cosinus": 0.2,
        "retenu": True,
    }
    request = ChatRequest(question=question, parcours="documentaire")
    answer = chat(request, None, lambda _: [source])
    assert answer.reponse == TEXT[lang]["dms_answer"]
    assert answer.citations[0].fragment == source["fragment"]
    assert chat(request, None, lambda _: [{**source, "retenu": False}]).statut == "refus"


def test_ati_translation_requires_cited_definition():
    original = "ATI signifie arrivées touristiques internationales."
    source = {
        "fragment": "glossaire.md#ati",
        "fichier": "glossaire.md",
        "section": "ATI",
        "texte": original,
        "distance_cosinus": 0.2,
        "retenu": True,
    }
    model = Mock()
    model.invoke.return_value = SimpleNamespace(
        content=json.dumps(
            {
                "reponse": original,
                "fragments": [source["fragment"]],
            }
        )
    )
    request = ChatRequest(question="¿Qué significa ATI?", parcours="documentaire")
    answer = chat(request, lambda _: model, lambda _: [source])
    assert (
        answer.langue == "es"
        and answer.reponse == "ATI significa llegadas turísticas internacionales."
    )
    assert answer.reponse_originale == original
    assert chat(request, lambda _: model, lambda _: []).statut == "refus"


def test_translation_preserves_technical_expressions_and_does_not_accept_modified_tokens():
    original = "Le total des nuitées vaut `somme(nuitees)`."
    source = {
        "fragment": "formules.md#totaux",
        "fichier": "formules.md",
        "section": "Totaux",
        "texte": original,
        "distance_cosinus": 0.2,
        "retenu": True,
    }
    for marker, expected in [("[QVD0]", "traduite"), ("[QVD1]", "indisponible")]:
        model = Mock()
        model.invoke.side_effect = [
            SimpleNamespace(
                content=json.dumps({"reponse": original, "fragments": [source["fragment"]]})
            ),
            SimpleNamespace(content=json.dumps({"texte": f"Total nights are {marker}."})),
        ]
        answer = chat(
            ChatRequest(question="How are nights counted?"),
            lambda _, model=model: model,
            lambda _: [source],
        )
        assert answer.traduction == expected
        if expected == "traduite":
            assert answer.reponse == "Total nights are `somme(nuitees)`."

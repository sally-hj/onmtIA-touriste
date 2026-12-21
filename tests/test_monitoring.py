from runpy import run_path
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from app import main
from app.monitoring import REGISTRY

KPI = {"question": "Combien d’ATI à Agadir en juillet 2025 ?"}
REPORT = {
    "question": "Croise les ATI, les sièges et le budget à Marrakech en août 2025 pour la France."
}


def sample(name, **labels):
    value = REGISTRY.get_sample_value("onmt_" + name, labels)
    assert value is not None
    return value


def requests(route, classe):
    return sample("http_requests_total", route=route, classe=classe)


def test_scrapes_are_excluded_and_labels_are_bounded():
    client = TestClient(main.app)
    before = requests("autre", "4xx")
    static = requests("/static", "4xx")
    invalid = requests("/chat", "4xx")
    assert client.get("/confidentiel?identifiant=prive").status_code == 404
    assert client.get("/static/confidentiel").status_code == 404
    assert client.post("/chat", json={"confidentiel": "prive"}).status_code == 422
    assert requests("autre", "4xx") == before + 1
    assert requests("/static", "4xx") == static + 1
    assert requests("/chat", "4xx") == invalid + 1
    other = requests("autre", "2xx")
    metrics = client.get("/metrics")
    assert metrics.headers["content-type"].startswith("text/plain")
    assert "onmt_http_duration_seconds_bucket" in metrics.text
    assert "confidentiel" not in metrics.text and "prive" not in metrics.text
    assert requests("autre", "2xx") == other
    assert "/metrics" not in metrics.text


def test_metrics_respect_demo_guard(monkeypatch):
    monkeypatch.setenv("ONMT_DEMO_REQUIRED", "1")
    monkeypatch.setenv("ONMT_DEMO_USER", "demo")
    monkeypatch.setenv("ONMT_DEMO_PASSWORD", "local-password-test")
    client = TestClient(run_path(main.__file__)["app"])
    assert client.get("/metrics").status_code == 401
    assert client.get("/metrics", auth=("demo", "local-password-test")).status_code == 200


@pytest.mark.parametrize(
    "question,route,status",
    [
        ("Combien de nuitées à Agadir ?", "chiffree", "clarification"),
        ("Quelle est la température à la surface de Neptune ?", "documentaire", "refus"),
        ("Combien d’ATI à Agadir en janvier 2027 ?", "chiffree", "sans_donnees"),
    ],
)
def test_chat_decisions(monkeypatch, question, route, status):
    monkeypatch.setitem(
        main.app.dependency_overrides, main.get_retriever, lambda: lambda *args, **kwargs: []
    )
    labels = {"parcours": route, "statut": status}
    before = sample("chat_responses_total", **labels)
    duration = sample("chat_duration_seconds_count", parcours=route)
    fallback = sample("chat_fallbacks_total", parcours=route)
    response = TestClient(main.app).post("/chat", json={"question": question})
    assert response.json()["statut"] == status
    assert sample("chat_responses_total", **labels) == before + 1
    assert sample("chat_duration_seconds_count", parcours=route) == duration + 1
    assert sample("chat_fallbacks_total", parcours=route) == fallback


def test_invalid_draft_counts_actual_invocation_and_fallback(monkeypatch):
    model = Mock()
    model.invoke.return_value.content = "invalide"
    monkeypatch.setattr(main, "ollama_model", lambda schema: model)
    calls = sample("ollama_duration_seconds_count")
    before = sample("chat_fallbacks_total", parcours="chiffree")
    result = TestClient(main.app).post("/chat", json=KPI).json()
    assert result["statut_redaction"] == "repli"
    assert model.invoke.call_count > 0
    assert sample("ollama_duration_seconds_count") == calls + model.invoke.call_count
    assert sample("chat_fallbacks_total", parcours="chiffree") == before + 1


@pytest.mark.parametrize("issue,code", [("succes", 200), ("erreur", 500)])
def test_pdf_and_http_failures(monkeypatch, issue, code):
    if code == 500:
        monkeypatch.setattr(main, "render_pdf", Mock(side_effect=RuntimeError("rendu impossible")))
    before = sample("pdf_duration_seconds_count", issue=issue)
    family = f"{code // 100}xx"
    http = requests("/rapport.pdf", family)
    response = TestClient(main.app, raise_server_exceptions=False).post("/rapport.pdf", json=REPORT)
    assert response.status_code == code
    assert sample("pdf_duration_seconds_count", issue=issue) == before + 1
    assert requests("/rapport.pdf", family) == http + 1

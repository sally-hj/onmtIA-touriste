from runpy import run_path
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from app.demo import install_demo_guard


AUTH = ("demo", "test-password-123456")


def test_demo_enabled_at_startup(monkeypatch):
    monkeypatch.setenv("ONMT_DEMO_REQUIRED", "1")
    monkeypatch.setenv("ONMT_DEMO_USER", AUTH[0])
    monkeypatch.setenv("ONMT_DEMO_PASSWORD", AUTH[1])
    entrypoint = Path(__file__).resolve().parents[1] / "app" / "main.py"
    with TestClient(run_path(str(entrypoint))["app"]) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/").status_code == 401
        assert client.get("/", auth=AUTH).status_code == 200


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("ONMT_DEMO_USER", AUTH[0])
    monkeypatch.setenv("ONMT_DEMO_PASSWORD", AUTH[1])
    app = FastAPI()
    install_demo_guard(app)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/chat")
    def chat():
        return {"status": "ok"}

    with TestClient(app) as test_client:
        yield test_client


def test_demo_access_and_size(client):
    assert client.get("/health").status_code == 200
    assert client.post("/chat", json={}).status_code == 401
    assert client.post("/chat", content=b"x" * 16_385, auth=AUTH).status_code == 413


@pytest.mark.parametrize("path", ["/chat", "/rapport.pdf"])
def test_demo_requires_content_length(client, path):
    response = client.post(path, content=iter([b"{}"]), auth=AUTH)
    assert "content-length" not in response.request.headers
    assert response.status_code == 411
    assert response.json() == {"detail": "Content-Length requis."}


def test_demo_sliding_quota(client, monkeypatch):
    now = 0
    monkeypatch.setattr("app.demo.monotonic", lambda: now)
    assert client.post("/chat", json={}, auth=AUTH).status_code == 200
    now = 10
    for _ in range(11):
        assert client.post("/chat", json={}, auth=AUTH).status_code == 200
    now = 59.99
    response = client.post("/chat", json={}, auth=AUTH)
    assert response.status_code == 429
    assert response.headers["retry-after"] == "60"
    now = 60
    assert client.post("/chat", json={}, auth=AUTH).status_code == 200
    assert client.post("/chat", json={}, auth=AUTH).status_code == 429
    now = 70
    for _ in range(11):
        assert client.post("/chat", json={}, auth=AUTH).status_code == 200


def test_demo_requires_credentials(monkeypatch):
    monkeypatch.delenv("ONMT_DEMO_PASSWORD", raising=False)
    with pytest.raises(RuntimeError, match="Identifiants"):
        install_demo_guard(FastAPI())

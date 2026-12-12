from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from app.demo import install_demo_guard


def test_demo_access_and_budget(monkeypatch):
    monkeypatch.setenv("ONMT_DEMO_USER", "demo")
    monkeypatch.setenv("ONMT_DEMO_PASSWORD", "test-password-123456")
    app = FastAPI()
    install_demo_guard(app)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/chat")
    def chat():
        return {"status": "ok"}

    client = TestClient(app)
    auth = ("demo", "test-password-123456")
    assert client.get("/health").status_code == 200
    assert client.post("/chat", json={}).status_code == 401
    assert client.post("/chat", content=b"x" * 16_385, auth=auth).status_code == 413
    for _ in range(12):
        assert client.post("/chat", json={}, auth=auth).status_code == 200
    response = client.post("/chat", json={}, auth=auth)
    assert response.status_code == 429
    assert response.headers["retry-after"] == "60"


def test_demo_requires_credentials(monkeypatch):
    monkeypatch.delenv("ONMT_DEMO_PASSWORD", raising=False)
    with pytest.raises(RuntimeError, match="Identifiants"):
        install_demo_guard(FastAPI())

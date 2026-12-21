"""Mesures par processus. Aucun contenu des échanges ne devient un label."""

from time import perf_counter

from fastapi import Response
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Histogram,
    ProcessCollector,
    generate_latest,
)

REGISTRY = CollectorRegistry()
ProcessCollector(registry=REGISTRY)
SECONDS = (
    0.001,
    0.005,
    0.01,
    0.025,
    0.05,
    0.1,
    0.25,
    0.5,
    1,
    2,
    3,
    5,
    10,
    15,
    20,
    30,
    45,
    60,
    90,
    180,
)
ROUTES = ("/", "/health", "/chat", "/rapport.pdf", "/static", "autre")


def duration(name, help_text, *labels):
    return Histogram(name, help_text, labels, buckets=SECONDS, registry=REGISTRY)


HTTP = Counter(
    "onmt_http_requests_total",
    "Requêtes terminées hors collecte.",
    ("route", "classe"),
    registry=REGISTRY,
)
HTTP_TIME = duration("onmt_http_duration_seconds", "Durée HTTP côté serveur.", "route")
CHAT_TIME = duration(
    "onmt_chat_duration_seconds", "Traitement complet par le moteur Python.", "parcours"
)
CHAT = Counter(
    "onmt_chat_responses_total", "Décisions du chat.", ("parcours", "statut"), registry=REGISTRY
)
FALLBACK = Counter(
    "onmt_chat_fallbacks_total", "Rendus de secours du chat.", ("parcours",), registry=REGISTRY
)
MODEL_TIME = duration(
    "onmt_ollama_duration_seconds", "Appels de génération Ollama, échecs compris."
)
PDF_TIME = duration("onmt_pdf_duration_seconds", "Rendu des octets du PDF.", "issue")

# Publier les séries au repos afin de compter aussi le premier appel entre deux collectes.
for route in ROUTES:
    HTTP_TIME.labels(route)
    for family in ("2xx", "3xx", "4xx", "5xx"):
        HTTP.labels(route, family)
for path in ("documentaire", "chiffree"):
    CHAT_TIME.labels(path)
    FALLBACK.labels(path)
    for status in (
        "ok",
        "refus",
        "clarification",
        "sans_donnees",
        "partiel",
        "sources_indisponibles",
        "fournisseur_indisponible",
        "delai_fournisseur",
    ):
        CHAT.labels(path, status)
for issue in ("succes", "erreur"):
    PDF_TIME.labels(issue)


class HttpMetrics:
    """Middleware ASGI externe à la garde de démo, sans lecture des corps HTTP."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["path"] == "/metrics":
            return await self.app(scope, receive, send)
        path = scope["path"]
        if path.startswith("/static/"):
            path = "/static"
        route = path if path in ROUTES else "autre"
        status = 500
        start = perf_counter()

        async def record_status(message):
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
            await send(message)

        try:
            await self.app(scope, receive, record_status)
        finally:
            HTTP.labels(route, f"{status // 100}xx").inc()
            HTTP_TIME.labels(route).observe(perf_counter() - start)


class TimedModel:
    """Une observation par invocation réelle, y compris une éventuelle seconde tentative."""

    def __init__(self, model):
        self.model = model

    def invoke(self, *args, **kwargs):
        with MODEL_TIME.time():
            return self.model.invoke(*args, **kwargs)


def record_chat(result, seconds):
    CHAT_TIME.labels(result.route).observe(seconds)
    CHAT.labels(result.route, result.statut).inc()
    if result.statut_redaction != "ok":
        FALLBACK.labels(result.route).inc()


def metrics():
    return Response(generate_latest(REGISTRY), headers={"Content-Type": CONTENT_TYPE_LATEST})

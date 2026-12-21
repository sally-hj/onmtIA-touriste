from collections.abc import Callable
from os import environ
from pathlib import Path
from time import perf_counter
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app import monitoring
from app.charts import presentation_charts
from app.chat import ChatRequest, ChatResponse, chat, documentary_search, ollama_model
from app.demo import install_demo_guard
from app.localisation import TEXT
from app.report import render_pdf

app = FastAPI(title="ONMT IA Touriste")
if environ.get("ONMT_DEMO_REQUIRED") == "1":
    install_demo_guard(app)
app.add_middleware(monitoring.HttpMetrics)
app.add_api_route("/metrics", monitoring.metrics, methods=["GET"], include_in_schema=False)
WEB = Path(__file__).with_name("web")
app.mount("/static", StaticFiles(directory=WEB), name="static")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(WEB / "index.html")


def get_model_factory():
    return lambda schema: monitoring.TimedModel(ollama_model(schema))


def get_retriever():
    return documentary_search


@app.post("/chat", responses={503: {"model": ChatResponse}, 504: {"model": ChatResponse}})
def post_chat(
    request: ChatRequest,
    response: Response,
    model_factory: Annotated[Callable | None, Depends(get_model_factory)],
    retrieve: Annotated[Callable, Depends(get_retriever)],
) -> ChatResponse:
    start = perf_counter()
    result = chat(request, model_factory, retrieve)
    monitoring.record_chat(result, perf_counter() - start)
    if result.statut == "delai_fournisseur":
        response.status_code = 504
    elif result.statut in {"sources_indisponibles", "fournisseur_indisponible"}:
        response.status_code = 503
    else:
        result.graphiques = presentation_charts(result)
    return result


@app.post(
    "/rapport.pdf",
    response_class=Response,
    responses={
        200: {"content": {"application/pdf": {}}, "description": "Rapport de synthèse"},
    },
)
def download_report(request: ChatRequest) -> Response:
    request = request.model_copy(update={"format": "note", "parcours": "rapport"})
    result = chat(request, model_factory=None)
    labels = TEXT[result.langue]
    if result.note is None:
        status = 503 if result.statut == "sources_indisponibles" else 422
        raise HTTPException(status, labels.get(result.statut, result.reponse))
    start = perf_counter()
    issue = "erreur"
    try:
        pdf = render_pdf(result)
        issue = "succes"
    finally:
        monitoring.PDF_TIME.labels(issue).observe(perf_counter() - start)
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="rapport-onmt-{result.langue}.pdf"'},
    )

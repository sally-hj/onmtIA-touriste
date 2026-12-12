from os import environ
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.chat import ChatRequest, ChatResponse, Clarification, chat, documentary_search, ollama_model, resolve_selection
from app.demo import install_demo_guard
from app.localisation import TEXT
from app.report import render_pdf

app = FastAPI(title="ONMT IA Touriste")
if environ.get("ONMT_DEMO_REQUIRED") == "1":
    install_demo_guard(app)
WEB = Path(__file__).with_name("web")
app.mount("/static", StaticFiles(directory=WEB), name="static")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(WEB / "index.html")


def get_model_factory():
    return ollama_model


def get_retriever():
    return documentary_search


@app.post("/chat", responses={503: {"model": ChatResponse}, 504: {"model": ChatResponse}})
def post_chat(
    request: ChatRequest,
    response: Response,
    model_factory=Depends(get_model_factory),
    retrieve=Depends(get_retriever),
) -> ChatResponse:
    result = chat(request, model_factory, retrieve)
    if result.statut == "delai_fournisseur":
        response.status_code = 504
    elif result.statut in {"sources_indisponibles", "fournisseur_indisponible"}:
        response.status_code = 503
    return result


@app.post("/rapport.pdf", response_class=Response, responses={
    200: {"content": {"application/pdf": {}}, "description": "Rapport de synthèse"},
})
def download_report(request: ChatRequest) -> Response:
    labels = TEXT[request.langue]
    request = request.model_copy(update={"format": "note", "parcours": "rapport"})
    try:
        selection, _ = resolve_selection(request)
    except Clarification as error:
        raise HTTPException(422, labels["selection_help"]) from error
    if selection is None:
        raise HTTPException(422, labels["selection_help"])
    result = chat(request, model_factory=None)
    if result.note is None:
        status = 503 if result.statut == "sources_indisponibles" else 422
        raise HTTPException(status, labels.get(result.statut, labels["selection_help"]))
    return Response(
        content=render_pdf(result), media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="rapport-onmt-{request.langue}.pdf"'},
    )

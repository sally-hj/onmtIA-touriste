from pathlib import Path

from fastapi import Depends, FastAPI, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.chat import ChatRequest, ChatResponse, chat, documentary_search, ollama_model

app = FastAPI(title="ONMT IA Touriste")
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

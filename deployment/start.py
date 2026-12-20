"""Vérifie le fournisseur et reconstruit l’index avant de servir FastAPI."""

import os
import sys
from socket import create_connection
from time import monotonic, sleep
from urllib.parse import urlsplit

from app import rag
from app.demo import credentials
from app.sources import load_dataset


def main():
    credentials()
    endpoint = urlsplit(os.environ.get("ONMT_OLLAMA_URL", ""))
    if (
        not endpoint.hostname
        or endpoint.scheme not in {"https", "http"}
        or endpoint.username is not None
    ):
        raise SystemExit("Configurez ONMT_OLLAMA_URL avec une URL Ollama sans identifiants.")
    if endpoint.scheme == "http" and endpoint.hostname not in {"host.docker.internal", "127.0.0.1"}:
        raise SystemExit("HTTPS est requis pour le fournisseur distant.")
    if endpoint.scheme == "http" and os.environ.get("ONMT_OLLAMA_TOKEN"):
        raise SystemExit("Le fournisseur HTTP local doit être utilisé sans jeton.")
    load_dataset()
    if endpoint.hostname == "127.0.0.1":
        deadline = monotonic() + 90
        while True:
            try:
                with create_connection((endpoint.hostname, endpoint.port or 80), timeout=2):
                    break
            except OSError:
                if monotonic() >= deadline:
                    raise SystemExit("Ollama interne indisponible après 90 secondes.") from None
                sleep(1)
    try:
        if not rag.configured_chat(num_predict=8).invoke("Reply with OK.").content:
            raise ValueError("Réponse vide")
        ids = rag.index_corpus(rag.INDEX_DIR, rag.CORPUS_DIR, rag.configured_embeddings())
    except Exception as error:
        raise SystemExit(
            f"Vérification Ollama ou indexation en échec ({type(error).__name__})."
        ) from None
    print(f"QVD validés, Ollama joignable, {len(ids)} fragments indexés.", flush=True)
    os.execv(
        sys.executable,
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "0.0.0.0",
            "--port",
            "8000",
            "--no-access-log",
        ],
    )


if __name__ == "__main__":
    main()

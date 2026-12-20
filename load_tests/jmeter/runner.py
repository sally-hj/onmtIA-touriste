"""Pilote JMeter sur un serveur ONMT éphémère lié exclusivement à la boucle locale."""

import argparse
import csv
import json
import logging
import os
import platform
import socket
import subprocess
import tempfile
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from threading import Thread
from types import SimpleNamespace

import uvicorn
from starlette.responses import Response

from app import rag

HERE = Path(__file__).resolve().parent
PROFILES = {
    "validation": (1, 1, 0),
    "charge": (3, 5, 1),
    "stress": (6, 4, 0),
    "ollama": (1, 4, 0),
}
LABELS = ("Sante", "Documentaire", "Intermodules", "PDF")


def configuration(profile, vus=None, loops=None, ramp=None):
    defaults = PROFILES[profile]
    users, cycles, seconds = (
        fallback if value is None else value
        for value, fallback in zip((vus, loops, ramp), defaults, strict=True)
    )
    real = profile == "ollama"
    if not 1 <= users <= (1 if real else 6) or not 1 <= cycles <= (4 if real else 5):
        raise ValueError("Budget dépassé (simulation 6 × 5, Ollama 1 × 4 au maximum)")
    if not 0 <= seconds <= 10:
        raise ValueError("Montée en charge limitée à 0–10 secondes")
    return {"vus": users, "loops": cycles, "ramp": seconds, "timeout": 165000 if real else 30000}


def application(real, index, ollama_port=11434):
    if real:
        os.environ["ONMT_OLLAMA_URL"] = f"http://127.0.0.1:{ollama_port}"
        os.environ.pop("ONMT_OLLAMA_TOKEN", None)
        os.environ["NO_PROXY"] = os.environ["no_proxy"] = "localhost,127.0.0.1"
        from app.main import app

        rag.INDEX_DIR = index
        rag.index_corpus(index, rag.CORPUS_DIR, rag.configured_embeddings())
        return app

    from load_tests.simulateur import SimulatedModel, app, get_model_factory, get_retriever

    doc = next(d for d in rag.read_corpus(rag.CORPUS_DIR) if d.id == "formules.md#dms")
    hit = {**doc.metadata, "texte": doc.page_content, "retenu": True, "distance_cosinus": 0.0}

    class Model(SimulatedModel):
        def invoke(self, messages):
            payload = json.loads(messages[1][1])
            if "extraits" not in payload:
                return super().invoke(messages)
            excerpt = payload["extraits"][0]
            draft = {
                "reponse": excerpt["texte"].split("\n\n", 1)[1],
                "fragments": [excerpt["fragment"]],
            }
            return SimpleNamespace(content=json.dumps(draft))

    app.dependency_overrides[get_retriever] = lambda: lambda question: [hit]
    app.dependency_overrides[get_model_factory] = lambda: lambda schema: Model()
    return app


def limited(app, cycles):
    # Un seul événement HTTP à la fois avant le premier await sur la boucle Uvicorn.
    remaining = {"/health": cycles, "/chat": 2 * cycles, "/rapport.pdf": cycles}

    async def serve(scope, receive, send):
        if scope["type"] == "http":
            path = scope["path"]
            if remaining.get(path, 0) <= 0:
                return await Response(status_code=429)(scope, receive, send)
            remaining[path] -= 1
        await app(scope, receive, send)

    return serve


def check_results(folder, cycles):
    with (folder / "resultats.jtl").open(encoding="utf-8") as stream:
        samples = list(csv.DictReader(stream))
    counts = Counter(row["label"] for row in samples)
    failed = [r for r in samples if r["success"] != "true" or r["responseCode"] != "200"]
    print(f"{len(samples)} requêtes, {len(failed)} en échec, détail dans {folder}")
    expected = dict.fromkeys(LABELS, cycles)
    if counts != expected or failed:
        raise SystemExit(f"Échec HTTP, assertion ou volume incomplet. Comptages {dict(counts)}")
    stats = json.loads((folder / "html/statistics.json").read_text())
    if not (folder / "html/index.html").is_file() or stats["Total"]["sampleCount"] != len(samples):
        raise SystemExit("Rapport HTML incomplet")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profil", choices=PROFILES)
    parser.add_argument("--ollama-port", type=int, default=11434, help="Port local sur 127.0.0.1")
    for name in ("vus", "loops", "ramp"):
        parser.add_argument("--" + name, type=int)
    args = parser.parse_args()
    if not 1 <= args.ollama_port <= 65535:
        parser.error("Port local Ollama invalide")
    try:
        options = configuration(args.profil, args.vus, args.loops, args.ramp)
    except ValueError as exc:
        parser.error(str(exc))
    home = Path(os.getenv("JMETER_HOME", Path.home() / "Downloads/apache-jmeter"))
    jar = home / "bin/ApacheJMeter.jar"
    if not jar.is_file():
        parser.error("Définir JMETER_HOME vers Apache JMeter 5.6.3")
    if os.getenv("ONMT_DEMO_REQUIRED") == "1":
        parser.error("Lancer dans un environnement local indépendant de la démo protégée")
    real = args.profil == "ollama"
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    folder = rag.ROOT / "artifacts/jmeter" / stamp / args.profil
    folder.mkdir(parents=True)
    print(folder, flush=True)
    config = {
        **options,
        "profil": args.profil,
        "modele": [rag.CHAT_MODEL, rag.EMBEDDING_MODEL] if real else "simulation",
        "port_ollama": args.ollama_port if real else None,
        "plateforme": platform.platform(),
        "python": platform.python_version(),
        "debut_utc": stamp,
        "requetes_prevues": 4 * options["vus"] * options["loops"],
    }
    (folder / "configuration.json").write_text(json.dumps(config, indent=2) + "\n")
    with tempfile.TemporaryDirectory() as tmp, socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        app = limited(
            application(real, Path(tmp) / "index", args.ollama_port),
            options["vus"] * options["loops"],
        )
        server = uvicorn.Server(uvicorn.Config(app, log_level="warning", access_log=False))
        if real:
            handler = logging.FileHandler(folder / "fastapi.log", encoding="utf-8")
            handler.setFormatter(logging.Formatter("%(asctime)s %(name)s %(message)s"))
            for logger in (logging.getLogger("uvicorn.access"), rag.logger):
                logger.setLevel(logging.INFO)
                logger.addHandler(handler)
        thread = Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + 15
            while not server.started:
                if not thread.is_alive() or time.monotonic() > deadline:
                    raise RuntimeError("Serveur local indisponible")
                time.sleep(0.05)
            command = [
                "java",
                "-Djava.awt.headless=true",
                "-Xmx512m",
                "-jar",
                str(jar),
                "-n",
                "-t",
                str(HERE / "onmt.jmx"),
                "-Jjmeterengine.nongui.port=0",
                "-Jjmeter.reportgenerator.overall_granularity=1000",
                "-Jjmeter.save.saveservice.assertion_results_failure_message=true",
                "-Jhttpclient4.retrycount=0",
                f"-Jport={port}",
                *(f"-J{k}={v}" for k, v in options.items()),
                "-l",
                str(folder / "resultats.jtl"),
                "-j",
                str(folder / "jmeter.log"),
                "-e",
                "-o",
                str(folder / "html"),
            ]
            subprocess.run(command, check=True, timeout=1500 if real else 300)
        finally:
            server.should_exit = True
            thread.join(timeout=10)
            if real:
                for logger in (logging.getLogger("uvicorn.access"), rag.logger):
                    logger.removeHandler(handler)
                handler.close()
    check_results(folder, options["vus"] * options["loops"])


if __name__ == "__main__":
    main()

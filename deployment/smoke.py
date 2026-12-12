"""Vérifie la santé, le contrôle d’accès et les preuves sur une instance démarrée."""

import argparse
from base64 import b64encode
import json
import os
from time import monotonic, sleep
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    args = parser.parse_args()
    base = args.url.rstrip("/")
    parsed = urlsplit(base)
    if parsed.scheme != "https" and parsed.hostname not in {"127.0.0.1", "localhost"}:
        parser.error("Une URL distante doit utiliser HTTPS.")
    encoded = b64encode(f"{os.environ['ONMT_DEMO_USER']}:{os.environ['ONMT_DEMO_PASSWORD']}".encode()).decode()

    def get_json(path, question=None):
        headers = {}
        body = None
        if question:
            headers = {"Authorization": "Basic " + encoded, "Content-Type": "application/json"}
            body = json.dumps({"question": question}).encode()
        with urlopen(Request(base + path, data=body, headers=headers), timeout=60 if question else 5) as result:
            return json.load(result)

    deadline = monotonic() + 120
    while True:
        try:
            assert get_json("/health") == {"status": "ok"}
            break
        except (URLError, ConnectionError, TimeoutError):
            if monotonic() >= deadline:
                raise
            sleep(3)
    print("GET /health 200", flush=True)

    try:
        urlopen(base + "/", timeout=10).close()
    except HTTPError as error:
        if error.code != 401:
            raise
    else:
        raise RuntimeError("La démo est accessible sans identifiants.")
    print("GET / sans identifiants 401", flush=True)

    doc = get_json("/chat", "Comment calcule-t-on la croissance des ATI ?")
    assert doc["route"] == "documentaire" and doc["statut"] == "ok"
    assert any(item["fragment"] == "formules.md#croissance" for item in doc["citations"]), doc["citations"]
    print("POST /chat documentaire 200 · formules.md#croissance", flush=True)

    data = get_json("/chat", "How many international tourist arrivals were recorded in Agadir in July 2025?")
    assert data["route"] == "chiffree" and data["statut"] == "ok"
    indicator = data["donnees"]["indicateurs"]["ati"]
    assert indicator["valeur"] == 7065 and indicator["filtres"]["marche"] is None
    assert any(item["fichier"].endswith("/performance.qvd") and "ati" in item["champs"]
               for item in indicator["sources"])
    print("POST /chat chiffré 200 · Agadir, 2025-07, tous marchés · 7065 arrivées · performance.qvd/ati")


if __name__ == "__main__":
    main()

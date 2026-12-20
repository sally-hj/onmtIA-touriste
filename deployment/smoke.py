"""Vérifie la santé, le contrôle d’accès et les preuves sur une instance démarrée."""

import argparse
import json
import os
from base64 import b64encode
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
    encoded = b64encode(
        f"{os.environ['ONMT_DEMO_USER']}:{os.environ['ONMT_DEMO_PASSWORD']}".encode()
    ).decode()

    def authenticated(path, payload=None):
        headers = {"Authorization": "Basic " + encoded}
        body = None
        if payload:
            headers["Content-Type"] = "application/json"
            body = json.dumps(payload).encode()
        return urlopen(Request(base + path, data=body, headers=headers), timeout=90)

    def chat(question):
        with authenticated("/chat", {"question": question}) as result:
            return json.load(result)

    deadline = monotonic() + 240
    while True:
        try:
            with urlopen(base + "/health", timeout=30) as result:
                assert json.load(result) == {"status": "ok"}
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

    with authenticated("/") as page:
        assert page.status == 200 and page.headers.get_content_type() == "text/html"
    print("GET / avec identifiants 200", flush=True)

    doc = chat("Comment calcule-t-on la croissance des ATI ?")
    assert doc["route"] == "documentaire" and doc["statut"] == "ok"
    assert any(item["fragment"] == "formules.md#croissance" for item in doc["citations"]), doc[
        "citations"
    ]
    print("POST /chat documentaire 200 · formules.md#croissance", flush=True)

    data = chat("How many international tourist arrivals were recorded in Agadir in July 2025?")
    assert data["route"] == "chiffree" and data["statut"] == "ok"
    indicator = data["donnees"]["indicateurs"]["ati"]
    assert indicator["valeur"] == 7065 and indicator["filtres"]["marche"] is None
    assert any(
        item["fichier"].endswith("/performance.qvd") and "ati" in item["champs"]
        for item in indicator["sources"]
    )
    print(
        "POST /chat chiffré 200 · Agadir, 2025-07, tous marchés · 7065 arrivées · performance.qvd/ati"
    )

    report = {
        "question": "Note de synthèse",
        "filtres": {
            "indicateur": "croise",
            "periode": {"debut": "2025-08", "fin": "2025-08"},
            "destination": "Marrakech",
            "marche": "France",
        },
    }
    with authenticated("/rapport.pdf", report) as response:
        assert response.status == 200 and response.headers.get_content_type() == "application/pdf"
        assert response.headers.get_content_disposition() == "attachment"
        pdf = response.read()
        assert pdf.startswith(b"%PDF-") and pdf.rstrip().endswith(b"%%EOF")
    print(f"POST /rapport.pdf 200 · Marrakech, France, août 2025 · {len(pdf)} octets")


if __name__ == "__main__":
    main()

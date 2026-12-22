"""Vérifie la santé, le contrôle d’accès et les preuves sur une instance démarrée."""

import argparse
import json
import os
import re
from base64 import b64encode
from time import monotonic, sleep
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument(
        "--metrics", action="store_true", help="Contrôler la collecte protégée depuis la phase 8.4"
    )
    args = parser.parse_args()
    base = args.url.rstrip("/")
    parsed = urlsplit(base)
    local = parsed.hostname in {"127.0.0.1", "localhost"} and parsed.scheme in {"http", "https"}
    revision = os.getenv("REVISION", "")
    green = re.fullmatch(r"ca-onmt-ai--s[a-f0-9]{8}-[0-9]+-1", revision) and base == (
        f"https://{revision}.salmonrock-aeb5bbd5.francecentral.azurecontainerapps.io"
    )
    if (
        not local
        and not green
        and base != "https://ca-onmt-ai.salmonrock-aeb5bbd5.francecentral.azurecontainerapps.io"
    ):
        parser.error("Seules la démo ONMT HTTPS et la boucle locale sont autorisées.")
    if (
        parsed.username is not None
        or parsed.query
        or parsed.path
        or parsed.fragment
        or not __debug__
    ):
        parser.error("Origine seule et assertions actives requises.")
    urlopen = build_opener(NoRedirect()).open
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

    if args.metrics:
        try:
            urlopen(base + "/metrics", timeout=10).close()
        except HTTPError as error:
            if error.code != 401:
                raise
        else:
            raise RuntimeError("Métriques accessibles sans authentification.")
        with authenticated("/metrics") as response:
            lines = response.read().decode().splitlines()
            assert response.status == 200 and response.headers.get_content_type() == "text/plain"
            for prefix in (
                'onmt_chat_responses_total{parcours="documentaire",statut="ok"}',
                'onmt_chat_responses_total{parcours="chiffree",statut="ok"}',
                'onmt_pdf_duration_seconds_count{issue="succes"}',
            ):
                assert any(
                    line.startswith(prefix + " ") and float(line.split()[-1]) >= 1 for line in lines
                ), prefix
        print("GET /metrics 401 puis 200 · documentaire, KPI et PDF observés")


if __name__ == "__main__":
    main()

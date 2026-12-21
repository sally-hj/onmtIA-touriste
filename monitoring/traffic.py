"""Exerce exclusivement la pile Compose locale, sans démarrer une seconde API."""

import argparse
import json
import os
import subprocess
from datetime import datetime, timezone
from http.client import HTTPConnection
from pathlib import Path

from load_tests.jmeter.runner import HERE, check_results, configuration


def request(path, payload=None, expected=200):
    connection = HTTPConnection("127.0.0.1", 8084, timeout=165)
    try:
        body = json.dumps(payload) if payload is not None else None
        connection.request(
            "POST" if body else "GET", path, body, {"Content-Type": "application/json"}
        )
        response = connection.getresponse()
        content = response.read()
        if response.status != expected:
            raise SystemExit(f"{path} HTTP {response.status}, attendu {expected}")
        return content
    finally:
        connection.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--test-alerte",
        action="store_true",
        help="Envoyer uniquement six erreurs HTTP 422 volontaires",
    )
    args = parser.parse_args()
    title = json.loads(request("/openapi.json"))["info"]["title"]
    if title != "ONMT IA Touriste" or b"onmt_http_requests_total" not in request("/metrics"):
        raise SystemExit("API locale instrumentée introuvable")
    if args.test_alerte:
        for _ in range(6):
            request("/chat", {}, expected=422)
        print("6 réponses HTTP 422 provoquées sur /chat")
        return

    jar = (
        Path(os.getenv("JMETER_HOME", Path.home() / "Downloads/apache-jmeter"))
        / "bin/ApacheJMeter.jar"
    )
    if not jar.is_file():
        parser.error("Définir JMETER_HOME vers Apache JMeter 5.6.3")
    request("/")
    for question in (
        "Combien de nuitées à Agadir ?",
        "Quelle est la température à la surface de Neptune ?",
        "Combien d’ATI à Agadir en janvier 2027 ?",
    ):
        result = json.loads(request("/chat", {"question": question}))
        print(result["route"], result["statut"], flush=True)

    options = configuration("ollama")
    folder = Path("artifacts/monitoring") / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    folder.mkdir(parents=True)
    subprocess.run(
        [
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
            "-Jport=8084",
            *(f"-J{k}={v}" for k, v in options.items()),
            "-l",
            str(folder / "resultats.jtl"),
            "-j",
            str(folder / "jmeter.log"),
            "-e",
            "-o",
            str(folder / "html"),
        ],
        check=True,
        timeout=1500,
    )
    check_results(folder, options["vus"] * options["loops"])


if __name__ == "__main__":
    main()

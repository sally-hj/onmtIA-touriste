"""Refuser les preuves manquantes, incomplètes ou issues d'un autre candidat."""

import json
import os
import re
import sqlite3
import sys
from contextlib import closing
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(artifacts, batch, sha, run):
    require(re.fullmatch("[0-9a-f]{40}", sha), "SHA invalide")
    expected = {"couverture-python", "couverture-javascript"}
    for prefix in (
        "ct-rapide",
        "ct-ragas-mlflow",
        "jmeter-validation",
        "jmeter-charge",
        "jmeter-stress",
        "jmeter-ollama",
        "recette",
    ):
        expected.add(f"{prefix}-{sha}")
    found = {
        item["name"]
        for item in artifacts
        if item["workflow_run"]["head_sha"] == sha
        and str(item["workflow_run"]["id"]) == run
        and not item["expired"]
        and item["size_in_bytes"] > 0
    }
    require(expected <= found, f"Artefacts manquants pour ce run : {sorted(expected-found)}")
    origin = json.loads((batch / "provenance.json").read_text())
    require(
        origin["git_sha"] == sha and origin["sources_modifiees"] is False, "Sources CT divergentes"
    )
    reports = json.loads((batch / "comparaison.json").read_text())
    validate_reports(reports, sha)
    return reports


def verify_mlflow(database, reports, lot, sha):
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        for report in reports:
            params = dict(
                db.execute(
                    "SELECT key, value FROM params JOIN runs USING (run_uuid) "
                    "WHERE run_uuid = ? AND status = 'FINISHED' AND lifecycle_stage = 'active'",
                    (report["run_id"],),
                )
            )
            require(
                params.get("lot") == lot
                and params.get("git_sha") == sha
                and params.get("top_k") == str(report["top_k"]),
                "Run MLflow incomplet ou étranger au candidat",
            )


def validate_reports(reports, sha):
    require([r["top_k"] for r in reports] == [3, 5], "Paire top_k incomplète")
    require(len({r["run_id"] for r in reports}) == 2, "Runs MLflow distincts requis")
    for row in reports:
        k = row["top_k"]
        require(re.fullmatch("[0-9a-f]{32}", row["run_id"]), "Run MLflow invalide")
        require(
            row["cas_total"] == 21 and not row["echecs"] and not row["erreurs_total"],
            f"Échec CT k={k}",
        )
        for metric in ("fidelite", "pertinence", "precision_contextes"):
            require(
                0 < row[metric + "_notes"] == row[metric + "_tentatives"],
                f"Mesure incomplète {metric}",
            )
        for key, n in (
            ("numerique_valeurs", 8),
            ("numerique_sources", 8),
            ("numerique_filtres", 8),
            ("refus_correct", 5),
        ):
            require(row[key + "_corrects"] == n, f"Régression {key}")
        print(f"k={k}, run MLflow {row['run_id']}, SHA {sha}")


if __name__ == "__main__":
    listing, folder = map(Path, sys.argv[1:])
    (report,) = folder.glob("*/comparaison.json")
    runs = validate(
        json.loads(listing.read_text())["artifacts"],
        report.parent,
        os.environ["GITHUB_SHA"],
        os.environ["GITHUB_RUN_ID"],
    )
    verify_mlflow(
        folder.parent.parent / "mlflow.db", runs, report.parent.name, os.environ["GITHUB_SHA"]
    )

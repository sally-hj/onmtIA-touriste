"""Les tests du verrou n'utilisent ni GitHub ni Azure."""

import json
import os
import sqlite3
import subprocess
from contextlib import closing
from pathlib import Path

import pytest

from deployment import smoke
from deployment.evidence import validate, validate_reports, verify_mlflow
from deployment.verify_revision import BASELINE, HOST, expected_images, verify

ROOT = Path(__file__).resolve().parents[1]
SHA = "a" * 40


@pytest.mark.parametrize(
    "change",
    [
        {},
        {"AZURE_DEPLOY_ENABLED": "false"},
        {"AZURE_DEPLOY_ENABLED": "TRUE"},
        {"AZURE_DEPLOY_ENABLED": ""},
        {"GITHUB_EVENT_NAME": "push"},
        {"GITHUB_REF": "refs/heads/dev"},
        {"DEPLOY_SHA": "b" * 40},
        {"GITHUB_RUN_ATTEMPT": "2"},
        {"REMOTE_HEAD": "c" * 40},
        {"LOCAL_HEAD": "d" * 40},
        {"GITHUB_REPOSITORY": "other/fork"},
    ],
)
def test_manual_gate(tmp_path, change):
    for tool, name in (("git", "LOCAL_HEAD"), ("gh", "REMOTE_HEAD")):
        command = tmp_path / tool
        command.write_text(f'#!/bin/sh\necho "${name}"\n')
        command.chmod(0o700)
    env = {
        "PATH": f"{tmp_path}{os.pathsep}/usr/bin:/bin",
        "GITHUB_REF": "refs/heads/main",
        "GITHUB_REPOSITORY": "sally-hj/onmtIA-touriste",
        "GITHUB_SHA": SHA,
        "REMOTE_HEAD": SHA,
        "LOCAL_HEAD": SHA,
        "GITHUB_EVENT_NAME": "workflow_dispatch",
        "GITHUB_RUN_ATTEMPT": "1",
        "DEPLOY_SHA": SHA,
        "AZURE_DEPLOY_ENABLED": "true",
        **change,
    }
    result = subprocess.run(["bash", str(ROOT / "deployment/authorize.sh")], env=env, check=False)
    assert (result.returncode == 0) == (not change)


def test_revision_health_and_pair():
    app = {
        "latestRevisionName": BASELINE["revision"],
        "latestReadyRevisionName": BASELINE["revision"],
        "configuration": {
            "activeRevisionsMode": "Single",
            "ingress": {"fqdn": HOST, "allowInsecure": False},
        },
    }
    state = {
        "healthState": "Healthy",
        "active": True,
        "trafficWeight": 100,
        "template": {
            "scale": {"minReplicas": 0, "maxReplicas": 1},
            "containers": [
                {"name": name, "image": ref} for name, ref in expected_images(BASELINE).items()
            ],
        },
    }
    revision = {"name": BASELINE["revision"], "properties": state}
    verify(app, [revision], BASELINE)
    for change in [{"healthState": "Unhealthy"}, {"trafficWeight": 90}]:
        with pytest.raises(ValueError):
            verify(app, [{**revision, "properties": {**state, **change}}], BASELINE)
    with pytest.raises(ValueError):
        verify(app, [revision], {**BASELINE, "ollama": "sha256:" + "1" * 64})
    with pytest.raises(ValueError):
        verify(app, [revision, revision], BASELINE)


def test_evidence_belongs_to_current_run(tmp_path):
    names = ["couverture-python", "couverture-javascript"] + [
        f"{kind}-{SHA}"
        for kind in (
            "ct-rapide",
            "ct-ragas-mlflow",
            "jmeter-validation",
            "jmeter-charge",
            "jmeter-stress",
            "jmeter-ollama",
            "recette",
        )
    ]
    artifacts = [
        {
            "name": n,
            "size_in_bytes": 1,
            "expired": False,
            "workflow_run": {"head_sha": SHA, "id": 7},
        }
        for n in names
    ]
    # Une paire historique complète fournit le format réel des rapports, sans appel au juge.
    source = ROOT / "docs/phase8/preuves-8.2/comparaison.json"
    reports = json.loads(source.read_text())
    (tmp_path / "comparaison.json").write_text(json.dumps(reports))
    origin = tmp_path / "provenance.json"
    origin.write_text(json.dumps({"git_sha": SHA, "sources_modifiees": False}))
    validate(artifacts, tmp_path, SHA, "7")
    for invalid in (artifacts[:-1], [{**artifacts[0], "expired": True}, *artifacts[1:]]):
        with pytest.raises(ValueError):
            validate(invalid, tmp_path, SHA, "7")
    with pytest.raises(ValueError):
        validate(artifacts, tmp_path, SHA, "8")
    for change in ({"git_sha": "c" * 40}, {"sources_modifiees": True}):
        origin.write_text(json.dumps({"git_sha": SHA, "sources_modifiees": False, **change}))
        with pytest.raises(ValueError):
            validate(artifacts, tmp_path, SHA, "7")


@pytest.mark.parametrize(
    "change",
    [
        {"top_k": 3},
        {"cas_total": 20},
        {"erreurs_total": 1},
        {"fidelite_notes": 0},
        {"numerique_valeurs_corrects": 7},
    ],
)
def test_partial_campaign_blocks_delivery(tmp_path, change):
    reports = json.loads((ROOT / "docs/phase8/preuves-8.2/comparaison.json").read_text())
    reports[-1].update(change)
    with pytest.raises(ValueError):
        validate_reports(reports, SHA)


def test_only_completed_mlflow_runs_for_candidate(tmp_path):
    database = tmp_path / "mlflow.db"
    report = {"run_id": "a" * 32, "top_k": 3}
    with closing(sqlite3.connect(database)) as db:
        db.executescript("""
        CREATE TABLE runs (run_uuid TEXT, status TEXT, lifecycle_stage TEXT);
        CREATE TABLE params (run_uuid TEXT, key TEXT, value TEXT);
        """)
        db.execute("INSERT INTO runs VALUES (?, 'FINISHED', 'active')", (report["run_id"],))
        db.executemany(
            "INSERT INTO params VALUES (?,?,?)",
            [
                (report["run_id"], key, value)
                for key, value in [("lot", "lot"), ("top_k", "3"), ("git_sha", SHA)]
            ],
        )
        db.commit()
        verify_mlflow(database, [report], "lot", SHA)
        for lot, sha in (("other", SHA), ("lot", "b" * 40)):
            with pytest.raises(ValueError):
                verify_mlflow(database, [report], lot, sha)
        db.execute("UPDATE runs SET status='FAILED'")
        db.commit()
        with pytest.raises(ValueError):
            verify_mlflow(database, [report], "lot", SHA)


@pytest.mark.parametrize(
    "url",
    [
        "http://example.org",
        "https://example.org",
        "http://user@localhost",
        "http://localhost/other",
    ],
)
def test_smoke_rejects_untrusted_origin(monkeypatch, url):
    monkeypatch.setattr("sys.argv", ["smoke.py", url])
    with pytest.raises(SystemExit) as failure:
        smoke.main()
    assert failure.value.code == 2

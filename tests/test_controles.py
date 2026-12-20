"""Tests du contrat CT sans téléchargement ni appel aux modèles."""

import json

import pytest

from evaluation.controles import CASES, failures, quick_check, validate_cases


@pytest.fixture
def cases():
    return json.loads(CASES.read_text(encoding="utf-8"))


def test_fast_evaluation_checks_real_qvd_and_preserves_references(cases):
    report = quick_check(cases)
    assert len(report["cas"]) == 11 and not report["echecs"]
    assert all(c["lot"] == "evaluation" for c in report["cas"])
    assert sorted(c["statut"] for c in report["cas"]) == ["clarification"] * 2 + ["ok"] * 8 + [
        "sans_donnees"
    ]
    assert cases == json.loads(CASES.read_text(encoding="utf-8"))


@pytest.mark.parametrize("field", ["id", "question"])
def test_rejects_leakage_between_calibration_and_evaluation(cases, field):
    cases[-1][field] = cases[0][field]
    with pytest.raises(ValueError):
        validate_cases(cases)


def test_rejects_unknown_document_reference(cases):
    cases[0]["sources_attendues"] = ["inconnu.md#section"]
    with pytest.raises(ValueError, match="Source documentaire"):
        validate_cases(cases)


def test_wrong_kpi_blocks_fast_check_without_changing_dataset(cases):
    case = next(c for c in cases if c["id"] == "KPI-01")
    case["valeurs_attendues"]["ati"]["valeur"] += 1
    assert quick_check(cases)["echecs"] == ["KPI-01 : valeur_correcte"]


def test_unretained_citation_blocks_real_evaluation():
    row = {
        "id": "DOC",
        "categorie": "documentaire",
        "statut": "ok",
        "citations": [{"fragment": "test"}],
        "extraits": [{"fragment": "test", "retenu": False}],
    }
    assert failures([row])
    row["extraits"][0]["retenu"] = True
    assert not failures([row])

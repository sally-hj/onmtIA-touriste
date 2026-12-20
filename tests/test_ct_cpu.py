"""Contrat de la campagne CPU, avec les dépendances d'évaluation et sans serveur."""

import asyncio
import json
from unittest.mock import AsyncMock, Mock, patch

import httpx
import pytest
from pydantic import BaseModel


@pytest.fixture(scope="module")
def runner():
    # La CI applicative légère n'installe pas requirements-eval.txt.
    pytest.importorskip("ragas")
    from evaluation import runner

    return runner


class Verdict(BaseModel):
    valide: bool


def test_cpu_timeout_only_changes_judge_transport(runner):
    with (
        patch("evaluation.juge.Client") as client,
        patch("evaluation.juge.SearchEmbeddings") as embed,
    ):
        metrics = runner.build_metrics("qwen2.5:3b", timeout=180)
        client.assert_called_once_with(host="http://127.0.0.1:11434", timeout=180)
        assert embed.call_args.kwargs["client_kwargs"]["timeout"] == 45
        judge = metrics["fidelite"].llm
        assert all(metric.llm is judge for metric in metrics.values())
        call = client.return_value.chat
        call.return_value.done_reason = "stop"
        call.return_value.message.content = '{"valide": true}'
        assert judge.generate("test", Verdict).valide
        assert call.call_args.kwargs["options"] == {
            "temperature": 0,
            "seed": 42,
            "num_predict": 600,
            "num_ctx": 4096,
        }
        call.return_value.done_reason = "length"
        with pytest.raises(ValueError, match="tronquée"):
            judge.generate("test", Verdict)


def test_invalid_timeout_rejected_before_calling_ollama(runner, monkeypatch):
    monkeypatch.setattr("sys.argv", ["runner", "--ct", "--judge-timeout", "0"])
    with pytest.raises(SystemExit) as error:
        runner.main()
    assert error.value.code == 2


def test_read_timeout_keeps_missing_score_and_checkpoint(runner, tmp_path):
    with patch("evaluation.juge.Client") as client:
        call = client.return_value.chat
        call.side_effect = httpx.ReadTimeout("timed out")
        metrics = runner.build_metrics("qwen2.5:3b", timeout=180)
        # Une note nulle valide doit rester distincte d'une note absente.
        metrics["pertinence"] = Mock(ascore=AsyncMock(return_value=Mock(value=0.0)))
        row = {
            "id": "DOC-05",
            "categorie": "documentaire",
            "question": "Quelle est la formule de croissance des arrivées ?",
            "reference": "La croissance est exprimée en pourcentage.",
            "reponse": "La croissance est exprimée en pourcentage.",
            "extraits": [{"texte": "Croissance des arrivées", "retenu": True}],
            "ragas": dict.fromkeys(metrics),
            "erreurs": {},
            "non_admissible": {},
        }
        checkpoint = tmp_path / "chat_3.json"
        asyncio.run(runner.score_documents([row], metrics, {"DOC-05"}, checkpoint))
        (saved,) = json.loads(checkpoint.read_text())
        assert saved["ragas"] == {"fidelite": None, "pertinence": 0, "precision_contextes": None}
        assert saved["erreurs"] == {
            "fidelite": "ReadTimeout: timed out",
            "precision_contextes": "ReadTimeout: timed out",
        }
        assert call.call_count == 2


def test_missing_faithfulness_is_still_blocking(runner, tmp_path):
    with (
        patch.object(runner, "mlflow"),
        patch.object(runner, "summarize", return_value={"fidelite_notes": 0}),
    ):
        report = runner.log_run(
            tmp_path,
            {"top_k": 3, "git_sha": "test", "juge_options": {}},
            [],
            {"fidelite": set(), "pertinence": {"DOC-05"}, "precision_contextes": {"DOC-05"}},
        )
    assert report["echecs"] == ["Aucun score apparié pour fidelite"]

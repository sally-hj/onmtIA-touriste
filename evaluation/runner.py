"""Compare deux top_k, exporte les cas et crée deux runs MLflow locaux."""

import argparse
import asyncio
import json
import os
from collections import Counter
from hashlib import sha256
from importlib.metadata import version
from math import isclose, isfinite
from pathlib import Path
from statistics import mean, median, quantiles
from time import perf_counter
from uuid import uuid4

os.environ.setdefault("RAGAS_DO_NOT_TRACK", "true")
os.environ.setdefault("MLFLOW_DISABLE_TELEMETRY", "true")

import mlflow
from ollama import Client

from app import rag
from app.chat import ChatRequest, chat
from app.sources import DATA_DIR
from evaluation.juge import JUDGE_OPTIONS, JUDGE_TIMEOUT, build_metrics

CASES = Path(__file__).with_name("cas.json")
OUTPUT = rag.ROOT / "artifacts" / "evaluation"
THRESHOLDS = (0.45, 0.60, 0.70)
EXPECTED_METRICS = ("fidelite", "pertinence", "precision_contextes")


def write_json(path, value):
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )


def calibrate(store, cases):
    """Teste la présence de preuves sans consulter le lot évalué."""
    retrievals = {
        case["id"]: rag.search(store, case["question"], top_k=3, max_distance=2) for case in cases
    }
    results = []
    for threshold in THRESHOLDS:
        decisions = {}
        for case in cases:
            retained = {
                hit["fragment"]
                for hit in retrievals[case["id"]]
                if hit["distance_cosinus"] <= threshold
            }
            expected = set(case["sources_attendues"])
            decisions[case["id"]] = bool(retained & expected) if expected else not retained
        results.append(
            {"seuil": threshold, "corrects": sum(decisions.values()), "decisions": decisions}
        )
    best = max(results, key=lambda item: (item["corrects"], -abs(item["seuil"] - rag.MAX_DISTANCE)))
    return best["seuil"], {"top_k": 3, "cas": cases, "essais": results, "extraits": retrievals}


def check_proofs(case, output):
    expected = case.get("valeurs_attendues")
    indicators = (output.get("donnees") or {}).get("indicateurs", {})
    citations = {item["fragment"] for item in output.get("citations", [])}
    check = {"statut_correct": output.get("statut") == case["statut_attendu"]}
    if expected is None:
        allowed = set(case["sources_attendues"])
        check["sources_correctes"] = (
            (bool(citations) and citations <= allowed)
            if allowed
            else not citations and not indicators
        )
    else:
        entries = {}
        for name, target in expected.items():
            result = indicators.get(name, {})
            actual = result.get("valeur")
            value = target["valeur"]
            matching = (
                actual is None
                if value is None
                else isinstance(actual, (int, float))
                and not isinstance(actual, bool)
                and (
                    actual == value
                    if isinstance(value, int)
                    else isclose(actual, value, abs_tol=1e-9, rel_tol=1e-9)
                )
            )
            sources = {
                Path(item["fichier"]).name: set(item["champs"])
                for item in result.get("sources", [])
            }
            filters = result.get("filtres") or {}
            filters = {
                name: val for name, val in filters.items() if name != "reference" or val is not None
            }
            entries[name] = {
                "valeur_correcte": bool(result) and matching and result["unite"] == target["unite"],
                "sources_correctes": sources
                == {path: set(fields) for path, fields in target["sources"].items()}
                and bool(result.get("formule")),
                "filtres_corrects": filters == case["filtres_attendus"],
            }
        complete = set(indicators) == set(expected)
        check.update(
            {
                key: complete and all(entry[key] for entry in entries.values())
                for key in ("valeur_correcte", "sources_correctes", "filtres_corrects")
            }
        )
        check["par_indicateur"] = entries
    if case["categorie"] == "refus":
        check["refus_correct"] = (
            check["statut_correct"]
            and not citations
            and all(item["valeur"] is None for item in indicators.values())
        )
    return check


def run_chat(cases, store, top_k, threshold):
    rows = []
    for case in cases:
        start = perf_counter()
        errors = {}
        try:
            output = chat(
                ChatRequest(question=case["question"]),
                retrieve=lambda question: rag.search(
                    store, question, top_k=top_k, max_distance=threshold
                ),
            ).model_dump()
        except Exception as error:
            output = {"statut": "erreur", "reponse": None}
            errors["chat"] = f"{type(error).__name__}: {error}"
        rows.append(
            {
                **case,
                **output,
                "extraits": output.get("extraits", []),
                "latence_chat_s": perf_counter() - start,
                "controles": check_proofs(case, output),
                "ragas": dict.fromkeys(EXPECTED_METRICS),
                "non_admissible": {},
                "erreurs": errors,
            }
        )
    return rows


async def score_documents(rows, metrics, paired_ids):
    for row in rows:
        if row["categorie"] != "documentaire":
            row["non_admissible"] = dict.fromkeys(EXPECTED_METRICS, "parcours non documentaire")
            continue

        ranked = [hit["texte"] for hit in row["extraits"]]
        retained = [hit["texte"] for hit in row["extraits"] if hit["retenu"]]
        arguments = {
            "precision_contextes": {
                "user_input": row["question"],
                "reference": row["reference"],
                "retrieved_contexts": ranked,
            },
            "fidelite": {
                "user_input": row["question"],
                "response": row["reponse"],
                "retrieved_contexts": retained,
            },
            "pertinence": {"user_input": row["question"], "response": row["reponse"]},
        }
        start = perf_counter()
        for key, metric in metrics.items():
            if (key == "precision_contextes" and not ranked) or (
                key != "precision_contextes" and row["id"] not in paired_ids
            ):
                row["non_admissible"][key] = (
                    "aucun extrait retrouvé"
                    if key == "precision_contextes"
                    else "pas de réponse étayée dans les deux configurations"
                )
                continue
            try:
                score = float((await metric.ascore(**arguments[key])).value)
                if not isfinite(score):
                    raise ValueError("score non fini")
                row["ragas"][key] = score
            except Exception as error:
                row["erreurs"][key] = f"{type(error).__name__}: {error}"
        row["latence_ragas_s"] = perf_counter() - start
        print(f"{row['id']} {row['ragas']} {row['erreurs']}", flush=True)


def comparable_docs(rows):
    return {
        row["id"]
        for row in rows
        if row["categorie"] == "documentaire"
        and row["statut"] == "ok"
        and row["reponse"]
        and any(hit["retenu"] for hit in row["extraits"])
    }


def summarize(rows, paired_ids):
    summary = {
        "cas_total": len(rows),
        "cas_documentaires": sum(row["categorie"] == "documentaire" for row in rows),
        "cas_documentaires_repondus": len(comparable_docs(rows)),
        "latence_chat_mediane_s": median(row["latence_chat_s"] for row in rows),
        "latence_chat_p95_s": quantiles(
            [row["latence_chat_s"] for row in rows], n=100, method="inclusive"
        )[94],
        "latence_ragas_totale_s": sum(row.get("latence_ragas_s", 0) for row in rows),
    }
    for name in EXPECTED_METRICS:
        valid = [
            row["ragas"][name]
            for row in rows
            if row["id"] in paired_ids[name] and row["ragas"][name] is not None
        ]
        summary[f"{name}_notes"] = len(valid)
        summary[f"{name}_tentatives"] = sum(name not in row["non_admissible"] for row in rows)
        summary[f"{name}_scores_obtenus"] = sum(row["ragas"][name] is not None for row in rows)
        if valid:
            summary[name] = mean(valid)
    groups = {
        "numerique_valeurs": ("valeur_correcte", {"kpi", "intermodules"}),
        "numerique_sources": ("sources_correctes", {"kpi", "intermodules"}),
        "numerique_filtres": ("filtres_corrects", {"kpi", "intermodules"}),
        "refus_correct": ("refus_correct", {"refus"}),
        "refus_sources": ("sources_correctes", {"refus"}),
        "documentaire_citations": ("sources_correctes", {"documentaire"}),
    }
    for name, (check, categories) in groups.items():
        checks = [row["controles"][check] for row in rows if row["categorie"] in categories]
        summary[f"{name}_corrects"] = sum(checks)
        summary[f"{name}_total"] = len(checks)
        summary[f"{name}_taux"] = mean(checks)
    summary["refus_documentaire_strict_corrects"] = sum(
        row["statut_attendu"] == "refus" and row["controles"].get("refus_correct", False)
        for row in rows
    )
    summary["refus_documentaire_strict_total"] = sum(
        row["statut_attendu"] == "refus" for row in rows
    )
    summary["cas_en_erreur"] = sum(bool(row["erreurs"]) for row in rows)
    summary["erreurs_total"] = sum(len(row["erreurs"]) for row in rows)
    summary["redactions_repli"] = sum(row.get("statut_redaction") == "repli" for row in rows)
    return summary


def hash_files(paths):
    return {
        path.relative_to(rag.ROOT).as_posix(): sha256(path.read_bytes()).hexdigest()
        for path in paths
    }


def prepare_index(parent):
    embeddings = rag.SearchEmbeddings(
        model=rag.EMBEDDING_MODEL,
        base_url="http://127.0.0.1:11434",
        client_kwargs={"timeout": JUDGE_TIMEOUT},
    )
    # Reconstruit depuis les Markdown mesurés, y compris après une modification du corpus.
    index = parent / "index"
    rag.index_corpus(index, rag.CORPUS_DIR, embeddings)
    return rag.open_index(index, embeddings)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--top-k", nargs=2, type=int, default=(3, 5))
    parser.add_argument("--juge", default=rag.CHAT_MODEL)
    args = parser.parse_args()
    if min(args.top_k) < 1 or len(set(args.top_k)) != 2:
        parser.error("Indiquez deux valeurs de top_k positives et distinctes.")

    client = Client(host="http://127.0.0.1:11434", timeout=JUDGE_TIMEOUT)
    models = {model.model: model.digest for model in client.list().models}
    required = {rag.CHAT_MODEL, rag.EMBEDDING_MODEL, args.juge}
    if missing := required - models.keys():
        parser.error(f"Modèles Ollama locaux absents ({', '.join(sorted(missing))}).")

    batch = OUTPUT / uuid4().hex[:12]
    batch.mkdir(parents=True)
    case_list = json.loads(CASES.read_text(encoding="utf-8"))
    calibration = [case for case in case_list if case["lot"] == "reglage"]
    evaluation = [case for case in case_list if case["lot"] == "evaluation"]
    params = {
        "lot": batch.name,
        "juge": args.juge,
        "modele_chat": rag.CHAT_MODEL,
        "modele_embeddings": rag.EMBEDDING_MODEL,
        "juge_options": JUDGE_OPTIONS,
        "delai_juge_s": JUDGE_TIMEOUT,
        "pertinence_questions": 1,
        "ragas": version("ragas"),
        "mlflow": version("mlflow"),
        "langchain_core": version("langchain-core"),
        "modeles_sha256": {name: models[name] for name in sorted(required)},
        "sha256": hash_files(
            [CASES, *sorted(rag.CORPUS_DIR.rglob("*.md")), *sorted(DATA_DIR.glob("*.qvd"))]
        ),
        "categories": dict(Counter(case["categorie"] for case in evaluation)),
    }
    store = prepare_index(batch)
    threshold, calibration_report = calibrate(store, calibration)
    print(
        f"Lot {batch.name}, seuil {threshold}, réglages {calibration_report['essais']}", flush=True
    )
    write_json(batch / "reglage.json", calibration_report)

    evaluations = []
    for top_k in args.top_k:
        print(f"Chat top_k={top_k}", flush=True)
        evaluations.append(run_chat(evaluation, store, top_k, threshold))
    paired_docs = comparable_docs(evaluations[0]) & comparable_docs(evaluations[1])
    metrics = build_metrics(args.juge)
    for top_k, rows in zip(args.top_k, evaluations, strict=True):
        print(f"RAGAS top_k={top_k}", flush=True)
        asyncio.run(score_documents(rows, metrics, paired_docs))
    paired_scores = {
        name: {row["id"] for row in evaluations[0] if row["ragas"][name] is not None}
        & {row["id"] for row in evaluations[1] if row["ragas"][name] is not None}
        for name in EXPECTED_METRICS
    }

    mlflow.set_tracking_uri(f"sqlite:///{rag.ROOT / 'mlflow.db'}")
    mlflow.set_experiment("ONMT IA Touriste - Phase 4")
    reports = []
    for top_k, rows in zip(args.top_k, evaluations, strict=True):
        config = {**params, "top_k": top_k, "distance_max": threshold}
        reports.append(log_run(batch, config, rows, paired_scores))
    write_json(batch / "comparaison.json", reports)
    print(
        json.dumps({"dossier": str(batch), "runs": reports}, ensure_ascii=False, indent=2),
        flush=True,
    )


def log_run(batch, config, rows, paired_scores):
    top_k = config["top_k"]
    directory = batch / f"top_{top_k}"
    directory.mkdir()
    metrics = summarize(rows, paired_scores)
    manifest = {
        "configuration": config,
        "metriques": metrics,
        "cas_scores_comparables": {name: sorted(ids) for name, ids in paired_scores.items()},
    }
    write_json(directory / "resume.json", manifest)
    write_json(directory / "cas.json", rows)
    with mlflow.start_run(run_name=f"{batch.name}-top-{top_k}") as run:
        mlflow.log_params(
            {key: value for key, value in config.items() if isinstance(value, (str, int, float))}
        )
        mlflow.log_metrics(metrics)
        mlflow.log_artifacts(str(directory))
        mlflow.log_artifact(str(batch / "reglage.json"))
        return {"top_k": top_k, "run_id": run.info.run_id, **metrics}


if __name__ == "__main__":
    main()

"""Contrôles déterministes communs aux PR et aux campagnes réelles."""

import json
from collections import Counter
from math import isclose
from pathlib import Path

from app import rag
from app.chat import ChatRequest, chat

CASES = Path(__file__).with_name("cas.json")
QUICK_REPORT = rag.ROOT / "artifacts" / "ct" / "rapide.json"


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


def validate_cases(cases):
    """Empêche la dilution du lot ou la perte d'une référence de phase 4."""
    if len({c["id"] for c in cases}) != len(cases):
        raise ValueError("Identifiants dupliqués")
    if len({c["question"].strip().casefold() for c in cases}) != len(cases):
        raise ValueError("Question répétée entre les lots ou dans un lot")
    expected = {
        ("reglage", "documentaire"): 2,
        ("reglage", "refus"): 2,
        ("evaluation", "documentaire"): 8,
        ("evaluation", "kpi"): 6,
        ("evaluation", "intermodules"): 2,
        ("evaluation", "refus"): 5,
    }
    if Counter((c["lot"], c["categorie"]) for c in cases) != expected:
        raise ValueError("Composition des lots différente de la phase 4")
    fragments = {doc.id for doc in rag.read_corpus(rag.CORPUS_DIR)}
    for case in cases:
        if not all(case[k].strip() for k in ("id", "question", "reference")):
            raise ValueError("Annotation vide")
        if case["categorie"] == "documentaire":
            sources = set(case["sources_attendues"])
            if not sources or not sources <= fragments:
                raise ValueError(f"Source documentaire invalide pour {case['id']}")
        if case["categorie"] in {"kpi", "intermodules"} or case["statut_attendu"] == "sans_donnees":
            if not case.get("valeurs_attendues") or not case.get("filtres_attendus"):
                raise ValueError(f"Preuves manquantes pour {case['id']}")


def failures(rows):
    """Les scores qualitatifs restent informatifs. Les invariants sont bloquants."""
    errors = []
    for row in rows:
        case_id = row["id"]
        if "chat" in row.get("erreurs", {}):
            errors.append(f"{case_id} : erreur du chat")
        if row["categorie"] == "documentaire":
            retained = {h["fragment"] for h in row["extraits"] if h["retenu"]}
            cited = {c["fragment"] for c in row.get("citations", [])}
            if not cited <= retained or (row["statut"] == "ok" and not cited):
                errors.append(f"{case_id} : réponse sans preuve vérifiable")
        else:
            for key, value in row["controles"].items():
                if value is False:
                    errors.append(f"{case_id} : {key}")
    return errors


def quick_check(cases):
    validate_cases(cases)
    rows = []
    for case in cases:
        if (
            case["lot"] != "evaluation"
            or case["statut_attendu"] == "refus"
            or case["categorie"] == "documentaire"
        ):
            continue
        # Aucun fournisseur de texte ni de recherche dans le contrôle rapide.
        result = chat(
            ChatRequest(question=case["question"]), model_factory=None, retrieve=no_retrieval
        ).model_dump()
        rows.append({**case, **result, "controles": check_proofs(case, result)})
    if len(rows) != 11:
        raise ValueError("Lot rapide incomplet")
    return {"mode": "sans modèle, sans RAGAS", "cas": rows, "echecs": failures(rows)}


def no_retrieval(_question):
    raise RuntimeError("Routage documentaire inattendu dans un contrôle chiffré")


def main():
    QUICK_REPORT.parent.mkdir(parents=True, exist_ok=True)
    try:
        report = quick_check(json.loads(CASES.read_text(encoding="utf-8")))
    except Exception as error:
        report = {"echecs": [str(error)], "cas": []}
    QUICK_REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(len(report["cas"]), "contrôles déterministes ; échecs", report["echecs"])
    if report["echecs"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

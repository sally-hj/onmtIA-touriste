"""Calcule les indicateurs et affiche leur provenance en JSON."""

import argparse
import json
from pathlib import Path

from app.sources import DATA_DIR, KEY, SCHEMAS, load_dataset, validate_month

METRICS = {
    "ati": (("ati",), "arrivées", "somme(ati)"),
    "nuitees": (("nuitees",), "nuitées", "somme(nuitees)"),
    "dms": (("nuitees", "ati"), "nuitées par arrivée", "somme(nuitees) / somme(ati)"),
    "croissance": (("ati",), "%", "100 × (somme(ati) période / somme(ati) référence − 1)"),
    "sieges": (("sieges",), "sièges", "somme(sieges)"),
    "budget_engage": (("budget_engage_mad",), "MAD", "somme(budget_engage_mad)"),
    "budget_par_arrivee": (
        ("budget_engage_mad", "ati"),
        "MAD par arrivée",
        "somme(budget_engage_mad) / somme(ati)",
    ),
    "arrivees_par_siege": (
        ("ati", "sieges"),
        "arrivées par siège",
        "somme(ati) / somme(sieges)",
    ),
}
CROSS_METRICS = ("ati", "sieges", "budget_engage", "budget_par_arrivee", "arrivees_par_siege")


def select(rows, start, end, destination=None, marche=None):
    return [
        row
        for row in rows
        if start <= row["mois"] <= end
        and (destination is None or row["destination"] == destination)
        and (marche is None or row["marche"] == marche)
    ]


def calculate(metric, rows, fields, reference_rows):
    if not rows:
        return None, "aucune_ligne"
    if metric == "croissance" and not reference_rows:
        return None, "aucune_ligne_reference"

    numerator = sum(row[fields[0]] for row in rows)
    if metric == "croissance":
        denominator = sum(row["ati"] for row in reference_rows)
        if denominator == 0:
            return None, "division_par_zero"
        return 100 * (numerator - denominator) / denominator, "ok"
    if len(fields) == 2:
        denominator = sum(row[fields[1]] for row in rows)
        if denominator == 0:
            return None, "division_par_zero"
        return numerator / denominator, "ok"
    return numerator, "ok"


def validate_period(start, end):
    validate_month(start)
    validate_month(end)
    if start > end:
        raise ValueError("Le début de période doit précéder ou égaler la fin.")


def analyze(metric, start, end, destination=None, marche=None, reference=None, directory=DATA_DIR):
    if metric not in METRICS and metric != "croise":
        raise ValueError(f"Indicateur inconnu : {metric}")
    validate_period(start, end)
    if metric == "croissance":
        if reference is None:
            raise ValueError("La croissance des ATI exige une période de référence explicite.")
        validate_period(*reference)
    elif reference is not None:
        raise ValueError("La période de référence s'applique à la croissance des ATI.")

    rows, files = load_dataset(directory)
    selected = select(rows, start, end, destination, marche)
    reference_rows = select(rows, *reference, destination, marche) if reference else []
    filters = {"debut": start, "fin": end, "destination": destination, "marche": marche}
    if reference:
        filters["reference"] = {**filters, "debut": reference[0], "fin": reference[1]}

    results = {}
    for name in CROSS_METRICS if metric == "croise" else (metric,):
        fields, unit, formula = METRICS[name]
        value, status = calculate(name, selected, fields, reference_rows)
        sources = [
            {"fichier": str(files[module]), "champs": [*KEY, *used_fields]}
            for module, module_fields in SCHEMAS.items()
            if (used_fields := [field for field in fields if field in module_fields])
        ]
        results[name] = {
            "valeur": value,
            "statut": status,
            "unite": unit,
            "sources": sources,
            "filtres": filters,
            "formule": formula,
        }

    report = {
        "fichiers_lus": [str(path) for path in files.values()],
        "lignes_periode": len(selected),
        "indicateurs": results,
    }
    if reference:
        report["lignes_reference"] = len(reference_rows)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("indicateur", choices=(*METRICS, "croise"))
    parser.add_argument("--debut", required=True)
    parser.add_argument("--fin", required=True)
    parser.add_argument("--destination")
    parser.add_argument("--marche")
    parser.add_argument("--reference", nargs=2, metavar=("DEBUT", "FIN"))
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    args = parser.parse_args()
    try:
        report = analyze(
            args.indicateur,
            args.debut,
            args.fin,
            args.destination,
            args.marche,
            args.reference,
            args.data_dir,
        )
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(report, ensure_ascii=False, indent=2))

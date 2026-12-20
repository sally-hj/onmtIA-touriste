"""Lecture et validation des trois sources de la phase 1."""

import re
from datetime import date
from pathlib import Path

from pyqvd import QvdTable

KEY = ("mois", "destination", "marche")
SCHEMAS = {
    "performance": ("ati", "nuitees"),
    "commercial": ("sieges",),
    "finance": ("budget_engage_mad",),
}
DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def validate_month(value):
    if type(value) is not str or not re.fullmatch(r"[0-9]{4}-[0-9]{2}", value):
        raise ValueError(f"Mois attendu au format AAAA-MM, reçu {value!r}")
    date.fromisoformat(f"{value}-01")


def read_module(path, fields):
    table = QvdTable.from_qvd(path).to_dict()
    columns = table["columns"]
    expected = (*KEY, *fields)
    if len(columns) != len(expected) or set(columns) != set(expected):
        raise ValueError(f"{path}: colonnes attendues {expected}, reçues {columns}")

    records = {}
    for number, values in enumerate(table["data"], start=1):
        row = dict(zip(columns, values, strict=True))
        try:
            validate_month(row["mois"])
            for field in KEY[1:]:
                value = row[field]
                if type(value) is not str or not value.strip() or value != value.strip():
                    raise ValueError(
                        f"{field} doit être un texte non vide sans espaces aux extrémités"
                    )
            for field in fields:
                if type(row[field]) is not int or row[field] < 0:
                    raise ValueError(f"{field} doit être un entier positif ou nul")
            key = tuple(row[field] for field in KEY)
            if key in records:
                raise ValueError(f"clé en double {key}")
        except ValueError as error:
            raise ValueError(f"{path}, ligne {number}: {error}") from error
        records[key] = {field: row[field] for field in fields}
    return records


def load_dataset(directory=DATA_DIR):
    """Exige les mêmes clés des trois côtés avant la jointure un-à-un."""
    files = {module: Path(directory) / f"{module}.qvd" for module in SCHEMAS}
    tables = {module: read_module(files[module], fields) for module, fields in SCHEMAS.items()}
    performance = tables["performance"]
    for module in ("commercial", "finance"):
        missing = performance.keys() - tables[module].keys()
        extra = tables[module].keys() - performance.keys()
        if missing or extra:
            raise ValueError(
                f"{files[module]} vs {files['performance']}: "
                f"{len(missing)} clés manquantes (exemple {min(missing, default=None)}), "
                f"{len(extra)} clés supplémentaires (exemple {min(extra, default=None)})"
            )

    rows = [
        dict(zip(KEY, key, strict=True))
        | measures
        | tables["commercial"][key]
        | tables["finance"][key]
        for key, measures in performance.items()
    ]
    return rows, files

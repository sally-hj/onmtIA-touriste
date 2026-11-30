"""Génère trois QVD synthétiques reproductibles au niveau des lignes."""

import argparse
from pathlib import Path
from random import Random

from pyqvd import QvdTable

from app.sources import DATA_DIR, KEY, SCHEMAS

SEED = 2026
DESTINATIONS = ("Agadir", "Casablanca", "Fès", "Marrakech")
MARKETS = ("Allemagne", "Espagne", "France", "Italie", "Royaume-Uni")
SEASONALITY = (80, 78, 90, 99, 105, 115, 135, 145, 110, 100, 85, 95)


def generate(directory):
    rng = Random(SEED)
    tables = {module: [] for module in SCHEMAS}
    for year in range(2024, 2027):
        for month, seasonal_factor in enumerate(SEASONALITY, start=1):
            for destination_index, destination in enumerate(DESTINATIONS):
                for market_index, market in enumerate(MARKETS):
                    key = [f"{year}-{month:02d}", destination, market]
                    base = 800 + 140 * destination_index + 90 * market_index + rng.randint(-40, 40)
                    arrivals = base * seasonal_factor * (100 + 5 * (year - 2024)) // 10_000
                    if (year, month, destination, market) == (2025, 8, "Marrakech", "France"):
                        arrivals = arrivals * 60 // 100
                    nights = arrivals * rng.randint(24, 49) // 10
                    seats = base * seasonal_factor * 15 // 1000
                    budget = base * seasonal_factor * rng.randint(16, 24) // 10
                    tables["performance"].append([*key, arrivals, nights])
                    tables["commercial"].append([*key, seats])
                    tables["finance"].append([*key, budget])

    directory.mkdir(parents=True, exist_ok=True)
    for module, fields in SCHEMAS.items():
        path = directory / f"{module}.qvd"
        QvdTable.from_dict({"columns": [*KEY, *fields], "data": tables[module]}).to_qvd(path)
        print(f"{path}: {len(tables[module])} lignes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    generate(parser.parse_args().data_dir)

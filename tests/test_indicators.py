import pytest
from pyqvd import QvdTable

from app.generate_data import generate
from app.indicators import analyze
from app.sources import KEY, SCHEMAS, load_dataset, read_module


def write_table(directory, module, rows, columns=None):
    path = directory / f"{module}.qvd"
    QvdTable.from_dict(
        {
            "columns": columns or [*KEY, *SCHEMAS[module]],
            "data": rows,
        }
    ).to_qvd(path)
    return path


@pytest.fixture
def dataset(tmp_path):
    keys = [
        ("2024-01", "Fès", "France"),
        ("2025-01", "Fès", "France"),
        ("2025-02", "Fès", "France"),
        ("2025-02", "Agadir", "France"),
        ("2025-02", "Fès", "Italie"),
    ]
    for module, values in {
        "performance": [(10, 20), (10, 20), (30, 120), (99, 99), (0, 0)],
        "commercial": [(15,), (20,), (60,), (99,), (0,)],
        "finance": [(100,), (120,), (280,), (999,), (10,)],
    }.items():
        write_table(
            tmp_path, module, [list(key + value) for key, value in zip(keys, values, strict=True)]
        )
    return tmp_path


@pytest.mark.parametrize(
    ("metric", "expected"),
    [
        ("ati", 40),
        ("nuitees", 140),
        ("dms", 3.5),
        ("sieges", 80),
        ("budget_engage", 400),
    ],
)
def test_aggregates(dataset, metric, expected):
    report = analyze(metric, "2025-01", "2025-02", "Fès", "France", directory=dataset)
    assert report["lignes_periode"] == 2
    assert report["indicateurs"][metric]["valeur"] == expected


def test_growth_and_provenance(dataset):
    report = analyze(
        "croissance", "2025-01", "2025-02", "Fès", "France", ("2024-01", "2024-02"), dataset
    )
    result = report["indicateurs"]["croissance"]
    assert result["valeur"] == 300
    assert result["unite"] == "%"
    assert result["sources"] == [
        {"fichier": str(dataset / "performance.qvd"), "champs": [*KEY, "ati"]}
    ]
    assert result["filtres"]["reference"]["debut"] == "2024-01"
    assert result["formule"]
    assert {path.name for path in dataset.iterdir()} == {f"{module}.qvd" for module in SCHEMAS}
    assert len(report["fichiers_lus"]) == 3


def test_cross_module(dataset):
    report = analyze("croise", "2025-01", "2025-02", "Fès", "France", directory=dataset)
    metrics = report["indicateurs"]
    assert metrics["budget_par_arrivee"]["valeur"] == 10
    assert metrics["arrivees_par_siege"]["valeur"] == 0.5


@pytest.mark.parametrize(
    ("metric", "market", "reference", "status", "value"),
    [
        ("dms", "Italie", None, "division_par_zero", None),
        ("ati", "Italie", None, "ok", 0),
        ("ati", "Espagne", None, "aucune_ligne", None),
        ("croissance", "France", ("2023-01", "2023-02"), "aucune_ligne_reference", None),
        ("croissance", "Italie", ("2025-02", "2025-02"), "division_par_zero", None),
    ],
)
def test_empty_and_zero(dataset, metric, market, reference, status, value):
    result = analyze(metric, "2025-02", "2025-02", "Fès", market, reference, dataset)[
        "indicateurs"
    ][metric]
    assert (result["statut"], result["valeur"]) == (status, value)


def test_growth_requires_reference(dataset):
    with pytest.raises(ValueError, match="référence explicite"):
        analyze("croissance", "2025-01", "2025-02", directory=dataset)


@pytest.mark.parametrize(
    ("row", "message"),
    [
        (["2025-13", "Fès", "France", 1], "month must be"),
        (["2025-1", "Fès", "France", 1], "AAAA-MM"),
        (["2025-01", " ", "France", 1], "texte non vide"),
        (["2025-01", "Fès", "France", -1], "entier positif ou nul"),
        (["2025-01", "Fès", "France", "1"], "entier positif ou nul"),
        (["2025-01", "Fès", "France", 1.5], "entier positif ou nul"),
        (["2025-01", "Fès", "France", None], "entier positif ou nul"),
    ],
)
def test_invalid_values(tmp_path, row, message):
    path = write_table(tmp_path, "commercial", [row])
    with pytest.raises(ValueError, match=message):
        read_module(path, SCHEMAS["commercial"])


def test_invalid_columns_and_duplicates(tmp_path):
    row = ["2025-01", "Fès", "France", 1]
    path = write_table(tmp_path, "commercial", [row], [*KEY, "places"])
    with pytest.raises(ValueError, match="colonnes attendues"):
        read_module(path, SCHEMAS["commercial"])
    write_table(tmp_path, "commercial", [row, row])
    with pytest.raises(ValueError, match="clé en double"):
        read_module(path, SCHEMAS["commercial"])


def test_incompatible_join(dataset):
    write_table(dataset, "commercial", [["2025-02", "Fès", "Allemagne", 1]])
    with pytest.raises(ValueError, match="5 clés manquantes.*1 clés supplémentaires"):
        load_dataset(dataset)


def test_generated_data(tmp_path):
    generate(tmp_path)
    rows, _ = load_dataset(tmp_path)
    assert len(rows) == 720
    assert len({row["mois"] for row in rows}) == 36
    assert len({row["destination"] for row in rows}) == 4
    assert len({row["marche"] for row in rows}) == 5
    generate(tmp_path)
    assert load_dataset(tmp_path)[0] == rows

    def arrivals(year, month):
        result = analyze(
            "ati", f"{year}-{month}", f"{year}-{month}", "Marrakech", "France", directory=tmp_path
        )
        return result["indicateurs"]["ati"]["valeur"]

    assert arrivals(2025, "08") == 1261
    assert arrivals(2025, "08") < arrivals(2024, "08")
    assert arrivals(2024, "01") < arrivals(2024, "08")

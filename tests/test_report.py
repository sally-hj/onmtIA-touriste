"""Vérifie les données effectivement transmises au rendu, sans lecteur PDF additionnel."""

import pytest
from fastapi.testclient import TestClient

from app.charts import chart_series, period_label
from app.chat import ChatRequest, chat
from app.localisation import RTL, TEXT
from app.main import app
from app.report import Report


def response(
    lang="fr",
    metric="croise",
    start="2025-08",
    end=None,
    reference=None,
    destination="Marrakech",
    market="France",
):
    selection = {
        "indicateur": metric,
        "destination": destination,
        "marche": market,
        "periode": {"debut": start, "fin": end or start},
    }
    previous = {"debut": reference, "fin": reference} if reference else None
    if metric == "croissance":
        selection["reference"] = previous
        previous = None
    request = ChatRequest(
        question="Rapport",
        parcours="rapport",
        langue=lang,
        filtres=selection,
        periode_reference=previous,
    )
    return chat(request, model_factory=None)


class RecordedReport(Report):
    def __init__(self, result):
        super().__init__(result)
        self.drawn = []
        self.bars = []

    def write_at(self, x, y, w, text, *args, **kwargs):
        height = super().write_at(x, y, w, text, *args, **kwargs)
        if not kwargs.get("measure"):
            assert 13.9 <= x and x + w <= 196.1
            assert y + height < self.h
            self.drawn.append(str(text))
        return height

    def bar(self, value, maximum, color, offset, width):
        self.bars.append((value, maximum))
        super().bar(value, maximum, color, offset, width)


@pytest.mark.parametrize("lang", TEXT)
def test_localized_report_cards_and_evidence(lang):
    report = RecordedReport(response(lang))
    pdf = report.compose()
    assert pdf.startswith(b"%PDF-") and pdf.rstrip().endswith(b"%%EOF")
    assert report.page_no() == 1
    assert report.rtl == (lang in RTL)
    assert not report.bars
    assert report.labels["disclaimer"] in report.drawn
    assert TEXT[lang]["executive"] in report.drawn
    assert {"1 261", "3 003", "340 416", "Σ(budget_engage_mad) / Σ(ati)"} <= set(report.drawn)
    assert all(
        name in report.drawn for name in ("performance.qvd", "commercial.qvd", "finance.qvd")
    )
    assert "2025-08" in report.drawn


@pytest.mark.parametrize("lang", TEXT)
def test_comparison_independent_scales_and_dates(lang):
    report = RecordedReport(response(lang, reference="2024-08"))
    report.compose()
    assert report.page_no() == 2
    assert report.bars == [
        (1261, 1996),
        (1996, 1996),
        (3003, 3003),
        (2994, 3003),
        (340416, 340416),
        (339430, 340416),
    ]
    assert "-735" in report.drawn
    assert report.number(-36.82364729, 2) + " %" in report.drawn
    assert "2024-08" in report.drawn


@pytest.mark.parametrize("months", [12, 36])
def test_trend_matches_aggregates(months):
    result = response(start="2024-01", end="2024-12" if months == 12 else "2026-12")
    field, points = chart_series(result.selection, "ati")
    assert field == "mois" and len(points) == months
    assert sum(value for _, value in points) == result.donnees.indicateurs["ati"].valeur
    report = RecordedReport(result)
    report.compose()
    assert period_label(result.selection.periode) in report.drawn
    assert report.labels["trend"] in report.drawn
    assert all(month in report.drawn for month, _ in points)
    assert report.page_no() == 2


@pytest.mark.parametrize("filters,count", [({"destination": None}, 4), ({"market": None}, 5)])
def test_grouped_bars_match_backend_totals(filters, count):
    result = response(**filters)
    report = RecordedReport(result)
    report.compose()
    assert len(report.bars) == 2 * count
    for index, key in enumerate(("ati", "budget_engage")):
        bars = report.bars[index * count : (index + 1) * count]
        assert sum(v for v, _ in bars) == result.donnees.indicateurs[key].valeur
    assert report.labels["trend"] not in report.drawn


def test_missing_data_never_generates_zero_or_invented_comparison():
    client = TestClient(app)
    payload = {
        "question": "Rapport",
        "filtres": {"indicateur": "croise", "periode": {"debut": "2027-01", "fin": "2027-01"}},
    }
    error = client.post("/rapport.pdf", json=payload)
    assert error.status_code == 422
    assert error.json()["detail"] == TEXT["fr"]["sans_donnees"]
    report = RecordedReport(response(reference="2023-08"))
    report.compose()
    assert report.bars == []
    assert TEXT["fr"]["reference_missing"] in report.drawn
    assert "—" in report.drawn
    assert "0 %" not in report.drawn


def test_partial_range_no_fabricated_trend():
    report = RecordedReport(response(start="2023-12", end="2024-04"))
    report.compose()
    assert report.labels["incomplete"] in report.drawn
    assert report.labels["trend"] not in report.drawn


def test_single_kpi_and_growth():
    dms = RecordedReport(response(metric="dms"))
    dms.compose()
    assert "Σ(nuitees) / Σ(ati)" in dms.drawn
    assert "finance.qvd" not in dms.drawn
    assert "commercial.qvd" not in dms.drawn
    growth = RecordedReport(response(metric="croissance", reference="2024-08"))
    growth.compose()
    assert growth.bars == [(1261, 1996), (1996, 1996)]
    assert "-36,8236" in growth.drawn
    assert "100 × (Σ(ati) A / Σ(ati) B − 1)" in growth.drawn


def test_repeat_table_heading_on_new_page():
    report = RecordedReport(response())
    report.add_page()
    report.table_block("Table", ["KPI", "QVD"], [91, 91], [["ATI", "performance.qvd"]] * 50, {1})
    assert report.page_no() > 1
    assert report.drawn.count("QVD") == report.page_no()
    assert report.drawn.count("ATI") == 50


@pytest.mark.parametrize(
    "start,end,destination,market,axis,count,total",
    [
        ("2025-01", "2025-12", "Marrakech", "France", "mois", 12, 17423),
        ("2025-08", "2025-08", None, "France", "destination", 4, 6361),
        ("2025-08", "2025-08", "Marrakech", None, "marche", 5, 9800),
    ],
)
def test_chat_charts_match_selected_qvd(start, end, destination, market, axis, count, total):
    payload = {
        "question": "Arrivals",
        "langue": "en",
        "parcours": "analyse",
        "filtres": {
            "indicateur": "ati",
            "destination": destination,
            "marche": market,
            "periode": {"debut": start, "fin": end},
        },
    }
    data = TestClient(app).post("/chat", json=payload).json()
    (chart,) = data["graphiques"]
    metric = data["donnees"]["indicateurs"]["ati"]
    assert chart["indicateur"] == "ati" and chart["axe"] == axis
    assert len(chart["points"]) == count
    assert sum(value for _, value in chart["points"]) == metric["valeur"] == total
    assert metric["sources"][0]["fichier"].endswith("performance.qvd")


def test_chat_comparison_shares_the_pdf_series():
    payload = {
        "question": "Rapport",
        "parcours": "rapport",
        "filtres": {
            "indicateur": "croise",
            "destination": "Marrakech",
            "marche": "France",
            "periode": {"debut": "2025-08", "fin": "2025-08"},
        },
        "periode_reference": {"debut": "2024-08", "fin": "2024-08"},
    }
    client = TestClient(app)
    data = client.post("/chat", json=payload).json()
    assert {g["indicateur"]: g["points"] for g in data["graphiques"]} == {
        "ati": [["2025-08", 1261], ["2024-08", 1996]],
        "sieges": [["2025-08", 3003], ["2024-08", 2994]],
        "budget_engage": [["2025-08", 340416], ["2024-08", 339430]],
    }
    payload["periode_reference"] = {"debut": "2023-08", "fin": "2023-08"}
    assert client.post("/chat", json=payload).json()["graphiques"] == []
    del payload["periode_reference"]
    assert client.post("/chat", json=payload).json()["graphiques"] == []
    payload["filtres"]["periode"] = {"debut": "2027-01", "fin": "2027-03"}
    assert client.post("/chat", json=payload).json()["graphiques"] == []

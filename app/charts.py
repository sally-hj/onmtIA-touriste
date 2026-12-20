"""Séries de présentation partagées par FastAPI et les rapports touristiques."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from app.indicators import METRICS, calculate, select
from app.sources import load_dataset


class Chart(BaseModel):
    indicateur: str
    axe: Literal["mois", "destination", "marche", "periode"]
    points: list[tuple[str, int | float]]


def period_label(period):
    return period.debut if period.debut == period.fin else f"{period.debut} – {period.fin}"


def chart_series(selection, key, rows=None):
    """Réutilise les calculs métier par mois ou dimension, sans combler de trous."""
    period = selection.periode
    if period.debut != period.fin:
        field = "mois"
    elif selection.destination is None:
        field = "destination"
    elif selection.marche is None:
        field = "marche"
    else:
        return None

    if rows is None:
        rows, _ = load_dataset()
    selected = select(rows, period.debut, period.fin, selection.destination, selection.marche)
    groups = {}
    for row in selected:
        groups.setdefault(row[field], []).append(row)

    points = [
        (name, calculate(key, group, METRICS[key][0], [])[0])
        for name, group in sorted(groups.items())
    ]
    if field == "mois":
        start, end = datetime.strptime(period.debut, "%Y-%m"), datetime.strptime(
            period.fin, "%Y-%m"
        )
        months = (end.year - start.year) * 12 + end.month - start.month + 1
        if len(points) != months or any(value is None for _, value in points):
            return "incomplete", []
    points = [(label, value) for label, value in points if value is not None]
    return (field, points) if len(points) > 1 else None


def presentation_charts(result):
    """Ne ventile que des mesures présentes et calculables dans la sélection."""
    selection = result.selection
    if not selection or not result.donnees or result.statut not in {"ok", "partiel"}:
        return []
    available = {k: v for k, v in result.donnees.indicateurs.items() if v.valeur is not None}
    if not available:
        return []
    comp = result.comparaison
    if comp:
        return [
            Chart(
                indicateur=key,
                axe="periode",
                points=[
                    (period_label(selection.periode), item.valeur),
                    (period_label(comp.periode), comp.reference.indicateurs[key].valeur),
                ],
            )
            for key, item in list(available.items())[:3]
            if comp.ecarts[key].absolu is not None
        ]
    if selection.reference:
        rows, _ = load_dataset()
        points = []
        for period in (selection.periode, selection.reference):
            group = select(rows, period.debut, period.fin, selection.destination, selection.marche)
            value, _ = calculate("ati", group, METRICS["ati"][0], [])
            if value is None:
                return []
            points.append((period_label(period), value))
        return [Chart(indicateur="ati", axe="periode", points=points)]
    period = selection.periode
    if period.debut == period.fin and selection.destination and selection.marche:
        return []
    rows, _ = load_dataset()
    keys = [next(iter(available))]
    if period.debut == period.fin and "budget_engage" in available and "ati" in available:
        keys.append("budget_engage")
    charts = []
    for key in keys:
        series = chart_series(selection, key, rows)
        if series and series[0] != "incomplete":
            charts.append(Chart(indicateur=key, axe=series[0], points=series[1]))
    return charts

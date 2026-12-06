"""Génère le PDF de synthèse à partir du résultat Python validé."""

from pathlib import Path

from fpdf import FPDF
from fpdf.enums import XPos, YPos

from app.localisation import RTL, TEXT, dimension_label, number_text, unit_text

FONTS = Path(__file__).with_name("fonts")


def period_label(period):
    return period.debut if period.debut == period.fin else f"{period.debut} – {period.fin}"


def render_pdf(result):
    lang = result.langue
    labels = TEXT[lang]
    rtl = lang in RTL
    selection = result.selection
    note = result.note
    pdf = FPDF()
    pdf.set_margins(17, 16, 17)
    pdf.set_auto_page_break(True, margin=16)
    pdf.add_font("DV", "", FONTS / "DejaVuSans.ttf")
    pdf.add_font("DV", "B", FONTS / "DejaVuSans-Bold.ttf")
    pdf.set_title(f"ONMT IA Touriste — {labels['note']}")
    pdf.add_page()

    def line(text, *, size=10, bold=False, technical=False, align=None):
        pdf.set_font("DV", "B" if bold else "", size)
        pdf.set_text_color(16, 54, 45)
        pdf.set_text_shaping(True, direction="rtl" if rtl and not technical else "ltr")
        pdf.multi_cell(pdf.epw, size * .55, text, align=align or ("R" if rtl and not technical else "L"),
                       new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    def heading(text):
        pdf.ln(2)
        line(text, size=13, bold=True)

    def date_line(label, value):
        if rtl:
            # Une plage ISO est une unité LTR, y compris dans un document arabe.
            line(label, bold=True)
            line(value, technical=True, align="R")
        else:
            line(f"{label}: {value}")

    line("ONMT IA Touriste", bold=True, technical=True)
    line(labels["note"], size=21, bold=True)
    line(labels["synthetic"], bold=True)
    date_line(labels["period"], period_label(selection.periode))
    for title, value in (
        ("destination", dimension_label(selection.destination, lang)),
        ("market", dimension_label(selection.marche, lang)),
    ):
        line(f"{labels[title]}: {value}")
    baseline = result.comparaison
    if baseline or selection.reference:
        date_line(labels["reference"], period_label(baseline.periode if baseline else selection.reference))

    heading(labels["executive"])
    line(note.resume.texte)
    for heading_key, findings in (("highlights", note.faits_saillants), ("reading", note.lecture)):
        if findings:
            heading(labels[heading_key])
            for finding in findings:
                line(f"• {finding.texte}")
                line(" / ".join(labels[key] for key in finding.preuves), size=8)
    heading(labels["checks"])
    for item in note.points_a_verifier:
        line(f"• {item}")

    heading(labels["results"])
    pdf.set_font("DV", size=9)
    pdf.set_text_shaping(True, direction="rtl" if rtl else "ltr")
    columns = ["kpi", "value", "unit"] + (["reference", "delta"] if baseline else [])
    widths = [2, 1, 1.2] + ([1.3, 1] if baseline else [])
    if rtl:
        columns.reverse()
        widths.reverse()
    with pdf.table(col_widths=widths, line_height=6, text_align="RIGHT" if rtl else "LEFT") as table:
        header = table.row()
        for key in columns:
            header.cell(labels[key])
        for key, indicator in result.donnees.indicateurs.items():
            values = {
                "kpi": labels[key],
                "value": number_text(indicator.valeur, lang),
                "unit": unit_text(key, indicator.unite, lang),
            }
            if baseline:
                delta = baseline.ecarts[key]
                values.update(reference=number_text(baseline.reference.indicateurs[key].valeur, lang),
                              delta=number_text(delta.absolu, lang))
            row = table.row()
            for column in columns:
                row.cell(values[column])

    heading(labels["sources"])
    for key, indicator in result.donnees.indicateurs.items():
        line(labels[key], bold=True)
        line(indicator.formule, technical=True)
        for evidence in indicator.sources:
            line(f"{Path(evidence.fichier).name} · {', '.join(evidence.champs)}", technical=True)
    if baseline:
        line(baseline.formule_absolue, technical=True)
        line(baseline.formule_pourcentage, technical=True)
    return bytes(pdf.output())

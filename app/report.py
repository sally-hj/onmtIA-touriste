"""Rapport A4 construit à partir des mesures validées et de leurs preuves."""

from datetime import datetime, timezone
from pathlib import Path

from fpdf import FPDF

from app.charts import period_label, presentation_charts
from app.localisation import RTL, TEXT, dimension_label, number_text, unit_text
from app.report_labels import report_labels

FONTS = Path(__file__).with_name("fonts")
# Le vert de la bannière et ses nuances, sur papier blanc.
PINE, GREEN, MINT = "#122e2d", "#264844", "#a3cec4"
PAPER, PALE, SAGE, LINE = "#ffffff", "#f5f9f8", "#e6f1ed", "#c4d9d3"
INK, MUTED = "#262626", "#545454"
LEFT, WIDTH, BOTTOM = 14, 182, 279


class Report(FPDF):
    """Blocs mesurés en millimètres. Les positions logiques suivent la langue."""

    def __init__(self, result):
        super().__init__(format="A4")
        self.result = result
        self.locale = result.langue
        self.rtl = self.locale in RTL
        self.labels = {**TEXT[self.locale], **report_labels(self.locale)}
        self.values = {k: v for k, v in result.donnees.indicateurs.items() if v.valeur is not None}
        self.comparison = result.comparaison
        self.reference = self.comparison.periode if self.comparison else result.selection.reference
        self.set_margins(LEFT, 0, LEFT)
        self.set_auto_page_break(False)
        self.set_image_filter("DCTDecode")
        self.c_margin = 0
        self.add_font("DV", "", FONTS / "DejaVuSans.ttf")
        self.add_font("DV", "B", FONTS / "DejaVuSans-Bold.ttf")
        self.set_title(f"ONMT IA Touriste — {self.labels['title']}")
        self.set_lang("ar-MA" if self.locale == "ary" else self.locale)
        self.issued = datetime.now(timezone.utc).date().isoformat()

    def start(self, offset, width):
        return LEFT + (WIDTH - offset - width if self.rtl else offset)

    def box(self, x, y, w, h, color, radius=0):
        self.set_fill_color(color)
        self.rect(x, y, w, h, "F", round_corners=bool(radius), corner_radius=radius)

    def write_at(
        self,
        x,
        y,
        w,
        text,
        size=9,
        bold=False,
        color=PINE,
        *,
        align=None,
        technical=False,
        measure=False,
    ):
        # Chiffres signés, dates ISO et expressions QVD gardent l’ordre LTR.
        self.set_text_shaping(True, direction="rtl" if self.rtl and not technical else "ltr")
        self.set_font("DV", "B" if bold else "", size)
        self.set_text_color(color)
        self.set_xy(x, y)
        return self.multi_cell(
            w,
            size * 0.47,
            str(text),
            align=align or ("R" if self.rtl else "L"),
            dry_run=measure,
            output="HEIGHT",
        )

    def header(self):
        t, s = self.labels, self.result.selection
        assets = Path(__file__).with_name("web")
        # Deux photos locales derrière des filets obliques, sans modifier les originaux.
        with self.local_context(), self.rect_clip(78, 0, 132, 29):
            self.image(assets / "medina-atlas.webp", x=68, y=-16, w=94)
            self.image(assets / "merzouga.jpg", x=152, y=-16, w=67)
            self.set_fill_color(PAPER)
            self.polygon([(77, 0), (111, 0), (90, 29), (77, 29)], style="F")
            self.polygon([(152, 0), (175, 0), (152, 30)], style="F")
            self.set_fill_color(PINE)
            self.polygon([(101, 0), (108, 0), (87, 29), (80, 29)], style="F")
            self.polygon([(152, 0), (173, 0), (152, 27)], style="F")
        self.write_at(LEFT, 5, 75, "ONMT", 20, True, align="L", technical=True)
        self.write_at(LEFT + 27, 8.5, 49, "IA Touriste", 12, True, GREEN, align="L", technical=True)
        self.write_at(LEFT, 18, 36, t["date"], 8.5, color=MUTED, align="L")
        self.write_at(LEFT + 36, 18, 34, self.issued, 8.5, True, align="L", technical=True)
        self.write_at(LEFT, 32, WIDTH, t["title"], 18, True, align="C")
        fields = [
            ("destination", dimension_label(s.destination, self.locale)),
            ("market", dimension_label(s.marche, self.locale)),
            ("period", period_label(s.periode)),
        ]
        if self.reference:
            fields.append(("reference", period_label(self.reference)))
        step = WIDTH / len(fields)
        self.box(LEFT, 44, WIDTH, 14, PINE)
        for i, (key, value) in enumerate(fields):
            x = self.start(i * step, step)
            if i:
                self.box(self.start(i * step, 0.25), 46, 0.25, 10, MINT)
            self.write_at(x + 3, 45.5, step - 6, t[key], 7.6, color=MINT)
            self.write_at(
                x + 3,
                50.5,
                step - 6,
                value,
                8.4 if len(value) > 14 else 10,
                True,
                PAPER,
                technical=key in ("period", "reference"),
            )
        self.cursor = 61

    def footer(self):
        self.box(LEFT, 283, WIDTH, 0.35, LINE)
        self.write_at(self.start(0, 157), 286, 157, self.labels["disclaimer"], 8, True, GREEN)
        self.write_at(
            self.start(159, 23),
            286,
            23,
            f"{self.page_no():02d}",
            9,
            True,
            GREEN,
            align="L" if self.rtl else "R",
            technical=True,
        )

    def room(self, height):
        if self.cursor + height > BOTTOM:
            self.add_page()

    def heading(self, title):
        self.box(self.start(0, 1.2), self.cursor + 0.4, 1.2, 5, GREEN)
        self.write_at(self.start(4, WIDTH - 4), self.cursor, WIDTH - 4, title, 12, True)
        self.cursor += 9

    def summary(self):
        text = self.result.note.resume.texte
        change = None
        if self.comparison:
            first = next(iter(self.values))
            delta = self.comparison.ecarts[first]
            if delta.pourcentage is not None:
                change = self.number(delta.pourcentage, 2, True) + " %"
        h = self.write_at(0, 0, WIDTH - 10, text, 10, measure=True)
        height = h + (20 if change else 13)
        self.box(self.start(0, 0.8), self.cursor, 0.8, height, GREEN)
        self.write_at(
            LEFT + 5, self.cursor + 3, WIDTH - 10, self.labels["executive"], 9, True, GREEN
        )
        self.write_at(LEFT + 5, self.cursor + 9, WIDTH - 10, text, 10, color=INK)
        if change:
            self.write_at(
                self.start(5, 120),
                self.cursor + h + 11,
                120,
                self.labels[first] + " · " + self.labels["delta"],
                9,
                True,
                GREEN,
            )
            self.write_at(
                self.start(132, 45),
                self.cursor + h + 11,
                45,
                change,
                10,
                True,
                GREEN,
                align="L" if self.rtl else "R",
                technical=True,
            )
        self.cursor += height + 3

    def number(self, value, decimals=4, signed=False):
        if value is None:
            return "—"
        prefix = "+" if signed and value > 0 else ""
        return prefix + number_text(value, self.locale, decimals)

    def unit(self, key):
        return unit_text(key, self.values[key].unite, self.locale)

    def cards(self):
        self.heading(self.labels["highlights"])
        keys = list(self.values)
        for first in range(0, len(keys), 3):
            group = keys[first : first + 3]
            width = (WIDTH + 4) / len(group) - 4
            h = 32 if self.comparison else 25
            self.room(h)
            for i, key in enumerate(group):
                x, y = self.start(i * (width + 4), width), self.cursor
                item = self.values[key]
                module = Path(item.sources[0].fichier).stem if len(item.sources) == 1 else "ratio"
                self.box(x, y, width, h, PALE if first else SAGE)
                self.box(x, y, width, 0.7, GREEN if first else PINE)
                self.write_at(x + 3, y + 2, width - 6, self.labels[module], 7.5, True, GREEN)
                self.write_at(x + 3, y + 6.2, width - 6, self.labels[key], 8.5, color=INK)
                value = item.valeur
                display = (
                    f"{value:,}".replace(",", " ") if isinstance(value, int) else self.number(value)
                )
                self.write_at(x + 3, y + 10.7, width - 6, display, 16, True, technical=True)
                self.write_at(x + 3, y + 19, width - 6, self.unit(key), 8, color=MUTED)
                if self.comparison:
                    delta = self.comparison.ecarts[key]
                    if delta.absolu is not None:
                        change = self.number(delta.absolu, signed=True)
                        if delta.pourcentage is not None:
                            change += "   /   " + self.number(delta.pourcentage, 2, True) + " %"
                        self.write_at(
                            x + 3, y + 25, width - 6, change, 8, True, GREEN, technical=True
                        )
            self.cursor += h + 3

    def panels(self, warnings):
        note, t = self.result.note, self.labels
        readings = [item.texte for item in note.lecture if len(item.preuves) > 1]
        panels = []
        if readings:
            panels.append((t["reading"], readings))
        panels.append((t["checks"], note.points_a_verifier + warnings))
        width = (WIDTH + 4) / len(panels) - 4

        def paragraph(x, y, text, measure=False):
            return self.write_at(x + 4, y, width - 8, text, 8.5, color=INK, measure=measure) + 1.5

        h = 12 + max(sum(paragraph(0, 0, text, True) for text in texts) for _, texts in panels)
        self.room(h)
        for i, (title, texts) in enumerate(panels):
            x = self.start(i * (width + 4), width)
            self.box(x, self.cursor, width, h, PALE)
            self.write_at(x + 4, self.cursor + 3, width - 8, title, 10, True, GREEN)
            y = self.cursor + 10
            for text in texts:
                y += paragraph(x, y, text)
        self.cursor += h + 4

    def table_block(self, title, columns, widths, rows, technical):
        """Mesure chaque ligne, puis répète le bandeau en cas de saut de page."""

        def cells(values, header=False, measure=False):
            offset, height = 0, 0
            for i, (width, value) in enumerate(zip(widths, values, strict=True)):
                code = i in technical and not header
                h = self.write_at(
                    self.start(offset, width) + 2,
                    self.cursor + 2,
                    width - 4,
                    value,
                    8,
                    header or i == 0,
                    PAPER if header else INK,
                    technical=code,
                    measure=measure,
                )
                height = max(height, h)
                offset += width
            return height + 3.5

        head_h = cells(columns, True, True)
        # Garder le tableau entier quand il tient sur une page vierge.
        heights = [cells(row, measure=True) for row in rows]
        total = 9 + head_h + sum(heights)
        self.room(total if total <= BOTTOM - 61 else 9 + head_h + heights[0])
        for index, row in enumerate(rows):
            height = heights[index]
            new_page = self.cursor + height > BOTTOM
            if new_page:
                self.add_page()
            if index == 0 or new_page:
                self.heading(title)
                self.box(LEFT, self.cursor, WIDTH, head_h, GREEN)
                cells(columns, True)
                self.cursor += head_h
            self.box(LEFT, self.cursor, WIDTH, height, PALE if index % 2 == 0 else PAPER)
            cells(row)
            self.cursor += height
        self.cursor += 4

    def comparison_table(self):
        t = self.labels
        rows = []
        for key, item in self.values.items():
            previous = self.comparison.reference.indicateurs[key].valeur
            delta = self.comparison.ecarts[key]
            rows.append(
                [
                    t[key],
                    self.unit(key),
                    self.number(item.valeur),
                    self.number(previous),
                    self.number(delta.absolu, signed=True),
                    self.number(delta.pourcentage, 2, True),
                ]
            )
        self.table_block(
            t["results"],
            [t["kpi"], t["unit"], t["value"], t["reference"], t["delta"], "%"],
            [44, 31, 23, 35, 27, 22],
            rows,
            {2, 3, 4, 5},
        )

    def sources(self):
        t = self.labels
        files, rows = {}, []
        for key, item in self.values.items():
            for source in item.sources:
                name = Path(source.fichier).name
                files.setdefault(name, {}).update(dict.fromkeys(source.champs))
            # Les identifiants techniques restent ceux des QVD dans toutes les langues.
            formula = item.formule.replace("somme(", "Σ(")
            if key == "croissance":
                formula = "100 × (Σ(ati) A / Σ(ati) B − 1)"
            rows.append([t[key], formula, " + ".join(Path(s.fichier).name for s in item.sources)])
        extra = []
        if self.reference:
            extra.append(
                f"A = {period_label(self.result.selection.periode)}     B = {period_label(self.reference)}"
            )
        if self.comparison:
            extra.append("Δ = A − B          % = 100 × (A − B) / B    (B ≠ 0)")
        for name, fields in files.items():
            extra.append(f"{name}    ·    {', '.join(fields)}")
        for citation in self.result.citations:
            extra.append(f"{citation.fragment}    ·    {citation.section}")
        self.room(21 + len(rows) * 7.5 + 5 * len(extra))
        self.table_block(t["sources"], [t["kpi"], t["formula"], "QVD"], [49, 73, 60], rows, {1, 2})
        self.room(6 + 5 * len(extra))
        self.write_at(LEFT, self.cursor, WIDTH, t["fields"], 8.5, True, GREEN)
        self.cursor += 5
        for text in extra:
            self.room(6)
            self.cursor += (
                self.write_at(LEFT, self.cursor, WIDTH, text, 8, color=MUTED, technical=True) + 1
            )

    def paired_bars(self, pairs):
        if not pairs:
            return
        self.room(22 + len(pairs) * 22)
        self.heading(self.labels["compare"])
        for i, (period, color) in enumerate(
            ((self.result.selection.periode, GREEN), (self.reference, MINT))
        ):
            self.box(self.start(i * 90, 4), self.cursor + 0.5, 4, 3, color)
            self.write_at(
                self.start(i * 90 + 6, 82),
                self.cursor,
                82,
                period_label(period),
                9,
                True,
                technical=True,
            )
        self.cursor += 8
        for key, current, previous in pairs:
            unit = self.labels["unit_ati"] if key == "ati" else self.unit(key)
            self.write_at(LEFT, self.cursor, WIDTH, self.labels[key] + "  ·  " + unit, 9, True)
            self.cursor += 6
            delta = (
                self.comparison.ecarts[key].absolu
                if self.comparison
                else self.values["croissance"].valeur
            )
            direction = "asc" if delta > 0 else "desc" if delta < 0 else "stable"
            self.side_note(
                self.labels[direction],
                self.number(delta, signed=True),
                unit if self.comparison else "%",
            )
            # Chaque paire a sa propre échelle, ancrée à zéro.
            for value, color in ((current, GREEN), (previous, MINT)):
                self.bar(value, max(current, previous), color, 0, 86)
            self.cursor += 5

    def side_note(self, title, value, caption, offset=0):
        x, y = self.start(126, 56), self.cursor + offset
        self.box(x, y, 56, 15, SAGE)
        self.write_at(x + 3, y + 1, 50, title, 8, True, GREEN)
        self.write_at(x + 3, y + 5, 50, value, 10, True, technical=True)
        self.write_at(x + 3, y + 10, 50, caption, 7.5, color=INK, technical=caption[:1].isdigit())

    def bar(self, value, maximum, color, offset, width):
        self.box(self.start(offset, width), self.cursor + 0.5, width, 3.5, PALE)
        if maximum and value:
            length = width * value / maximum
            self.box(self.start(offset, length), self.cursor + 0.5, length, 3.5, color)
        self.write_at(
            self.start(offset + width + 3, 35),
            self.cursor,
            35,
            self.number(value),
            8.5,
            True,
            technical=True,
        )
        self.cursor += 6

    def trend(self, points):
        # Les dates et l’axe du temps progressent de gauche à droite, même en RTL.
        peak = max(value for _, value in points)
        x0, y0, w, h = self.start(0, 120) + 24, self.cursor + 4, 86, 40
        for proportion in (0, 0.5, 1):
            y = y0 + h * (1 - proportion)
            self.box(x0, y, w, 0.25, LINE)
            self.write_at(
                x0 - 24,
                y - 2,
                21,
                self.number(peak * proportion, 2),
                8,
                color=MUTED,
                technical=True,
                align="R",
            )
        previous = None
        self.set_line_width(0.7)
        self.set_draw_color(GREEN)
        stride = (len(points) + 3) // 4
        for index, (month, value) in enumerate(points):
            x = x0 + w * index / (len(points) - 1)
            y = y0 + h * (1 - value / peak if peak else 1)
            if previous:
                self.line(*previous, x, y)
            self.set_fill_color(GREEN)
            self.circle(x, y, 1, style="F")
            previous = x, y
            if index == len(points) - 1 or (
                index % stride == 0 and len(points) - 1 - index >= stride
            ):
                self.write_at(x - 10, y0 + h + 3, 20, month, 7.8, align="C", technical=True)
        self.cursor += 56

    def breakdown(self, key, field, points):
        t = self.labels
        name = {"mois": "trend", "destination": "destination", "marche": "market"}[field]
        self.room(72 if field == "mois" else 19 + len(points) * 8)
        self.heading(t[name])
        self.write_at(LEFT, self.cursor, WIDTH, t[key] + "  ·  " + self.unit(key), 9, True)
        self.cursor += 6
        for i, (label, extreme) in enumerate((("maximum", max), ("minimum", min))):
            position, value = extreme(points, key=lambda point: point[1])
            caption = position if field == "mois" else dimension_label(position, self.locale)
            self.side_note(t[label], self.number(value), caption, i * 18)
        if field == "mois":
            self.trend(points)
        else:
            peak = max(value for _, value in points)
            for label, value in sorted(points, key=lambda pair: -pair[1]):
                self.write_at(
                    self.start(0, 41), self.cursor, 41, dimension_label(label, self.locale), 8.5
                )
                self.bar(value, peak, GREEN, 42, 46)
                self.cursor += 2
            self.cursor += max(4, 34 - 8 * len(points))

    def monthly_table(self, key, points):
        # Trois couples mois/valeur par ligne pour les séries allant jusqu’à 36 mois.
        count = min(3, len(points))
        rows = []
        for i in range(0, len(points), count):
            row = []
            for date, value in points[i : i + count]:
                row.extend([date, self.number(value)])
            rows.append(row + [""] * (count * 2 - len(row)))
        width = WIDTH / (2 * count)
        self.table_block(
            self.labels[key],
            [self.labels["period"], self.unit(key)] * count,
            [width] * (2 * count),
            rows,
            set(range(2 * count)),
        )

    def charts(self, warnings):
        series = presentation_charts(self.result)
        selection = self.result.selection
        if self.reference:
            pairs = [(chart.indicateur, chart.points[0][1], chart.points[1][1]) for chart in series]
            self.paired_bars(pairs)
            if self.comparison:
                if pairs and len(self.values) > 3:
                    self.add_page()
                self.comparison_table()
            return
        if not series and selection.periode.debut != selection.periode.fin:
            warnings.append(self.labels["incomplete"])
        for index, chart in enumerate(series):
            if index:
                self.add_page()
            self.breakdown(chart.indicateur, chart.axe, chart.points)
            if chart.axe == "mois":
                if len(chart.points) > 18:
                    return chart.indicateur, chart.points
                if len(self.values) > 3:
                    self.add_page()
                self.monthly_table(chart.indicateur, chart.points)

    def compose(self):
        self.add_page()
        self.summary()
        self.cards()
        warnings = []
        for key, item in self.result.donnees.indicateurs.items():
            if item.valeur is None:
                reason = "zero" if item.statut == "division_par_zero" else "sans_donnees"
                warnings.append(self.labels[key] + " · " + self.labels[reason])
        long_series = self.charts(warnings)
        self.panels(warnings)
        if long_series:
            self.add_page()
            self.monthly_table(*long_series)
        self.sources()
        return bytes(self.output())


def render_pdf(result):
    return Report(result).compose()

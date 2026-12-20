"""Constats reproductibles et liens vers les preuves d’une sélection."""

from pydantic import BaseModel

from app.localisation import TEXT, number_text, unit_text


class Finding(BaseModel):
    texte: str
    preuves: list[str]


class Synthesis(BaseModel):
    resume: Finding
    faits_saillants: list[Finding]
    lecture: list[Finding]
    points_a_verifier: list[str]


def result_line(key, result, lang):
    label = TEXT[lang][key]
    value = number_text(result.valeur, lang)
    unit = unit_text(key, result.unite, lang) if result.valeur is not None else ""
    return f"{label} — {value} {unit}".rstrip()


def build_synthesis(results, comparison, lang):
    labels = TEXT[lang]
    facts = [
        Finding(texte=result_line(key, result, lang), preuves=[key])
        for key, result in results.items()
        if result.valeur is not None
    ]
    primary = ("ati", "sieges", "budget_engage")
    amounts = {key: result.valeur for key, result in results.items() if result.valeur is not None}
    if all(key in amounts for key in primary):
        summary = Finding(
            texte=labels["exec_cross"].format(
                **{
                    "ati": number_text(amounts["ati"], lang),
                    "sieges": number_text(amounts["sieges"], lang),
                    "budget": number_text(amounts["budget_engage"], lang),
                }
            ),
            preuves=list(primary),
        )
    else:
        summary = facts[0]

    reading = [
        Finding(
            texte=labels[template].format(ratio=number_text(amounts[key], lang)),
            preuves=[key, *proofs],
        )
        for key, template, proofs in (
            ("arrivees_par_siege", "capacity", ("ati", "sieges")),
            ("budget_par_arrivee", "budget_read", ("budget_engage", "ati")),
        )
        if key in amounts
    ]
    checks = []
    if "arrivees_par_siege" in amounts:
        checks.append(labels["check_scope"])
    if "budget_par_arrivee" in amounts:
        checks.append(labels["check_budget"])
    if comparison:
        for key in primary if len(results) > 1 else results:
            delta = comparison.ecarts.get(key)
            if delta is None or delta.absolu is None:
                continue
            direction = labels[
                "asc" if delta.absolu > 0 else "desc" if delta.absolu < 0 else "stable"
            ]
            unit = unit_text(key, results[key].unite, lang)
            percent = (
                ""
                if delta.pourcentage is None
                else f" ({number_text(delta.pourcentage, lang, 2)} %)"
            )
            reading.append(
                Finding(
                    texte=f"{labels[key]} — {direction} · {number_text(delta.absolu, lang)} {unit}{percent}",
                    preuves=[key],
                )
            )
    elif "croissance" in amounts:
        reading.append(
            Finding(
                texte=result_line("croissance", results["croissance"], lang), preuves=["croissance"]
            )
        )
    checks.append(
        labels["check_period" if comparison or "croissance" in amounts else "check_no_ref"]
    )
    if comparison and any(delta.absolu is None for delta in comparison.ecarts.values()):
        checks.append(labels["reference_missing"])
    return Synthesis(
        resume=summary, faits_saillants=facts[:3], lecture=reading, points_a_verifier=checks
    )


def synthesis_text(note, lang):
    labels = TEXT[lang]
    sections = [
        (labels["executive"], [note.resume.texte]),
        (labels["highlights"], [item.texte for item in note.faits_saillants]),
        (labels["reading"], [item.texte for item in note.lecture]),
        (labels["checks"], note.points_a_verifier),
    ]
    return "\n\n".join(
        [labels["note"], *["\n".join([heading, *lines]) for heading, lines in sections if lines]]
    )

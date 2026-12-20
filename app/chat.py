"""Routage, validation et préparation des réponses du chat."""

import json
import re
import unicodedata
from typing import Literal

import httpx
from chromadb.errors import NotFoundError
from ollama import ResponseError
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from app import rag
from app.charts import Chart
from app.generate_data import DESTINATIONS, MARKETS
from app.indicators import METRICS, analyze, validate_period
from app.localisation import (
    ATI_DEFINITION,
    COMPARISON_LINKS,
    LANGUAGE_NAMES,
    TEXT,
    Language,
    ati_definition_question,
    dms_question,
    effective_language,
    folded,
    numeric_prompt,
)
from app.synthesis import Synthesis, build_synthesis, result_line, synthesis_text

PROVIDER_ERRORS = (httpx.RequestError, ConnectionError, TimeoutError, ResponseError)
LABELS = {
    "ati": "Arrivées internationales",
    "nuitees": "Nuitées",
    "dms": "Durée moyenne de séjour",
    "croissance": "Croissance des arrivées",
    "sieges": "Sièges aériens",
    "budget_engage": "Budget engagé",
    "budget_par_arrivee": "Budget par arrivée",
    "arrivees_par_siege": "Arrivées par siège",
    "croise": "Analyse intermodules",
}
ARRIVALS_ALIAS = r"arrivees?(?: (?:touristiques|internationales)){0,2}"
ALIASES = {
    "budget_par_arrivee": r"budget par arrivee",
    "arrivees_par_siege": r"arrivees? par siege",
    "croissance": rf"(?:croissance|variation)(?: des (?:ati|{ARRIVALS_ALIAS}))?",
    "ati": rf"ati|{ARRIVALS_ALIAS}",
    "nuitees": r"nuitees?",
    "dms": r"dms|duree moyenne (?:de|du) sejour",
    "sieges": r"sieges?(?: aeriens?)?",
    "budget_engage": r"budget(?: engage)?",
    "croise": r"intermodules?|croise(?:r|e|s)?",
}
METRIC_PATTERN = re.compile(
    r"\b(?:" + "|".join(f"(?P<{key}>{pattern})" for key, pattern in ALIASES.items()) + r")\b"
)
QUANTITY_PATTERN = re.compile(r"\b(combien|ch7al|quel total|valeur|croise\w*)\b")
MONTHS = (
    "janvier",
    "fevrier",
    "mars",
    "avril",
    "mai",
    "juin",
    "juillet",
    "aout",
    "septembre",
    "octobre",
    "novembre",
    "decembre",
)
DATE_PATTERN = re.compile(
    r"\b(?:[0-9]{4}-[0-9]{1,2}|(?:" + "|".join(MONTHS) + r")\s+[0-9]{4}|[0-9]{4})\b"
)
Metric = Literal[*METRICS, "croise"]
Destination = Literal[*DESTINATIONS]
Market = Literal[*MARKETS]


class Schema(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Period(Schema):
    debut: str
    fin: str

    @model_validator(mode="after")
    def valid_period(self):
        validate_period(self.debut, self.fin)
        return self


class Selection(Schema):
    indicateur: Metric
    periode: Period
    destination: Destination | None = None
    marche: Market | None = None
    reference: Period | None = None

    @model_validator(mode="after")
    def valid_reference(self):
        if (self.indicateur == "croissance") != (self.reference is not None):
            raise ValueError("Une référence est requise uniquement pour la croissance des ATI.")
        return self


class ChatRequest(Schema):
    question: str = Field(min_length=1, max_length=1500)
    filtres: Selection | None = None
    format: Literal["reponse", "note"] = "reponse"
    langue: Language = "fr"
    parcours: Literal["documentaire", "analyse", "rapport"] | None = None
    periode_reference: Period | None = None


class Citation(Schema):
    fichier: str
    section: str
    fragment: str


class Excerpt(Citation):
    texte: str
    distance_cosinus: float
    retenu: bool


class Source(Schema):
    fichier: str
    champs: list[str]


class EffectiveFilters(Period):
    destination: Destination | None
    marche: Market | None


class ProofFilters(EffectiveFilters):
    reference: EffectiveFilters | None = None


class Indicator(Schema):
    valeur: int | float | None
    statut: Literal["ok", "aucune_ligne", "aucune_ligne_reference", "division_par_zero"]
    unite: str
    sources: list[Source]
    filtres: ProofFilters
    formule: str


class Numbers(Schema):
    fichiers_lus: list[str]
    lignes_periode: int
    lignes_reference: int | None = None
    indicateurs: dict[Metric, Indicator]


class Delta(Schema):
    absolu: int | float | None
    pourcentage: float | None


class Comparison(Schema):
    periode: Period
    reference: Numbers
    ecarts: dict[Metric, Delta]
    formule_absolue: str = "valeur courante − valeur de référence"
    formule_pourcentage: str = "100 × (valeur courante − valeur de référence) / valeur de référence"


class ChatResponse(Schema):
    route: Literal["documentaire", "chiffree"]
    statut: Literal[
        "ok",
        "clarification",
        "refus",
        "sans_donnees",
        "partiel",
        "delai_fournisseur",
        "fournisseur_indisponible",
        "sources_indisponibles",
    ]
    reponse: str
    donnees: Numbers | None = None
    graphiques: list[Chart] = Field(default_factory=list)
    citations: list[Citation] = Field(default_factory=list)
    extraits: list[Excerpt] = Field(default_factory=list)
    redaction: Literal["modele", "deterministe"] = "deterministe"
    statut_redaction: Literal["ok", "repli", "delai_fournisseur", "fournisseur_indisponible"] = "ok"
    langue: Language = "fr"
    selection: Selection | None = None
    comparaison: Comparison | None = None
    note: Synthesis | None = None
    traduction: Literal["traduite", "indisponible"] | None = None
    reponse_originale: str | None = None


class Clarification(ValueError):
    pass


class EditorialPlan(Schema):
    ordre: list[Metric]
    titre: Literal["resultats", "synthese"]


class NumericDraft(EditorialPlan):
    lignes: list[str]


def normalize(text):
    decomposed = unicodedata.normalize("NFD", text.casefold().replace("’", "'"))
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def date_bounds(text):
    if "-" in text:
        return text, text
    if " " not in text:
        return f"{text}-01", f"{text}-12"
    month, year = text.split()
    value = f"{year}-{MONTHS.index(month) + 1:02d}"
    return value, value


def read_period(text):
    matches = list(DATE_PATTERN.finditer(text))
    if len(matches) not in (1, 2):
        raise Clarification(
            "Quelle période souhaitez-vous, par exemple août 2025 ou 2025-01 à 2025-03 ?"
        )
    start = date_bounds(matches[0][0])[0]
    if len(matches) == 2:
        between = text[matches[0].end() : matches[1].start()].strip()
        explicit_range = between in {"a", "au", "jusqu'a"} or (
            between == "et" and text[: matches[0].start()].strip().endswith("entre")
        )
        if not explicit_range:
            raise Clarification(
                "S’agit-il d’une seule période continue ? Indiquez ses deux bornes."
            )
    end = date_bounds(matches[-1][0])[1]
    # Un mois sans année dans une borne ferait sinon passer pour une demande annuelle.
    remaining = DATE_PATTERN.sub("", text)
    if re.search(r"\b(?:" + "|".join(MONTHS) + r")\b", remaining):
        raise Clarification("Indiquez le mois et l’année pour chaque borne.")
    try:
        return Period(debut=start, fin=end)
    except ValidationError as error:
        raise Clarification(
            "Les bornes doivent être des mois valides et être dans l’ordre chronologique."
        ) from error


def read_dimension(text, choices):
    return [choice for choice in choices if re.search(rf"\b{re.escape(normalize(choice))}\b", text)]


def natural_selection(question):
    """Reconnaît les expressions documentaires et les filtres explicites du prototype."""
    text = normalize(question)
    metrics = {match.lastgroup for match in METRIC_PATTERN.finditer(text)}
    methodological = re.search(
        r"\b(formule|definition|signifie|conventions?|difference|champ|colonne|comment calcul\w*|"
        r"qu'est-ce que|a quoi correspond)\b",
        text,
    )
    explicit_value = QUANTITY_PATTERN.search(text)
    numeric = explicit_value or re.search(r"\b(donne|affiche|intermodules?)\b", text)
    note = "note de synthese" in text
    has_date = bool(DATE_PATTERN.search(text))
    if methodological and not explicit_value and not note:
        return None
    if not (metrics or numeric or note or has_date):
        return None

    measures = metrics - {"croise"}
    cross_metrics = {"ati", "sieges", "budget_engage"}
    if ("croise" in metrics and measures <= cross_metrics) or measures == cross_metrics:
        metric = "croise"
    elif len(metrics) == 1:
        metric = next(iter(metrics))
    else:
        raise Clarification(
            "Quel indicateur souhaitez-vous ? Précisez les ATI, les nuitées, la DMS, "
            "la croissance, les sièges, le budget engagé ou une analyse intermodules."
        )

    if re.search(
        r"\b(par mois|par destination|par marche|compare|comparaison|sauf|hors|exclu\w*|ou)\b", text
    ):
        raise Clarification(
            "Précisez une période continue et une seule sélection de destination et de marché, "
            "au sein du jeu synthétique."
        )

    destinations = read_dimension(text, DESTINATIONS)
    markets = read_dimension(text, MARKETS)
    for marker, choices in (
        (r"\bdestination\s*[:=]?\s*", DESTINATIONS),
        (r"\bmarche\s*[:=]?\s*", MARKETS),
    ):
        labels = "|".join(re.escape(normalize(choice)) for choice in choices)
        for match in re.finditer(marker, text):
            if not re.match(rf"(?:{labels}|tous|toutes)\b", text[match.end() :]):
                raise Clarification("Précisez une destination et un marché du jeu synthétique.")
    if len(destinations) > 1 or len(markets) > 1:
        raise Clarification("Quelle destination et quel marché souhaitez-vous retenir ?")

    date_sections = re.split(r"\b(?:par rapport a|versus|vs\.?)\b", text)
    if metric == "croissance" and len(date_sections) != 2:
        raise Clarification("Quelle période de référence souhaitez-vous, par exemple août 2024 ?")
    if metric != "croissance" and len(date_sections) > 1:
        raise Clarification("Précisez une seule période ou demandez la croissance des ATI.")
    periods = [read_period(section) for section in date_sections]
    # Les libellés inconnus et les filtres non pris en charge ne doivent pas élargir la sélection.
    remainder = DATE_PATTERN.sub(" ", text)
    for label in (*DESTINATIONS, *MARKETS):
        remainder = re.sub(rf"\b{re.escape(normalize(label))}\b", " ", remainder)
    remainder = METRIC_PATTERN.sub(" ", remainder)
    remainder = re.sub(
        r"\b(?:quel(?:le|s|les)?|est|etait|sont|le|la|les|l|un|une|du|des|d|de|en|a|au|aux|et|sur|"
        r"pour|avec|entre|rapport|par|contre|vs|versus|donne|moi|montre|affiche|calcule|combien|ch7al|"
        r"y|t|il|total|valeur|taux|destination|marche|tous|toutes|note|courte|synthese|"
        r"prepare|redige|fais|peux|tu|s|plait|svp|jusqu|periode|reference)\b",
        " ",
        remainder,
    )
    if re.search(r"\w", remainder):
        raise Clarification(
            "Pouvez-vous préciser l’indicateur, la période et, si souhaité, "
            "une destination et un marché du jeu synthétique ?"
        )
    return Selection(
        indicateur=metric,
        periode=periods[0],
        reference=periods[1] if len(periods) == 2 else None,
        destination=next(iter(destinations), None),
        marche=next(iter(markets), None),
    )


def ollama_model(schema):
    return rag.configured_chat(schema)


def documentary_search(question):
    embeddings = rag.configured_embeddings()
    return rag.search(rag.open_index(rag.INDEX_DIR, embeddings), question)


def documentary_reply(question, model_factory, retrieve):
    route = "documentaire"
    try:
        excerpts = retrieve(question)
    except NotFoundError:
        return ChatResponse(
            route=route,
            statut="sources_indisponibles",
            reponse="L’index documentaire est indisponible. Lancez son indexation.",
        )
    except PROVIDER_ERRORS as error:
        return provider_reply(route, error)

    if not any(hit["retenu"] for hit in excerpts):
        return ChatResponse(route=route, statut="refus", reponse=rag.REFUSAL, extraits=excerpts)
    try:
        result = rag.answer(question, excerpts, model_factory(rag.ModelAnswer), extractive=True)
    except PROVIDER_ERRORS as error:
        return provider_reply(route, error, excerpts)

    if result["statut"] == "ok":
        cited = {citation["fragment"] for citation in result["citations"]}
        bodies = [hit["texte"].split("\n\n", 1)[-1] for hit in excerpts if hit["fragment"] in cited]
        # Comparer des phrases complètes empêche une reformulation de changer un nombre ou son contexte.
        allowed = {sentence for body in bodies for sentence in sentences(body)}
        if (
            set(sentences(result["reponse"])) <= allowed
            and result.get("statut_redaction") != "repli"
        ):
            return ChatResponse(route=route, redaction="modele", **result)
        result.update(reponse="\n\n".join(bodies), statut_redaction="repli")
    return ChatResponse(route=route, **result)


def sentences(text):
    normalized = " ".join(text.replace("’", "'").split())
    return re.split(r"(?<=[.!?])\s+", normalized)


def provider_reply(route, error, excerpts=()):
    timeout = isinstance(error, (httpx.TimeoutException, TimeoutError))
    return ChatResponse(
        route=route,
        statut="delai_fournisseur" if timeout else "fournisseur_indisponible",
        reponse=(
            "Le modèle local a dépassé le délai."
            if timeout
            else "Le modèle local est indisponible."
        ),
        extraits=list(excerpts),
    )


def editorial_plan(question, results, note, model_factory):
    default = EditorialPlan(ordre=list(results), titre="synthese" if note else "resultats")
    prompt = (
        "Rédige en français avec les phrases vérifiées. Choisis leur ordre selon la question. "
        "Retourne titre (le code fourni), ordre (les identifiants des phrases dans l’ordre choisi) et "
        "lignes (le texte de chaque phrase recopié exactement, sans titre ni puces). "
        "Inclue chaque phrase une fois."
    )
    lines = render_numbers(default, results).splitlines()[1:]
    try:
        message = model_factory(NumericDraft).invoke(
            [
                ("system", prompt),
                (
                    "human",
                    json.dumps(
                        {
                            "question": question,
                            "titre": default.titre,
                            "phrases": dict(zip(results, lines, strict=True)),
                        },
                        ensure_ascii=False,
                    ),
                ),
            ]
        )
        draft = NumericDraft.model_validate_json(message.content)
    except (ValidationError, TypeError):
        return default, "repli"
    except (httpx.TimeoutException, TimeoutError):
        return default, "delai_fournisseur"
    except PROVIDER_ERRORS:
        return default, "fournisseur_indisponible"

    if (
        draft.titre != default.titre
        or sorted(draft.ordre) != sorted(default.ordre)
        or draft.lignes != render_numbers(draft, results).splitlines()[1:]
    ):
        return default, "repli"
    return draft, "ok"


def render_numbers(plan, results):
    lines = ["Note de synthèse" if plan.titre == "synthese" else "Résultats"]
    for metric in plan.ordre:
        result = results[metric]
        label = LABELS[metric]
        if result.valeur is None:
            reason = {
                "aucune_ligne": "aucune ligne pour ces filtres",
                "aucune_ligne_reference": "aucune ligne dans la période de référence",
                "division_par_zero": "dénominateur nul",
            }[result.statut]
            lines.append(f"{label} — {reason}.")
        else:
            value = (
                str(result.valeur)
                if isinstance(result.valeur, int)
                else f"{result.valeur:.4f}".rstrip("0").rstrip(".")
            )
            lines.append(f"{label} — {value.replace('.', ',')} {result.unite}.")
    return "\n".join(lines)


class Translation(Schema):
    texte: str = Field(min_length=1, max_length=6000)


def localized_document(request, model_factory, retrieve):
    lang = request.langue
    labels = TEXT[lang]
    # La formulation de démonstration a une traduction relue, reliée à un fragment exact.
    if dms_question(request.question, lang) and (
        lang != "fr" or request.parcours == "documentaire"
    ):
        try:
            excerpts = retrieve(TEXT["fr"]["doc_query"])
        except NotFoundError:
            return ChatResponse(
                route="documentaire",
                statut="sources_indisponibles",
                reponse=labels["sources_indisponibles"],
                langue=lang,
            )
        except PROVIDER_ERRORS as error:
            result = provider_reply("documentaire", error)
            return result.model_copy(update={"langue": lang, "reponse": labels[result.statut]})
        original = next(
            (
                item
                for item in excerpts
                if item["retenu"]
                and item["fragment"]
                in {
                    "formules.md#dms",
                    "glossaire.md#dms",
                }
            ),
            None,
        )
        if original is None:
            return ChatResponse(
                route="documentaire",
                statut="refus",
                reponse=labels["refus"],
                langue=lang,
                extraits=excerpts,
            )
        citation = {field: original[field] for field in ("fichier", "section", "fragment")}
        return ChatResponse(
            route="documentaire",
            statut="ok",
            reponse=labels["dms_answer"],
            citations=[citation],
            extraits=excerpts,
            langue=lang,
            traduction="traduite" if lang != "fr" else None,
            reponse_originale=TEXT["fr"]["dms_answer"] if lang != "fr" else None,
        )

    definition = lang != "fr" and ati_definition_question(request.question)
    question = "Que signifie ATI ?" if definition else request.question
    result = documentary_reply(question, model_factory, retrieve)
    if result.statut != "ok":
        return result.model_copy(
            update={"langue": lang, "reponse": labels.get(result.statut, labels["error"])}
        )
    if lang == "fr":
        return result
    if (
        definition
        and ATI_DEFINITION["fr"] in result.reponse
        and any(c.fragment == "glossaire.md#ati" for c in result.citations)
    ):
        return result.model_copy(
            update={
                "langue": lang,
                "traduction": "traduite",
                "reponse_originale": ATI_DEFINITION["fr"],
                "reponse": ATI_DEFINITION[lang],
                "redaction": "deterministe",
            }
        )
    # Garder les formules et les noms de champs hors de la traduction libre.
    code = re.findall(r"`[^`]+`", result.reponse)
    source = result.reponse
    for index, snippet in enumerate(code):
        source = source.replace(snippet, f"[QVD{index}]", 1)
    target = LANGUAGE_NAMES[lang]
    try:
        message = model_factory(Translation).invoke(
            [
                (
                    "system",
                    f"You are a professional French to {target} translator for tourism statistics. "
                    f"Translate the entire passage into {target}. Keep identifiers like [QVD0] unchanged. "
                    "Output only JSON with key texte.",
                ),
                ("human", f"French:\n{source}\n\n{target}:"),
            ]
        )
        translated = Translation.model_validate_json(message.content).texte
        if re.findall(r"\[QVD\d+\]", translated) != [f"[QVD{i}]" for i in range(len(code))]:
            raise ValueError("Références techniques modifiées")
        for index, snippet in enumerate(code):
            translated = translated.replace(f"[QVD{index}]", snippet)
        protected = r"`[^`]+`|[0-9]+"
        prose = re.sub(protected, "", translated)
        if effective_language(prose, None) != lang:
            raise ValueError("Langue de traduction non confirmée")
        if sorted(re.findall(protected, folded(translated))) != sorted(
            re.findall(protected, folded(result.reponse))
        ):
            raise ValueError("Traduction incompatible avec les quantités ou formules de la source")
    except (*PROVIDER_ERRORS, ValidationError, ValueError, TypeError):
        return result.model_copy(
            update={
                "langue": lang,
                "traduction": "indisponible",
                "redaction": "deterministe",
                "statut_redaction": "repli",
                "reponse": labels["translation_unavailable"],
                "reponse_originale": result.reponse,
            }
        )
    return result.model_copy(
        update={
            "langue": lang,
            "traduction": "traduite",
            "reponse_originale": result.reponse,
            "reponse": translated,
        }
    )


def comparison_parts(text, lang):
    """Reconnaît les comparatifs explicites avant de valider les deux périodes."""
    parts = re.split(r"\b(?:par rapport a|versus|vs)\b\s*\.?\s*", text)
    if len(parts) != 1 or lang not in COMPARISON_LINKS or not re.search(r"\bcompare\b", text):
        return parts
    # Le verbe peut être en fin de phrase, notamment en turc.
    without_verb = re.sub(r"\bcompare\b", "", text)
    pair = re.split(rf"\b(?:{COMPARISON_LINKS[lang]})\b", without_verb)
    if len(pair) == 2 and all(DATE_PATTERN.search(side) for side in pair):
        return pair
    return parts


def resolve_selection(request):
    if request.filtres:
        if request.parcours == "documentaire":
            return None, None
        if request.filtres.indicateur == "croissance" and request.periode_reference:
            raise Clarification(TEXT[request.langue]["reference_help"])
        return request.filtres, request.periode_reference

    question = numeric_prompt(request.question, request.langue)
    if question is None or (
        request.langue != "fr" and dms_question(request.question, request.langue)
    ):
        if request.parcours in {"analyse", "rapport"}:
            raise Clarification(TEXT[request.langue]["selection_help"])
        return None, None
    canonical = normalize(question)
    # Une quantité explicite sans date doit aussi atteindre la clarification chiffrée.
    # Le parseur conserve la distinction entre une formule et une demande de valeur.
    if request.parcours == "documentaire" and not (
        METRIC_PATTERN.search(canonical)
        and (DATE_PATTERN.search(canonical) or QUANTITY_PATTERN.search(canonical))
    ):
        return None, None
    parts = comparison_parts(canonical, request.langue)
    comparison = request.periode_reference
    if len(parts) > 1 and not re.search(r"\b(?:croissance|variation)\b", canonical):
        if len(parts) != 2 or comparison is not None:
            raise Clarification(TEXT[request.langue]["reference_help"])
        if re.search(
            r"\w",
            re.sub(r"\b(?:en|de|du|a|au|entre|et|periode)\b", "", DATE_PATTERN.sub("", parts[1])),
        ):
            raise Clarification(TEXT[request.langue]["reference_help"])
        comparison = read_period(parts[1])
        question = re.sub(r"\bcompar(?:e|er|aison)\b", "", parts[0])
    elif re.search(r"\bcompar(?:e|er|aison)\b", canonical):
        if comparison is None:
            raise Clarification(TEXT[request.langue]["reference_help"])
        question = re.sub(r"\bcompar(?:e|er|aison)\b", "", canonical)
    selection = natural_selection(question)
    if selection is None and (request.parcours in {"analyse", "rapport"} or comparison):
        raise Clarification(TEXT[request.langue]["selection_help"])
    if selection and selection.indicateur == "croissance" and comparison:
        raise Clarification(TEXT[request.langue]["reference_help"])
    return selection, comparison


def read_numbers(selection, lang, period=None):
    period = period or selection.periode
    reference = selection.reference
    data = Numbers.model_validate(
        analyze(
            selection.indicateur,
            period.debut,
            period.fin,
            selection.destination,
            selection.marche,
            (reference.debut, reference.fin) if reference else None,
        )
    )
    if lang != "fr":
        for key, item in data.indicateurs.items():
            item.unite = TEXT[lang].get(f"unit_{key}", item.unite)
            item.formule = item.formule.replace("somme(", "Σ(")
            if key == "croissance":
                item.formule = item.formule.replace("période", TEXT[lang]["period"]).replace(
                    "référence", TEXT[lang]["reference"]
                )
    return data


def build_comparison(data, baseline, period, lang):
    deltas = {}
    for key, result in data.indicateurs.items():
        previous = baseline.indicateurs[key].valeur
        delta = (
            result.valeur - previous if result.valeur is not None and previous is not None else None
        )
        deltas[key] = Delta(
            absolu=delta,
            pourcentage=100 * delta / previous if delta is not None and previous else None,
        )
    comparison = Comparison(periode=period, reference=baseline, ecarts=deltas)
    if lang != "fr":
        current, previous = TEXT[lang]["value"], TEXT[lang]["reference"]
        comparison.formule_absolue = f"{current} − {previous}"
        comparison.formule_pourcentage = f"100 × ({comparison.formule_absolue}) / {previous}"
    return comparison


def chat(request, model_factory=ollama_model, retrieve=documentary_search):
    if request.filtres is None:
        detected = effective_language(request.question, request.langue)
        if detected != request.langue:
            request = request.model_copy(update={"langue": detected})
    lang = request.langue
    labels = TEXT[lang]
    try:
        selection, reference_period = resolve_selection(request)
    except Clarification as error:
        message = str(error)
        if lang != "fr" and message not in {labels["selection_help"], labels["reference_help"]}:
            message = (
                labels["reference_help"] if "référence" in message else labels["selection_help"]
            )
        return ChatResponse(route="chiffree", statut="clarification", reponse=message, langue=lang)
    if selection is None:
        return localized_document(request, model_factory, retrieve)

    try:
        data = read_numbers(selection, lang)
        comparison = None
        if reference_period:
            baseline = read_numbers(selection, lang, reference_period)
            comparison = build_comparison(data, baseline, reference_period, lang)
    except (OSError, ValueError):
        message = (
            "Les QVD sont absents ou leur validation a échoué."
            if lang == "fr"
            else labels["sources_indisponibles"]
        )
        return ChatResponse(
            route="chiffree", statut="sources_indisponibles", reponse=message, langue=lang
        )

    results = data.indicateurs
    available = sum(result.valeur is not None for result in results.values())
    status = "ok" if available == len(results) else "partiel" if available else "sans_donnees"
    note = (
        request.format == "note"
        or request.parcours == "rapport"
        or "note de synthese" in normalize(request.question)
    )
    synthesis = build_synthesis(results, comparison, lang) if note and available else None
    if lang == "fr":
        if available and model_factory is not None and request.parcours != "rapport":
            plan, draft_status = editorial_plan(request.question, results, note, model_factory)
        else:
            plan = EditorialPlan(ordre=list(results), titre="synthese" if note else "resultats")
            draft_status = "ok"
        response_text = render_numbers(plan, results)
        drafted = isinstance(plan, NumericDraft)
    else:
        lines = [result_line(key, result, lang) for key, result in results.items()]
        response_text = "\n".join([labels["note" if note else "results"], *lines])
        draft_status = "ok"
        drafted = False
    return ChatResponse(
        route="chiffree",
        statut=status,
        reponse=synthesis_text(synthesis, lang) if synthesis else response_text,
        donnees=data,
        redaction="modele" if drafted else "deterministe",
        statut_redaction=draft_status,
        langue=lang,
        selection=selection,
        comparaison=comparison,
        note=synthesis,
    )

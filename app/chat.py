"""Routage, validation et préparation des réponses du chat."""

import json
import re
import unicodedata
from typing import Literal

import httpx
from chromadb.errors import NotFoundError
from langchain_ollama import ChatOllama
from ollama import ResponseError
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from app import rag
from app.generate_data import DESTINATIONS, MARKETS
from app.indicators import METRICS, analyze, validate_period

TIMEOUT = 25.0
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
ALIASES = {
    "budget_par_arrivee": r"budget par arrivee",
    "arrivees_par_siege": r"arrivees? par siege",
    "croissance": r"(?:croissance|variation)(?: des (?:ati|arrivees(?: internationales)?))?",
    "ati": r"ati|arrivees?(?: (?:touristiques|internationales)){0,2}",
    "nuitees": r"nuitees?",
    "dms": r"dms|duree moyenne (?:de|du) sejour",
    "sieges": r"sieges?(?: aeriens?)?",
    "budget_engage": r"budget(?: engage)?",
    "croise": r"intermodules?|croise(?:r|e|s)?",
}
METRIC_PATTERN = re.compile(
    r"\b(?:" + "|".join(f"(?P<{key}>{pattern})" for key, pattern in ALIASES.items()) + r")\b"
)
MONTHS = ("janvier", "fevrier", "mars", "avril", "mai", "juin",
          "juillet", "aout", "septembre", "octobre", "novembre", "decembre")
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


class ChatResponse(Schema):
    route: Literal["documentaire", "chiffree"]
    statut: Literal["ok", "clarification", "refus", "sans_donnees", "partiel",
                    "delai_fournisseur", "fournisseur_indisponible", "sources_indisponibles"]
    reponse: str
    donnees: Numbers | None = None
    citations: list[Citation] = Field(default_factory=list)
    extraits: list[Excerpt] = Field(default_factory=list)
    redaction: Literal["modele", "deterministe"] = "deterministe"
    statut_redaction: Literal["ok", "repli", "delai_fournisseur", "fournisseur_indisponible"] = "ok"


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
        raise Clarification("Quelle période souhaitez-vous, par exemple août 2025 ou 2025-01 à 2025-03 ?")
    start = date_bounds(matches[0][0])[0]
    if len(matches) == 2:
        between = text[matches[0].end():matches[1].start()].strip()
        explicit_range = between in {"a", "au", "jusqu'a"} or (
            between == "et" and text[:matches[0].start()].strip().endswith("entre")
        )
        if not explicit_range:
            raise Clarification("S’agit-il d’une seule période continue ? Indiquez ses deux bornes.")
    end = date_bounds(matches[-1][0])[1]
    # Un mois sans année dans une borne ferait sinon passer pour une demande annuelle.
    remaining = DATE_PATTERN.sub("", text)
    if re.search(r"\b(?:" + "|".join(MONTHS) + r")\b", remaining):
        raise Clarification("Indiquez le mois et l’année pour chaque borne.")
    try:
        return Period(debut=start, fin=end)
    except ValidationError as error:
        raise Clarification("Les bornes doivent être des mois valides et être dans l’ordre chronologique.") from error


def read_dimension(text, choices):
    return [choice for choice in choices if re.search(rf"\b{re.escape(normalize(choice))}\b", text)]


def natural_selection(question):
    """Reconnaît les expressions documentaires et les filtres explicites du prototype."""
    text = normalize(question)
    metrics = {match.lastgroup for match in METRIC_PATTERN.finditer(text)}
    methodological = re.search(
        r"\b(formule|definition|signifie|conventions?|difference|champ|colonne|comment calcul\w*|"
        r"qu'est-ce que|a quoi correspond)\b", text,
    )
    explicit_value = re.search(r"\b(combien|ch7al|quel total|valeur|croise\w*)\b", text)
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
        raise Clarification("Quel indicateur souhaitez-vous ? Précisez les ATI, les nuitées, la DMS, "
                            "la croissance, les sièges, le budget engagé ou une analyse intermodules.")

    if re.search(r"\b(par mois|par destination|par marche|compare|comparaison|sauf|hors|exclu\w*|ou)\b", text):
        raise Clarification("Précisez une période continue et une seule sélection de destination et de marché, "
                            "au sein du jeu synthétique.")

    destinations = read_dimension(text, DESTINATIONS)
    markets = read_dimension(text, MARKETS)
    for marker, choices in ((r"\bdestination\s*[:=]?\s*", DESTINATIONS),
                            (r"\bmarche\s*[:=]?\s*", MARKETS)):
        labels = "|".join(re.escape(normalize(choice)) for choice in choices)
        for match in re.finditer(marker, text):
            if not re.match(rf"(?:{labels}|tous|toutes)\b", text[match.end():]):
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
        r"redige|fais|peux|tu|s|plait|svp|jusqu|periode|reference)\b",
        " ", remainder,
    )
    if re.search(r"\w", remainder):
        raise Clarification("Pouvez-vous préciser l’indicateur, la période et, si souhaité, "
                            "une destination et un marché du jeu synthétique ?")
    return Selection(indicateur=metric, periode=periods[0], reference=periods[1] if len(periods) == 2 else None,
                     destination=next(iter(destinations), None), marche=next(iter(markets), None))


def ollama_model(schema):
    return ChatOllama(model=rag.CHAT_MODEL, temperature=0, seed=42, num_predict=400,
                      format=schema.model_json_schema(), client_kwargs={"timeout": TIMEOUT})


def documentary_search(question):
    embeddings = rag.SearchEmbeddings(model=rag.EMBEDDING_MODEL, client_kwargs={"timeout": TIMEOUT})
    return rag.search(rag.open_index(rag.INDEX_DIR, embeddings), question)


def documentary_reply(question, model_factory, retrieve):
    route = "documentaire"
    try:
        excerpts = retrieve(question)
    except NotFoundError:
        return ChatResponse(route=route, statut="sources_indisponibles",
                            reponse="L’index documentaire est indisponible. Lancez son indexation.")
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
        if set(sentences(result["reponse"])) <= allowed:
            return ChatResponse(route=route, redaction="modele", **result)
        result.update(reponse="\n\n".join(bodies), statut_redaction="repli")
    return ChatResponse(route=route, **result)


def sentences(text):
    normalized = " ".join(text.replace("’", "'").split())
    return re.split(r"(?<=[.!?])\s+", normalized)


def provider_reply(route, error, excerpts=()):
    timeout = isinstance(error, (httpx.TimeoutException, TimeoutError))
    return ChatResponse(
        route=route, statut="delai_fournisseur" if timeout else "fournisseur_indisponible",
        reponse="Le modèle local a dépassé le délai." if timeout else "Le modèle local est indisponible.",
        extraits=list(excerpts),
    )


def editorial_plan(question, results, note, model_factory):
    default = EditorialPlan(ordre=list(results), titre="synthese" if note else "resultats")
    prompt = (
        "Compose une courte réponse avec les phrases vérifiées. Choisis leur ordre selon la question. "
        "Retourne titre (le code fourni), ordre (les identifiants des phrases dans l’ordre choisi) et "
        "lignes (le texte de chaque phrase recopié exactement, sans titre ni puces). "
        "Inclue chaque phrase une fois."
    )
    lines = render_numbers(default, results).splitlines()[1:]
    try:
        message = model_factory(NumericDraft).invoke([
            ("system", prompt),
            ("human", json.dumps({"question": question, "titre": default.titre,
                                  "phrases": dict(zip(results, lines, strict=True))},
                                 ensure_ascii=False)),
        ])
        draft = NumericDraft.model_validate_json(message.content)
    except (ValidationError, TypeError):
        return default, "repli"
    except (httpx.TimeoutException, TimeoutError):
        return default, "delai_fournisseur"
    except PROVIDER_ERRORS:
        return default, "fournisseur_indisponible"

    if (draft.titre != default.titre or sorted(draft.ordre) != sorted(default.ordre)
            or draft.lignes != render_numbers(draft, results).splitlines()[1:]):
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
            value = str(result.valeur) if isinstance(result.valeur, int) else f"{result.valeur:.4f}".rstrip("0").rstrip(".")
            lines.append(f"{label} — {value.replace('.', ',')} {result.unite}.")
    return "\n".join(lines)


def chat(request, model_factory=ollama_model, retrieve=documentary_search):
    try:
        selection = request.filtres or natural_selection(request.question)
    except Clarification as error:
        return ChatResponse(route="chiffree", statut="clarification", reponse=str(error))
    if selection is None:
        return documentary_reply(request.question, model_factory, retrieve)

    try:
        period, reference = selection.periode, selection.reference
        data = Numbers.model_validate(analyze(
            selection.indicateur, period.debut, period.fin, selection.destination, selection.marche,
            (reference.debut, reference.fin) if reference else None,
        ))
    except (OSError, ValueError):
        return ChatResponse(route="chiffree", statut="sources_indisponibles",
                            reponse="Les QVD sont absents ou leur validation a échoué.")

    results = data.indicateurs
    available = sum(result.valeur is not None for result in results.values())
    status = "ok" if available == len(results) else "partiel" if available else "sans_donnees"
    note = request.format == "note" or "note de synthese" in normalize(request.question)
    if available:
        plan, draft_status = editorial_plan(request.question, results, note, model_factory)
    else:
        plan = EditorialPlan(ordre=list(results), titre="synthese" if note else "resultats")
        draft_status = "ok"
    drafted = isinstance(plan, NumericDraft)
    return ChatResponse(
        route="chiffree", statut=status,
        reponse=render_numbers(plan, results), donnees=data,
        redaction="modele" if drafted else "deterministe", statut_redaction=draft_status,
    )

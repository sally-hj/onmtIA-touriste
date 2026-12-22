"""Rejouer les deux questions synthétiques JMeter sans conserver les brouillons."""

import json
from time import perf_counter
from urllib.parse import urlsplit

from pydantic import ValidationError

from app import rag
from app.chat import ChatRequest, NumericDraft, chat, ollama_model

QUESTIONS = (
    "Comment calcule-t-on la durée moyenne de séjour (DMS) ?",
    "Croise les ATI, les sièges et le budget engagé à Marrakech en août 2025 pour le marché France.",
)


def inspect_draft(schema, payload, content):
    try:
        draft = schema.model_validate_json(content)
    except (ValidationError, TypeError):
        return {"structure": False}
    if schema is NumericDraft:
        lines = payload["phrases"]
        return {
            "titre": draft.titre == payload["titre"],
            "ordre": sorted(draft.ordre) == sorted(lines),
            "recopie_exacte": draft.lignes == [lines.get(key) for key in draft.ordre],
        }
    allowed = {item["fragment"] for item in payload["extraits"]}
    return {
        "texte_vide": not draft.reponse.strip(),
        "citations_valides": bool(draft.fragments) and set(draft.fragments) <= allowed,
    }


class Diagnostic:
    def __init__(self, schema):
        self.schema = schema
        self.model = ollama_model(schema)

    def invoke(self, messages):
        started = perf_counter()
        reply = self.model.invoke(messages)
        print(
            json.dumps(
                {
                    "schema": self.schema.__name__,
                    "secondes": round(perf_counter() - started, 3),
                    "fin": reply.response_metadata.get("done_reason"),
                    **inspect_draft(self.schema, json.loads(messages[1][1]), reply.content),
                }
            ),
            flush=True,
        )
        return reply


if __name__ == "__main__":
    url = rag.provider_options()["base_url"]
    if not url or urlsplit(url).hostname != "127.0.0.1":
        raise SystemExit("Ce diagnostic exige Ollama sur la boucle locale.")
    for question in QUESTIONS:
        response = chat(ChatRequest(question=question), model_factory=Diagnostic)
        print(
            json.dumps(
                {
                    "route": response.route,
                    "statut": response.statut,
                    "redaction": response.statut_redaction,
                }
            ),
            flush=True,
        )

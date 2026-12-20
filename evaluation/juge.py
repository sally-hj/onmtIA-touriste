"""Adaptateurs des métriques collections de RAGAS 0.4.4 pour Ollama."""

import asyncio

from ollama import Client
from ragas.embeddings.base import BaseRagasEmbedding
from ragas.llms.base import InstructorBaseRagasLLM
from ragas.metrics.collections import AnswerRelevancy, ContextPrecisionWithReference, Faithfulness

from app.rag import EMBEDDING_MODEL, SearchEmbeddings

JUDGE_TIMEOUT = 45.0
JUDGE_OPTIONS = {"temperature": 0, "seed": 42, "num_predict": 600, "num_ctx": 4096}


class OllamaJudge(InstructorBaseRagasLLM):
    def __init__(self, model):
        self.model = model
        self.client = Client(host="http://127.0.0.1:11434", timeout=JUDGE_TIMEOUT)

    def generate(self, prompt, response_model):
        response = self.client.chat(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": "Suis les critères du test. Si tu génères une question depuis une réponse française, écris-la en français. Retourne le JSON demandé.",
                },
                {"role": "user", "content": prompt},
            ],
            format=response_model.model_json_schema(),
            options=JUDGE_OPTIONS,
        )
        return response_model.model_validate_json(response.message.content or "")

    async def agenerate(self, prompt, response_model):
        return await asyncio.to_thread(self.generate, prompt, response_model)


class RelevanceEmbeddings(BaseRagasEmbedding):
    def __init__(self):
        super().__init__()
        self.model = SearchEmbeddings(
            model=EMBEDDING_MODEL,
            base_url="http://127.0.0.1:11434",
            client_kwargs={"timeout": JUDGE_TIMEOUT},
        )

    def embed_text(self, text, **kwargs):
        return self.model.embed_query(text)

    async def aembed_text(self, text, **kwargs):
        return await asyncio.to_thread(self.embed_text, text)


def build_metrics(judge_model):
    judge = OllamaJudge(judge_model)
    return {
        "fidelite": Faithfulness(llm=judge),
        "pertinence": AnswerRelevancy(llm=judge, embeddings=RelevanceEmbeddings(), strictness=1),
        "precision_contextes": ContextPrecisionWithReference(llm=judge),
    }

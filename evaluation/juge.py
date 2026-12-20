"""Adaptateurs des métriques collections de RAGAS 0.4.4 pour Ollama."""

import asyncio
from time import perf_counter

from ollama import Client
from ragas.embeddings.base import BaseRagasEmbedding
from ragas.llms.base import InstructorBaseRagasLLM
from ragas.metrics.collections import AnswerRelevancy, ContextPrecisionWithReference, Faithfulness

from app.rag import EMBEDDING_MODEL, SearchEmbeddings

EMBEDDING_TIMEOUT = 45.0
DEFAULT_JUDGE_TIMEOUT = 45
JUDGE_OPTIONS = {"temperature": 0, "seed": 42, "num_predict": 600, "num_ctx": 4096}


class OllamaJudge(InstructorBaseRagasLLM):
    def __init__(self, model, timeout):
        self.model = model
        self.client = Client(host="http://127.0.0.1:11434", timeout=timeout)

    def generate(self, prompt, response_model):
        start = perf_counter()
        stage = response_model.__name__
        try:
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
            if response.done_reason == "length":
                raise ValueError("Génération du juge tronquée à la limite de jetons")
            result = response_model.model_validate_json(response.message.content or "")
        except Exception as error:
            print(f"Juge {stage} {perf_counter() - start:.2f}s {type(error).__name__}", flush=True)
            raise
        print(
            f"Juge {stage} {perf_counter() - start:.2f}s {response.eval_count} jetons", flush=True
        )
        return result

    async def agenerate(self, prompt, response_model):
        return await asyncio.to_thread(self.generate, prompt, response_model)


class RelevanceEmbeddings(BaseRagasEmbedding):
    def __init__(self):
        super().__init__()
        self.model = SearchEmbeddings(
            model=EMBEDDING_MODEL,
            base_url="http://127.0.0.1:11434",
            client_kwargs={"timeout": EMBEDDING_TIMEOUT},
        )

    def embed_text(self, text, **kwargs):
        return self.model.embed_query(text)

    async def aembed_text(self, text, **kwargs):
        return await asyncio.to_thread(self.embed_text, text)


def build_metrics(judge_model, timeout=DEFAULT_JUDGE_TIMEOUT):
    judge = OllamaJudge(judge_model, timeout)
    return {
        "fidelite": Faithfulness(llm=judge),
        "pertinence": AnswerRelevancy(llm=judge, embeddings=RelevanceEmbeddings(), strictness=1),
        "precision_contextes": ContextPrecisionWithReference(llm=judge),
    }

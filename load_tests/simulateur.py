"""Instance FastAPI à démarrer séparément pour le profil k6 simulé."""

import json
from types import SimpleNamespace

from app.main import app, get_model_factory, get_retriever


class SimulatedModel:
    def invoke(self, messages):
        payload = json.loads(messages[1][1])
        return SimpleNamespace(
            content=json.dumps(
                {
                    "titre": payload["titre"],
                    "ordre": list(payload["phrases"]),
                    "lignes": list(payload["phrases"].values()),
                }
            )
        )


app.title = "ONMT IA Touriste (simulation k6)"
app.dependency_overrides[get_model_factory] = lambda: lambda schema: SimulatedModel()
app.dependency_overrides[get_retriever] = lambda: lambda question: []

"""Construit le PATCH ARM de la révision à partir des deux digests publiés."""

import json
import os
import re


def image(name, digest):
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
        raise ValueError("Digest Docker invalide")
    return f"{os.environ['REGISTRY']}/{name}@{digest}"


def template():
    return {
        "revisionSuffix": os.environ["REVISION_SUFFIX"],
        "scale": {"minReplicas": 0, "maxReplicas": 1},
        "containers": [
            {
                "name": "api",
                "image": image("onmt-ia-touriste", os.environ["IMAGE_DIGEST"]),
                "resources": {"cpu": 1, "memory": "2Gi"},
                "env": [
                    {"name": "ONMT_DEMO_REQUIRED", "value": "1"},
                    {"name": "ONMT_DEMO_USER", "secretRef": "demo-user"},
                    {"name": "ONMT_DEMO_PASSWORD", "secretRef": "demo-password"},
                    {"name": "ONMT_OLLAMA_URL", "value": "http://127.0.0.1:11434"},
                ],
                "probes": [
                    {
                        "type": kind,
                        "httpGet": {"path": "/health", "port": 8000},
                        "periodSeconds": 5,
                        "failureThreshold": failures,
                    }
                    for kind, failures in [("Startup", 48), ("Readiness", 3)]
                ],
            },
            {
                "name": "ollama",
                "image": image("onmt-ollama", os.environ["OLLAMA_DIGEST"]),
                "resources": {"cpu": 3, "memory": "6Gi"},
                "env": [
                    {"name": "OLLAMA_HOST", "value": "127.0.0.1:11434"},
                    {"name": "OLLAMA_NUM_PARALLEL", "value": "1"},
                    {"name": "OLLAMA_CONTEXT_LENGTH", "value": "4096"},
                    {"name": "OLLAMA_MAX_LOADED_MODELS", "value": "2"},
                ],
            },
        ],
    }


if __name__ == "__main__":
    print(json.dumps({"properties": {"template": template()}}))

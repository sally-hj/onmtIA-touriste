"""Déploie les deux digests sur la Container App dédiée depuis GitHub Actions."""

import json
import os
import re
import subprocess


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


def application():
    pull_password = os.environ["ACR_PULL_PASSWORD"]
    if not pull_password:
        raise ValueError("Secret de lecture ACR absent")
    user = os.environ["ONMT_DEMO_USER"]
    password = os.environ["ONMT_DEMO_PASSWORD"]
    if not user or ":" in user or len(password) < 16:
        raise ValueError("Identifiants de démo absents ou invalides")
    return {
        "location": "francecentral",
        "properties": {
            "managedEnvironmentId": os.environ["ENV_ID"],
            "workloadProfileName": "Consumption",
            "configuration": {
                "activeRevisionsMode": "Single",
                "ingress": {"external": True, "targetPort": 8000, "allowInsecure": False},
                "registries": [
                    {
                        "server": os.environ["REGISTRY"],
                        "username": "onmt-pull",
                        "passwordSecretRef": "acr-pull",
                    }
                ],
                "secrets": [
                    {"name": "acr-pull", "value": pull_password},
                    {"name": "demo-user", "value": user},
                    {"name": "demo-password", "value": password},
                ],
            },
            "template": template(),
        },
    }


if __name__ == "__main__":
    resource = (
        f"/subscriptions/{os.environ['AZURE_SUBSCRIPTION_ID']}/resourceGroups/"
        "rg-onmt-ai/providers/Microsoft.App/containerApps/ca-onmt-ai"
    )
    subprocess.run(
        [
            "az",
            "rest",
            "--method",
            "put",
            "--output",
            "none",
            "--url",
            f"https://management.azure.com{resource}?api-version=2025-01-01",
            "--body",
            "@-",
        ],
        input=json.dumps(application()),
        text=True,
        check=True,
    )

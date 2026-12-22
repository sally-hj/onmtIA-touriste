"""Déploie les deux digests sur la Container App dédiée depuis GitHub Actions."""

import json
import os
import re
import subprocess
from time import sleep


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


def stage(patch, read):
    from deployment.verify_revision import BASELINE, verify

    verify(*read(), BASELINE)
    candidate = template()
    # Aucune nouvelle image tant que le routage explicite n’est pas confirmé.
    patch(
        {
            "configuration": {
                "activeRevisionsMode": "Multiple",
                "ingress": {
                    "traffic": [
                        {
                            "revisionName": BASELINE["revision"],
                            "weight": 100,
                            "latestRevision": False,
                        }
                    ]
                },
            }
        }
    )
    for _ in range(30):
        app, revisions = read()
        if app.get("provisioningState") == "Failed":
            raise RuntimeError("Azure a refusé la configuration de Blue")
        if app.get("provisioningState") == "Succeeded":
            verify(app, revisions, BASELINE, pinned=True)
            break
        sleep(4)
    else:
        raise TimeoutError("Épinglage de Blue non confirmé")
    patch({"template": candidate})


def patch_properties(properties):
    resource = (
        f"/subscriptions/{os.environ['AZURE_SUBSCRIPTION_ID']}/resourceGroups/"
        "rg-onmt-ai/providers/Microsoft.App/containerApps/ca-onmt-ai"
    )
    subprocess.run(
        [
            "az",
            "rest",
            "--method",
            "patch",
            "--output",
            "none",
            "--url",
            f"https://management.azure.com{resource}?api-version=2025-01-01",
            "--body",
            "@-",
        ],
        input=json.dumps({"properties": properties}),
        text=True,
        check=True,
    )


if __name__ == "__main__":
    from deployment.verify_revision import current

    subprocess.run(["bash", "deployment/authorize.sh"], check=True)
    stage(patch_properties, current)

"""Contrôles Azure en lecture seule avant publication et après le smoke HTTPS."""

import argparse
import json
import os
import subprocess
from pathlib import Path

REGISTRY = "acrontouriste6fc.azurecr.io"
HOST = "ca-onmt-ai.salmonrock-aeb5bbd5.francecentral.azurecontainerapps.io"
BASELINE = json.loads(Path(__file__).with_name("rollback.json").read_text())


def expected_images(pair):
    return {
        "api": f"{REGISTRY}/onmt-ia-touriste@{pair['api']}",
        "ollama": f"{REGISTRY}/onmt-ollama@{pair['ollama']}",
    }


def verify(app, revisions, expected):
    config = app["configuration"]
    (revision,) = [item for item in revisions if item["properties"]["active"]]
    state = revision["properties"]
    template = state["template"]
    images = {item["name"]: item["image"] for item in template["containers"]}
    if not (
        app["latestReadyRevisionName"]
        == app["latestRevisionName"]
        == revision["name"]
        == expected["revision"]
        and config["activeRevisionsMode"] == "Single"
        and config["ingress"]["fqdn"] == HOST
        and config["ingress"]["allowInsecure"] is False
        and state["healthState"] == "Healthy"
        and state["trafficWeight"] == 100
        and template["scale"]["minReplicas"] == 0
        and template["scale"]["maxReplicas"] == 1
        and images == expected_images(expected)
    ):
        raise ValueError("Révision, trafic, santé, HTTPS, limites ou digests inattendus")
    print(revision["name"], state["healthState"], "100 %", images)


def current():
    resource = (
        f"https://management.azure.com/subscriptions/{os.environ['AZURE_SUBSCRIPTION_ID']}"
        "/resourceGroups/rg-onmt-ai/providers/Microsoft.App/containerApps/ca-onmt-ai"
    )

    def read(path):
        return json.loads(
            subprocess.check_output(
                [
                    "az",
                    "rest",
                    "--method",
                    "get",
                    "--url",
                    resource + path + "?api-version=2025-01-01",
                    "-o",
                    "json",
                ]
            )
        )

    return read("")["properties"], read("/revisions")["value"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--delivered", action="store_true")
    parser.add_argument("--refs", action="store_true")
    args = parser.parse_args()
    target = BASELINE
    if args.delivered:
        target = {
            "revision": os.environ["REVISION"],
            "api": os.environ["IMAGE_DIGEST"],
            "ollama": os.environ["OLLAMA_DIGEST"],
        }
    if args.refs:
        print(*expected_images(target).values(), sep="\n")
    else:
        verify(*current(), target)

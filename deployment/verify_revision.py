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


def verify_state(revision, expected, weight):
    state = revision["properties"]
    template = state["template"]
    images = {item["name"]: item["image"] for item in template["containers"]}
    if not (
        revision["name"] == expected["revision"]
        and state["healthState"] == "Healthy"
        and state["trafficWeight"] == weight
        and template["scale"]["minReplicas"] == 0
        and template["scale"]["maxReplicas"] == 1
        and len(template["containers"]) == 2
        and images == expected_images(expected)
    ):
        raise ValueError("Révision, trafic, santé, limites ou digests inattendus")


def verify(app, revisions, expected, *, pinned=False):
    config = app["configuration"]
    ingress = config["ingress"]
    active = [r for r in revisions if r["properties"]["active"]]
    green = expected["revision"] != BASELINE["revision"]
    mode = "Multiple" if pinned or green else "Single"
    if not (
        app["latestReadyRevisionName"] == app["latestRevisionName"] == expected["revision"]
        and config["activeRevisionsMode"] == mode
        and ingress["fqdn"] == HOST
        and ingress["allowInsecure"] is False
        and len(active) == 1 + int(green)
    ):
        raise ValueError("État Azure inattendu")
    by_name = {r["name"]: r for r in active}
    verify_state(by_name[BASELINE["revision"]], BASELINE if green else expected, 100)
    if mode == "Multiple":
        (rule,) = ingress["traffic"]
        if (
            rule.get("latestRevision")
            or rule.get("revisionName") != BASELINE["revision"]
            or rule["weight"] != 100
        ):
            raise ValueError("Le trafic doit rester fixé sur Blue")
    if green:
        candidate = by_name[expected["revision"]]
        verify_state(candidate, expected, 0)
        host = candidate["properties"]["fqdn"]
        if host != expected["revision"] + "." + HOST.split(".", 1)[1]:
            raise ValueError("Domaine de révision inattendu")
        return host
    return HOST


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
        print(verify(*current(), target))

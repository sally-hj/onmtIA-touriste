from copy import deepcopy

import pytest

from deployment import revision
from deployment.verify_revision import BASELINE, HOST, expected_images, verify

BLUE = BASELINE["revision"]
GREEN = {**BASELINE, "revision": "ca-onmt-ai--s01234567-1-1", "api": "sha256:" + "a" * 64}


def snapshot(mode="Single", green=False):
    name = GREEN["revision"] if green else BLUE
    ingress = {
        "fqdn": HOST,
        "allowInsecure": False,
        "traffic": [{"revisionName": BLUE, "weight": 100}],
    }
    app = {
        "provisioningState": "Succeeded",
        "configuration": {"activeRevisionsMode": mode, "ingress": ingress},
        "latestReadyRevisionName": name,
        "latestRevisionName": name,
    }
    revisions = []
    for pair in ([BASELINE, GREEN] if green else [BASELINE]):
        revisions.append(
            {
                "name": pair["revision"],
                "properties": {
                    "fqdn": pair["revision"] + "." + HOST.split(".", 1)[1],
                    "active": True,
                    "healthState": "Healthy",
                    "trafficWeight": 100 if pair == BASELINE else 0,
                    "template": {
                        "scale": {"minReplicas": 0, "maxReplicas": 1},
                        "containers": [
                            {"name": n, "image": i} for n, i in expected_images(pair).items()
                        ],
                    },
                },
            }
        )
    return app, revisions


def test_pin_before_template(monkeypatch):
    monkeypatch.setattr(revision, "template", lambda: {"revisionSuffix": "new"})
    changes = []
    reads = iter([snapshot(), snapshot("Multiple")])
    revision.stage(changes.append, lambda: next(reads))
    assert changes[0]["configuration"]["ingress"]["traffic"] == [
        {"revisionName": BLUE, "weight": 100, "latestRevision": False}
    ]
    assert changes[1] == {"template": {"revisionSuffix": "new"}}
    assert "secrets" not in str(changes)


def test_stop_if_pin_not_applied(monkeypatch):
    monkeypatch.setattr(revision, "template", lambda: {})
    changes = []
    with pytest.raises(ValueError):
        revision.stage(changes.append, snapshot)
    assert len(changes) == 1 and "template" not in changes[0]


def test_isolated_green():
    app, revisions = snapshot("Multiple", True)
    assert verify(app, revisions, GREEN) == revisions[1]["properties"]["fqdn"]
    for i, change in [
        (0, {"trafficWeight": 99}),
        (1, {"trafficWeight": 1}),
        (1, {"fqdn": HOST}),
        (1, {"healthState": "Unhealthy"}),
    ]:
        invalid = deepcopy(revisions)
        invalid[i]["properties"].update(change)
        with pytest.raises(ValueError):
            verify(app, invalid, GREEN)
    app["configuration"]["ingress"]["traffic"][0]["latestRevision"] = True
    with pytest.raises(ValueError):
        verify(app, revisions, GREEN)


def test_abort_on_azure_failure(monkeypatch):
    monkeypatch.setattr(revision, "template", lambda: {})
    changes = []
    app, revisions = snapshot("Multiple")
    app["provisioningState"] = "Failed"
    reads = iter([snapshot(), (app, revisions)])
    with pytest.raises(RuntimeError):
        revision.stage(changes.append, lambda: next(reads))
    assert len(changes) == 1

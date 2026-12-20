"""Les tests de garde ne lancent ni JMeter, ni Ollama, ni requête réseau."""

import csv
from xml.etree import ElementTree

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from load_tests.jmeter.runner import HERE, LABELS, check_results, configuration, limited


def test_plan_is_local_bounded_and_does_not_follow_redirects():
    tree = ElementTree.parse(HERE / "onmt.jmx")
    assert tree.find(".//boolProp[@name='LoopController.continue_forever']").text == "false"
    assert tree.find(".//stringProp[@name='LoopController.loops']").text == "${__P(loops,1)}"
    samplers = tree.findall(".//HTTPSamplerProxy")
    assert tuple(s.get("testname") for s in samplers) == LABELS
    for sampler in samplers:
        props = {node.get("name"): node.text for node in sampler}
        assert props["HTTPSampler.domain"] == "127.0.0.1"
        assert props["HTTPSampler.path"] in ("/health", "/chat", "/rapport.pdf")
        assert (
            props["HTTPSampler.follow_redirects"] == props["HTTPSampler.auto_redirects"] == "false"
        )


@pytest.mark.parametrize(
    "profile,vus,loops",
    [("ollama", 2, 1), ("ollama", 1, 5), ("stress", 7, 1), ("charge", 3, 0), ("validation", 0, 1)],
)
def test_reject_unbounded_or_excessive_profiles(profile, vus, loops):
    with pytest.raises(ValueError):
        configuration(profile, vus, loops)


def test_server_refuses_extra_calls_before_invoking_application():
    api = FastAPI()

    @api.post("/chat")
    @api.post("/rapport.pdf")
    def respond():
        return {"ok": True}

    with TestClient(limited(api, 1)) as client:
        assert [client.post("/chat").status_code for _ in range(3)] == [200, 200, 429]
        assert [client.post("/rapport.pdf").status_code for _ in range(2)] == [200, 429]


@pytest.mark.parametrize("fault", ["missing", "extra", "assertion", "http"])
def test_bad_jtl_blocks_run_even_if_java_succeeds(tmp_path, fault):
    rows = [[name, "200", "true"] for name in LABELS]
    if fault == "missing":
        rows.pop()
    elif fault == "extra":
        rows.append(rows[0])
    elif fault == "assertion":
        rows[0][2] = "false"
    else:
        rows[0][1] = "503"
    with (tmp_path / "resultats.jtl").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["label", "responseCode", "success"])
        writer.writerows(rows)
    with pytest.raises(SystemExit, match="Échec"):
        check_results(tmp_path, 1)

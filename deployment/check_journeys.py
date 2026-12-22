"""Recette locale des six parcours linguistiques avec Ollama et les QVD du dépôt."""

import json
import os

from app.localisation import TEXT

SELECTION = {
    "indicateur": "croise",
    "periode": {"debut": "2025-08", "fin": "2025-08"},
    "destination": "Marrakech",
    "marche": "France",
}


def check_language(client, language, labels):
    def chat(path, payload):
        response = client.post("/chat", json={"langue": language, "parcours": path, **payload})
        response.raise_for_status()
        data = response.json()
        assert data["langue"] == language and data["statut"] == "ok", (
            language,
            path,
            data["statut"],
        )
        return data

    doc = chat("documentaire", {"question": labels["doc_query"]})
    ids = [c["fragment"] for c in doc["citations"]]
    assert "formules.md#dms" in ids
    assert language == "fr" or doc["traduction"] == "traduite"
    kpi = chat("analyse", {"question": labels["numeric_query"]})
    ati = kpi["donnees"]["indicateurs"]["ati"]
    assert ati["valeur"] == 1261 and labels["ati"] in kpi["reponse"]
    assert any(s["fichier"].endswith("performance.qvd") for s in ati["sources"])
    payload = {
        "question": "Rapport",
        "filtres": SELECTION,
        "periode_reference": {"debut": "2024-08", "fin": "2024-08"},
    }
    note = chat("rapport", payload)
    assert note["note"]["faits_saillants"] and note["graphiques"]
    assert note["comparaison"]["ecarts"]["ati"]["absolu"] == 1261 - 1996
    pdf = client.post("/rapport.pdf", json={**payload, "langue": language})
    assert pdf.headers["content-type"] == "application/pdf" and pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF-") and pdf.content.rstrip().endswith(b"%%EOF")
    return {
        "langue": language,
        "questions": [labels["doc_query"], labels["numeric_query"]],
        "citations": ids,
        "traduction": doc["traduction"],
        "ati": ati["valeur"],
        "graphiques": len(note["graphiques"]),
        "pdf_octets": len(pdf.content),
    }


def main():
    from fastapi.testclient import TestClient

    from app.main import app

    if os.getenv("ONMT_OLLAMA_URL") != "http://127.0.0.1:11434" or not __debug__:
        raise SystemExit("Activer les assertions et utiliser Ollama local sur 127.0.0.1:11434.")
    failures = []
    with TestClient(app) as client:
        for language, labels in TEXT.items():
            try:
                print(
                    json.dumps(check_language(client, language, labels), ensure_ascii=False),
                    flush=True,
                )
            except (AssertionError, KeyError, TypeError) as error:
                print(language, type(error).__name__, str(error), flush=True)
                failures.append(language)
    if failures:
        raise SystemExit(f"Parcours en échec : {failures}")


if __name__ == "__main__":
    main()

"""Recette de la seule URL de révision vérifiée, sans modifier le trafic."""

import os
import time

import httpx
from playwright.sync_api import expect, sync_playwright

from deployment.check_journeys import TEXT, check_language
from deployment.verify_revision import current, verify


def main():
    target = {
        "revision": os.environ["REVISION"],
        "api": os.environ["IMAGE_DIGEST"],
        "ollama": os.environ["OLLAMA_DIGEST"],
    }
    if (
        not __debug__
        or target["revision"]
        != f"ca-onmt-ai--s{os.environ['GITHUB_SHA'][:8]}-{os.environ['GITHUB_RUN_NUMBER']}-1"
    ):
        raise ValueError("Révision inattendue")
    origin = "https://" + verify(*current(), target)
    user, password = os.environ["ONMT_DEMO_USER"], os.environ["ONMT_DEMO_PASSWORD"]
    with httpx.Client(
        base_url=origin, auth=(user, password), timeout=180, trust_env=False
    ) as client:
        for lang, labels in TEXT.items():
            # Quatre POST par langue. Laisser expirer la fenêtre du lot précédent.
            time.sleep(61)
            print(check_language(client, lang, labels), flush=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(
            http_credentials={"origin": origin, "username": user, "password": password}
        )
        page.goto(origin)
        page.wait_for_function(
            """() => document.querySelector("#example").textContent.trim().length > 0 && typeof catalog !== "undefined" """
        )
        for question in (TEXT["fr"]["doc_query"], TEXT["fr"]["numeric_query"]):
            page.fill("#question", question)
            with page.expect_response(origin + "/chat", timeout=180000) as response:
                page.click("#submit")
            assert response.value.json()["statut"] == "ok"
        stream = page.locator('[data-stream="documentaire"] .assistant-message')
        expect(stream).to_have_count(2)
        page.click('[data-path="analyse"]')
        page.locator("#start").evaluate("el => el.value = '2025-01'")
        page.select_option("#destination", "Marrakech")
        page.select_option("#market", "France")
        page.click("#submit")
        expect(page.locator('[data-stream="analyse"] svg').first).to_be_visible(timeout=180000)
        page.click('[data-path="documentaire"]')
        expect(stream).to_have_count(2)
        expect(stream.first).to_be_visible()
        browser.close()
    print("Chromium : graphique et deux échanges conservés après changement de parcours")


if __name__ == "__main__":
    main()

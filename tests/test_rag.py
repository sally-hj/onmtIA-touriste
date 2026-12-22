import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from langchain_core.embeddings import Embeddings

from app import chat, rag
from app.rag import REFUSAL, answer, index_corpus, open_index, read_corpus, search


@pytest.fixture(autouse=True)
def clean_ollama_environment(monkeypatch):
    for name in ("ONMT_OLLAMA_URL", "ONMT_OLLAMA_TOKEN", "OLLAMA_HOST", "OLLAMA_API_KEY"):
        monkeypatch.delenv(name, raising=False)


def test_local_ollama_defaults(monkeypatch):
    model = Mock()
    monkeypatch.setattr(rag, "ChatOllama", model)
    assert rag.configured_chat(num_predict=8) is model.return_value
    model.assert_called_once_with(
        model="qwen2.5:3b",
        temperature=0,
        seed=42,
        num_predict=8,
        format=None,
        base_url=None,
        client_kwargs={"timeout": 25.0, "follow_redirects": False, "trust_env": False},
    )


@pytest.mark.parametrize("port", [11434, 11485])
def test_internal_cpu_timeout_only_applies_to_chat(monkeypatch, port):
    monkeypatch.setenv("ONMT_OLLAMA_URL", f"http://127.0.0.1:{port}")
    model, embeddings = Mock(), Mock()
    monkeypatch.setattr(rag, "ChatOllama", model)
    monkeypatch.setattr(rag, "SearchEmbeddings", embeddings)
    rag.configured_chat(rag.ModelAnswer)
    rag.configured_embeddings()
    assert model.call_args.kwargs["client_kwargs"]["timeout"] == 75.0
    assert embeddings.call_args.kwargs["client_kwargs"]["timeout"] == 25.0


@pytest.mark.parametrize(
    "url",
    [
        "http://ollama.example.test:11434",
        "http://127.0.0.1.example.test:11434",
        "http://127.0.0.1@ollama.example.test:11434",
        "https://user@ollama.example.test",
        "ftp://127.0.0.1:11434",
        "http://127.0.0.1:65536",
        "http://127.0.0.1:0",
    ],
)
def test_reject_invalid_or_cleartext_remote_provider(monkeypatch, url):
    monkeypatch.setenv("ONMT_OLLAMA_URL", url)
    for factory in (rag.configured_chat, rag.configured_embeddings):
        with pytest.raises(ValueError):
            factory()


@pytest.mark.parametrize("key", ["ONMT_OLLAMA_TOKEN", "OLLAMA_API_KEY"])
def test_http_never_receives_a_token(monkeypatch, key):
    monkeypatch.setenv("ONMT_OLLAMA_URL", "http://host.docker.internal:11434")
    assert rag.provider_options(chat=True)["client_kwargs"]["timeout"] == 25.0
    monkeypatch.setenv(key, "token-test")
    for factory in (rag.configured_chat, rag.configured_embeddings):
        with pytest.raises(ValueError, match="HTTPS"):
            factory()


def test_ollama_host_fallback_cannot_bypass_https(monkeypatch):
    monkeypatch.setenv("OLLAMA_HOST", "ollama.example.test:11434")
    with pytest.raises(ValueError, match="HTTPS"):
        rag.provider_options()
    monkeypatch.setenv("OLLAMA_HOST", "127.0.0.1:11434")
    assert rag.provider_options()["base_url"] == "127.0.0.1:11434"


def test_chat_and_search_share_ollama_configuration(monkeypatch):
    url = "https://ollama.example.test"
    monkeypatch.setenv("ONMT_OLLAMA_URL", url)
    monkeypatch.setenv("ONMT_OLLAMA_TOKEN", "token-test")
    model, embeddings, open_store = Mock(), Mock(), Mock()
    monkeypatch.setattr(rag, "ChatOllama", model)
    monkeypatch.setattr(rag, "SearchEmbeddings", embeddings)
    monkeypatch.setattr(rag, "open_index", open_store)
    open_store.return_value.similarity_search_with_score.return_value = []

    assert chat.documentary_search("DMS") == []
    assert chat.ollama_model(rag.ModelAnswer) is model.return_value
    options = {
        "timeout": 25.0,
        "follow_redirects": False,
        "headers": {"Authorization": "Bearer token-test"},
    }
    embeddings.assert_called_once_with(
        model="embeddinggemma:300m",
        base_url=url,
        client_kwargs=options,
    )
    open_store.assert_called_once_with(rag.INDEX_DIR, embeddings.return_value)
    model.assert_called_once_with(
        model="qwen2.5:3b",
        temperature=0,
        seed=42,
        num_predict=400,
        format=rag.ModelAnswer.model_json_schema(),
        base_url=url,
        client_kwargs=options,
    )


class FixedEmbeddings(Embeddings):
    def embed_documents(self, texts):
        vectors = {"Durée": [1, 0, 0], "Budget": [0, 1, 0], "Sièges": [0, 0, 1]}
        return [vectors[text.splitlines()[0]] for text in texts]

    def embed_query(self, text):
        return {"dms": [1, 0, 0], "budget": [0, 1, 0], "hors sujet": [-1, 0, 0]}[text]


@pytest.fixture
def corpus(tmp_path):
    path = tmp_path / "corpus"
    path.mkdir()
    (path / "formules.md").write_text(
        "# Formules\n\n## Durée\n<!-- fragment: dms -->\n\nTotal des nuitées / total des arrivées.\n"
        "\n## Budget\n<!-- fragment: budget -->\n\nTotal en MAD.\n",
        encoding="utf-8",
    )
    (path / "commercial.md").write_text(
        "# Commercial\n\n## Sièges\n<!-- fragment: sieges -->\n\nPlaces offertes.\n",
        encoding="utf-8",
    )
    return path


def test_cli_answer_uses_configured_clients(tmp_path, corpus, monkeypatch, capsys):
    path = tmp_path / "index"
    index_corpus(path, corpus, FixedEmbeddings())
    monkeypatch.setattr(rag, "SearchEmbeddings", Mock(return_value=FixedEmbeddings()))
    model = Mock()
    model.return_value.invoke.return_value.content = json.dumps(
        {
            "reponse": "Diviser les totaux.",
            "fragments": ["formules.md#dms"],
        }
    )
    monkeypatch.setattr(rag, "ChatOllama", model)
    monkeypatch.setattr("sys.argv", ["rag", "--index-dir", str(path), "repondre", "dms"])
    rag.main()
    result = json.loads(capsys.readouterr().out)
    assert result["reponse"] == "Diviser les totaux."
    assert result["citations"][0]["fragment"] == "formules.md#dms"
    assert model.call_args.kwargs["format"] == rag.ModelAnswer.model_json_schema()


def test_top_k_and_persistence(tmp_path, corpus):
    path = tmp_path / "index"
    ids = index_corpus(path, corpus, FixedEmbeddings())
    assert ids == ["commercial.md#sieges", "formules.md#budget", "formules.md#dms"]
    reopened = open_index(path, FixedEmbeddings())
    hits = search(reopened, "dms", top_k=2)
    assert len(hits) == 2
    assert hits[0] == {
        "fragment": "formules.md#dms",
        "fichier": "formules.md",
        "section": "Durée",
        "texte": "Durée\n\nTotal des nuitées / total des arrivées.",
        "distance_cosinus": 0.0,
        "retenu": True,
    }
    assert hits[1]["distance_cosinus"] == pytest.approx(1)
    assert hits[1]["retenu"] is False
    assert index_corpus(path, corpus, FixedEmbeddings()) == ids


def test_reindex_updates_content_and_removes_stale_fragments(tmp_path, corpus):
    path = tmp_path / "index"
    index_corpus(path, corpus, FixedEmbeddings())
    (corpus / "commercial.md").unlink()
    formules = corpus / "formules.md"
    formules.write_text(
        formules.read_text(encoding="utf-8").replace("Total en MAD.", "Somme en MAD."),
        encoding="utf-8",
    )
    assert index_corpus(path, corpus, FixedEmbeddings()) == [
        "formules.md#budget",
        "formules.md#dms",
    ]
    assert (
        "Somme en MAD."
        in search(open_index(path, FixedEmbeddings()), "budget", top_k=1)[0]["texte"]
    )


def test_duplicate_fragment_is_rejected(corpus):
    path = corpus / "formules.md"
    path.write_text(
        path.read_text(encoding="utf-8").replace("fragment: budget", "fragment: dms"),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="Fragment vide ou répété"):
        read_corpus(corpus)


@pytest.fixture
def excerpts():
    return [
        {
            "fragment": "formules.md#dms",
            "fichier": "formules.md",
            "section": "Durée",
            "texte": "Somme des nuitées / somme des arrivées.",
            "retenu": True,
        },
        {
            "fragment": "commercial.md#sieges",
            "fichier": "commercial.md",
            "section": "Sièges",
            "texte": "Places offertes.",
            "retenu": False,
        },
    ]


def test_answer_uses_only_retained_excerpts_and_resolves_citations(excerpts):
    model = Mock()
    model.invoke.return_value = SimpleNamespace(
        content='{"reponse":"Diviser les totaux.", "fragments":["formules.md#dms","formules.md#dms"]}'
    )
    result = answer("Comment calculer la DMS ?", excerpts, model)
    assert result["statut"] == "ok"
    assert result["citations"] == [
        {"fragment": "formules.md#dms", "fichier": "formules.md", "section": "Durée"}
    ]
    user_message = model.invoke.call_args.args[0][1][1]
    assert [entry["fragment"] for entry in json.loads(user_message)["extraits"]] == [
        "formules.md#dms"
    ]


@pytest.mark.parametrize(
    "content",
    [
        '{"reponse":"Réponse inventée.", "fragments":["hors-corpus.md#x"]}',
        '{"reponse":"Réponse hors seuil.", "fragments":["commercial.md#sieges"]}',
        '{"reponse":"", "fragments":[]}',
        "format invalide",
    ],
)
def test_unverifiable_answer_is_refused(excerpts, content):
    model = Mock()
    model.invoke.return_value = SimpleNamespace(content=content)
    result = answer("Question", excerpts, model)
    assert result["statut"] == "refus"
    assert result["reponse"] == REFUSAL
    assert result["citations"] == []


def test_threshold_boundary_skips_generation_below_relevance(tmp_path, corpus):
    path = tmp_path / "index"
    index_corpus(path, corpus, FixedEmbeddings())
    store = open_index(path, FixedEmbeddings())
    assert all(hit["retenu"] for hit in search(store, "hors sujet", top_k=2, max_distance=1))
    excerpts = search(store, "hors sujet", top_k=2, max_distance=0.99)
    assert len(excerpts) == 2
    model = Mock()
    result = answer("Question", excerpts, model)
    assert result["statut"] == "refus"
    assert result["citations"] == []
    model.invoke.assert_not_called()


def test_growth_retries_only_a_truncated_draft_with_same_retained_sources():
    question = "Comment calcule-t-on la croissance des ATI ?"
    doc = next(d for d in rag.read_corpus(rag.CORPUS_DIR) if d.id == "formules.md#croissance")
    proof = {**doc.metadata, "texte": doc.page_content, "retenu": True, "distance_cosinus": 0.265}
    model = Mock()
    model.invoke.side_effect = [
        SimpleNamespace(
            content='{"reponse":"La croissance des ATI', response_metadata={"done_reason": "length"}
        ),
        SimpleNamespace(
            content=json.dumps(
                {"reponse": doc.page_content.split("\n\n", 1)[1], "fragments": [doc.id]}
            ),
            response_metadata={"done_reason": "stop"},
        ),
    ]
    result = chat.chat(chat.ChatRequest(question=question), lambda _: model, lambda _: [proof])
    assert result.statut == "ok" and result.route == "documentaire"
    assert [c.fragment for c in result.citations] == [doc.id]
    assert "100 ×" in result.reponse
    first, second = model.invoke.call_args_list
    assert first.args[0][1] == second.args[0][1]
    assert first.args[0][0] != second.args[0][0]


@pytest.mark.parametrize(
    "reason,content",
    [
        ("length", '{"reponse":"Texte","fragments":["formules.md#dms"]}'),
        ("stop", '{"reponse":"Non retenu","fragments":["commercial.md#sieges"]}'),
        ("stop", '{"reponse":"","fragments":[]}'),
        ("stop", "invalide"),
    ],
)
def test_retry_never_bypasses_proof_validation(excerpts, reason, content):
    model = Mock()
    model.invoke.side_effect = [
        SimpleNamespace(content="{", response_metadata={"done_reason": "length"}),
        SimpleNamespace(content=content, response_metadata={"done_reason": reason}),
    ]
    result = answer("Question", excerpts, model, extractive=True)
    assert result["statut"] == "refus" and not result["citations"]
    assert model.invoke.call_count == 2
    assert "commercial.md" not in model.invoke.call_args.args[0][1][1]


def test_explicit_refusal_is_not_retried(excerpts):
    model = Mock()
    model.invoke.return_value = SimpleNamespace(
        content='{"reponse":"","fragments":[]}', response_metadata={"done_reason": "stop"}
    )
    assert answer("Question", excerpts, model, extractive=True)["statut"] == "refus"
    model.invoke.assert_called_once()


@pytest.mark.parametrize(
    "question",
    [
        "Comment calcule-t-on la croissance des ATI ?",
        "Quelle est la formule de croissance des arrivées ?",
        "Comment calculer la croissance des arrivées touristiques internationales ?",
    ],
)
def test_growth_empty_draft_returns_only_cited_original(question):
    docs = {doc.id: doc for doc in read_corpus(rag.CORPUS_DIR)}
    ids = ["formules.md#croissance", "glossaire.md#ati", "formules.md#totaux"]
    hits = [{**docs[key].metadata, "texte": docs[key].page_content, "retenu": True} for key in ids]
    model = Mock()
    model.invoke.return_value = SimpleNamespace(
        content=json.dumps({"reponse": "", "fragments": ids})
    )
    result = answer(question, hits, model, extractive=True)
    assert result["statut"] == "ok" and result["statut_redaction"] == "repli"
    assert result["citations"] == [docs[ids[0]].metadata]
    assert result["reponse"] == docs[ids[0]].page_content.split("\n\n", 1)[1]
    assert "100 ×" in result["reponse"]
    model.invoke.assert_called_once()


@pytest.mark.parametrize(
    "case", ["absent", "altered", "unselected", "unknown", "filtered", "compound", "not_extractive"]
)
def test_growth_fallback_rejects_unverified_or_ambiguous(case):
    question = "Comment calcule-t-on la croissance des ATI ?"
    if case == "filtered":
        question = "Comment calculer la croissance des ATI à Fès en 2025 ?"
    if case == "compound":
        question = "Comment calculer la croissance des ATI et les nuitées ?"
    doc = next(d for d in read_corpus(rag.CORPUS_DIR) if d.id == "formules.md#croissance")
    hits = [
        {
            **doc.metadata,
            "texte": doc.page_content + ("!" if case == "altered" else ""),
            "retenu": case != "unselected",
        }
    ]
    ids = [] if case == "absent" else [doc.id]
    if case == "unknown":
        ids.append("source-inconnue")
    model = Mock()
    model.invoke.return_value = SimpleNamespace(
        content=json.dumps({"reponse": "", "fragments": ids})
    )
    result = answer(question, hits, model, extractive=case != "not_extractive")
    assert result["statut"] == "refus" and result["citations"] == []

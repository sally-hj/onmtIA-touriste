import json
from types import SimpleNamespace
from unittest.mock import Mock

from langchain_core.embeddings import Embeddings
import pytest

from app.rag import REFUSAL, answer, index_corpus, open_index, read_corpus, search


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


def test_top_k_and_persistence(tmp_path, corpus):
    path = tmp_path / "index"
    ids = index_corpus(path, corpus, FixedEmbeddings())
    assert ids == ["commercial.md#sieges", "formules.md#budget", "formules.md#dms"]
    reopened = open_index(path, FixedEmbeddings())
    hits = search(reopened, "dms", top_k=2)
    assert len(hits) == 2
    assert hits[0] == {
        "fragment": "formules.md#dms", "fichier": "formules.md", "section": "Durée",
        "texte": "Durée\n\nTotal des nuitées / total des arrivées.",
        "distance_cosinus": 0.0, "retenu": True,
    }
    assert hits[1]["distance_cosinus"] == pytest.approx(1)
    assert hits[1]["retenu"] is False
    assert index_corpus(path, corpus, FixedEmbeddings()) == ids


def test_reindex_updates_content_and_removes_stale_fragments(tmp_path, corpus):
    path = tmp_path / "index"
    index_corpus(path, corpus, FixedEmbeddings())
    (corpus / "commercial.md").unlink()
    formules = corpus / "formules.md"
    formules.write_text(formules.read_text(encoding="utf-8").replace("Total en MAD.", "Somme en MAD."),
                        encoding="utf-8")
    assert index_corpus(path, corpus, FixedEmbeddings()) == ["formules.md#budget", "formules.md#dms"]
    assert "Somme en MAD." in search(open_index(path, FixedEmbeddings()), "budget", top_k=1)[0]["texte"]


def test_duplicate_fragment_is_rejected(corpus):
    path = corpus / "formules.md"
    path.write_text(path.read_text(encoding="utf-8").replace("fragment: budget", "fragment: dms"),
                    encoding="utf-8")
    with pytest.raises(ValueError, match="Fragment vide ou répété"):
        read_corpus(corpus)


@pytest.fixture
def excerpts():
    return [
        {"fragment": "formules.md#dms", "fichier": "formules.md", "section": "Durée",
         "texte": "Somme des nuitées / somme des arrivées.", "retenu": True},
        {"fragment": "commercial.md#sieges", "fichier": "commercial.md", "section": "Sièges",
         "texte": "Places offertes.", "retenu": False},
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
    assert [entry["fragment"] for entry in json.loads(user_message)["extraits"]] == ["formules.md#dms"]


@pytest.mark.parametrize("content", [
    '{"reponse":"Réponse inventée.", "fragments":["hors-corpus.md#x"]}',
    '{"reponse":"Réponse hors seuil.", "fragments":["commercial.md#sieges"]}',
    '{"reponse":"", "fragments":[]}',
    'format invalide',
])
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

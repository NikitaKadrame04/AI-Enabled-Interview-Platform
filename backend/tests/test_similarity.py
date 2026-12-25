import numpy as np

from app.config import get_settings
from app.services import similarity

DATA_JOB = "Looking for a data analyst skilled in Python, SQL and dashboards to analyse sales reports."
DATA_RESUME = "Data analyst who builds dashboards and sales reports using Python and SQL."
COOKING = "Experienced pastry chef who bakes sourdough bread, croissants and wedding cakes."


def test_tfidf_related_texts_score_higher_than_unrelated():
    related, method = similarity.semantic_similarity(DATA_RESUME, DATA_JOB)
    unrelated, _ = similarity.semantic_similarity(COOKING, DATA_JOB)
    assert method == "tfidf"
    assert related > 0.3
    assert unrelated < 0.05
    assert 0.0 <= related <= 1.0


def test_identical_texts_score_one():
    score, _ = similarity.semantic_similarity(DATA_JOB, DATA_JOB)
    assert score == 1.0


def test_text_of_only_stop_words_scores_zero():
    score, _ = similarity.semantic_similarity("the and of to", "is a the")
    assert score == 0.0


def test_chunks_respect_size_and_limit():
    text = "\n".join(["word " * 40] * 100)
    chunks = similarity._chunks(text, size=600, limit=12)
    assert len(chunks) == 12
    assert all(len(chunk) <= 600 for chunk in chunks)
    assert similarity._chunks("   \n  ") == []
    assert all(len(c) <= 600 for c in similarity._chunks("x" * 2000))


class FakeModel:
    """Stands in for the real embedding model: encodes a text by whether it mentions 'python'."""

    def encode(self, texts, normalize_embeddings=True):
        return np.array([[1.0, 0.0] if "python" in t.lower() else [0.0, 1.0] for t in texts])


def test_embedding_method_is_used_when_a_model_is_available(monkeypatch):
    monkeypatch.setattr(get_settings(), "use_embeddings", True)
    monkeypatch.setattr(similarity, "_load_model", lambda: FakeModel())
    same, method = similarity.semantic_similarity("python developer", "we need python skills")
    different, _ = similarity.semantic_similarity("python developer", "pastry chef")
    assert method == "embeddings"
    assert same == 1.0
    assert different == 0.0


def test_falls_back_to_tfidf_when_the_model_cannot_load(monkeypatch):
    monkeypatch.setattr(get_settings(), "use_embeddings", True)
    monkeypatch.setattr(similarity, "_load_model", lambda: None)
    assert similarity.semantic_similarity(DATA_RESUME, DATA_JOB)[1] == "tfidf"


def test_falls_back_to_tfidf_when_encoding_fails(monkeypatch):
    class BrokenModel:
        def encode(self, *args, **kwargs):
            raise RuntimeError("boom")

    monkeypatch.setattr(get_settings(), "use_embeddings", True)
    monkeypatch.setattr(similarity, "_load_model", lambda: BrokenModel())
    assert similarity.semantic_similarity(DATA_RESUME, DATA_JOB)[1] == "tfidf"
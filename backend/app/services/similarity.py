from functools import lru_cache

from app.config import get_settings

MODEL_NAME = "all-MiniLM-L6-v2"

# Raw cosine values are not percentages, so each method is rescaled to 0..1. Below "low" counts as
# unrelated and above "high" counts as a very close match. These bounds are a practical calibration.
EMBEDDING_LOW, EMBEDDING_HIGH = 0.15, 0.65
TFIDF_LOW, TFIDF_HIGH = 0.0, 0.5


def _rescale(value: float, low: float, high: float) -> float:
    return max(0.0, min(1.0, (value - low) / (high - low)))


def _chunks(text: str, size: int = 600, limit: int = 12) -> list[str]:
    """Cut a long text into pieces of about `size` characters. The embedding model only reads
    a short stretch of text at a time, so a whole resume is embedded piece by piece."""
    pieces: list[str] = []
    for line in text.split("\n"):
        line = line.strip()
        pieces.extend(line[i : i + size] for i in range(0, len(line), size))
    chunks: list[str] = []
    current = ""
    for piece in pieces:
        if current and len(current) + 1 + len(piece) > size:
            chunks.append(current)
            current = piece
        else:
            current = f"{current} {piece}".strip()
    if current:
        chunks.append(current)
    return chunks[:limit]


@lru_cache
def _load_model():
    """Load the embedding model once. Returns None when it cannot be loaded (package missing,
    or the first-run download failed), and the TF-IDF method is used instead."""
    try:
        from sentence_transformers import SentenceTransformer

        return SentenceTransformer(MODEL_NAME)
    except Exception:
        return None


def _embedding_score(model, first: str, second: str) -> float:
    import numpy as np

    vectors = []
    for text in (first, second):
        chunks = _chunks(text)
        if not chunks:
            return 0.0
        vectors.append(np.mean(model.encode(chunks, normalize_embeddings=True), axis=0))
    norm = float(np.linalg.norm(vectors[0]) * np.linalg.norm(vectors[1]))
    if norm == 0:
        return 0.0
    cosine = float(np.dot(vectors[0], vectors[1])) / norm
    return _rescale(cosine, EMBEDDING_LOW, EMBEDDING_HIGH)


def _tfidf_score(first: str, second: str) -> float:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity

    try:
        vectors = TfidfVectorizer(
            stop_words="english", ngram_range=(1, 2), sublinear_tf=True
        ).fit_transform([first, second])
    except ValueError:  # a text made only of stop words has no vocabulary
        return 0.0
    cosine = float(cosine_similarity(vectors[0], vectors[1])[0][0])
    return _rescale(cosine, TFIDF_LOW, TFIDF_HIGH)


def semantic_similarity(first: str, second: str) -> tuple[float, str]:
    """How close two texts are in meaning, from 0 to 1, plus the method used."""
    if get_settings().use_embeddings:
        model = _load_model()
        if model is not None:
            try:
                return _embedding_score(model, first, second), "embeddings"
            except Exception:
                pass  # fall through to the keyword method rather than failing the request
    return _tfidf_score(first, second), "tfidf"
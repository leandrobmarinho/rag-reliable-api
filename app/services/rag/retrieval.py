from dataclasses import dataclass

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.services.rag.types import Chunk


@dataclass
class ScoredChunk:
    chunk: Chunk
    score: float


class TfidfRetriever:
    """Lexical retrieval with cosine similarity on TF–IDF vectors."""

    def __init__(self, chunks: list[Chunk]) -> None:
        if not chunks:
            raise ValueError("Cannot build retriever with zero chunks")
        self._chunks = chunks
        texts = [c.text for c in chunks]
        self._vectorizer = TfidfVectorizer(
            lowercase=True,
            stop_words="english",
            ngram_range=(1, 2),
            max_features=8192,
        )
        self._matrix = self._vectorizer.fit_transform(texts)

    def retrieve(self, query: str, top_k: int) -> list[ScoredChunk]:
        q = self._vectorizer.transform([query])
        sims = cosine_similarity(q, self._matrix)[0]
        order = np.argsort(-sims)
        out: list[ScoredChunk] = []
        for idx in order[:top_k]:
            score = float(sims[idx])
            # Cosine can be slightly outside [0,1] numerically; clamp for API/logging.
            score = max(0.0, min(1.0, score))
            out.append(ScoredChunk(chunk=self._chunks[int(idx)], score=score))
        return out

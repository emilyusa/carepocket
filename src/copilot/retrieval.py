"""Dependency-free BM25 retrieval baseline.

Exists so the eval harness can measure retrieval quality before any
embedding model or LLM API is wired in. Hybrid (BM25 + vector) comes next.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass


@dataclass
class Chunk:
    id: str
    text: str
    source_url: str = ""
    fetched_date: str = ""
    clinic: str = ""  # owning clinic; retrieval is scoped per clinic
    context: str = ""  # contextual-retrieval prefix (clinic + section topic);
    # indexed with the text so a chunk keeps its meaning out of context,
    # but never shown to users or cited as source text


_STOPWORDS = {
    # English + Spanish function words: without these, unknown questions
    # ("Do you have a swimming pool?") match chunks on "you/have/a" alone.
    "the", "a", "an", "i", "you", "do", "does", "is", "are", "can", "could",
    "what", "where", "when", "how", "my", "me", "to", "for", "of", "in",
    "on", "at", "here", "there", "this", "that", "it", "if", "or", "and",
    "el", "la", "los", "las", "un", "una", "de", "en", "que", "qué",
    "puedo", "tienen", "hay", "con", "por", "para", "mi", "su", "se",
}


def _tokenize(text: str) -> list[str]:
    # Latin words (accent-folded, stopwords dropped) + CJK characters.
    import unicodedata
    folded = unicodedata.normalize("NFKD", text.lower())
    folded = "".join(c for c in folded if not unicodedata.combining(c))
    return [t for t in re.findall(r"[a-z0-9]+|[一-鿿]", folded)
            if t not in _STOPWORDS]


class BM25Index:
    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75):
        self.chunks = chunks
        self.k1, self.b = k1, b
        self._tokens = [_tokenize((c.context + ' ') * 2 + c.text) for c in chunks]
        self._avg_len = (
            sum(len(t) for t in self._tokens) / len(self._tokens)
            if self._tokens else 0.0
        )
        df: Counter[str] = Counter()
        for toks in self._tokens:
            df.update(set(toks))
        n = len(chunks)
        self._idf = {
            term: math.log(1 + (n - freq + 0.5) / (freq + 0.5))
            for term, freq in df.items()
        }

    def search(self, query: str, top_k: int = 5, clinic: str | None = None) -> list[tuple[Chunk, float]]:
        q_tokens = _tokenize(query)
        scored: list[tuple[Chunk, float]] = []
        for chunk, toks in zip(self.chunks, self._tokens):
            if clinic is not None and chunk.clinic != clinic:
                continue  # never cite another clinic's documents
            tf = Counter(toks)
            score = 0.0
            for term in q_tokens:
                if term not in tf:
                    continue
                idf = self._idf.get(term, 0.0)
                denom = tf[term] + self.k1 * (
                    1 - self.b + self.b * len(toks) / (self._avg_len or 1)
                )
                score += idf * tf[term] * (self.k1 + 1) / denom
            if score > 0:
                scored.append((chunk, score))
        scored.sort(key=lambda pair: pair[1], reverse=True)
        return scored[:top_k]


class HybridIndex(BM25Index):
    """BM25 + TF-IDF cosine, fused with reciprocal rank fusion (RRF).

    Dependency-free stand-in for BM25 + embedding retrieval: the
    TF-IDF leg catches vocabulary overlap BM25 underweights, and RRF
    merges rankings without score calibration. Swap the TF-IDF leg
    for a real embedding model when one is wired in; the fusion and
    the per-clinic scoping stay the same.
    """

    def __init__(self, chunks: list[Chunk], **kw):
        super().__init__(chunks, **kw)
        self._tfidf: list[dict[str, float]] = []
        for toks in self._tokens:
            tf = Counter(toks)
            vec = {t: (1 + math.log(c)) * self._idf.get(t, 0.0)
                   for t, c in tf.items()}
            norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
            self._tfidf.append({t: v / norm for t, v in vec.items()})

    def _cosine_ranking(self, query: str, clinic: str | None):
        q_tf = Counter(_tokenize(query))
        q_vec = {t: (1 + math.log(c)) * self._idf.get(t, 0.0)
                 for t, c in q_tf.items()}
        norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0
        q_vec = {t: v / norm for t, v in q_vec.items()}
        scored = []
        for chunk, vec in zip(self.chunks, self._tfidf):
            if clinic is not None and chunk.clinic != clinic:
                continue
            score = sum(q_vec.get(t, 0.0) * v for t, v in vec.items())
            if score > 0:
                scored.append((chunk, score))
        scored.sort(key=lambda p: p[1], reverse=True)
        return scored

    def search(self, query: str, top_k: int = 5, clinic: str | None = None):
        bm25 = super().search(query, top_k=20, clinic=clinic)
        cosine = self._cosine_ranking(query, clinic)[:20]
        fused: dict[str, list] = {}
        for ranking in (bm25, cosine):
            for rank, (chunk, _score) in enumerate(ranking):
                entry = fused.setdefault(chunk.id, [chunk, 0.0])
                entry[1] += 1.0 / (60 + rank + 1)  # RRF, k=60
        results = sorted(fused.values(), key=lambda e: e[1], reverse=True)
        # Keep BM25 magnitude for the service MIN_SCORE gate: rescale
        # fused score by the top BM25 score so thresholds stay tuned.
        scale = bm25[0][1] / results[0][1] if bm25 and results else 1.0
        return [(chunk, score * scale) for chunk, score in results[:top_k]]


def query_coverage(query: str, chunk: Chunk) -> float:
    """Fraction of query content tokens present in the chunk.

    The relevance gate hybrid retrieval alone cannot provide: a
    question about a service the clinic does not offer ("book a
    massage") lexically matches the appointments chunk on "book"
    alone. Low coverage means the match is incidental -> escalate.
    """
    q_tokens = set(_tokenize(query))
    if not q_tokens:
        return 1.0
    chunk_tokens = set(_tokenize(chunk.context + " " + chunk.text))
    return len(q_tokens & chunk_tokens) / len(q_tokens)

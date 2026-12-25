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

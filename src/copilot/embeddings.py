"""Semantic-embedding relevance gate (provider-agnostic, opt-in).

Why: lexical retrieval cannot tell "book a massage" (a service the
clinic does not offer, matching the appointments chunk on "book")
from a legitimate paraphrase with little word overlap ("I'm
uninsured, will the clinic still see me?"). Experiments on the
236-question golden set (2026-12-28, see docs/eval-plan.md) showed
dependency-free lexical proxies -- TF-IDF cosine, character n-grams,
IDF-weighted coverage, corpus-only LSA -- cannot separate the two
classes without losing legitimate answers: the best no-answer-loss
gate fixed 1 of 10 escalation failures, and LSA similarity for the
failures was ~0.99. The missing signal is pretrained semantics, so
this gate needs a real embedding model.

Design, mirroring llm.py: an Embedder protocol, plain-HTTPS API
adapter(s) with no SDK dependency, and a deterministic fake in tests.
The gate is OFF unless a caller passes one to service.ask(), so the
zero-dependency demo and the eval baseline are unchanged until a
provider is chosen and the threshold is tuned on the golden set.
Do not enable it in the public demo with an untuned threshold.

Provider choice is pending (2026-12-28): hosted API (e.g. OpenAI
text-embedding-3-small; needs a key, sends question text to the
provider) vs a local multilingual model (no key, no data leaves,
but a several-hundred-MB model and a new runtime dependency).
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import urllib.request
from typing import Protocol, Sequence


class Embedder(Protocol):
    def embed(self, texts: Sequence[str]) -> list[list[float]]: ...


def cosine(a: Sequence[float], b: Sequence[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / norm if norm else 0.0


class SemanticGate:
    """Escalate when the question is semantically far from every
    retrieved chunk, however strong the lexical match was.

    `threshold` has no safe default: tune it on the golden set for
    the chosen provider (refusal correctness must not drop, answer
    count must not drop) before enabling.
    """

    def __init__(self, embedder: Embedder, threshold: float):
        self.embedder = embedder
        self.threshold = threshold
        self._chunk_cache: dict[str, list[float]] = {}

    def _chunk_vectors(self, chunks) -> list[list[float]]:
        keys = [hashlib.sha256((c.context + "\n" + c.text).encode()).hexdigest()
                for c in chunks]
        missing = [c for c, k in zip(chunks, keys) if k not in self._chunk_cache]
        if missing:
            vectors = self.embedder.embed(
                [(c.context + ". " + c.text).strip() for c in missing])
            for chunk, vector in zip(missing, vectors):
                key = hashlib.sha256(
                    (chunk.context + "\n" + chunk.text).encode()).hexdigest()
                self._chunk_cache[key] = vector
        return [self._chunk_cache[k] for k in keys]

    def relevance(self, question: str, chunks) -> float:
        """Max cosine similarity between the question and any chunk."""
        if not chunks:
            return 0.0
        (q_vector,) = self.embedder.embed([question])
        return max(cosine(q_vector, v) for v in self._chunk_vectors(chunks))

    def allows(self, question: str, chunks) -> bool:
        return self.relevance(question, chunks) >= self.threshold


class OpenAIEmbedder:
    """Hosted-API adapter (plain HTTPS, no SDK), like llm.py providers.

    Sends question and chunk text to OpenAI; only wire this in where
    that data flow is acceptable and a key is configured.
    """

    def __init__(self, api_key: str, model: str = "text-embedding-3-small"):
        self.api_key, self.model = api_key, model

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        req = urllib.request.Request(
            "https://api.openai.com/v1/embeddings",
            data=json.dumps({"model": self.model,
                             "input": list(texts)}).encode(),
            headers={"Authorization": f"Bearer {self.api_key}",
                     "content-type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.load(resp)
        rows = sorted(data["data"], key=lambda row: row["index"])
        return [row["embedding"] for row in rows]


def gate_from_env(threshold: float) -> SemanticGate | None:
    """Build a gate only when explicitly configured; else None (off)."""
    if os.environ.get("OPENAI_API_KEY"):
        return SemanticGate(
            OpenAIEmbedder(os.environ["OPENAI_API_KEY"],
                           os.environ.get("NAVIGATOR_EMBED_MODEL",
                                          "text-embedding-3-small")),
            threshold)
    return None

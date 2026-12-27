"""LLM answering layer: grounded generation with citation enforcement.

Contract (the reason this layer is safe to add):
- The model sees ONLY retrieved chunks, numbered [1..n].
- Every sentence must carry a [n] citation that actually supports it:
  validation checks per sentence that the citation exists, that most
  content words appear in the cited chunk, and that every number
  appears verbatim there. Any failure rejects the whole answer and
  the service falls back to the extractive answer / escalation.
- The model may answer INSUFFICIENT, which escalates to clinic staff.
- No diagnosis/treatment/eligibility (safety gate runs before this).
- No specific prices unless present verbatim in a cited chunk.

Providers: Anthropic and OpenAI via plain HTTPS (no SDK dependency),
selected by env var. A deterministic MockProvider powers tests/CI so
the contract is verified without API keys or cost.
"""
from __future__ import annotations

import json
import os
import re
import urllib.request
from typing import Protocol

SYSTEM_PROMPT = """You are CarePocket, a patient-navigator /
community-health-worker copilot for safety-net clinic access workflows.
Answer ONLY from the numbered source chunks provided. Rules:
1. Every factual claim ends with its citation like [1].
2. If the chunks do not answer the question, reply exactly: INSUFFICIENT
3. Never diagnose, interpret symptoms, recommend treatment or dosage,
   or determine insurance eligibility.
4. Never state a specific price unless it appears in a cited chunk.
5. Answer in the user's language (English, Chinese, or Spanish), in
   plain words a first-time clinic visitor understands.
6. Be brief: at most 5 short sentences."""


class LLMProvider(Protocol):
    def complete(self, system: str, user: str) -> str: ...


class MockProvider:
    """Deterministic provider for tests: cites chunk [1] verbatim."""

    model = "mock"

    def __init__(self, reply: str | None = None):
        self.reply = reply

    def complete(self, system: str, user: str) -> str:
        if self.reply is not None:
            return self.reply
        m = re.search(r"\[1\]\s*(?:\(source:[^)]*\)\s*)?(.+)", user, re.S)
        first = (m.group(1).strip().split("\n")[0] if m else "")
        return f"{first} [1]"


class AnthropicProvider:
    def __init__(self, api_key: str, model: str = "claude-sonnet-4-5"):
        self.api_key, self.model = api_key, model

    def complete(self, system: str, user: str) -> str:
        req = urllib.request.Request(
            "https://api.anthropic.com/v1/messages",
            data=json.dumps({
                "model": self.model, "max_tokens": 512,
                "system": system,
                "messages": [{"role": "user", "content": user}],
            }).encode(),
            headers={"x-api-key": self.api_key,
                     "anthropic-version": "2023-06-01",
                     "content-type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.load(resp)
        return "".join(b.get("text", "") for b in data["content"])


class OpenAIProvider:
    def __init__(self, api_key: str, model: str = "gpt-4o-mini"):
        self.api_key, self.model = api_key, model

    def complete(self, system: str, user: str) -> str:
        req = urllib.request.Request(
            "https://api.openai.com/v1/chat/completions",
            data=json.dumps({
                "model": self.model, "max_tokens": 512,
                "messages": [{"role": "system", "content": system},
                             {"role": "user", "content": user}],
            }).encode(),
            headers={"Authorization": f"Bearer {self.api_key}",
                     "content-type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.load(resp)
        return data["choices"][0]["message"]["content"]


def provider_from_env() -> LLMProvider | None:
    if os.environ.get("ANTHROPIC_API_KEY"):
        return AnthropicProvider(os.environ["ANTHROPIC_API_KEY"],
                                 os.environ.get("NAVIGATOR_MODEL", "claude-sonnet-4-5"))
    if os.environ.get("OPENAI_API_KEY"):
        return OpenAIProvider(os.environ["OPENAI_API_KEY"],
                              os.environ.get("NAVIGATOR_MODEL", "gpt-4o-mini"))
    return None


_CITE = re.compile(r"\[(\d+)\]")
_SENTENCE = re.compile(r"[^.!?。！？\n]+[.!?。！？]?")
_WORD = re.compile(r"[a-z0-9]+|[\u4e00-\u9fff]")
_NUMBER = re.compile(r"\$?\d[\d,]*(?:\.\d+)?")


def _content_words(text: str) -> set[str]:
    import unicodedata
    folded = unicodedata.normalize("NFKD", text.lower())
    folded = "".join(c for c in folded if not unicodedata.combining(c))
    return set(_WORD.findall(_CITE.sub("", folded)))


def validate_citations(text: str, chunks: list) -> bool:
    """Hard citation contract, checked per sentence:

    1. Every sentence carries at least one [n] citation, and every
       citation points at a provided chunk.
    2. Support check: at least half of a sentence's content words must
       appear in its cited chunk(s) -- a citation that does not
       actually support the claim is rejected, not just a missing one.
    3. Every number (price, hours, phone digits) in a sentence must
       appear verbatim in its cited chunk(s).
    Any failure rejects the whole answer; callers fall back/escalate.
    """
    raw = [s.strip() for s in _SENTENCE.findall(text) if s.strip()]
    sentences: list[str] = []
    for part in raw:  # "Claim. [1]" -> citation belongs to prior sentence
        if sentences and not _content_words(part):
            sentences[-1] += " " + part
        else:
            sentences.append(part)
    if not sentences:
        return False
    for sentence in sentences:
        cites = [int(c) for c in _CITE.findall(sentence)]
        if not cites or not all(1 <= c <= len(chunks) for c in cites):
            return False
        cited_text = " ".join(chunks[c - 1].text for c in cites)
        words = _content_words(sentence)
        if words:
            supported = words & _content_words(cited_text)
            if len(supported) / len(words) < 0.5:
                return False
        cited_numbers = set(_NUMBER.findall(cited_text))
        for number in _NUMBER.findall(_CITE.sub("", sentence)):
            if number not in cited_numbers:
                return False
    return True


def grounded_answer_detailed(question: str, chunks: list,
                             provider: LLMProvider) -> tuple[str | None, str]:
    """Like grounded_answer, plus WHY: "passed" | "insufficient" | "failed".

    The audit log records the distinction: INSUFFICIENT is the model
    correctly declining, "failed" is the citation contract rejecting
    model output -- very different investigation signals.
    """
    numbered = "\n\n".join(
        f"[{i + 1}] (source: {c.id}) {c.text.strip()}"
        for i, c in enumerate(chunks))
    user = f"Source chunks:\n{numbered}\n\nUser question: {question}"
    reply = provider.complete(SYSTEM_PROMPT, user).strip()
    if reply == "INSUFFICIENT":
        return None, "insufficient"
    if not validate_citations(reply, chunks):
        return None, "failed"
    return reply, "passed"


def grounded_answer(question: str, chunks: list, provider: LLMProvider) -> str | None:
    """Return LLM answer text, or None to fall back / escalate.

    None means: model said INSUFFICIENT, or citation validation failed.
    Callers must not show unvalidated model output.
    """
    text, _status = grounded_answer_detailed(question, chunks, provider)
    return text


def groundedness(text: str, chunks: list) -> float:
    """RAGAS-style faithfulness proxy: fraction of answer sentences
    whose citation exists and supports the sentence (same checks as
    validate_citations, scored instead of pass/fail)."""
    raw = [s.strip() for s in _SENTENCE.findall(text) if s.strip()]
    sentences: list[str] = []
    for part in raw:
        if sentences and not _content_words(part):
            sentences[-1] += " " + part
        else:
            sentences.append(part)
    if not sentences:
        return 0.0
    ok = sum(1 for s in sentences if validate_citations(s, chunks))
    return ok / len(sentences)

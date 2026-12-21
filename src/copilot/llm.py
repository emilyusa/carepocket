"""LLM answering layer: grounded generation with citation enforcement.

Contract (the reason this layer is safe to add):
- The model sees ONLY retrieved chunks, numbered [1..n].
- Every factual sentence must carry a [n] citation; answers whose
  citations don't map to provided chunks are rejected and the service
  falls back to the extractive answer.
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

SYSTEM_PROMPT = """You are Pocket Health Navigator, a patient-navigator /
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

    def __init__(self, reply: str | None = None):
        self.reply = reply

    def complete(self, system: str, user: str) -> str:
        if self.reply is not None:
            return self.reply
        m = re.search(r"\[1\]\s*(.+)", user, re.S)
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


def validate_citations(text: str, n_chunks: int) -> bool:
    """At least one citation, all citations within provided chunks."""
    cites = [int(c) for c in _CITE.findall(text)]
    return bool(cites) and all(1 <= c <= n_chunks for c in cites)


def grounded_answer(question: str, chunks: list, provider: LLMProvider) -> str | None:
    """Return LLM answer text, or None to fall back / escalate.

    None means: model said INSUFFICIENT, or citation validation failed.
    Callers must not show unvalidated model output.
    """
    numbered = "\n\n".join(
        f"[{i + 1}] (source: {c.id}) {c.text.strip()}"
        for i, c in enumerate(chunks))
    user = f"Source chunks:\n{numbered}\n\nUser question: {question}"
    reply = provider.complete(SYSTEM_PROMPT, user).strip()
    if reply == "INSUFFICIENT" or not validate_citations(reply, len(chunks)):
        return None
    return reply

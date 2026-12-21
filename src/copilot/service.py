"""Answer service v0: safety gate -> retrieval -> cited extractive answer.

The LLM layer will replace the extractive answer; the contract stays:
answer only from retrieved chunks, always with citations, escalate when
retrieval is weak.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .retrieval import BM25Index, Chunk
from .safety import check

MIN_SCORE = 2.0  # tuned on seed set: below this, escalate instead of guessing


@dataclass
class Answer:
    text: str
    citations: list[str] = field(default_factory=list)
    escalate: bool = False
    category: str = "logistics"


def ask(question: str, index: BM25Index) -> Answer:
    decision = check(question)
    if not decision.allowed:
        return Answer(decision.message, escalate=True, category=decision.category)
    results = index.search(question, top_k=3)
    if not results or results[0][1] < MIN_SCORE:
        return Answer(
            "I don't have a reliable source for that yet. I've sent your "
            "question to clinic staff for review. / 我暂时没有可靠来源回答"
            "这个问题，已转交诊所工作人员。",
            escalate=True,
        )
    top_chunk, _ = results[0]
    return Answer(
        text=top_chunk.text.strip(),
        citations=[c.id for c, _ in results],
    )

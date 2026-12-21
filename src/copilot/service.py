"""Answer service: safety gate -> retrieval -> grounded answer.

With an LLM provider configured, answers are generated from retrieved
chunks under citation enforcement (see llm.py); invalid or
INSUFFICIENT model output falls back to the extractive answer or
escalates. Without a provider, the extractive baseline answers.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .newcomer import render_tip, tips_for
from .pricing import cost_tips_for, render_cost_tip
from .retrieval import BM25Index, Chunk
from .safety import check

MIN_SCORE = 2.0  # tuned on seed set: below this, escalate instead of guessing


@dataclass
class Answer:
    text: str
    citations: list[str] = field(default_factory=list)
    escalate: bool = False
    category: str = "logistics"


def ask(question: str, index: BM25Index, provider=None, clinic: str | None = None) -> Answer:
    decision = check(question)
    if not decision.allowed:
        return Answer(decision.message, escalate=True, category=decision.category)
    results = index.search(question, top_k=3, clinic=clinic)
    if not results or results[0][1] < MIN_SCORE:
        return Answer(
            "I don't have a reliable source for that yet. I've sent your "
            "question to clinic staff for review. / 我暂时没有可靠来源回答"
            "这个问题，已转交诊所工作人员。",
            escalate=True,
        )
    top_chunk, _ = results[0]
    text = top_chunk.text.strip()
    if provider is not None:
        from .llm import grounded_answer
        generated = grounded_answer(question, [c for c, _ in results], provider)
        if generated is not None:
            text = generated
    # Newcomer guidance layer: attach one process-difference tip when the
    # question touches a known US-vs-home-country difference.
    if any("\u4e00" <= ch <= "\u9fff" for ch in question):
        lang = "zh"
    elif any(w in question.lower() for w in ("seguro", "cita", "receta", "cuánto", "cuanto", "factura", "clínica", "clinica", "médico", "medico")):
        lang = "es"
    else:
        lang = "en"
    for tip in tips_for(question, max_tips=1):
        text += "\n\n" + render_tip(tip, lang)
    # Cost guidance layer: price-sensitive users get one money-saving tip.
    for tip in cost_tips_for(question, max_tips=1):
        text += "\n\n" + render_cost_tip(tip, lang)
    return Answer(
        text=text,
        citations=[c.id for c, _ in results],
    )

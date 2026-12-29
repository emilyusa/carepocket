"""Answer service: safety gate -> retrieval -> grounded answer.

With an LLM provider configured, answers are generated from retrieved
chunks under citation enforcement (see llm.py); invalid or
INSUFFICIENT model output falls back to the extractive answer or
escalates. Without a provider, the extractive baseline answers.

Pass an AuditLog (see audit.py) to record one structured event for
every call -- answered, refused, and escalated alike -- so escalation
and citation-validation rates have a denominator. Logging is opt-in:
the public demo does not persist visitor questions.
"""
from __future__ import annotations

import time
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
    escalate_reason: str = ""   # "" | "safety:<category>" | "no_reliable_source"
    answer_mode: str = "extractive"
    audit_event_id: str = ""    # set when an AuditLog recorded this call


_SPANISH_MARKERS = {
    "seguro", "cita", "receta", "cuánto", "cuanto", "factura", "clínica",
    "clinica", "médico", "medico", "tengo", "puedo", "qué", "que", "hago",
    "soy", "elegible", "califico", "tienen", "servicio", "dolor", "pecho",
    "respirar", "síntomas", "sintomas", "necesito", "dónde", "donde",
    "cómo", "como", "cuáles", "cuales", "para", "sin", "una", "los", "las",
}


def _detect_lang(question: str) -> str:
    if any("\u4e00" <= ch <= "\u9fff" for ch in question):
        return "zh"
    lowered = question.lower()
    if "¿" in question or "¡" in question:
        return "es"
    words = {w.strip(".,?!;:()\"'") for w in lowered.split()}
    if words & _SPANISH_MARKERS:
        return "es"
    return "en"


def ask(question: str, index: BM25Index, provider=None, clinic: str | None = None,
        audit_log=None, semantic_gate=None) -> Answer:
    started = time.perf_counter()
    lang = _detect_lang(question)

    def finish(answer: Answer, retrieved=(), citation_validation="not_applicable",
               groundedness=None, llm_ran=False) -> Answer:
        if audit_log is not None:
            from .audit import AuditEvent
            event = audit_log.record(AuditEvent(
                question=question,
                outcome="escalated" if answer.escalate else "answered",
                answer_mode=answer.answer_mode,
                category=answer.category,
                escalate_reason=answer.escalate_reason,
                lang=lang,
                clinic=clinic or "",
                retrieved=[{"chunk_id": c.id, "score": round(score, 4)}
                           for c, score in retrieved],
                citations=list(answer.citations),
                citation_validation=citation_validation,
                groundedness=groundedness,
                provider=type(provider).__name__ if llm_ran else "",
                model=getattr(provider, "model", "") if llm_ran else "",
                latency_ms=round((time.perf_counter() - started) * 1000, 2),
            ))
            answer.audit_event_id = event.event_id
        return answer

    decision = check(question)
    if not decision.allowed:
        return finish(Answer(
            decision.message, escalate=True, category=decision.category,
            escalate_reason=f"safety:{decision.category}",
            answer_mode="safety_refusal"))
    results = index.search(question, top_k=3, clinic=clinic)
    # Optional semantic-embedding relevance gate (see embeddings.py):
    # a strong lexical match on an incidental word ("book a massage")
    # still escalates when the question is semantically far from every
    # retrieved chunk. Off unless a gate is passed in; the safety gate
    # above runs first either way, so refusals are unaffected.
    semantically_relevant = (
        semantic_gate is None or not results
        or semantic_gate.allows(question, [c for c, _ in results]))
    if not semantically_relevant or not results or results[0][1] < MIN_SCORE:
        return finish(Answer(
            "I don't have a reliable source for that yet. I've sent your "
            "question to clinic staff for review. / 我暂时没有可靠来源回答"
            "这个问题，已转交诊所工作人员。",
            escalate=True,
            escalate_reason="no_reliable_source",
            answer_mode="no_source",
        ), retrieved=results)
    top_chunk, _ = results[0]
    text = top_chunk.text.strip()
    answer_mode = "extractive"
    citation_validation = "not_applicable"
    grounded = None
    if provider is not None:
        from .llm import grounded_answer_detailed, groundedness
        chunks = [c for c, _ in results]
        generated, citation_validation = grounded_answer_detailed(
            question, chunks, provider)
        if generated is not None:
            text = generated
            answer_mode = "llm"
            grounded = round(groundedness(generated, chunks), 4)
    # Newcomer guidance layer: attach one process-difference tip when the
    # question touches a known US-vs-home-country difference.
    for tip in tips_for(question, max_tips=1):
        text += "\n\n" + render_tip(tip, lang)
    # Cost guidance layer: price-sensitive users get one money-saving tip.
    for tip in cost_tips_for(question, max_tips=1):
        text += "\n\n" + render_cost_tip(tip, lang)
    return finish(Answer(
        text=text,
        citations=[c.id for c, _ in results],
        answer_mode=answer_mode,
    ), retrieved=results, citation_validation=citation_validation,
        groundedness=grounded, llm_ran=provider is not None)

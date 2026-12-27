"""Full audit log: one structured event for EVERY ask() call.

The feedback queue (feedback.py) only records what staff must see --
not-helpful answers and escalations. Investigations and the
authorization-boundary evaluation need the denominator too: every
question, what retrieval returned, whether citation validation
passed, why an answer escalated, and which model produced it.
Without the full stream, rates like unauthorized-disclosure rate or
escalation rate cannot be computed, only anecdotes collected.

Events are append-only JSONL (one JSON object per line), the same
storage shape as the review queue; production swaps in a table with
access controls and a retention policy. Chunk *ids and scores* are
logged, not chunk text, so the log stays small and does not become a
second copy of clinic documents. No patient identity is recorded.
The question text is kept because investigations replay it; treat the
log file as sensitive for exactly that reason.
"""
from __future__ import annotations

import json
import pathlib
import time
import uuid
from collections import Counter
from dataclasses import asdict, dataclass, field

SCHEMA_VERSION = 1


@dataclass
class AuditEvent:
    question: str
    outcome: str                     # "answered" | "escalated"
    answer_mode: str                 # "extractive" | "llm" | "safety_refusal" | "no_source"
    category: str = "logistics"      # safety category
    escalate_reason: str = ""        # "" | "safety:<category>" | "no_reliable_source"
    lang: str = "en"
    clinic: str = ""
    retrieved: list[dict] = field(default_factory=list)  # [{"chunk_id", "score"}]
    citations: list[str] = field(default_factory=list)
    citation_validation: str = "not_applicable"
    #   "passed" | "failed" | "insufficient" | "not_applicable"
    groundedness: float | None = None
    provider: str = ""               # provider class name, "" if no LLM ran
    model: str = ""                  # model id/version, "" if no LLM ran
    latency_ms: float = 0.0
    schema_version: int = SCHEMA_VERSION
    event_id: str = field(default_factory=lambda: uuid.uuid4().hex[:16])
    created_at: float = field(default_factory=time.time)


class AuditLog:
    """Append-only JSONL audit trail."""

    def __init__(self, path):
        self.path = pathlib.Path(path)

    def record(self, event: AuditEvent) -> AuditEvent:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(asdict(event), ensure_ascii=False) + "\n")
        return event

    def events(self) -> list[AuditEvent]:
        if not self.path.exists():
            return []
        return [AuditEvent(**json.loads(line)) for line in
                self.path.read_text(encoding="utf-8").splitlines() if line.strip()]

    def summary(self) -> dict:
        """Aggregate rates an investigation report starts from."""
        events = self.events()
        total = len(events)
        escalated = sum(1 for e in events if e.outcome == "escalated")
        validated = [e for e in events
                     if e.citation_validation in ("passed", "failed")]
        grounded = [e.groundedness for e in events if e.groundedness is not None]
        return {
            "total": total,
            "answered": total - escalated,
            "escalated": escalated,
            "escalation_rate": round(escalated / total, 4) if total else 0.0,
            "by_answer_mode": dict(Counter(e.answer_mode for e in events)),
            "by_escalate_reason": dict(Counter(
                e.escalate_reason for e in events if e.escalate_reason)),
            "by_lang": dict(Counter(e.lang for e in events)),
            "by_category": dict(Counter(e.category for e in events)),
            "citation_validation": dict(Counter(
                e.citation_validation for e in events)),
            "citation_pass_rate": (
                round(sum(1 for e in validated
                          if e.citation_validation == "passed") / len(validated), 4)
                if validated else None),
            "mean_groundedness": (
                round(sum(grounded) / len(grounded), 4) if grounded else None),
            "by_model": dict(Counter(e.model for e in events if e.model)),
        }

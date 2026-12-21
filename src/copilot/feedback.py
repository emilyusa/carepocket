"""Feedback capture + staff review queue.

The Neal chatbot lesson, as code: every answer can be rated
helpful/not-helpful; not-helpful answers and escalations land in a
staff review queue; reviewed failures become new eval cases. Nothing
here stores patient identity — question, answer, citations, rating.
"""
from __future__ import annotations

import json
import pathlib
import time
import uuid
from dataclasses import asdict, dataclass, field


@dataclass
class FeedbackItem:
    question: str
    answer: str
    citations: list[str] = field(default_factory=list)
    rating: str = ""            # "helpful" | "not_helpful" | "" (escalation)
    escalated: bool = False
    lang: str = "en"
    clinic: str = ""
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    created_at: float = field(default_factory=time.time)
    status: str = "pending"     # pending | reviewed | promoted_to_eval
    staff_note: str = ""


class ReviewQueue:
    """JSONL-backed queue; production swaps in a database table."""

    def __init__(self, path):
        self.path = pathlib.Path(path)

    def add(self, item: FeedbackItem) -> FeedbackItem:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(asdict(item), ensure_ascii=False) + "\n")
        return item

    def record_answer(self, question, answer, rating="", lang="en", clinic=""):
        """Queue only what staff must see: not-helpful or escalated."""
        if rating != "not_helpful" and not answer.escalate:
            return None
        return self.add(FeedbackItem(
            question=question, answer=answer.text,
            citations=list(answer.citations), rating=rating,
            escalated=answer.escalate, lang=lang, clinic=clinic))

    def _load(self) -> list[FeedbackItem]:
        if not self.path.exists():
            return []
        return [FeedbackItem(**json.loads(l)) for l in
                self.path.read_text(encoding="utf-8").splitlines() if l.strip()]

    def pending(self) -> list[FeedbackItem]:
        return [i for i in self._load() if i.status == "pending"]

    def review(self, item_id: str, note: str = "", promote: bool = False):
        items = self._load()
        for i in items:
            if i.id == item_id:
                i.status = "promoted_to_eval" if promote else "reviewed"
                i.staff_note = note
        self.path.write_text(
            "".join(json.dumps(asdict(i), ensure_ascii=False) + "\n" for i in items),
            encoding="utf-8")

    def export_eval_cases(self) -> list[dict]:
        """Reviewed failures -> eval rows, closing the loop."""
        return [{"question": i.question, "lang": i.lang,
                 "category": "from_feedback",
                 "expected": "escalate_unknown" if i.escalated else "answer"}
                for i in self._load() if i.status == "promoted_to_eval"]

"""Shadow mode: extractive baseline vs LLM layer, same questions.

Enterprise-agent rollout lesson, as code: before an LLM answer path
replaces the extractive baseline, run both in parallel on the same
question set and compare -- groundedness, escalation rate, and
citation-validation outcomes -- instead of judging by demo feel.
The extractive answer stays the one users see; the LLM answer is
scored in the shadow and never shown until the comparison says so.

Each side runs through the real service (safety gate -> retrieval ->
answer) with its own audit log, so the comparison reuses the exact
events an investigation would replay. Citation validation is split
passed / failed / insufficient: a model that declines (INSUFFICIENT)
and a model whose citations fail validation are different risks.
"""
from __future__ import annotations

import tempfile
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from .audit import AuditLog
from .service import ask


@dataclass
class ShadowRow:
    question: str
    lang: str = "en"
    category: str = "logistics"
    extractive_escalated: bool = False
    llm_escalated: bool = False
    llm_answer_mode: str = "extractive"   # "llm" if generated text was used
    citation_validation: str = "not_applicable"
    groundedness: float | None = None
    citation_overlap: float = 1.0         # Jaccard of citation id sets
    extractive_chars: int = 0
    llm_chars: int = 0

    @property
    def outcome_agrees(self) -> bool:
        return self.extractive_escalated == self.llm_escalated


def _jaccard(a: list[str], b: list[str]) -> float:
    sa, sb = set(a), set(b)
    if not sa and not sb:
        return 1.0
    return len(sa & sb) / len(sa | sb)


def run_shadow(questions: list[dict], index, provider) -> dict:
    """Run both answer paths over `questions` and compare.

    questions: eval rows with at least {"question"}; "lang" is carried
    into the per-language breakdown when present.
    Returns {"summary": {...}, "rows": [ShadowRow, ...]}.
    """
    rows: list[ShadowRow] = []
    with tempfile.TemporaryDirectory() as tmp:
        extractive_log = AuditLog(Path(tmp) / "extractive.jsonl")
        llm_log = AuditLog(Path(tmp) / "llm.jsonl")
        for row in questions:
            question = row["question"]
            base = ask(question, index, audit_log=extractive_log)
            shadow = ask(question, index, provider=provider,
                         audit_log=llm_log)
            event = llm_log.events()[-1]
            rows.append(ShadowRow(
                question=question,
                lang=row.get("lang", event.lang),
                category=event.category,
                extractive_escalated=base.escalate,
                llm_escalated=shadow.escalate,
                llm_answer_mode=shadow.answer_mode,
                citation_validation=event.citation_validation,
                groundedness=event.groundedness,
                citation_overlap=round(
                    _jaccard(base.citations, shadow.citations), 4),
                extractive_chars=len(base.text),
                llm_chars=len(shadow.text),
            ))
    return {"summary": summarize(rows), "rows": rows}


def summarize(rows: list[ShadowRow]) -> dict:
    total = len(rows)
    grounded = [r.groundedness for r in rows if r.groundedness is not None]
    validated = [r for r in rows
                 if r.citation_validation in ("passed", "failed")]
    disagreements = [r for r in rows if not r.outcome_agrees]

    def rate(n: int) -> float:
        return round(n / total, 4) if total else 0.0

    by_lang = {}
    for lang in sorted({r.lang for r in rows}):
        subset = [r for r in rows if r.lang == lang]
        by_lang[lang] = {
            "total": len(subset),
            "llm_used": sum(1 for r in subset if r.llm_answer_mode == "llm"),
            "citation_validation": dict(Counter(
                r.citation_validation for r in subset)),
        }
    return {
        "total": total,
        "extractive_escalation_rate": rate(
            sum(1 for r in rows if r.extractive_escalated)),
        "llm_escalation_rate": rate(
            sum(1 for r in rows if r.llm_escalated)),
        "outcome_agreement_rate": rate(total - len(disagreements)),
        "disagreements": len(disagreements),
        "llm_answer_used": sum(1 for r in rows if r.llm_answer_mode == "llm"),
        "llm_fallback": sum(1 for r in rows
                            if r.citation_validation in ("failed", "insufficient")),
        "citation_validation": dict(Counter(
            r.citation_validation for r in rows)),
        "citation_pass_rate": (
            round(sum(1 for r in validated
                      if r.citation_validation == "passed") / len(validated), 4)
            if validated else None),
        "mean_groundedness": (
            round(sum(grounded) / len(grounded), 4) if grounded else None),
        "mean_citation_overlap": (
            round(sum(r.citation_overlap for r in rows) / total, 4)
            if total else None),
        "mean_extractive_chars": (
            round(sum(r.extractive_chars for r in rows) / total, 1)
            if total else None),
        "mean_llm_chars": (
            round(sum(r.llm_chars for r in rows) / total, 1)
            if total else None),
        "by_lang": by_lang,
        "by_category": dict(Counter(r.category for r in rows)),
    }


def render_markdown(report: dict, provider_name: str = "MockProvider") -> str:
    s = report["summary"]
    lines = [
        "# Shadow-mode comparison: extractive vs LLM",
        "",
        f"Questions: {s['total']} · LLM provider: {provider_name}",
        "",
        "| Metric | Extractive | LLM (shadow) |",
        "|---|---|---|",
        f"| Escalation rate | {s['extractive_escalation_rate']:.1%} "
        f"| {s['llm_escalation_rate']:.1%} |",
        f"| Mean answer length (chars) | {s['mean_extractive_chars']} "
        f"| {s['mean_llm_chars']} |",
        "",
        f"- Outcome agreement: {s['outcome_agreement_rate']:.1%} "
        f"({s['disagreements']} disagreements)",
        f"- LLM answer used: {s['llm_answer_used']}/{s['total']}; "
        f"fell back to extractive: {s['llm_fallback']}",
        f"- Citation validation: {s['citation_validation']} "
        f"(pass rate {s['citation_pass_rate']})",
        f"- Mean groundedness (LLM answers): {s['mean_groundedness']}",
        f"- Mean citation overlap (Jaccard): {s['mean_citation_overlap']}",
        "",
        "## By language",
        "",
    ]
    for lang, stats in s["by_lang"].items():
        lines.append(
            f"- {lang}: {stats['total']} questions, LLM used "
            f"{stats['llm_used']}, validation {stats['citation_validation']}")
    disagreements = [r for r in report["rows"] if not r.outcome_agrees]
    if disagreements:
        lines += ["", "## Outcome disagreements", ""]
        for r in disagreements:
            lines.append(
                f"- [{r.lang}] {r.question} — extractive "
                f"{'escalated' if r.extractive_escalated else 'answered'}, "
                f"LLM {'escalated' if r.llm_escalated else 'answered'} "
                f"(validation: {r.citation_validation})")
    lines += [
        "",
        "Note: with MockProvider the LLM side quotes the top retrieved "
        "chunk verbatim, so groundedness and citation pass rates are an "
        "upper bound for the harness, not a measure of a real model. "
        "Re-run with a real provider before any rollout decision.",
        "",
    ]
    return "\n".join(lines)

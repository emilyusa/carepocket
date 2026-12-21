"""Visit-prep summary: multimodal input, traceable output.

Medical terminology is a core barrier at the visit itself. Users may
describe their concern by voice, attach photos or short videos (a rash,
a pill bottle, a home blood-pressure log), and add text notes. The AI
organizes this into a one-page visit summary for the clinician — under
a strict traceability rule: every statement in the summary carries its
source (which user input, when), nothing is inferred into a diagnosis,
and uncertainty is shown, not smoothed over. Plain-language glossary
cards (EN/ZH, with a visual cue) lower the terminology barrier in both
directions: patient -> clinician and clinician -> patient.

This module is the data model + renderer. Speech-to-text and image
understanding plug in behind `Transcriber` / media captions; the summary
contract does not change.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class Source:
    kind: str            # "voice" | "photo" | "video" | "text" | "profile"
    ref: str             # file name / transcript id / profile field
    captured_at: str = ""  # ISO timestamp, user device time
    caption: str = ""    # user caption or reviewed AI caption


@dataclass
class SummaryItem:
    text_en: str
    text_zh: str
    sources: list[Source]  # required: no source, no statement
    uncertain: bool = False

    def __post_init__(self):
        if not self.sources:
            raise ValueError("summary item without a source is not allowed")


@dataclass
class VisitSummary:
    reason: list[SummaryItem] = field(default_factory=list)
    timeline: list[SummaryItem] = field(default_factory=list)
    medications: list[SummaryItem] = field(default_factory=list)
    allergies: list[SummaryItem] = field(default_factory=list)
    questions_for_clinician: list[SummaryItem] = field(default_factory=list)
    attachments: list[Source] = field(default_factory=list)

    def all_items(self) -> list[SummaryItem]:
        return (self.reason + self.timeline + self.medications
                + self.allergies + self.questions_for_clinician)


class Transcriber(Protocol):
    """Speech-to-text provider (e.g. Whisper-class model), ZH/EN."""

    def transcribe(self, audio_ref: str, language: str = "") -> str: ...


def _render_items(items: list[SummaryItem], lang: str) -> list[str]:
    lines = []
    for item in items:
        text = item.text_en if lang == "en" else item.text_zh
        mark = " (?) " if item.uncertain else " "
        src = "; ".join(
            f"{s.kind}:{s.ref}" + (f" {s.captured_at}" if s.captured_at else "")
            for s in item.sources
        )
        lines.append(f"-{mark}{text}  [source: {src}]")
    return lines


def render_summary(summary: VisitSummary, lang: str = "en") -> str:
    """One-page bilingual-ready summary; every line traceable to a source."""
    heads = {
        "en": ("Visit summary (prepared by patient with AI help — "
               "please verify with patient)",
               "Reason for visit", "Timeline", "Medications", "Allergies",
               "Questions for the clinician", "Attachments"),
        "zh": ("就诊摘要（患者在 AI 协助下准备 — 请与患者核对）",
               "就诊原因", "时间线", "正在服用的药物", "过敏史",
               "想问医生的问题", "附件"),
    }[lang]
    sections = [summary.reason, summary.timeline, summary.medications,
                summary.allergies, summary.questions_for_clinician]
    out = [f"# {heads[0]}", ""]
    for head, items in zip(heads[1:6], sections):
        if items:
            out.append(f"## {head}")
            out.extend(_render_items(items, lang))
            out.append("")
    if summary.attachments:
        out.append(f"## {heads[6]}")
        for a in summary.attachments:
            cap = f" — {a.caption}" if a.caption else ""
            out.append(f"- {a.kind}: {a.ref} {a.captured_at}{cap}")
    return "\n".join(out).strip() + "\n"

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from copilot.glossary import find_terms, render_card  # noqa: E402
from copilot.visit_summary import (  # noqa: E402
    Source, SummaryItem, VisitSummary, render_summary,
)


def test_item_without_source_rejected():
    try:
        SummaryItem("Knee pain", "膝盖疼", sources=[])
        raise AssertionError("should reject")
    except ValueError:
        pass


def test_summary_is_traceable_and_bilingual():
    s = VisitSummary(
        reason=[SummaryItem(
            "Right knee pain for 3 weeks, worse on stairs",
            "右膝疼三周，上下楼更疼",
            sources=[Source("voice", "note-2026-12-20.m4a", "2026-12-20T09:12")],
        )],
        attachments=[Source("photo", "knee.jpg", "2026-12-20T09:15",
                            caption="right knee, slight swelling")],
    )
    en = render_summary(s, "en")
    zh = render_summary(s, "zh")
    assert "voice:note-2026-12-20.m4a" in en and "knee.jpg" in en
    assert "右膝疼三周" in zh and "就诊摘要" in zh


def test_glossary_finds_and_renders_terms():
    cards = find_terms("医生说我高血压，需要空腹抽血")
    terms = {c.term_en for c in cards}
    assert "hypertension" in terms and "fasting" in terms
    assert "配图" in render_card(cards[0], "zh")

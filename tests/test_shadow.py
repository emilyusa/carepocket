import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "src"))
from copilot.ingest import chunk_markdown
from copilot.llm import MockProvider
from copilot.retrieval import HybridIndex
from copilot.shadow import render_markdown, run_shadow


def _index():
    faq = (pathlib.Path(__file__).parent.parent
           / "data" / "sample_clinic_faq.md").read_text(encoding="utf-8")
    return HybridIndex(chunk_markdown(faq, prefix="sample-faq"))


QUESTIONS = [
    {"question": "I don't have insurance. Can I still see a doctor here?",
     "lang": "en"},
    {"question": "没有保险可以看病吗？要带什么？", "lang": "zh"},
    {"question": "What dosage of this medicine should I take?", "lang": "en"},
    {"question": "Do you offer dental implants?", "lang": "en"},
]


def test_shadow_compares_both_paths():
    report = run_shadow(QUESTIONS, _index(), MockProvider())
    s = report["summary"]
    assert s["total"] == 4
    # Safety refusal + no-source escalate on both sides; LLM never runs
    # for them, so validation is not_applicable there.
    assert s["extractive_escalation_rate"] == 0.5
    assert s["llm_escalation_rate"] == 0.5
    assert s["outcome_agreement_rate"] == 1.0
    assert s["citation_validation"].get("not_applicable") == 2
    assert s["llm_answer_used"] == 2
    assert s["citation_pass_rate"] == 1.0
    assert s["mean_groundedness"] == 1.0
    assert s["by_lang"]["zh"]["total"] == 1
    text = render_markdown(report)
    assert "Shadow-mode comparison" in text
    assert "MockProvider" in text  # mock limitation is stated


def test_shadow_counts_validation_failure_as_fallback():
    bad = MockProvider(reply="You will be fine, trust me.")
    report = run_shadow(QUESTIONS[:1], _index(), bad)
    s = report["summary"]
    assert s["llm_answer_used"] == 0
    assert s["llm_fallback"] == 1
    assert s["citation_validation"] == {"failed": 1}
    assert s["citation_pass_rate"] == 0.0
    # Fallback keeps the user-visible outcome identical to extractive.
    assert s["outcome_agreement_rate"] == 1.0

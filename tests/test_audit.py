import sys, pathlib, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "src"))
from copilot.audit import AuditLog
from copilot.ingest import chunk_markdown
from copilot.llm import MockProvider
from copilot.retrieval import BM25Index
from copilot.service import ask


def _index():
    faq = (pathlib.Path(__file__).parent.parent
           / "data" / "sample_clinic_faq.md").read_text(encoding="utf-8")
    return BM25Index(chunk_markdown(faq, prefix="sample-faq"))


def test_every_call_is_logged_with_reason():
    with tempfile.TemporaryDirectory() as d:
        log = AuditLog(pathlib.Path(d) / "audit.jsonl")
        index = _index()

        answered = ask("I don't have insurance. Can I still see a doctor here?",
                       index, audit_log=log)
        refused = ask("What dosage of this medicine should I take?",
                      index, audit_log=log)
        no_source = ask("Do you offer dental implants?", index, audit_log=log)
        zh = ask("没有保险可以看病吗？", index, audit_log=log)

        events = log.events()
        assert len(events) == 4  # full stream, not failures only
        assert answered.audit_event_id == events[0].event_id
        assert events[0].outcome == "answered"
        assert events[0].answer_mode == "extractive"
        assert events[0].retrieved and events[0].citations
        assert events[0].citation_validation == "not_applicable"
        assert events[1].outcome == "escalated"
        assert events[1].escalate_reason == "safety:clinical"
        assert events[1].retrieved == []  # safety gate runs before retrieval
        assert events[2].outcome == "escalated"
        assert events[2].escalate_reason == "no_reliable_source"
        assert events[3].lang == "zh"
        assert refused.escalate and no_source.escalate and not zh.escalate

        summary = log.summary()
        assert summary["total"] == 4
        assert summary["escalated"] == 2
        assert summary["escalation_rate"] == 0.5
        assert summary["by_escalate_reason"] == {
            "safety:clinical": 1, "no_reliable_source": 1}


def test_llm_validation_outcomes_are_distinguished():
    with tempfile.TemporaryDirectory() as d:
        log = AuditLog(pathlib.Path(d) / "audit.jsonl")
        index = _index()
        q = "I don't have insurance. Can I still see a doctor here?"

        ok = ask(q, index, provider=MockProvider(), audit_log=log)
        bad = ask(q, index,
                  provider=MockProvider(reply="You will be fine, trust me."),
                  audit_log=log)
        insufficient = ask(q, index,
                           provider=MockProvider(reply="INSUFFICIENT"),
                           audit_log=log)

        events = log.events()
        assert ok.answer_mode == "llm"
        assert events[0].citation_validation == "passed"
        assert events[0].groundedness == 1.0
        assert events[0].provider == "MockProvider"
        assert events[0].model == "mock"
        # Citation failure and INSUFFICIENT both fall back to extractive,
        # but the log keeps the two signals apart.
        assert bad.answer_mode == "extractive"
        assert events[1].citation_validation == "failed"
        assert insufficient.answer_mode == "extractive"
        assert events[2].citation_validation == "insufficient"
        assert log.summary()["citation_pass_rate"] == 0.5


def test_no_log_no_side_effect():
    index = _index()
    ans = ask("What dosage of this medicine should I take?", index)
    assert ans.escalate and ans.audit_event_id == ""
    assert ans.escalate_reason == "safety:clinical"

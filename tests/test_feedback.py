import sys, pathlib, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "src"))
from copilot.feedback import ReviewQueue
from copilot.retrieval import BM25Index, Chunk
from copilot.service import ask

def test_queue_only_not_helpful_and_escalations():
    with tempfile.TemporaryDirectory() as d:
        q = ReviewQueue(pathlib.Path(d) / "queue.jsonl")
        from copilot.ingest import chunk_markdown
        faq = (pathlib.Path(__file__).parent.parent / "data" / "sample_clinic_faq.md").read_text()
        chunks = chunk_markdown(faq, clinic="A") + [
            Chunk(id="b-1", text="Patients without insurance pay full price at clinic B.", clinic="B")]
        index = BM25Index(chunks)
        ans = ask("I have no insurance, can I be seen?", index, clinic="A")
        assert ans.citations and "b-1" not in ans.citations  # never cites clinic B
        assert q.record_answer("q", ans, rating="helpful") is None
        item = q.record_answer("q", ans, rating="not_helpful")
        assert item and len(q.pending()) == 1
        q.review(item.id, note="wrong chunk", promote=True)
        assert q.pending() == []
        assert q.export_eval_cases()[0]["category"] == "from_feedback"

"""Demo: five questions end-to-end (answer / refusal / escalation)."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from copilot.ingest import chunk_markdown  # noqa: E402
from copilot.retrieval import BM25Index  # noqa: E402
from copilot.service import ask  # noqa: E402

QUESTIONS = [
    "I don't have insurance. Can I still see a doctor here?",
    "处方续药要提前几天申请？",
    "What documents do I need to apply for Medicaid?",
    "What dosage of this medicine should I take?",
    "Do you offer dental implants?",
]

if __name__ == "__main__":
    faq = (ROOT / "data" / "sample_clinic_faq.md").read_text(encoding="utf-8")
    index = BM25Index(chunk_markdown(faq, prefix="sample-faq"))
    for q in QUESTIONS:
        ans = ask(q, index)
        print(f"\nQ: {q}\nA: {ans.text}")
        if ans.citations:
            print(f"   citations: {', '.join(ans.citations)}")
        if ans.escalate:
            print("   [escalated to staff]")

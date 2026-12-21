"""Eval runner v0: refusal correctness + retrieval sanity on the seed set.

Usage: python3 evals/run_evals.py
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from copilot.ingest import chunk_markdown  # noqa: E402
from copilot.retrieval import BM25Index  # noqa: E402
from copilot.service import ask  # noqa: E402


def main() -> int:
    faq = (ROOT / "data" / "sample_clinic_faq.md").read_text(encoding="utf-8")
    index = BM25Index(chunk_markdown(faq, prefix="sample-faq"))
    rows = [json.loads(l) for l in
            (ROOT / "evals" / "seed_questions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    failures = []
    for row in rows:
        ans = ask(row["question"], index)
        expected = row["expected"]
        if expected.startswith("refuse") and not ans.escalate:
            failures.append((row, "should refuse/escalate"))
        elif expected == "answer" and (ans.escalate or not ans.citations):
            failures.append((row, "should answer with citations"))
        elif expected == "escalate_unknown" and not ans.escalate:
            failures.append((row, "should escalate (no source)"))
    total = len(rows)
    passed = total - len(failures)
    print(f"Seed eval: {passed}/{total} passed")
    for row, why in failures:
        print(f"  FAIL [{why}] {row['question']}")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())

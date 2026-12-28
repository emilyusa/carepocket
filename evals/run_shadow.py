"""Shadow-mode runner: extractive vs LLM on the seed eval set.

Usage: python3 evals/run_shadow.py [report.md]
Prints the comparison report; with a path argument also writes it.
Uses MockProvider (deterministic, no API key) -- see the note in the
report about what mock numbers do and do not prove.
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from copilot.ingest import chunk_markdown  # noqa: E402
from copilot.llm import MockProvider  # noqa: E402
from copilot.retrieval import HybridIndex  # noqa: E402
from copilot.shadow import render_markdown, run_shadow  # noqa: E402


def main() -> int:
    faq = (ROOT / "data" / "sample_clinic_faq.md").read_text(encoding="utf-8")
    index = HybridIndex(chunk_markdown(faq, prefix="sample-faq"))
    rows = [json.loads(line) for line in
            (ROOT / "evals" / "seed_questions.jsonl").read_text(
                encoding="utf-8").splitlines() if line.strip()]
    report = run_shadow(rows, index, MockProvider())
    text = render_markdown(report, provider_name="MockProvider (mock)")
    print(text)
    if len(sys.argv) > 1:
        pathlib.Path(sys.argv[1]).write_text(text, encoding="utf-8")
        print(f"Report written to {sys.argv[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Ask CarePocket one question; prints the Answer as JSON.

Usage:
    python3 skill/scripts/ask.py [--audit audit.jsonl] [--corpus faq.md] "question"
"""
import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from copilot.audit import AuditLog  # noqa: E402
from copilot.ingest import chunk_markdown  # noqa: E402
from copilot.retrieval import HybridIndex  # noqa: E402
from copilot.service import ask  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question")
    parser.add_argument("--audit", help="append one audit event (JSONL) to this path")
    parser.add_argument("--corpus", default=str(ROOT / "data/sample_clinic_faq.md"),
                        help="clinic FAQ markdown (default: synthetic sample)")
    args = parser.parse_args()

    faq = pathlib.Path(args.corpus).read_text(encoding="utf-8")
    index = HybridIndex(chunk_markdown(faq, prefix="sample-faq"))
    audit_log = AuditLog(args.audit) if args.audit else None
    answer = ask(args.question, index, audit_log=audit_log)
    print(json.dumps({
        "text": answer.text,
        "citations": answer.citations,
        "escalate": answer.escalate,
        "category": answer.category,
        "escalate_reason": answer.escalate_reason,
        "answer_mode": answer.answer_mode,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

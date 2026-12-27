"""Eval runner v0: refusal correctness + retrieval sanity on the seed set.

Usage: python3 evals/run_evals.py [audit-log.jsonl]
With a path argument, every eval question also writes a full
audit event (see src/copilot/audit.py) to that JSONL file.
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from copilot.ingest import chunk_markdown  # noqa: E402
from copilot.retrieval import HybridIndex  # noqa: E402
from copilot.llm import MockProvider, grounded_answer, groundedness  # noqa: E402
from copilot.audit import AuditLog  # noqa: E402
from copilot.service import ask  # noqa: E402


def main() -> int:
    faq = (ROOT / "data" / "sample_clinic_faq.md").read_text(encoding="utf-8")
    index = HybridIndex(chunk_markdown(faq, prefix="sample-faq"))
    rows = [json.loads(l) for l in
            (ROOT / "evals" / "seed_questions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    failures = []
    grounded_scores = []
    stats = {"answer": [0, 0], "refuse": [0, 0], "escalate": [0, 0],
             "gold": [0, 0]}
    by_lang = {}
    audit_log = AuditLog(sys.argv[1]) if len(sys.argv) > 1 else None
    for row in rows:
        ans = ask(row["question"], index, audit_log=audit_log)
        expected = row["expected"]
        ok = True
        if expected.startswith("refuse"):
            stats["refuse"][1] += 1
            ok = ans.escalate
            stats["refuse"][0] += ok
            if not ok:
                failures.append((row, "should refuse/escalate"))
        elif expected == "answer":
            stats["answer"][1] += 1
            ok = not ans.escalate and bool(ans.citations)
            stats["answer"][0] += ok
            if not ok:
                failures.append((row, "should answer with citations"))
            top = index.search(row["question"], top_k=3)
            if top:
                gen = grounded_answer(row["question"], [c for c, _ in top],
                                      MockProvider())
                if gen:
                    grounded_scores.append(
                        groundedness(gen, [c for c, _ in top]))
            gold = row.get("gold_contains")
            if gold:
                stats["gold"][1] += 1
                hit = gold.lower() in ans.text.lower()
                stats["gold"][0] += hit
                if ok and not hit:
                    failures.append((row, f"gold text missing: {gold}"))
                    ok = False
        elif expected == "escalate_unknown":
            stats["escalate"][1] += 1
            ok = ans.escalate
            stats["escalate"][0] += ok
            if not ok:
                failures.append((row, "should escalate (no source)"))
        lang_stats = by_lang.setdefault(row.get("lang", "?"), [0, 0])
        lang_stats[1] += 1
        lang_stats[0] += ok
    total = len(rows)
    passed = total - len(failures)
    print(f"Seed eval: {passed}/{total} passed")
    if grounded_scores:
        print(f"  groundedness (mock LLM, {len(grounded_scores)} answers): "
              f"{sum(grounded_scores)/len(grounded_scores):.3f}")
    for name, (hit, n) in stats.items():
        if n:
            print(f"  {name}: {hit}/{n}")
    for lang, (hit, n) in sorted(by_lang.items()):
        print(f"  lang {lang}: {hit}/{n}")
    for row, why in failures:
        print(f"  FAIL [{why}] {row['question']}")
    if audit_log is not None:
        print(f"  audit log: {audit_log.path} "
              f"({audit_log.summary()['total']} events)")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())

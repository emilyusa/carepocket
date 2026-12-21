# First-week plan (late Dec 2026 – early Jan 2027)

Goal: a public repo that honestly shows architecture, safety thinking, a runnable retrieval baseline, and an eval harness — before any LLM API is wired in.

- [x] Repo skeleton: README, architecture, eval plan, safety gate, BM25 baseline, tests, CI
- [x] Pick 2–3 public safety-net clinic FAQ sources; record URLs + access dates in `data/SOURCES.md` (candidates identified 2026-12-21; ingestion pending)
- [x] Ingestion v0 + live fetch of both FQHC FAQ pages (`src/copilot/fetch_sources.py`, 66 chunks 2026-12-21, cache gitignored)
- [ ] Per-clinic retrieval scoping
- [ ] Grow seed eval set to 50 questions (EN + ZH pairs)
- [x] Eval runner v0 (`evals/run_evals.py`): seed set 16/16 on 2026-12-21 after bilingual corpus + escalation threshold tuning
- [x] Demo script (`demo.py`): 5 questions end-to-end (answer with citation, refusal, escalation)
- [ ] README: add eval results table (real numbers) + demo GIF/screenshot
- [ ] Push to GitHub; link from resume/application

## After week 1

- Vector retrieval + reranking; hybrid fusion tuning against eval set
- LLM answering layer with citation validation
- Feedback capture + staff review queue
- Bootcamp capstone continuation if enrolled

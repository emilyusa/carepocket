# Pocket Health Navigator · 随身就医问询

An AI patient-navigator / community-health-worker copilot: a trilingual (English / 中文 / Español), citation-grounded assistant for safety-net clinic **access workflows** — appointments, pharmacy refills, insurance-enrollment paperwork, transportation, and language help — built for patients who are too often shut out of the healthcare system, and for the front-line staff who serve them.

> Status: working prototype (started December 2026). Architecture, safety policy, retrieval prototype, eval runner (seed set 20/20 incl. Spanish, 2026-12-21), LLM answering layer with citation enforcement (live-verified 2026-12-21, see [docs/live-demo-2026-12-21.md](docs/live-demo-2026-12-21.md)), and demo are in place; staff review UI and demo deployment are next. See [docs/week1-plan.md](docs/week1-plan.md).

## Why this exists

Many low-income people lack stable, long-term health coverage and cannot get timely care when they fall ill. The barrier is often not medicine — it is process: not knowing whether a clinic will see you without insurance, what documents to bring, how a refill works, or how to reschedule. This project uses AI to make those routine processes faster and clearer, with human oversight where judgment matters.

## What it does (and refuses to do)

Answers logistics/process questions in English, Chinese, or Spanish, grounded in clinic-published source documents, with citations. It does the work of a patient navigator / community health worker — process, barriers, resources, cost, communication prep — keeps the navigator's non-clinical boundary, and escalates to a human navigator/CHW when it cannot help:

- "I don't have insurance. Can I still be seen? What should I bring?"
- "How do I request a prescription refill, and how long does it take?"
- "How do I reschedule my appointment? Is interpreter help available?"
- "What documents do I need to apply for Medicaid?" (document checklist navigation only)

Hard safety boundary — it does **not** diagnose, interpret symptoms, recommend treatment, or advise on medication dosage. Clinical questions are refused and routed to clinic staff. Eligibility determinations are never made by the system.

## Newcomer guidance

Low-income recent immigrants may need this most, and their hardest problems
are often process problems — habits from the care system at home applied to
a US system that works differently. A guidance layer attaches one short
trilingual "how it works here" tip to answers when a question touches a known
difference (primary-care-first vs. going straight to a hospital, appointment
culture, ER vs. urgent care, in-network rules, sliding-scale care without
insurance, prescription/refill norms, free interpreter rights, preventive
care). See [docs/newcomer-guide.md](docs/newcomer-guide.md).

## Design principles

1. **Citations or refusal.** Every factual answer cites its source document; if retrieval finds no adequate source, the system says so and escalates instead of guessing.
2. **Feedback loop, not static FAQ.** Users mark answers helpful/not helpful; unhelpful answers enter a staff review queue and become evaluation cases. (This mirrors a production policy chatbot I built earlier, where user feedback and a growing stored Q&A corpus improved answer accuracy by 60%.)
3. **Evaluation before tuning.** A seed eval set (see [evals/](evals/)) measures citation accuracy, refusal correctness, and bilingual consistency; changes are accepted only if evals improve.
4. **Privacy by design.** No real patient data in this repo; sample data is synthetic. Production deployment would require HIPAA review, access controls, and audit logging.

## Architecture

See [docs/architecture.md](docs/architecture.md). Summary: FastAPI service; hybrid retrieval (BM25 + vector) over clinic documents in Postgres/pgvector; structured LLM outputs with citation enforcement; safety classifier in front of retrieval; feedback + review-queue tables; Docker Compose for local runs; CI runs unit tests and the eval harness.

Current prototype in `src/copilot/` implements the safety gate, a dependency-free BM25 retrieval baseline, and the LLM layer; the eval harness runs without any model API via a mock provider.

## Evaluation

See [docs/eval-plan.md](docs/eval-plan.md) and [evals/seed_questions.jsonl](evals/seed_questions.jsonl).

## Roadmap

- [x] Safety policy + refusal routing
- [x] Newcomer guidance layer (US-vs-China care-process tips, bilingual)
- [x] Cost guidance layer (financial assistance, cash price/good-faith estimate, 340B, payment plans) — see [docs/pricing-guide.md](docs/pricing-guide.md)
- [ ] Hospital price-file (MRF) ingestion for cited per-service prices
- [x] Opt-in private profile (consent-enforced, user-owned, export/delete) — see [docs/private-profile.md](docs/private-profile.md)
- [x] Visit communication: multimodal input (voice/photo/video) → traceable bilingual visit summary + plain-language glossary cards — see [docs/visit-communication.md](docs/visit-communication.md)
- [x] BM25 retrieval baseline + seed eval set
- [x] Ingestion v0 (markdown → chunks with source metadata); candidate public sources recorded in `data/SOURCES.md`
- [x] Live fetch of two public FQHC FAQ pages (66 chunks, 2026-12-21; cached locally, not redistributed)
- [ ] Per-clinic retrieval scoping (multi-clinic index can cite the wrong clinic)
- [ ] Vector retrieval + reranking; hybrid fusion
- [x] LLM answering layer with citation enforcement (Anthropic/OpenAI via `ANTHROPIC_API_KEY`/`OPENAI_API_KEY`; unvalidated output never shown — extractive fallback)
- [ ] Feedback capture + staff review queue UI
- [ ] Eval dashboard; bilingual consistency checks
- [ ] Demo deployment

## Author

Chunyan (Emily) Li — backend/applied AI engineer; Washington Pharmacy Assistant License holder.

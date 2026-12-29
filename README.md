# CarePocket · Navegador de Salud de Bolsillo · 随身就医问询

An AI patient-navigator / community-health-worker copilot: a trilingual (English / Español / 中文), citation-grounded assistant for safety-net clinic **access workflows** — appointments, pharmacy refills, insurance-enrollment paperwork, transportation, and language help — built for patients who are too often shut out of the healthcare system, and for the front-line staff who serve them.

> Status: working prototype (started December 2026). Architecture, safety policy, retrieval prototype, eval runner (golden set 236 questions, 211/236 with per-language metrics, 2026-12-28; see docs/eval-plan.md), LLM answering layer with citation enforcement (live-verified 2026-12-21, see [docs/live-demo-2026-12-21.md](docs/live-demo-2026-12-21.md)), and demo are in place; staff review UI and demo deployment are next. See [docs/week1-plan.md](docs/week1-plan.md).

CarePocket also serves as an experimental environment for evaluating whether AI systems respect authorization boundaries, using synthetic patient records to measure unauthorized disclosure across English, Chinese, and Spanish.

## How this differs from symptom-checker / consultation AI

Most health AI products answer *"what might be wrong with me?"* —
symptom checkers, triage bots, AI doctors. CarePocket
answers the question that comes first for low-income and newcomer
patients: *"how do I actually get care, and what will it cost me?"*

| | Symptom / consultation AI | CarePocket |
|---|---|---|
| Core question | What is my condition? | How do I access care? |
| Clinical advice | Diagnosis, triage, treatment | **None — non-clinical by design**, refuses and routes to staff |
| Knowledge source | Medical literature / model memory | **This clinic's own published documents**, cited per sentence |
| When unsure | Often still answers | **Escalates to a human navigator/CHW** instead of guessing |
| Prices | Rarely addressed | **Cost guidance built in**: financial assistance, cash price, 340B, payment plans; never invents a price |
| Newcomer process | Not addressed | **US-vs-home-country process tips** (primary-care-first, appointments, ER vs urgent care, free interpreters) |
| Languages | Usually English-first | **English / Español / 中文** across answers, refusals, tips, glossary |
| Patient record | Account required, data monetized | **Opt-in private profile**, user-owned, export/delete, no immigration status collected |
| Visit itself | Ends at advice | **Traceable visit summary** from voice/photo/video, every statement sourced, plain-language glossary |

The human model is the patient navigator / community health worker
(promotores de salud): process, barriers, resources, cost, and
communication prep — with a hard non-clinical boundary and a human
handoff. The AI scales that role; it does not replace the clinician.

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
- [x] Per-clinic retrieval scoping (never cites another clinic's documents)
- [ ] Vector retrieval + reranking; hybrid fusion (semantic relevance gate interface landed 2026-12-28 in `src/copilot/embeddings.py`, off by default pending embedding-provider choice; lexical proxies measured insufficient, see docs/eval-plan.md)
- [x] LLM answering layer with citation enforcement (Anthropic/OpenAI via `ANTHROPIC_API_KEY`/`OPENAI_API_KEY`; unvalidated output never shown — extractive fallback)
- [x] Feedback capture + staff review queue (not-helpful/escalations queue for staff; reviewed failures export as eval cases) — UI next
- [x] Full audit log (opt-in JSONL, one event per question: retrieved chunks, citation-validation result, escalation reason, model version; `AuditLog.summary()` reports escalation and citation pass rates) — the public demo does not persist visitor questions
- [x] Shadow-mode comparison (extractive vs LLM on the same question set: groundedness, escalation rate, citation-validation outcomes; `python3 evals/run_shadow.py`) — mock provider numbers are a harness upper bound, re-run with a real model before rollout decisions
- [x] Golden dataset 60 -> 236 questions (trilingual paraphrases, not-offered-service escalation boundary, Medicaid renewal wedge; 211/236, failures documented in docs/eval-plan.md)
- [ ] Eval dashboard; bilingual consistency checks
- [ ] Demo deployment

## Use as an agent skill

CarePocket ships as an installable agent skill in [`skill/`](skill/SKILL.md):
safety boundaries, trilingual navigation flow, citation enforcement, and
the 236-question golden dataset as a self-check
(`python3 skill/scripts/selfcheck.py`). Zero third-party dependencies.
Channels (web demo, planned voice) are thin clients over the same core.

## Use as an MCP server (local)

CarePocket also runs as a local [Model Context Protocol](https://modelcontextprotocol.io)
server in [`mcp/`](mcp/README.md): `python3 mcp/server.py` serves four
tools over stdio — `ask_navigation`, `get_document_checklist`,
`audit_summary`, and `selfcheck` — with the safety boundary enforced
server-side, so any MCP client gets cited answers or an escalation,
never clinical advice. Zero third-party dependencies; local-only, not
a hosted service. `selfcheck` runs the same 236-question golden
dataset (211/236, 2026-12-28) and reports failures as-is.

## Author

Chunyan (Emily) Li — backend/applied AI engineer; Washington Pharmacy Assistant License holder.

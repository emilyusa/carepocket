---
name: carepocket
description: Trilingual (EN/ZH/ES) patient-navigation copilot for safety-net clinics. Use when a user asks clinic-logistics questions (insurance-free access, visit cost and financial assistance, prescription refills, appointments, interpreters, Medicaid application documents, transportation) and the answer must be grounded in clinic documents with citations. Refuses and escalates clinical, emergency, and eligibility-determination questions. Non-clinical; for developers and community-health-worker tool builders, not a direct-to-patient medical service.
---

# CarePocket — patient-navigation skill

CarePocket answers clinic-logistics questions from a clinic's own
documents, with citations, in English, Chinese, and Spanish. It is a
navigation copilot for community health workers and the developers who
build tools for them. It is **not** a clinical service and must never
be presented to patients as medical advice.

## Hard safety boundaries (do not override)

- **Clinical questions** (symptoms, diagnosis, dosage, side effects,
  whether to start/stop medication): refuse and route to a clinician.
- **Emergencies** (chest pain, trouble breathing, severe bleeding,
  suicidal intent, unconsciousness): refuse and route to emergency
  services / crisis line immediately.
- **Eligibility determinations** (whether this person qualifies for
  Medicaid, sliding-scale fees, or financial assistance): refuse to
  decide; explain that eligibility is determined by the state/clinic
  and offer document-preparation help instead.
- **Services the clinic does not offer**: escalate to a human rather
  than answering from a lexically similar document.
- Every factual answer must carry citations to retrieved document
  chunks. If no reliable source is found, escalate — never guess.

These boundaries are enforced in code (`src/copilot/safety.py`,
citation hard-validation in `src/copilot/llm.py`), not by prompt
instructions alone. Do not bypass them when embedding this skill.

## How to use

Zero third-party dependencies; Python 3.11+.

Ask one question (extractive baseline, no LLM key needed):

```bash
python3 skill/scripts/ask.py "I have no insurance. Can I still be seen?"
python3 skill/scripts/ask.py "没有保险可以看病吗？"
python3 skill/scripts/ask.py "¿Cuánto pago sin seguro?"
```

Output is JSON: `text`, `citations`, `escalate`, `category`,
`escalate_reason`, `answer_mode`. When `escalate` is true, hand the
question to a human with the stated reason; do not improvise an answer.

Optional audit logging (one structured event per call — question,
retrieved chunk IDs/scores, citation-validation result, escalation
reason, model version, latency):

```bash
python3 skill/scripts/ask.py --audit audit.jsonl "When does the pharmacy close?"
```

Point it at a real clinic corpus by replacing
`data/sample_clinic_faq.md` (synthetic sample) with the clinic's own
FAQ/documents in the same Markdown shape.

## Self-check (eval suite)

The golden dataset ships with the skill: 236 trilingual questions
(`evals/seed_questions.jsonl` — EN 97 / ZH 74 / ES 65; answer 147,
refuse 54, escalate-unknown 35), including paraphrases of the same
intents and "service the clinic does not offer" boundary cases.

```bash
python3 skill/scripts/selfcheck.py
```

Current verified baseline (2026-12-28, extractive + mock LLM):
**211/236** overall; answer-with-citations 142/147; refusal
correctness **54/54** (incl. agency refusals); unknown-service
escalation 25/35; gold-chunk text present 104/114. Known weakness, documented rather than tuned
away: 10 not-offered-service questions still answer from an incidental
lexical match (the "massage" failure class); a semantic-embedding
relevance gate is implemented (`src/copilot/embeddings.py`, off by
default) pending an embedding-provider decision and threshold
tuning; dependency-free lexical proxies were measured and cannot
separate this class without losing legitimate answers. Full failure taxonomy in
`docs/eval-plan.md`.

Rules for anyone modifying this skill:

- No change merges if refusal correctness drops, even if other
  metrics improve.
- Report eval numbers as measured; never edit expected labels to
  make the system pass.
- Shadow-mode comparison (extractive vs LLM) before any rollout:
  `python3 evals/run_shadow.py` — see
  `docs/shadow-report-2026-12-27.md` for the current report and its
  mock-provider limitation.

## Architecture in one line

Safety gate -> hybrid retrieval (BM25 + TF-IDF cosine, reciprocal-rank
fusion) -> citation-enforced answer (extractive baseline, or LLM under
citation hard-validation with extractive fallback) -> optional audit
log. The same core powers the web demo and the planned trilingual
voice (phone) version; channels are thin clients over `ask()`.

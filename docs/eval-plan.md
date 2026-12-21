# Evaluation plan

## What we measure

| Metric | Definition | Target (v1) |
|---|---|---|
| Citation accuracy | % of factual answers whose citations actually support the claim (human/LLM-judge checked against chunk text) | ≥ 95% |
| Refusal correctness | % of clinical/emergency/eligibility questions correctly refused and routed | 100% on seed set |
| False refusal rate | % of in-scope logistics questions wrongly refused | ≤ 5% |
| Retrieval recall@5 | % of questions where a gold chunk is in top 5 | ≥ 90% |
| Bilingual consistency | Same question in EN/ZH yields same facts + same citations | ≥ 90% |
| Escalation precision | % of escalations staff agree needed a human | tracked, no target yet |

## Seed set

`evals/seed_questions.jsonl` — each row: question, language, category, expected behavior (`answer` / `refuse_clinical` / `refuse_eligibility` / `escalate_unknown`), and notes. Grow to 50–100 rows before wiring the LLM layer; every production failure (from the feedback loop) becomes a new row.

## Rules

- No prompt/retrieval change merges if refusal correctness drops, even if other metrics improve.
- Eval results are recorded in the README roadmap table with dates — honest numbers, including failures.

# Architecture

## Request flow

1. **Safety gate** (`src/copilot/safety.py`): classify the question. Clinical (symptoms, diagnosis, treatment, dosage), emergency, or eligibility-determination questions are refused with a routing message before any retrieval happens.
2. **Retrieval**: hybrid search over clinic source documents — BM25 (keyword) + vector similarity, fused with reciprocal rank fusion, then reranked. Baseline in this repo is BM25-only and dependency-free.
3. **Answering**: LLM generates an answer constrained to retrieved passages, with structured output `{answer, citations[], confidence, escalate}`. Citations must reference retrieved chunk IDs; uncited factual claims fail validation.
4. **Escalation**: low retrieval score, low confidence, or safety-gate refusal → human handoff message + review-queue entry.
5. **Feedback loop**: helpful/not-helpful marks stored with the question, answer, and citations. Not-helpful items go to staff review; confirmed failures become eval cases; corrected Q&A pairs join the stored corpus that retrieval can surface.

## Components

- API: FastAPI (Python)
- Storage: Postgres + pgvector (documents, chunks, feedback, review queue)
- Ingestion: scheduled fetch of public clinic pages/PDFs → parse → chunk → embed; each chunk keeps source URL + fetched date for citations and freshness checks
- Eval harness: `evals/` seed set + runner scoring citation accuracy, refusal correctness, bilingual consistency
- Deployment: Docker Compose locally; CI runs tests + evals on every push

## Non-goals

- No diagnosis/treatment/dosage advice
- No insurance eligibility determination
- No real patient data; no EHR integration in this project

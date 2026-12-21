# Data sources

Policy: public pages only; record URL + access date; respect robots/terms;
no real patient data ever. Sample data in this repo is synthetic until a
source below is marked ingested.

## Public sources (identified and first ingested 2026-12-21)

- Community Healthcare Center (Wichita Falls, TX) FAQ — sliding-fee,
  uninsured welcome, bilingual/interpreter services, pharmacy:
  https://www.chcwf.com/faqs/
- Sayre Health Center (Philadelphia, PA) FAQ — FQHC, sliding scale,
  refill timing (2–4 business days), hours:
  https://www.sayrehealth.org/faq

## Ingestion

- `data/sources.json` lists sources; `PYTHONPATH=src python3 -m copilot.fetch_sources`
  fetches each page, chunks it (question headings merged with their answers),
  and writes `data/cache/chunks.jsonl` with source URL + fetch date per chunk.
- Fetched text is cached locally only (gitignored) — this repo does not
  redistribute other organizations' page content.
- First run 2026-12-21: chcwf 38 chunks, sayre 28 chunks.
- Known limitation: chunks from multiple clinics share one index, so answers
  can cite a different clinic than the user meant. Production use must scope
  retrieval per clinic; tracked in docs/week1-plan.md.
- `sample_clinic_faq.md` remains synthetic development data.

# Opt-in private profile

Low-income patients' health records are often fragmented — different
clinics, pharmacies, paper forms, no regular doctor. Every new encounter
starts from zero. This product offers users a **choice**: keep a private
profile so each use starts from what is already known and advice gets
faster and more accurate. No profile, no penalty — the copilot works
fully without one.

## What the profile holds (data minimization)

Only fields that improve access advice: preferred language, home clinic,
insurance status, medication list, allergies, key conditions, last
preventive visit, free-text notes. Explicitly **not** collected:
immigration status, SSN, payment details, precise location history.

## How it personalizes

- Answers in the preferred language without being asked each time
- Retrieval scoped to the user's home clinic first (fixes the
  multi-clinic citation problem)
- Cost tips matched to insurance status (sliding scale / Medicaid
  renewal / in-network reminders)
- Refill and preventive-care reminders from medication list and last
  preventive visit
- A one-page summary the user can show at any clinic — their record,
  portable, in their hands

## Privacy contract

- **Opt-in only**, with plain-language consent in the user's language.
  Nothing is created, read, or inferred without it (enforced in code:
  `ProfileStore.save` refuses non-consented profiles).
- **Private by default**: never public, never sold, never shared with
  clinics/insurers/employers without separate explicit permission.
- **User-owned**: view, export (JSON), correct, and delete at any time;
  deletion is immediate and complete.
- **Local-first prototype**: profile lives in a user-owned file
  (`src/copilot/profile.py`). Production requires encryption at rest and
  in transit, access control, audit logging, breach procedures, and
  HIPAA review with the host organization before any real patient data.
- **No silent inference**: the system does not add conditions, medications,
  or status to the profile from chat content without asking.

## Roadmap

- [x] Profile model + consent enforcement + export/delete + tests
- [ ] Wire profile context into answer service (language, clinic scope,
      insurance-matched cost tips)
- [ ] Consent UX copy (EN/ZH) reviewed with community members
- [ ] Printable one-page visit summary (EN/ZH)
- [ ] Production privacy review (encryption, HIPAA, data retention)

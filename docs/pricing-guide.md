# Cost guidance and price transparency

Low-income patients are price-sensitive, and US healthcare prices are
negotiable in ways newcomers rarely know. The copilot therefore treats
cost as a first-class topic (`src/copilot/pricing.py`): price-related
answers carry one bilingual money-saving tip, and the roadmap below turns
published price data into per-service guidance.

## What users should be told today

- **Financial assistance (charity care):** nonprofit hospitals must have
  assistance policies that can reduce or erase bills by income — but
  patients usually must apply. Ask before paying; request an itemized bill.
- **Cash price + good-faith estimate:** hospitals must publish discounted
  cash prices; uninsured/self-pay patients can request a good-faith
  estimate before scheduled care (No Surprises Act).
- **Sliding scale:** FQHC/community health center fees scale with income.
- **340B pharmacy pricing** and generics/$4 lists for prescriptions.
- **Interest-free payment plans** are common; get terms in writing.
- **Compare shoppable services** (imaging, labs, scheduled procedures)
  across facilities when care can be planned.

Tips are general information, not financial/legal advice. Any specific
price shown to a user must come from a cited source with a date.

## Price-transparency landscape (checked 2026-12-21)

- **Current rules (CMS, 45 CFR Part 180):** every US hospital must publish
  (1) a machine-readable file (MRF) of all standard charges — gross,
  discounted cash, payer-negotiated, de-identified min/max — and
  (2) a consumer-friendly display of at least 300 shoppable services
  (or a price-estimator tool). 2026 updates added allowed-amount
  percentiles, organizational NPIs, and attestation.
- **Legislation in motion:** the Health Care Extenders and Improvement
  Act passed the House on 2026-12-14 (358–6) and the Senate on
  2026-12-20, and was heading to the President as of 2026-12-21. It would
  write hospital/insurer price posting into statute: from 2028-01-01
  hospitals post all standard charges in dollars plus ≥300 shoppable
  services, with CEO/CFO attestation, compliance review at least every
  three years, and larger per-bed daily fines; health-plan transparency
  duties follow from 2029. A separate bipartisan bill, the Patients
  Deserve Price Tags Act, advanced through the Senate HELP Committee in
  July 2026 and would require actual cash-price posting and stronger
  advance estimates.
- **Why it matters here:** statutory, dollar-denominated, regularly
  updated price files are exactly the data this product needs to answer
  "what will this cost me, and where is it cheaper?" with citations —
  instead of today's patchy compliance.

Status must be re-verified before being quoted to users; this file is a
dated snapshot, not legal advice.

## Roadmap

- [x] Cost-tip layer (financial assistance, cash price/estimate, 340B,
      payment plans), bilingual, wired into the answer service
- [ ] Ingest hospital MRFs for target clinics/hospitals; normalize
      shoppable-service prices with source + date per price
- [ ] Price answers: cash price vs. negotiated range, cheaper nearby
      alternative, assistance/sliding-scale reminder
- [ ] Watch: presidential action on the Dec 2026 package; CMS standard
      format rulemaking ahead of the 2028-01-01 hospital deadline
- [ ] Eval rows: price questions get a cost tip; no invented prices —
      uncited dollar figures fail validation

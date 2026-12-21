# Newcomer guidance layer

Low-income recent immigrants may need this assistant most — and their
hardest problems are often *process* problems: habits formed by the care
system at home, applied to a US system that works differently. Bilingual
answers alone don't fix that. So the copilot carries a guidance layer
(`src/copilot/newcomer.py`): short bilingual "how it works here" tips
attached to answers when a question touches a known difference.

Design rules:

- Tips are general process education, never medical or legal advice.
- Clinic-specific facts still come only from cited retrieved sources;
  tips never substitute for a citation.
- One tip per answer, in the user's language, so guidance helps instead
  of lecturing.
- Content is written for Chinese newcomers first (the author's community)
  and structured so other origin countries/languages can be added as data.

## Differences covered (v1)

| Topic | Habit from home (China) | How it works in the US |
|---|---|---|
| Entry point | Go straight to a big hospital / specialist | Primary care or community clinic first; referral to specialists |
| Booking | Same-day registration (挂号) | Appointments days–weeks ahead; same-day slots scarce |
| Urgent problems | Hospital ER for everything | 911 for life-threatening; urgent care cheaper/faster otherwise |
| Insurance | Pay first, claim later; any hospital | In-network only, deductible/copay, bill mailed later |
| No insurance | No coverage = pay full price or delay care | FQHC sliding-scale care regardless of ability to pay |
| Pharmacy | Many drugs OTC, incl. antibiotics | Prescription required; refills requested days ahead |
| Language | Bring family to interpret | Free professional interpreter is a right; ask when booking |
| Prevention | Care when sick | Annual preventive visit/screenings routine, often free |

## Roadmap

- [x] Tip cards + trigger matching + bilingual rendering, wired into service
- [ ] Eval rows: tip attached when relevant, absent when not, correct language
- [ ] Staff review of tip wording with clinic/community reviewers
- [ ] Additional origin-country packs (e.g. Spanish-speaking newcomers)

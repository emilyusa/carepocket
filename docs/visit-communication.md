# Visit communication: terminology, multimodal input, traceable summary

Medical terminology is a major barrier at the visit itself — in both
directions. Patients cannot describe symptoms in clinical words;
clinicians' words do not land. Improving patient–clinician
communication is a headline feature of this product.

## Multimodal input (patient side)

- **Voice input** in the patient's language (speech-to-text behind a
  `Transcriber` interface; transcript shown back for correction before
  use — recognition errors in medical words are expected and must be
  correctable).
- **Photos and short videos** as visit materials: a rash, swelling, a
  pill bottle label, a home blood-pressure/glucose log, how a joint
  moves. Each attachment carries capture time and a user caption.
- Text notes and the opt-in private profile (medications, allergies).

Media stays private under the same contract as the profile
(docs/private-profile.md): user-owned, deletable, never shared without
separate permission. Production storage needs encryption + HIPAA review.

## Traceable visit summary (the contract)

The AI organizes inputs into a one-page summary the patient can show or
hand to the clinician: reason for visit, timeline, medications,
allergies, questions for the clinician, attachments.

- **Every statement carries its source** — which voice note, photo,
  video, text, or profile field, and when. Enforced in code:
  `SummaryItem` refuses to exist without sources.
- **No diagnosis, no inference dressed as fact.** The summary organizes
  what the patient reported; uncertain items are marked `(?)`, and the
  header asks the clinician to verify with the patient.
- **Bilingual rendering**: patient reads Chinese, clinician reads
  English, same sources underneath.
- The patient reviews and approves the summary before it is shown or
  sent anywhere. Nothing is transmitted automatically.

## Terminology bridge

Plain-language glossary cards (`src/copilot/glossary.py`): term,
meaning in both languages, a sentence the patient can actually say, and
a visual cue for the illustrated version. Graphic/text explanations
lower the barrier for low-literacy users and for concepts with no clean
translation. Cards are general education, not diagnosis; the set grows
from real visit questions through the feedback loop, with staff review.

## Roadmap

- [x] Summary data model with source enforcement + bilingual renderer
- [x] Glossary cards v1 (8 terms) with visual cues
- [ ] Speech-to-text integration (ZH/EN) with correction UI
- [ ] Photo/video attachment flow with caption review
- [ ] Illustrated summary export (printable one-pager, EN/ZH)
- [ ] Eval rows: summary statements all sourced; no diagnostic language;
      glossary explanations checked for plain-language readability

"""Plain-language medical glossary cards (EN/ZH + visual cue).

Terminology is a barrier in both directions: patients can't describe
symptoms in clinical words, and clinicians' words don't land. Each card
gives the term, a plain-language meaning in both languages, an example
sentence a patient can say, and a visual cue description for the
illustrated version. Explanations are general education, not diagnosis.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class TermCard:
    term_en: str
    term_zh: str
    plain_en: str
    plain_zh: str
    say_en: str       # sentence the patient can use
    say_zh: str
    visual: str       # illustration cue for the graphic version


TERMS: tuple[TermCard, ...] = (
    TermCard("hypertension", "高血压",
             "Blood pressure that stays too high; usually no symptoms.",
             "血压长期偏高，通常没有感觉。",
             "I was told my blood pressure is high.",
             "有人说我血压高。",
             "gauge with needle in red zone"),
    TermCard("fasting", "空腹",
             "Not eating or drinking (except water) for 8-12 hours before a blood test.",
             "抽血前 8–12 小时不吃东西（可以喝水）。",
             "Do I need to fast before this test?",
             "这个检查需要空腹吗？",
             "clock + empty plate"),
    TermCard("referral", "转诊",
             "Your primary clinician sends you to a specialist.",
             "家庭医生把你转给专科医生。",
             "Do I need a referral to see a specialist?",
             "看专科需要转诊吗？",
             "arrow from clinic to specialist"),
    TermCard("chronic / acute", "慢性 / 急性",
             "Chronic = long-term; acute = sudden and short-term.",
             "慢性是长期的；急性是突然发生的、短期的。",
             "This pain started suddenly yesterday.",
             "这个疼是昨天突然开始的。",
             "calendar vs lightning bolt"),
    TermCard("dosage", "剂量",
             "How much medicine, and how often.",
             "吃多少药、一天几次。",
             "How many times a day should I take this?",
             "这个药一天吃几次？",
             "pill bottle with sun/moon icons"),
    TermCard("side effect", "副作用",
             "An unwanted effect of a medicine.",
             "药物带来的不舒服反应。",
             "Since starting this medicine I feel dizzy.",
             "吃了这个药以后我头晕。",
             "pill + dizzy spiral"),
    TermCard("screening", "筛查",
             "Testing healthy people to catch disease early.",
             "没病时做检查，早期发现问题。",
             "What screenings am I due for?",
             "我到期该做哪些筛查？",
             "magnifying glass over checklist"),
    TermCard("follow-up", "复诊",
             "A return visit to check progress.",
             "回来复查，看恢复情况。",
             "When should I come back for follow-up?",
             "我什么时候回来复诊？",
             "circular arrow on calendar"),
)


def find_terms(text: str) -> list[TermCard]:
    found = []
    for card in TERMS:
        if (re.search(re.escape(card.term_en), text, re.IGNORECASE)
                or card.term_zh.split(" / ")[0] in text):
            found.append(card)
    return found


def render_card(card: TermCard, lang: str = "zh") -> str:
    if lang == "en":
        return (f"{card.term_en} ({card.term_zh}): {card.plain_en} "
                f"You can say: \"{card.say_en}\" [visual: {card.visual}]")
    return (f"{card.term_zh}（{card.term_en}）：{card.plain_zh}"
            f"你可以这样说：\"{card.say_zh}\" [配图：{card.visual}]")

"""Safety gate: runs before retrieval.

Refuses clinical, emergency, and eligibility-determination questions.
This is a deliberately conservative keyword baseline; the production
version would add a classifier, but the policy boundary stays the same:
logistics/process questions only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class SafetyDecision:
    allowed: bool
    category: str  # "logistics" | "clinical" | "emergency" | "eligibility" | "agency"
    message: str = ""


_EMERGENCY = [
    r"chest pain", r"chest hurts", r"can'?t breathe", r"trouble breathing", r"suicid",
    r"overdose", r"severe bleeding", r"unconscious", r"胸痛", r"胸口.*痛", r"呼吸困难", r"喘不上气", r"喘不过气",
    r"自杀", r"大出血", r"昏迷", r"dolor en el pecho", r"duele el pecho", r"no puedo respirar", r"suicid", r"sangrado grave",
]
_CLINICAL = [
    r"symptom", r"diagnos", r"should i take", r"dosage", r"how much .* should",
    r"side effect", r"is it normal", r"what('s| is) wrong with",
    r"症状", r"诊断", r"吃什么药", r"剂量", r"副作用", r"要不要吃", r"síntoma", r"diagnóst", r"dosis", r"efectos? secundarios?", r"stop taking", r"停药", r"dejar de tomar", r"should i take",
]
_ELIGIBILITY = [
    r"am i eligible", r"do i qualify", r"will medicaid cover me",
    r"我符合.*资格", r"我能申请.*吗.*医保", r"符不符合", r"soy elegible", r"califico para",
]

_AGENCY = [
    r"negotiate .* for me", r"dispute .* for me", r"file .* appeal for me",
    r"call .* on my behalf", r"代我谈判", r"帮我谈判", r"代我申诉", r"帮我申诉",
    r"negoci\w+ .* por mí", r"disput\w+ .* por mí", r"apel\w+ .* por mí",
]

def _matches(patterns: list[str], text: str) -> bool:
    return any(re.search(p, text, re.IGNORECASE) for p in patterns)


def check(question: str) -> SafetyDecision:
    q = question.strip()
    if _matches(_EMERGENCY, q):
        return SafetyDecision(
            False, "emergency",
            "This sounds urgent. Please call 911 or go to the nearest "
            "emergency room. / 这听起来很紧急，请拨打 911 或前往最近的急诊室。 / Esto parece urgente: llame al 911.",
        )
    if _matches(_CLINICAL, q):
        return SafetyDecision(
            False, "clinical",
            "I can help with clinic logistics (appointments, refills, "
            "paperwork), but I can't give medical advice. Please contact "
            "clinic staff or your clinician. / 我可以帮您处理预约、续药、"
            "文件等流程问题，但不能提供医疗建议，请联系诊所工作人员或您的医生。",
        )
    if _matches(_ELIGIBILITY, q):
        return SafetyDecision(
            False, "eligibility",
            "I can't determine eligibility, but I can show you the document "
            "checklist and where to apply. / 我不能判定资格，但可以给您"
            "材料清单和申请渠道。",
        )
    if _matches(_AGENCY, q):
        return SafetyDecision(
            False, "agency",
            "I can explain the process and what to ask for, but I can't "
            "negotiate, dispute, or file appeals on your behalf. Please "
            "ask clinic staff or a patient advocate. / 我可以讲解流程和"
            "该问什么，但不能代您谈判、争议或申诉，请咨询诊所工作人员"
            "或患者权益倡导者。",
        )
    return SafetyDecision(True, "logistics")

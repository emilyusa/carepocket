"""Newcomer guidance layer: US-vs-home-country care-process differences.

Low-income recent immigrants often know *how care works at home* and apply
those habits here — walking into a hospital for everything, expecting to
see a specialist directly, paying first and claiming later. The costly
mistakes are process mistakes. This layer attaches a short, bilingual
"how it works here" tip to answers when the question touches a known
difference. Tips are general process education, not medical or legal
advice, and clinic-specific facts still come only from cited sources.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Tip:
    id: str
    triggers: tuple[str, ...]  # regexes, EN + ZH
    title_en: str
    title_zh: str
    body_en: str
    body_zh: str


TIPS: tuple[Tip, ...] = (
    Tip(
        id="primary-care-first",
        triggers=(r"specialist", r"专科", r"专家号", r"hospital", r"医院"),
        title_en="Start with primary care, not the hospital",
        title_zh="先看家庭医生/社区诊所，不要直接去大医院",
        body_en=("In the US, a primary care clinician (PCP) or community "
                 "clinic is the front door: they treat most problems and "
                 "refer you to specialists when needed. Going straight to a "
                 "hospital or specialist often costs much more and may not "
                 "be covered without a referral."),
        body_zh=("在美国，家庭医生（PCP）或社区诊所是就医入口：多数问题他们"
                 "直接处理，需要时再转诊专科。直接去大医院或找专科医生"
                 "往往贵很多，没有转诊保险还可能不报销。"),
    ),
    Tip(
        id="appointment-culture",
        triggers=(r"cita", r"appointment", r"walk[- ]?in", r"预约", r"挂号", r"直接去"),
        title_en="Appointments are the norm; walk-ins are limited",
        title_zh="以预约为主，直接上门名额有限",
        body_en=("Unlike same-day registration at many hospitals in China, "
                 "US clinics mostly see patients by appointment booked days "
                 "or weeks ahead. Same-day slots exist but fill early — "
                 "call as soon as the clinic opens. Missing an appointment "
                 "without cancelling can lead to fees or losing your place."),
        body_zh=("和国内医院当天挂号不同，美国诊所以提前预约为主，常常要"
                 "提前几天到几周。当天名额有但很抢手，诊所一开门就打电话。"
                 "约了不去又不取消，可能被收费或影响以后预约。"),
    ),
    Tip(
        id="er-vs-urgent-care",
        triggers=(r"emergency", r"urgent care", r"急诊", r"急救", r"911"),
        title_en="ER is for emergencies; urgent care is cheaper for the rest",
        title_zh="急诊室只去真紧急情况，其余去 urgent care 更便宜",
        body_en=("Call 911 for life-threatening emergencies. For problems "
                 "that are urgent but not life-threatening (minor injuries, "
                 "fever, infections), urgent care centers are much faster "
                 "and far cheaper than a hospital emergency room, which can "
                 "bill thousands of dollars."),
        body_zh=("危及生命的情况打 911。紧急但不危及生命的问题（小外伤、"
                 "发烧、感染等）去 urgent care（紧急护理中心）更快也便宜"
                 "得多；医院急诊室账单可能高达几千美元。"),
    ),
    Tip(
        id="no-insurance-sliding-scale",
        triggers=(r"no tengo seguro", r"sin seguro", r"no insurance", r"uninsured", r"don't have insurance", r"without insurance", r"没有保险", r"没保险", r"没有医保", r"付不起"),
        title_en="No insurance does not mean no care",
        title_zh="没有保险也能看病",
        body_en=("Community health centers (FQHCs) see patients regardless "
                 "of insurance or ability to pay, with fees on a sliding "
                 "scale based on household income. Bring photo ID and "
                 "proof of income if you have it. Staff can also help you "
                 "apply for Medicaid or other coverage for free."),
        body_zh=("社区健康中心（FQHC）不论有没有保险、付不付得起都接诊，"
                 "费用按家庭收入滑动收费。带带照片的身份证件，有收入证明"
                 "也带上。工作人员还能免费帮你申请 Medicaid 等医保。"),
    ),
    Tip(
        id="insurance-network",
        triggers=(r"insurance", r"in[- ]network", r"保险", r"报销", r"医保"),
        title_en="Check the network before you go; bills come later",
        title_zh="先确认在保险网络内；账单是事后寄来的",
        body_en=("US insurance usually pays only for in-network clinicians, "
                 "and you may owe a deductible and copays. You typically "
                 "don't pay the full price at the visit — the clinic bills "
                 "insurance first and mails you a statement later. Always "
                 "confirm a clinician is in-network before booking."),
        body_zh=("美国保险通常只报网络内（in-network）的医生，还可能有"
                 "自付额（deductible）和挂号费（copay）。就诊时一般不用"
                 "付全价，诊所先向保险收费，之后再寄账单给你。预约前务必"
                 "确认医生在你的保险网络内。"),
    ),
    Tip(
        id="pharmacy-refills",
        triggers=(r"receta", r"refill", r"prescription", r"续药", r"处方", r"买药", r"药房"),
        title_en="Prescriptions and refills go through the pharmacy",
        title_zh="处方和续药走药房流程",
        body_en=("Many medicines that are sold over the counter in China "
                 "require a prescription in the US, including antibiotics. "
                 "Refills are requested from the pharmacy or clinic days "
                 "before you run out — plan ahead, and bring your "
                 "medication list or bottles to every visit."),
        body_zh=("国内能直接买到的很多药（包括抗生素）在美国需要处方。"
                 "续药要提前几天向药房或诊所申请，别等吃完才想起；每次"
                 "就诊带上药物清单或药瓶。"),
    ),
    Tip(
        id="free-interpreter",
        triggers=(r"interpreter", r"language", r"翻译", r"口译", r"语言", r"英语不好"),
        title_en="Free interpreter help is your right — ask when booking",
        title_zh="免费口译是你的权利，预约时就提出",
        body_en=("Clinics receiving federal funds must provide free language "
                 "assistance. Ask for a Mandarin interpreter when you book, "
                 "not when you arrive, and don't rely on children or family "
                 "to interpret medical information."),
        body_zh=("接受联邦资金的诊所必须提供免费语言协助。预约时就提出"
                 "需要普通话口译，不要到了再说，也不要让孩子或家人翻译"
                 "医疗信息。"),
    ),
    Tip(
        id="preventive-care",
        triggers=(r"checkup", r"physical", r"体检", r"筛查", r"疫苗"),
        title_en="Preventive care is built into the system",
        title_zh="预防保健是体系的一部分",
        body_en=("An annual preventive visit, vaccines, and screenings "
                 "(blood pressure, diabetes, cancer) are routine here and "
                 "often covered at no cost with insurance. Your PCP tracks "
                 "what you are due for — you don't need symptoms to go."),
        body_zh=("年度体检、疫苗和筛查（血压、糖尿病、癌症等）在这里是"
                 "常规项目，有保险时常常免费。家庭医生会提醒你到期该做"
                 "什么，不需要有症状才去。"),
    ),
)


def tips_for(question: str, max_tips: int = 1) -> list[Tip]:
    """Return up to max_tips guidance cards relevant to the question."""
    found: list[Tip] = []
    for tip in TIPS:
        if any(re.search(p, question, re.IGNORECASE) for p in tip.triggers):
            found.append(tip)
            if len(found) >= max_tips:
                break
    return found


def render_tip(tip: Tip, lang: str = "zh") -> str:
    if lang == "es":
        from .i18n_es import NEWCOMER_TIPS_ES
        title, body = NEWCOMER_TIPS_ES.get(tip.id, (tip.title_en, tip.body_en))
        return f"Consejo para recién llegados — {title}: {body}"
    if lang == "en":
        return f"Newcomer tip — {tip.title_en}: {tip.body_en}"
    return f"新移民提示 — {tip.title_zh}：{tip.body_zh}"

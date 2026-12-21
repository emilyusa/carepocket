"""Cost guidance layer: price questions get money-saving process advice.

Low-income patients are price-sensitive, and US healthcare prices are
negotiable in ways newcomers rarely know: cash prices, financial
assistance (charity care), sliding scales, 340B pharmacy pricing,
good-faith estimates, itemized-bill review, and payment plans. Hospital
price-transparency rules already require machine-readable price files;
pending federal legislation would write those duties into statute
(see docs/pricing-guide.md). This layer attaches one bilingual cost tip
to price-related answers. Tips are general information, not financial
or legal advice; specific prices must come from cited sources.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class CostTip:
    id: str
    triggers: tuple[str, ...]
    title_en: str
    title_zh: str
    body_en: str
    body_zh: str


COST_TIPS: tuple[CostTip, ...] = (
    CostTip(
        id="financial-assistance",
        triggers=(r"no puedo pagar", r"factura", r"can'?t afford", r"too expensive", r"bill", r"付不起", r"太贵", r"账单", r"欠费"),
        title_en="Ask about financial assistance before you pay",
        title_zh="付钱之前先问财务援助",
        body_en=("Nonprofit hospitals must have financial assistance "
                 "(charity care) policies that can reduce or erase bills "
                 "based on income — but you usually have to apply. Ask "
                 "for the financial assistance application and an itemized "
                 "bill, and don't put medical bills on a credit card "
                 "before checking your options."),
        body_zh=("非营利医院必须有财务援助（charity care）政策，可按收入"
                 "减免甚至全免账单，但通常要主动申请。先要财务援助申请表"
                 "和明细账单，确认选项之前不要刷信用卡付医疗账单。"),
    ),
    CostTip(
        id="cash-price-and-estimate",
        triggers=(r"cuánto cuesta", r"cuanto cuesta", r"how much", r"cost", r"price", r"多少钱", r"费用", r"价格", r"收费"),
        title_en="Ask the cash price and get a good-faith estimate",
        title_zh="问现金价，并要求预估费用",
        body_en=("Hospitals must publish prices, including discounted cash "
                 "prices, and uninsured/self-pay patients can request a "
                 "good-faith estimate before scheduled care. The cash "
                 "price is often far below the billed charge — always ask "
                 "before the visit, and compare the same service across "
                 "facilities when you can plan ahead."),
        body_zh=("医院必须公布价格，包括折扣现金价；无保险/自费患者在"
                 "预约就诊前可以要求 good-faith estimate（预估费用）。"
                 "现金价常常远低于账单价，就诊前一定要问；能提前计划的"
                 "项目，可以比较不同机构的价格。"),
    ),
    CostTip(
        id="pharmacy-savings",
        triggers=(r"prescription.*(cost|price|expensive)", r"药.*(贵|多少钱|费用)", r"340b", r"discount.*drug"),
        title_en="Ask about 340B and discount pharmacy pricing",
        title_zh="问 340B 和折扣药价",
        body_en=("Community health centers and many safety-net hospitals "
                 "participate in the federal 340B program, which can make "
                 "prescription drugs much cheaper for their patients. "
                 "Generic versions and $4-list programs can also cut "
                 "costs — ask the pharmacy before paying full price."),
        body_zh=("社区健康中心和许多安全网医院参加联邦 340B 项目，其患者"
                 "的处方药价可以便宜很多。仿制药和 $4 药单项目也能省钱，"
                 "付全价之前先问药房。"),
    ),
    CostTip(
        id="payment-plan",
        triggers=(r"payment plan", r"installment", r"分期", r"慢慢还", r"还不起"),
        title_en="Payment plans are usually interest-free — ask",
        title_zh="分期付款通常免息，主动问",
        body_en=("Hospitals and clinics commonly offer interest-free "
                 "payment plans. Agreeing a plan you can afford protects "
                 "you better than ignoring the bill, which can go to "
                 "collections. Get the plan terms in writing."),
        body_zh=("医院和诊所通常提供免息分期。谈一个付得起的分期方案，"
                 "比不理账单（可能被催收）更能保护你。分期条款要拿到"
                 "书面确认。"),
    ),
)


def cost_tips_for(question: str, max_tips: int = 1) -> list[CostTip]:
    found: list[CostTip] = []
    for tip in COST_TIPS:
        if any(re.search(p, question, re.IGNORECASE) for p in tip.triggers):
            found.append(tip)
            if len(found) >= max_tips:
                break
    return found


def render_cost_tip(tip: CostTip, lang: str = "zh") -> str:
    if lang == "es":
        from .i18n_es import COST_TIPS_ES
        title, body = COST_TIPS_ES.get(tip.id, (tip.title_en, tip.body_en))
        return f"Consejo de costos — {title}: {body}"
    if lang == "en":
        return f"Cost tip — {tip.title_en}: {tip.body_en}"
    return f"费用提示 — {tip.title_zh}：{tip.body_zh}"

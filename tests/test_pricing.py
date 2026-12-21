import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from copilot.pricing import cost_tips_for, render_cost_tip  # noqa: E402


def test_price_question_gets_cash_price_tip():
    tips = cost_tips_for("How much does a visit cost?")
    assert tips and tips[0].id == "cash-price-and-estimate"


def test_unaffordable_bill_gets_financial_assistance_tip():
    tips = cost_tips_for("这个账单太贵了，我付不起")
    assert tips and tips[0].id == "financial-assistance"


def test_non_price_question_gets_no_tip():
    assert cost_tips_for("What are your Saturday hours?") == []


def test_render_bilingual():
    tip = cost_tips_for("多少钱")[0]
    assert "费用提示" in render_cost_tip(tip, "zh")
    assert "Cost tip" in render_cost_tip(tip, "en")

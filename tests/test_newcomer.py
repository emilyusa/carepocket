import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from copilot.newcomer import render_tip, tips_for  # noqa: E402


def test_specialist_question_gets_primary_care_tip():
    tips = tips_for("我想直接挂专科专家号")
    assert tips and tips[0].id == "primary-care-first"


def test_uninsured_question_gets_sliding_scale_tip():
    tips = tips_for("I have no insurance, can I be seen?")
    assert any(t.id == "no-insurance-sliding-scale" for t in tips)


def test_unrelated_question_gets_no_tip():
    assert tips_for("What are your Saturday hours?") == []


def test_render_bilingual():
    tip = tips_for("处方续药怎么申请")[0]
    assert "新移民提示" in render_tip(tip, "zh")
    assert "Newcomer tip" in render_tip(tip, "en")

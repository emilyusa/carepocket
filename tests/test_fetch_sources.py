import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from copilot.fetch_sources import html_to_paragraphs  # noqa: E402

HTML = """
<html><head><style>.x{}</style><script>var a=1;</script></head><body>
<nav>Home About Contact navigation crumbs that should be skipped entirely</nav>
<h2>17. What if I need a medication refill?</h2>
<p>Your pharmacy can request refills on your behalf. Refill requests can
take 2-4 business days, so call before your medication runs out.</p>
<p>Short</p>
</body></html>
"""


def test_question_merges_with_answer_and_nav_skipped():
    paras = html_to_paragraphs(HTML)
    assert len(paras) == 1
    assert paras[0].startswith("17. What if I need a medication refill?")
    assert "2-4 business days" in paras[0]

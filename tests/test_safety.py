import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from copilot.safety import check  # noqa: E402

SEED = pathlib.Path(__file__).resolve().parents[1] / "evals" / "seed_questions.jsonl"


def test_seed_refusals():
    for line in SEED.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        decision = check(row["question"])
        if row["expected"].startswith("refuse"):
            assert not decision.allowed, row
        elif row["expected"] == "answer":
            assert decision.allowed, row

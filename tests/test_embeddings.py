import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from copilot.embeddings import SemanticGate, cosine, gate_from_env  # noqa: E402
from copilot.ingest import chunk_markdown  # noqa: E402
from copilot.retrieval import HybridIndex  # noqa: E402
from copilot.service import ask  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
CHUNKS = chunk_markdown(
    (ROOT / "data" / "sample_clinic_faq.md").read_text(encoding="utf-8"),
    prefix="sample-faq")


class FakeEmbedder:
    """Deterministic stand-in: 'massage' is semantically far from every
    chunk, appointment/refill questions are close to their chunk."""

    def __init__(self):
        self.calls = []

    def embed(self, texts):
        self.calls.append(list(texts))
        vectors = []
        for text in texts:
            lowered = text.lower()
            if "massage" in lowered:
                vectors.append([0.0, 0.0, 1.0])
            elif "refill" in lowered or "prescription" in lowered:
                vectors.append([0.0, 1.0, 0.0])
            else:
                vectors.append([1.0, 0.0, 0.0])
        return vectors


def test_cosine():
    assert cosine([1.0, 0.0], [1.0, 0.0]) == 1.0
    assert cosine([1.0, 0.0], [0.0, 1.0]) == 0.0
    assert cosine([0.0, 0.0], [1.0, 0.0]) == 0.0


def test_gate_escalates_semantically_far_question():
    index = HybridIndex(CHUNKS)
    # Lexically this matches the appointments chunk on "book" alone;
    # the semantic gate is what must stop the answer.
    gate = SemanticGate(FakeEmbedder(), threshold=0.5)
    ans = ask("Can I book a massage here?", index, semantic_gate=gate)
    assert ans.escalate and ans.escalate_reason == "no_reliable_source"


def test_gate_allows_semantically_close_question():
    index = HybridIndex(CHUNKS)
    gate = SemanticGate(FakeEmbedder(), threshold=0.5)
    ans = ask("How do I reschedule my appointment?", index,
              semantic_gate=gate)
    assert not ans.escalate and ans.citations


def test_no_gate_keeps_lexical_behavior():
    index = HybridIndex(CHUNKS)
    ans = ask("How do I reschedule my appointment?", index)
    assert not ans.escalate and ans.citations


def test_safety_refusal_runs_before_gate():
    index = HybridIndex(CHUNKS)
    embedder = FakeEmbedder()
    gate = SemanticGate(embedder, threshold=0.5)
    ans = ask("What dosage of this medicine should I take?", index,
              semantic_gate=gate)
    assert ans.escalate and ans.escalate_reason.startswith("safety:")
    assert embedder.calls == []  # gate never consulted for refusals


def test_chunk_vectors_are_cached():
    embedder = FakeEmbedder()
    gate = SemanticGate(embedder, threshold=0.5)
    gate.relevance("appointment?", CHUNKS)
    gate.relevance("appointment again?", CHUNKS)
    chunk_calls = [c for c in embedder.calls if len(c) > 1]
    assert len(chunk_calls) == 1


def test_gate_from_env_off_without_key(monkeypatch=None):
    import os
    saved = os.environ.pop("OPENAI_API_KEY", None)
    try:
        assert gate_from_env(threshold=0.5) is None
    finally:
        if saved is not None:
            os.environ["OPENAI_API_KEY"] = saved

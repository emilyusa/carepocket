import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "src"))
from copilot.llm import MockProvider, grounded_answer, validate_citations
from copilot.retrieval import Chunk
from copilot.service import ask
from copilot.retrieval import BM25Index

CHUNKS = [Chunk(id="faq#1", text="Patients without insurance are welcome; fees slide by income."),
          Chunk(id="faq#2", text="Bring a photo ID.")]

def test_validate_citations():
    assert validate_citations("Patients without insurance are welcome [1].", CHUNKS)
    assert not validate_citations("No citations here.", CHUNKS)
    assert not validate_citations("Invented source [9].", CHUNKS)

def test_unsupported_citation_rejected():
    # Citation exists but does not support the claim.
    assert not validate_citations("Free dental surgery every Friday [1].", CHUNKS)

def test_uncited_sentence_rejected():
    assert not validate_citations(
        "Patients without insurance are welcome [1]. Bring cash.", CHUNKS)

def test_invented_number_rejected():
    assert not validate_citations(
        "Patients without insurance pay $25 [1].", CHUNKS)

def test_grounded_answer_accepts_cited():
    out = grounded_answer("No insurance?", CHUNKS, MockProvider())
    assert out and "[1]" in out

def test_insufficient_and_uncited_rejected():
    assert grounded_answer("?", CHUNKS, MockProvider("INSUFFICIENT")) is None
    assert grounded_answer("?", CHUNKS, MockProvider("Trust me.")) is None
    assert grounded_answer("?", CHUNKS, MockProvider("Made up [7].")) is None

def test_service_uses_llm_and_falls_back():
    from copilot.ingest import chunk_markdown
    faq = (pathlib.Path(__file__).parent.parent / "data" / "sample_clinic_faq.md").read_text()
    index = BM25Index(chunk_markdown(faq))
    ok = ask("I have no insurance, can I be seen?", index, provider=MockProvider())
    assert "[1]" in ok.text and ok.citations
    bad = ask("I have no insurance, can I be seen?", index,
              provider=MockProvider("Uncited claim."))
    assert "Uncited" not in bad.text  # extractive fallback, never raw model output

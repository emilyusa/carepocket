import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from copilot.retrieval import BM25Index, Chunk  # noqa: E402

CHUNKS = [
    Chunk("c1", "Patients without insurance are welcome. Sliding scale fees based on income."),
    Chunk("c2", "Request prescription refills at least 3 business days before you run out."),
    Chunk("c3", "To reschedule an appointment, call at least 24 hours ahead. Interpreter services are free."),
]


def test_refill_query_ranks_refill_chunk_first():
    index = BM25Index(CHUNKS)
    results = index.search("how do I request a prescription refill")
    assert results and results[0][0].id == "c2"


def test_no_match_returns_empty():
    index = BM25Index(CHUNKS)
    assert index.search("dental implants pricing") == []

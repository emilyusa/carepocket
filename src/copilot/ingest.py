"""Ingestion v0: markdown FAQ -> chunks with source metadata.

Each `## Heading` section becomes one chunk. Real clinic pages will be
fetched, cleaned, and chunked the same way, keeping source URL + date.
"""
from __future__ import annotations

import re

from .retrieval import Chunk


def chunk_markdown(text: str, source_url: str = "", fetched_date: str = "",
                   prefix: str = "doc", clinic: str = "") -> list[Chunk]:
    sections = re.split(r"\n##\s+", text)
    chunks: list[Chunk] = []
    for i, section in enumerate(sections):
        body = section.strip()
        # Drop the top-level title block and synthetic-data banners.
        if not body or body.startswith("# ") or "SYNTHETIC" in body.split("\n")[0]:
            if "\n" in body and not body.startswith("# "):
                pass
            else:
                continue
        heading = body.split("\n")[0].strip().lstrip("#").strip()
        context = " ".join(x for x in [clinic, heading] if x)
        chunks.append(Chunk(
            id=f"{prefix}-{i}",
            text=body,
            source_url=source_url,
            fetched_date=fetched_date, clinic=clinic, context=context,
        ))
    return chunks


def load_chunks_jsonl(path) -> list[Chunk]:
    """Load chunks written by fetch_sources (data/cache/chunks.jsonl)."""
    import json
    import pathlib

    chunks: list[Chunk] = []
    for line in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        chunks.append(Chunk(
            id=row["id"], text=row["text"],
            source_url=row.get("source_url", ""),
            fetched_date=row.get("fetched_date", ""),
            clinic=row.get("clinic", row.get("source_name", "")),
            context=row.get("context", row.get("source_name", "")),
        ))
    return chunks

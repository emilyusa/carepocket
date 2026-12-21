"""Ingestion v0: markdown FAQ -> chunks with source metadata.

Each `## Heading` section becomes one chunk. Real clinic pages will be
fetched, cleaned, and chunked the same way, keeping source URL + date.
"""
from __future__ import annotations

import re

from .retrieval import Chunk


def chunk_markdown(text: str, source_url: str = "", fetched_date: str = "",
                   prefix: str = "doc") -> list[Chunk]:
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
        chunks.append(Chunk(
            id=f"{prefix}-{i}",
            text=body,
            source_url=source_url,
            fetched_date=fetched_date,
        ))
    return chunks

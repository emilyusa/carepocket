"""Fetch public clinic FAQ pages and chunk them into data/cache/chunks.jsonl.

Fetched page text is cached locally only (gitignored): the repo ships the
source list and this pipeline, not copies of other organizations' pages.
Each chunk keeps its source URL and fetch date for citations/freshness.
Usage: python3 -m copilot.fetch_sources   (with PYTHONPATH=src)
"""
from __future__ import annotations

import datetime
import json
import pathlib
import re
import urllib.request
from html.parser import HTMLParser

ROOT = pathlib.Path(__file__).resolve().parents[2]
SOURCES = ROOT / "data" / "sources.json"
CACHE = ROOT / "data" / "cache" / "chunks.jsonl"
USER_AGENT = "health-access-copilot/0.1 (public FAQ ingestion; contact via GitHub repo)"


class _TextExtractor(HTMLParser):
    SKIP = {"script", "style", "nav", "header", "footer", "noscript", "svg"}
    BLOCK = {"p", "li", "h1", "h2", "h3", "h4", "div", "br", "tr"}

    def __init__(self) -> None:
        super().__init__()
        self._skip_depth = 0
        self.parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self._skip_depth += 1
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self._skip_depth:
            self._skip_depth -= 1

    def handle_data(self, data):
        if not self._skip_depth and data.strip():
            self.parts.append(re.sub(r"\s+", " ", data).strip())


def html_to_paragraphs(html: str) -> list[str]:
    parser = _TextExtractor()
    parser.feed(html)
    text = " ".join(parser.parts)
    paragraphs = [re.sub(r"\s+", " ", p).strip() for p in text.split("\n")]
    # Merge question headings with the answer paragraph that follows,
    # so a chunk never contains a bare question with no answer.
    merged: list[str] = []
    for p in paragraphs:
        if merged and (merged[-1].rstrip().endswith("?")
                       or re.match(r"^\d+\.\s", merged[-1]) and len(merged[-1]) < 90):
            merged[-1] = merged[-1] + " " + p
        else:
            merged.append(p)
    # Keep substantive paragraphs; drop nav crumbs and duplicates.
    seen: set[str] = set()
    out: list[str] = []
    for p in merged:
        if len(p) >= 40 and p not in seen:
            seen.add(p)
            out.append(p)
    return out


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:
        charset = resp.headers.get_content_charset() or "utf-8"
        return resp.read().decode(charset, errors="replace")


def main() -> int:
    sources = json.loads(SOURCES.read_text(encoding="utf-8"))
    today = datetime.date.today().isoformat()
    rows: list[dict] = []
    for src in sources:
        html = fetch(src["url"])
        paragraphs = html_to_paragraphs(html)
        for i, text in enumerate(paragraphs):
            rows.append({
                "id": f"{src['id']}-{i}",
                "text": text,
                "source_url": src["url"],
                "source_name": src["name"], "clinic": src["name"],
                "fetched_date": today,
            })
        print(f"{src['id']}: {len(paragraphs)} chunks from {src['url']}")
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {len(rows)} chunks to {CACHE.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

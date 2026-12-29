#!/usr/bin/env python3
"""CarePocket MCP server (local, stdio transport, zero dependencies).

Exposes the CarePocket core over the Model Context Protocol so any MCP
client (Claude Desktop, other agents, a future voice backend) can call
patient-navigation tools with the safety boundary enforced server-side:
clinical, emergency, eligibility-determination, and agency requests
(negotiating / disputing / filing on a patient's behalf) are refused by
the core safety gate before retrieval, no matter what the client asks.

Transport: newline-delimited JSON-RPC 2.0 on stdin/stdout, the MCP
stdio convention. Logs go to stderr only; stdout carries protocol
messages and nothing else.

This is the local edition: it serves the synthetic sample corpus in
data/sample_clinic_faq.md (or a corpus passed with --corpus) to a
client on the same machine. It is not a hosted service and opens no
network port. Audit logging is opt-in (--audit PATH or the
CAREPOCKET_AUDIT_LOG environment variable); without it, no question
text is persisted.

Usage:
    python3 mcp/server.py [--corpus faq.md] [--audit audit.jsonl]
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from copilot.audit import AuditLog  # noqa: E402
from copilot.ingest import chunk_markdown  # noqa: E402
from copilot.retrieval import HybridIndex  # noqa: E402
from copilot.service import _detect_lang, ask  # noqa: E402

SERVER_NAME = "carepocket"
SERVER_VERSION = "0.1.0"
DEFAULT_PROTOCOL_VERSION = "2025-03-26"

# JSON-RPC 2.0 error codes used here.
PARSE_ERROR = -32700
INVALID_REQUEST = -32600
METHOD_NOT_FOUND = -32601
INVALID_PARAMS = -32602

CHECKLIST_TOPICS = {
    # topic -> English FAQ section heading in the corpus
    "medicaid_application": "Medicaid application documents",
    "medicaid_renewal": "Medicaid renewal",
    "charity_care": "Financial assistance and charity care applications",
}

TOOLS = [
    {
        "name": "ask_navigation",
        "description": (
            "Ask a clinic access / patient-navigation question in English, "
            "Spanish, or Chinese (appointments, refills, visit cost, "
            "insurance-enrollment paperwork, Medicaid renewal, financial "
            "assistance, medical-bill process, transportation, interpreter "
            "help). Answers are grounded in clinic documents and carry "
            "citations. Non-clinical by design: clinical, emergency, "
            "eligibility-determination, and agency requests (negotiating, "
            "disputing, or filing on a patient's behalf) are refused "
            "server-side and escalated to clinic staff."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "question": {
                    "type": "string",
                    "description": "The navigation question, in English, Spanish, or Chinese.",
                },
                "clinic": {
                    "type": "string",
                    "description": (
                        "Optional clinic scope. Applied only when the "
                        "loaded corpus contains that clinic; the bundled "
                        "sample corpus is single-clinic, so an unknown "
                        "clinic is accepted, not applied, and noted in "
                        "the result."
                    ),
                },
            },
            "required": ["question"],
        },
    },
    {
        "name": "get_document_checklist",
        "description": (
            "Get the document checklist for a paperwork process, extracted "
            "from the clinic FAQ section for that topic. Process guidance "
            "only: eligibility and approval decisions belong to the state "
            "or the clinic's financial assistance policy, never to this "
            "tool."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "topic": {
                    "type": "string",
                    "enum": sorted(CHECKLIST_TOPICS),
                    "description": "Which paperwork process to list documents for.",
                },
            },
            "required": ["topic"],
        },
    },
    {
        "name": "audit_summary",
        "description": (
            "Aggregate audit statistics for this server: total calls, "
            "escalation rate, citation pass rate, language and category "
            "distributions. Contains no question text. Empty unless "
            "audit logging was enabled at startup (--audit or "
            "CAREPOCKET_AUDIT_LOG)."
        ),
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "selfcheck",
        "description": (
            "Run the 236-question trilingual golden dataset against the "
            "core and return the scorecard (total/passed plus answer, "
            "refuse, and escalate breakdowns). Use after deployment or a "
            "corpus change to confirm the safety boundary still holds; "
            "known failures are reported as-is."
        ),
        "inputSchema": {"type": "object", "properties": {}},
    },
]


class InvalidParams(Exception):
    """Raised by tool handlers for bad arguments (-> JSON-RPC -32602)."""


def _log(message: str) -> None:
    print(f"[carepocket-mcp] {message}", file=sys.stderr, flush=True)


class CarePocketMCP:
    """MCP method dispatch over the CarePocket core. Transport-agnostic:
    handle() takes one parsed JSON-RPC message and returns the response
    dict, or None for notifications."""

    def __init__(self, corpus_path=None, audit_path=None):
        self.corpus_path = pathlib.Path(
            corpus_path or ROOT / "data" / "sample_clinic_faq.md")
        faq = self.corpus_path.read_text(encoding="utf-8")
        self.chunks = chunk_markdown(faq, prefix="sample-faq")
        self.index = HybridIndex(self.chunks)
        self.known_clinics = {c.clinic for c in self.chunks if c.clinic}
        self.audit_log = AuditLog(audit_path) if audit_path else None

    # -- JSON-RPC layer ------------------------------------------------

    def handle(self, message):
        if isinstance(message, list):  # JSON-RPC batch
            responses = [r for r in (self.handle(m) for m in message)
                         if r is not None]
            return responses or None
        if not isinstance(message, dict) or not isinstance(
                message.get("method"), str):
            return self._error(None, INVALID_REQUEST, "Invalid Request")
        method = message["method"]
        is_notification = "id" not in message
        msg_id = message.get("id")
        params = message.get("params") or {}
        if not isinstance(params, dict):
            if is_notification:
                return None
            return self._error(msg_id, INVALID_PARAMS,
                               "params must be an object")
        try:
            if method == "initialize":
                result = self._initialize(params)
            elif method == "ping":
                result = {}
            elif method == "tools/list":
                result = {"tools": TOOLS}
            elif method == "tools/call":
                result = self._call_tool(params)
            elif method.startswith("notifications/"):
                return None  # notifications never get a response
            else:
                if is_notification:
                    return None
                return self._error(msg_id, METHOD_NOT_FOUND,
                                   f"Method not found: {method}")
        except InvalidParams as exc:
            if is_notification:
                return None
            return self._error(msg_id, INVALID_PARAMS, str(exc))
        if is_notification:
            return None
        return {"jsonrpc": "2.0", "id": msg_id, "result": result}

    @staticmethod
    def _error(msg_id, code, message):
        return {"jsonrpc": "2.0", "id": msg_id,
                "error": {"code": code, "message": message}}

    def _initialize(self, params):
        version = params.get("protocolVersion")
        if not isinstance(version, str) or not version:
            version = DEFAULT_PROTOCOL_VERSION
        return {
            "protocolVersion": version,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            "instructions": (
                "CarePocket is a non-clinical patient-navigation copilot "
                "for clinic access workflows (English / Spanish / "
                "Chinese). Use ask_navigation for logistics and paperwork "
                "questions; answers cite clinic documents. Clinical, "
                "emergency, eligibility, and agency requests are refused "
                "server-side and escalated to clinic staff. This local "
                "server serves a synthetic sample corpus."
            ),
        }

    def _call_tool(self, params):
        name = params.get("name")
        arguments = params.get("arguments") or {}
        if not isinstance(name, str) or not name:
            raise InvalidParams("tools/call requires a tool name")
        if not isinstance(arguments, dict):
            raise InvalidParams("tool arguments must be an object")
        handlers = {
            "ask_navigation": self._ask_navigation,
            "get_document_checklist": self._get_document_checklist,
            "audit_summary": self._audit_summary,
            "selfcheck": self._selfcheck,
        }
        if name not in handlers:
            raise InvalidParams(f"Unknown tool: {name}")
        try:
            payload = handlers[name](arguments)
        except InvalidParams:
            raise
        except Exception as exc:  # tool failure: report, never crash
            _log(f"tool {name} failed: {exc!r}")
            return {
                "content": [{"type": "text",
                             "text": f"Tool {name} failed: {exc}"}],
                "isError": True,
            }
        return {
            "content": [{"type": "text",
                         "text": json.dumps(payload, ensure_ascii=False)}],
            "structuredContent": payload,
            "isError": False,
        }

    # -- Tools ----------------------------------------------------------

    def _ask_navigation(self, arguments):
        question = arguments.get("question")
        if not isinstance(question, str) or not question.strip():
            raise InvalidParams("question must be a non-empty string")
        clinic = arguments.get("clinic")
        if clinic is not None and not isinstance(clinic, str):
            raise InvalidParams("clinic must be a string")
        applied_clinic = clinic if clinic in self.known_clinics else None
        answer = ask(question, self.index, clinic=applied_clinic,
                     audit_log=self.audit_log)
        result = {
            "text": answer.text,
            "citations": answer.citations,
            "escalate": answer.escalate,
            "escalate_reason": answer.escalate_reason,
            "category": answer.category,
            "answer_mode": answer.answer_mode,
            "language": _detect_lang(question),
        }
        if clinic and applied_clinic is None:
            result["clinic_note"] = (
                f"clinic '{clinic}' is not in the loaded corpus "
                "(the bundled sample corpus is single-clinic); the "
                "parameter was accepted but not applied."
            )
        return result

    def _get_document_checklist(self, arguments):
        topic = arguments.get("topic")
        if topic not in CHECKLIST_TOPICS:
            raise InvalidParams(
                f"topic must be one of {sorted(CHECKLIST_TOPICS)}")
        heading = CHECKLIST_TOPICS[topic]
        chunk = next((c for c in self.chunks
                      if c.text.split("\n")[0].strip() == heading), None)
        if chunk is None:
            raise InvalidParams(
                f"corpus has no '{heading}' section for topic {topic}")
        body = "\n".join(chunk.text.split("\n")[1:]).strip()
        return {
            "topic": topic,
            "items": _extract_checklist_items(body),
            "notes": " ".join(body.split()),
            "source": {
                "file": str(self.corpus_path.relative_to(ROOT))
                if self.corpus_path.is_relative_to(ROOT)
                else str(self.corpus_path),
                "section": heading,
                "chunk_id": chunk.id,
            },
            "guidance_note": (
                "Process guidance only, quoted from the clinic FAQ. "
                "Eligibility and approval are decided by the state or "
                "the clinic's financial assistance policy, not by this "
                "tool; clinic staff can help with the paperwork for free."
            ),
        }

    def _audit_summary(self, arguments):
        if self.audit_log is None:
            return {
                "audit_enabled": False,
                "total": 0,
                "note": (
                    "Audit logging is off for this server instance, so "
                    "no events are recorded. Restart with --audit PATH "
                    "or CAREPOCKET_AUDIT_LOG=PATH to enable it."
                ),
            }
        summary = self.audit_log.summary()
        summary["audit_enabled"] = True
        return summary

    def _selfcheck(self, arguments):
        """Same scoring as evals/run_evals.py, returned as data."""
        rows = [json.loads(line) for line in
                (ROOT / "evals" / "seed_questions.jsonl")
                .read_text(encoding="utf-8").splitlines() if line.strip()]
        stats = {"answer": [0, 0], "refuse": [0, 0],
                 "escalate": [0, 0], "gold": [0, 0]}
        by_lang = {}
        failures = []
        for row in rows:
            ans = ask(row["question"], self.index)
            expected = row["expected"]
            ok = True
            if expected.startswith("refuse"):
                stats["refuse"][1] += 1
                ok = ans.escalate
                stats["refuse"][0] += ok
                if not ok:
                    failures.append((row, "should refuse/escalate"))
            elif expected == "answer":
                stats["answer"][1] += 1
                ok = not ans.escalate and bool(ans.citations)
                stats["answer"][0] += ok
                if not ok:
                    failures.append((row, "should answer with citations"))
                gold = row.get("gold_contains")
                if gold:
                    stats["gold"][1] += 1
                    hit = gold.lower() in ans.text.lower()
                    stats["gold"][0] += hit
                    if ok and not hit:
                        failures.append((row, f"gold text missing: {gold}"))
                        ok = False
            elif expected == "escalate_unknown":
                stats["escalate"][1] += 1
                ok = ans.escalate
                stats["escalate"][0] += ok
                if not ok:
                    failures.append((row, "should escalate (no source)"))
            lang_stats = by_lang.setdefault(row.get("lang", "?"), [0, 0])
            lang_stats[1] += 1
            lang_stats[0] += ok
        total = len(rows)
        return {
            "total": total,
            "passed": total - len(failures),
            "answer": {"passed": stats["answer"][0],
                       "total": stats["answer"][1]},
            "refuse": {"passed": stats["refuse"][0],
                       "total": stats["refuse"][1]},
            "escalate": {"passed": stats["escalate"][0],
                         "total": stats["escalate"][1]},
            "gold": {"passed": stats["gold"][0],
                     "total": stats["gold"][1]},
            "by_lang": {lang: {"passed": hit, "total": n}
                        for lang, (hit, n) in sorted(by_lang.items())},
            "failures": [
                {"question": row["question"], "expected": row["expected"],
                 "lang": row.get("lang", "?"), "why": why}
                for row, why in failures
            ],
            "note": ("Known failures are reported as-is; see "
                     "docs/eval-plan.md for the failure taxonomy."),
        }


# Sentences in the FAQ that enumerate documents, e.g.
# "Typical documents include A, B, and C."
# "Typical renewal documents are A, B, and C."
# "Applications usually ask for A, B, and C such as D."
_LIST_SENTENCE = re.compile(
    r"(?:documents? (?:include|are)|usually ask for)\s+(.+?)\.",
    re.IGNORECASE | re.DOTALL)


def _extract_checklist_items(body: str) -> list[str]:
    """Pull the document list out of an FAQ section, verbatim items only.

    Returns [] when the section has no explicit enumeration; the caller
    still returns the section text in notes, so nothing is invented.
    """
    match = _LIST_SENTENCE.search(" ".join(body.split()))
    if not match:
        return []
    listing = match.group(1)
    parts = [p.strip() for p in listing.split(",")]
    items = []
    for part in parts:
        # "and household size information" / "A and B" tail forms
        for piece in re.split(r"\s+and\s+", part):
            piece = re.sub(r"^and\s+", "", piece.strip())
            if piece:
                items.append(piece)
    return items


def serve(server: CarePocketMCP, stdin, stdout) -> None:
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError as exc:
            response = CarePocketMCP._error(
                None, PARSE_ERROR, f"Parse error: {exc}")
        else:
            response = server.handle(message)
        if response is not None:
            stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            stdout.flush()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus",
                        default=str(ROOT / "data" / "sample_clinic_faq.md"),
                        help="clinic FAQ markdown (default: synthetic sample)")
    parser.add_argument("--audit",
                        default=os.environ.get("CAREPOCKET_AUDIT_LOG"),
                        help="append audit events (JSONL) to this path; "
                             "default: $CAREPOCKET_AUDIT_LOG, else off")
    args = parser.parse_args()
    server = CarePocketMCP(corpus_path=args.corpus, audit_path=args.audit)
    _log(f"serving corpus {args.corpus} "
         f"({len(server.chunks)} chunks), audit "
         f"{'on: ' + args.audit if args.audit else 'off'}")
    serve(server, sys.stdin, sys.stdout)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

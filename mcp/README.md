# CarePocket MCP server (local)

CarePocket as a [Model Context Protocol](https://modelcontextprotocol.io)
server, so any MCP client — Claude Desktop, another agent, a future
voice backend — can call patient-navigation tools with the safety
boundary enforced **server-side**, not left to the caller's good
behavior. Where the [agent skill](../skill/SKILL.md) is instructions an
agent reads, this is an interface with a gate in front of it.

Zero third-party dependencies: pure Python 3.11+ standard library,
newline-delimited JSON-RPC 2.0 over stdio (the MCP stdio transport).
Logs go to stderr; stdout carries protocol messages only.

## Run it

```bash
python3 mcp/server.py
```

Options:

- `--corpus faq.md` — clinic FAQ markdown to serve
  (default: the synthetic sample, `data/sample_clinic_faq.md`)
- `--audit audit.jsonl` — append one audit event per `ask_navigation`
  call (JSONL). Also settable via the `CAREPOCKET_AUDIT_LOG`
  environment variable. Off by default: without it, no question text
  is persisted.

## Client configuration

Claude Desktop (`claude_desktop_config.json`) or any generic MCP
client that launches stdio servers:

```json
{
  "mcpServers": {
    "carepocket": {
      "command": "python3",
      "args": ["/absolute/path/to/carepocket/mcp/server.py"]
    }
  }
}
```

With audit logging enabled:

```json
{
  "mcpServers": {
    "carepocket": {
      "command": "python3",
      "args": ["/absolute/path/to/carepocket/mcp/server.py"],
      "env": { "CAREPOCKET_AUDIT_LOG": "/absolute/path/to/audit.jsonl" }
    }
  }
}
```

## Tools

| Tool | Arguments | Returns |
|---|---|---|
| `ask_navigation` | `question` (string, English / Spanish / Chinese), `clinic` (optional string) | `text`, `citations`, `escalate`, `escalate_reason`, `category`, `answer_mode`, `language` |
| `get_document_checklist` | `topic`: `medicaid_application` \| `medicaid_renewal` \| `charity_care` | `items` extracted from the clinic FAQ section, `notes` (section text), `source` (file, section, chunk id) |
| `audit_summary` | — | totals, escalation rate, citation pass rate, language/category distributions; no question text. Empty unless audit logging is enabled |
| `selfcheck` | — | the 236-question golden-dataset scorecard: total/passed plus answer / refuse / escalate breakdowns and the failure list, reported as-is |

Notes:

- `clinic` scopes retrieval when the loaded corpus contains that
  clinic (retrieval never cites another clinic's documents). The
  bundled sample corpus is single-clinic, so an unknown clinic value
  is accepted, not applied, and flagged in a `clinic_note` field
  rather than silently filtering everything out.
- Checklist items are extracted verbatim from the FAQ section's
  document enumeration; if a corpus section has no explicit list, the
  tool returns the section text with empty `items` instead of
  inventing entries.

## Safety boundary

Non-clinical by design. The core safety gate runs before retrieval on
every `ask_navigation` call, whatever the client sends:

- **Clinical** questions (symptoms, diagnosis, dosage, side effects)
  are refused and routed to clinic staff.
- **Emergencies** are refused with a call-911 message.
- **Eligibility determinations** are refused; eligibility is decided
  by the state, not the clinic or this tool.
- **Agency** requests — negotiate, dispute, or file an appeal on a
  patient's behalf — are refused; the tool explains the process and
  points to clinic staff or a patient advocate instead.

Answers cite clinic documents; when retrieval finds no reliable
source, the tool escalates instead of guessing. The current
golden-dataset scorecard is 211/236 (refuse 54/54, escalate 25/35,
2026-12-28; see [docs/eval-plan.md](../docs/eval-plan.md)) — run
`selfcheck` to see it live, failures included.

## Local only

This edition runs on the same machine as its client, serves the
synthetic sample corpus (or a corpus you pass in), and opens no
network port. It is not a hosted service: there is no authentication,
rate limiting, or per-clinic corpus isolation beyond the retrieval
scope above, and a remote deployment that receives real patient
questions would need a privacy and log-retention policy first. Treat
the audit log as sensitive — it contains question text for replay.

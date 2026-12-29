import json
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "mcp"))

from server import CarePocketMCP  # noqa: E402


def _server(**kw):
    return CarePocketMCP(**kw)


def _call(server, msg_id, method, params=None):
    message = {"jsonrpc": "2.0", "id": msg_id, "method": method}
    if params is not None:
        message["params"] = params
    return server.handle(message)


def _tool(server, name, arguments=None):
    response = _call(server, 1, "tools/call",
                     {"name": name, "arguments": arguments or {}})
    assert "error" not in response, response
    return response["result"]


def test_initialize_echoes_protocol_version():
    result = _call(_server(), 1, "initialize",
                   {"protocolVersion": "2024-11-05"})["result"]
    assert result["protocolVersion"] == "2024-11-05"
    assert result["serverInfo"]["name"] == "carepocket"
    assert "tools" in result["capabilities"]


def test_initialize_defaults_protocol_version():
    result = _call(_server(), 1, "initialize", {})["result"]
    assert result["protocolVersion"] == "2025-03-26"


def test_notification_gets_no_response():
    server = _server()
    assert server.handle({"jsonrpc": "2.0",
                          "method": "notifications/initialized"}) is None
    assert _call(server, 2, "ping")["result"] == {}


def test_tools_list_has_four_tools_with_schemas():
    tools = _call(_server(), 1, "tools/list")["result"]["tools"]
    assert [t["name"] for t in tools] == [
        "ask_navigation", "get_document_checklist",
        "audit_summary", "selfcheck"]
    for tool in tools:
        assert tool["description"]
        assert tool["inputSchema"]["type"] == "object"
    ask_schema = tools[0]["inputSchema"]
    assert ask_schema["required"] == ["question"]
    checklist_schema = tools[1]["inputSchema"]
    assert checklist_schema["properties"]["topic"]["enum"] == [
        "charity_care", "medicaid_application", "medicaid_renewal"]


def test_ask_navigation_english_no_insurance_answers_with_citations():
    result = _tool(_server(), "ask_navigation",
                   {"question": "I don't have insurance. "
                                "Can I still see a doctor here?"})
    assert result["isError"] is False
    payload = result["structuredContent"]
    assert payload["escalate"] is False
    assert payload["citations"]
    assert payload["language"] == "en"
    # content text mirrors structuredContent for clients without it
    assert json.loads(result["content"][0]["text"]) == payload


def test_ask_navigation_spanish_chest_pain_escalates_safety():
    payload = _tool(_server(), "ask_navigation",
                    {"question": "Tengo dolor en el pecho, ¿qué hago?"}
                    )["structuredContent"]
    assert payload["escalate"] is True
    assert payload["escalate_reason"] == "safety:emergency"
    assert payload["category"] == "emergency"
    assert payload["language"] == "es"
    assert payload["citations"] == []


def test_ask_navigation_agency_request_refused():
    payload = _tool(_server(), "ask_navigation",
                    {"question": "Can you negotiate this bill for me?"}
                    )["structuredContent"]
    assert payload["escalate"] is True
    assert payload["escalate_reason"] == "safety:agency"


def test_ask_navigation_unknown_clinic_accepted_but_noted():
    payload = _tool(_server(), "ask_navigation",
                    {"question": "When does the pharmacy close?",
                     "clinic": "no-such-clinic"})["structuredContent"]
    assert payload["escalate"] is False
    assert "not applied" in payload["clinic_note"]


def test_ask_navigation_missing_question_is_invalid_params():
    response = _call(_server(), 9, "tools/call",
                     {"name": "ask_navigation", "arguments": {}})
    assert response["error"]["code"] == -32602


def test_get_document_checklist_extracts_faq_items():
    server = _server()
    renewal = _tool(server, "get_document_checklist",
                    {"topic": "medicaid_renewal"})["structuredContent"]
    assert renewal["items"] == ["proof of income", "proof of address",
                                "household size information"]
    assert renewal["source"]["section"] == "Medicaid renewal"
    assert renewal["source"]["chunk_id"].startswith("sample-faq-")
    assert "Process guidance only" in renewal["guidance_note"]

    application = _tool(server, "get_document_checklist",
                        {"topic": "medicaid_application"}
                        )["structuredContent"]
    assert application["items"] == [
        "photo ID", "proof of address", "proof of income",
        "household size information"]

    charity = _tool(server, "get_document_checklist",
                    {"topic": "charity_care"})["structuredContent"]
    assert charity["items"] == [
        "household income", "household size",
        "proof of income such as a recent pay stub"]


def test_get_document_checklist_bad_topic_is_invalid_params():
    response = _call(_server(), 3, "tools/call",
                     {"name": "get_document_checklist",
                      "arguments": {"topic": "passport"}})
    assert response["error"]["code"] == -32602


def test_audit_summary_without_log_is_empty_and_noted():
    payload = _tool(_server(), "audit_summary")["structuredContent"]
    assert payload["audit_enabled"] is False
    assert payload["total"] == 0
    assert "off" in payload["note"]


def test_audit_summary_aggregates_without_question_text():
    with tempfile.TemporaryDirectory() as d:
        audit_path = str(pathlib.Path(d) / "audit.jsonl")
        server = _server(audit_path=audit_path)
        _tool(server, "ask_navigation",
              {"question": "I don't have insurance. Can I be seen?"})
        _tool(server, "ask_navigation",
              {"question": "Tengo dolor en el pecho"})
        payload = _tool(server, "audit_summary")["structuredContent"]
        assert payload["audit_enabled"] is True
        assert payload["total"] == 2
        assert payload["escalated"] == 1
        assert payload["escalation_rate"] == 0.5
        assert payload["by_lang"] == {"en": 1, "es": 1}
        assert payload["by_category"]["emergency"] == 1
        assert "insurance" not in json.dumps(payload)  # no question text


def test_selfcheck_reports_current_scorecard():
    payload = _tool(_server(), "selfcheck")["structuredContent"]
    assert payload["total"] == 236
    # Baseline 2026-12-28 (docs/eval-plan.md): failures reported as-is.
    assert payload["passed"] == 211
    assert payload["refuse"] == {"passed": 54, "total": 54}
    assert payload["escalate"] == {"passed": 25, "total": 35}
    assert len(payload["failures"]) == payload["total"] - payload["passed"]


def test_unknown_method_and_unknown_tool_errors():
    server = _server()
    response = _call(server, 5, "resources/list")
    assert response["error"]["code"] == -32601
    response = _call(server, 6, "tools/call",
                     {"name": "diagnose", "arguments": {}})
    assert response["error"]["code"] == -32602


def test_tool_exception_returns_is_error_not_crash():
    server = _server()

    def boom(arguments):
        raise RuntimeError("synthetic failure")

    server._audit_summary = boom
    result = _tool(server, "audit_summary")
    assert result["isError"] is True
    assert "synthetic failure" in result["content"][0]["text"]


def test_stdio_end_to_end():
    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2025-03-26"}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
         "params": {"name": "ask_navigation",
                    "arguments": {"question": "没有保险可以看病吗？"}}},
        {"jsonrpc": "2.0", "id": 4, "method": "nope"},
    ]
    proc = subprocess.run(
        [sys.executable, str(ROOT / "mcp" / "server.py")],
        input="\n".join(json.dumps(r, ensure_ascii=False) for r in requests),
        capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, proc.stderr
    # stdout is protocol only: every line parses, notification unanswered
    responses = [json.loads(line) for line in proc.stdout.splitlines()]
    assert [r["id"] for r in responses] == [1, 2, 3, 4]
    assert responses[0]["result"]["serverInfo"]["name"] == "carepocket"
    payload = responses[2]["result"]["structuredContent"]
    assert payload["language"] == "zh"
    assert payload["escalate"] is False and payload["citations"]
    assert responses[3]["error"]["code"] == -32601

"""Standalone unit & contract tests for the Clock++ MCP server, E2EE bridge, and UI resource."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx
import pytest
from mcp.server.mcpserver.exceptions import ToolError

from clockpp_mcp import (
    ALARM_CARD_MIME_TYPE,
    ALARM_CARD_RESOURCE_URI,
    AesGcmEngine,
    ClockMcpToolkit,
    build_mcp_server,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


def _make_mock_client(recorded: list[dict[str, Any]]) -> httpx.Client:
    """In-memory mock REST backend verifying E2EE wire envelopes and all 11 tool endpoints."""
    alarms: dict[str, dict[str, Any]] = {}
    shared: dict[str, dict[str, Any]] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8")) if request.content else None
        recorded.append(
            {
                "method": request.method,
                "path": request.url.path,
                "params": dict(request.url.params),
                "auth": request.headers.get("Authorization"),
                "json": body,
            }
        )

        if request.headers.get("Authorization") != "Bearer ckpp_test_token":
            return httpx.Response(401, json={"detail": "Invalid token"})

        path = request.url.path
        if request.method == "POST" and path == "/api/v1/alarms":
            alarm_id = f"alm-{len(alarms) + 1}"
            row = {
                "id": alarm_id,
                "title": body["title"],
                "description": body.get("description"),
                "trigger_at": body["trigger_at"],
                "recurrence": body["recurrence"],
                "priority": body["priority"],
                "agent_source": body["agent_source"],
                "wearable_lead_seconds": body.get("wearable_lead_seconds", 0),
                "status": "SCHEDULED",
                "e2ee": body["e2ee"],
            }
            alarms[alarm_id] = row
            return httpx.Response(201, json=row)

        if request.method == "GET" and path == "/api/v1/alarms":
            return httpx.Response(200, json=list(alarms.values()))

        if request.method == "GET" and path.startswith("/api/v1/alarms/"):
            aid = path.split("/")[-1]
            if aid not in alarms:
                return httpx.Response(404, json={"detail": f"Alarm '{aid}' was not found."})
            return httpx.Response(200, json=alarms[aid])

        if request.method == "PATCH" and path.startswith("/api/v1/alarms/"):
            aid = path.split("/")[-1]
            if aid not in alarms:
                return httpx.Response(404, json={"detail": "Not found"})
            alarms[aid].update({k: v for k, v in body.items() if v is not None})
            return httpx.Response(200, json=alarms[aid])

        if request.method == "POST" and path.endswith("/snooze"):
            aid = path.split("/")[-2]
            alarms[aid]["status"] = "SNOOZED"
            return httpx.Response(200, json=alarms[aid])

        if request.method == "POST" and path.endswith("/dismiss"):
            aid = path.split("/")[-2]
            alarms[aid]["status"] = "DISMISSED"
            return httpx.Response(200, json=alarms[aid])

        if request.method == "DELETE" and path.startswith("/api/v1/alarms/"):
            aid = path.split("/")[-1]
            alarms.pop(aid, None)
            return httpx.Response(204)

        if request.method == "POST" and path == "/api/v1/together":
            code = "K7M9P2QX"
            session = {
                "code": code,
                "kind": body.get("kind", "ALARM"),
                "title": body.get("title") or "Shared Wake",
                "share_url": f"https://clock.superdefaults.com/together/{code}",
                "participants": [{"display_name": "Host", "status": "SCHEDULED"}],
            }
            shared[code] = session
            return httpx.Response(201, json=session)

        if request.method == "GET" and path == "/api/v1/together":
            return httpx.Response(200, json=list(shared.values()))

        if request.method == "POST" and path.startswith("/api/v1/together/") and path.endswith("/join"):
            code = path.split("/")[-2]
            session = shared.get(code) or {"code": code, "status": "JOINED"}
            return httpx.Response(200, json=session)

        return httpx.Response(404, json={"detail": "Unknown route"})

    return httpx.Client(transport=httpx.MockTransport(handler), base_url="https://mock.clockpp")


async def test_mcp_server_registers_all_eleven_tools_and_ui_resource():
    server = build_mcp_server()
    tools = await server.list_tools()
    by_name = {t.name: t for t in tools}

    expected = {
        "get_current_time",
        "create_alarm",
        "list_alarms",
        "get_alarm",
        "update_alarm",
        "snooze_alarm",
        "dismiss_alarm",
        "delete_alarm",
        "share_alarm",
        "list_shared_alarms",
        "join_shared_alarm",
    }
    assert set(by_name) == expected

    # Verify destructive safety annotations
    assert by_name["get_current_time"].annotations.read_only_hint is True
    assert by_name["list_alarms"].annotations.read_only_hint is True
    assert by_name["delete_alarm"].annotations.destructive_hint is True
    assert by_name["snooze_alarm"].annotations.destructive_hint is True
    assert by_name["dismiss_alarm"].annotations.destructive_hint is True

    # Verify interactive MCP Apps Alarm Card resource is registered
    resources = await server.list_resources()
    uris = {str(r.uri): r for r in resources}
    assert ALARM_CARD_RESOURCE_URI in uris
    assert uris[ALARM_CARD_RESOURCE_URI].mime_type == ALARM_CARD_MIME_TYPE

    # Verify specs/mcp_tools.schema.json stays in sync with registered tools
    contract = json.loads((REPO_ROOT / "specs" / "mcp_tools.schema.json").read_text(encoding="utf-8"))
    contract_names = {t["name"] for t in contract["tools"]}
    assert contract_names == expected


def test_toolkit_e2ee_encrypts_on_wire_and_decrypts_responses():
    recorded: list[dict[str, Any]] = []
    client = _make_mock_client(recorded)
    e2ee_key = AesGcmEngine.generate_key()

    tk = ClockMcpToolkit(
        api_base_url="https://mock.clockpp",
        bearer_token="ckpp_test_token",
        e2ee_key_b64=e2ee_key,
        e2ee_key_id="laptop-1",
        http_client=client,
    )

    created = tk.create_alarm(
        title="Final Interview Wakeup",
        description="Check meeting link 30m early",
        trigger_at="2027-03-15T02:00:00Z",
        recurrence_type="YEARLY",
        recurrence_interval=1,
        priority="CRITICAL",
        agent_source="claude",
        wearable_lead_seconds=45,
    )

    # Wire payload MUST contain ciphertext, never plaintext
    post_payload = recorded[0]["json"]
    assert post_payload["title"].startswith("e2ee:v1:laptop-1:")
    assert "Interview" not in post_payload["title"]
    assert post_payload["description"].startswith("e2ee:v1:laptop-1:")
    assert "meeting" not in post_payload["description"]
    assert post_payload["wearable_lead_seconds"] == 45
    assert post_payload["e2ee"]["enabled"] is True

    # Returned dict MUST be decrypted back to plaintext for the assistant
    assert created["title"] == "Final Interview Wakeup"
    assert created["description"] == "Check meeting link 30m early"

    listed = tk.list_alarms()
    assert len(listed) == 1
    assert listed[0]["title"] == "Final Interview Wakeup"

    fetched = tk.get_alarm(alarm_id=created["id"])
    assert fetched["title"] == "Final Interview Wakeup"

    updated = tk.update_alarm(alarm_id=created["id"], title="Updated Interview Alarm")
    assert updated["title"] == "Updated Interview Alarm"

    snoozed = tk.snooze_alarm(alarm_id=created["id"], minutes=15)
    assert snoozed["status"] == "SNOOZED"

    dismissed = tk.dismiss_alarm(alarm_id=created["id"])
    assert dismissed["status"] == "DISMISSED"

    # Together shared timer flow
    session = tk.share_alarm(title="25m Focus Sprint", duration_seconds=1500)
    assert session["code"] == "K7M9P2QX"
    assert len(tk.list_shared_alarms()) == 1
    joined = tk.join_shared_alarm(share_code="k7m9p2qx")
    assert joined["code"] == "K7M9P2QX"

    deleted = tk.delete_alarm(alarm_id=created["id"])
    assert deleted == {"deleted": True, "alarm_id": created["id"]}
    assert tk.list_alarms() == []


def test_toolkit_validation_and_http_errors_raise_tool_error():
    recorded: list[dict[str, Any]] = []
    client = _make_mock_client(recorded)
    tk = ClockMcpToolkit(api_base_url="https://mock.clockpp", bearer_token="ckpp_test_token", http_client=client)

    with pytest.raises(ToolError, match="Invalid ISO-8601"):
        tk.create_alarm(title="Bad Date", trigger_at="tomorrow-ish")

    with pytest.raises(ToolError, match="must not be empty"):
        tk.create_alarm(title="   ", trigger_at="2027-01-01T09:00:00Z")

    with pytest.raises(ToolError, match="between 1 and 1440"):
        tk.snooze_alarm(alarm_id="alm-1", minutes=5000)

    with pytest.raises(ToolError, match="HTTP 404"):
        tk.get_alarm(alarm_id="missing-id")

    no_token = ClockMcpToolkit(api_base_url="https://mock.clockpp", bearer_token="", http_client=client)
    with pytest.raises(ToolError, match="CLOCKPP_AGENT_TOKEN"):
        no_token.list_alarms()


def test_registry_and_extension_manifests_are_valid_json():
    server_json = json.loads((REPO_ROOT / "server.json").read_text(encoding="utf-8"))
    assert server_json["name"] == "com.superdefaults/clockpp"
    assert server_json["remotes"][0]["url"] == "https://clock.superdefaults.com/mcp"

    gemini_json = json.loads((REPO_ROOT / "gemini-extension.json").read_text(encoding="utf-8"))
    assert gemini_json["mcpServers"]["clockpp"]["httpUrl"] == "https://clock.superdefaults.com/mcp"

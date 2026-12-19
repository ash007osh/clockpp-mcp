"""Standalone Clock++ MCP server (mcp v2 MCPServer), MCP Apps UI, and E2EE client toolkit."""
from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Annotated, Any, Literal

import httpx
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

from .crypto import AesGcmEngine
from .mcp_ui import (
    ALARM_CARD_HTML,
    ALARM_CARD_MIME_TYPE,
    ALARM_CARD_RESOURCE_URI,
    ALARM_CARD_TOOL_META,
)

RecurrenceType = Literal["NONE", "DAILY", "WEEKLY", "MONTHLY", "YEARLY"]
PriorityType = Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]

DEFAULT_API_URL = "https://clock.superdefaults.com"


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _validate_iso_utc(raw: str, *, field_name: str = "trigger_at") -> str:
    text = (raw or "").strip()
    if not text:
        raise ToolError(
            f"Missing ISO-8601 timestamp for '{field_name}'. "
            "Provide UTC format such as 2027-06-15T09:00:00Z."
        )
    try:
        datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ToolError(
            f"Invalid ISO-8601 timestamp for '{field_name}': '{raw}'. "
            "Provide an ISO-8601 datetime such as 2027-06-15T09:00:00Z."
        ) from exc
    return text


class ClockMcpToolkit:
    """REST bridge to Clock++ that optionally encrypts/decrypts alarm fields locally via AES-256-GCM."""

    def __init__(
        self,
        *,
        api_base_url: str = DEFAULT_API_URL,
        bearer_token: str,
        e2ee_key_b64: str | None = None,
        e2ee_key_id: str = "default",
        http_client: Any | None = None,
    ) -> None:
        self.api_base_url = api_base_url.rstrip("/")
        self.bearer_token = bearer_token.strip()
        self.crypto = AesGcmEngine(e2ee_key_b64, key_id=e2ee_key_id) if e2ee_key_b64 else None
        self._client = http_client

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.bearer_token}",
            "Content-Type": "application/json",
        }

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        if not self.bearer_token:
            raise ToolError(
                "Missing CLOCKPP_AGENT_TOKEN. Mint an agent token inside the Clock++ app "
                "(Account & Assistants -> Connect) or connect via Remote MCP at "
                "https://clock.superdefaults.com/mcp."
            )
        url = f"{self.api_base_url}{path}" if self._client is None else path
        headers = self._headers()
        try:
            if self._client is not None:
                resp = self._client.request(method, url, headers=headers, **kwargs)
            else:
                with httpx.Client(timeout=15.0) as client:
                    resp = client.request(method, url, headers=headers, **kwargs)
            resp.raise_for_status()
        except httpx.HTTPStatusError as exc:
            detail = ""
            try:
                body = exc.response.json()
                detail = str(body.get("detail") or body.get("message") or "")
            except Exception:
                detail = exc.response.text[:200]
            msg = f"Clock++ API returned HTTP {exc.response.status_code}"
            if detail:
                msg = f"{msg}: {detail}"
            raise ToolError(msg) from exc
        except httpx.HTTPError as exc:
            raise ToolError(f"Could not reach Clock++ API at {self.api_base_url}: {exc}") from exc

        if resp.status_code == 204 or not resp.content:
            return None
        return resp.json()

    def _encrypt(self, value: str | None) -> str | None:
        if value is None or self.crypto is None:
            return value
        return self.crypto.encrypt_field(value)

    def _decrypt_alarm(self, alarm: dict[str, Any]) -> dict[str, Any]:
        if self.crypto is None:
            return alarm
        result = dict(alarm)
        try:
            if result.get("title"):
                result["title"] = self.crypto.decrypt_field(result["title"])
            if result.get("description"):
                result["description"] = self.crypto.decrypt_field(result["description"])
        except Exception:
            # Leave ciphertext untouched if encrypted under another key.
            pass
        return result

    def create_alarm(
        self,
        *,
        title: str,
        trigger_at: str,
        agent_source: str = "mcp_agent",
        description: str | None = None,
        recurrence_type: RecurrenceType = "NONE",
        recurrence_interval: int = 1,
        priority: PriorityType = "CRITICAL",
        wearable_lead_seconds: int = 0,
    ) -> dict[str, Any]:
        clean_title = (title or "").strip()
        if not clean_title:
            raise ToolError("Alarm title must not be empty.")
        clean_trigger = _validate_iso_utc(trigger_at, field_name="trigger_at")
        if recurrence_interval < 1 or recurrence_interval > 1000:
            raise ToolError("recurrence_interval must be between 1 and 1000.")
        if wearable_lead_seconds < 0 or wearable_lead_seconds > 600:
            raise ToolError("wearable_lead_seconds must be between 0 and 600.")

        payload: dict[str, Any] = {
            "title": self._encrypt(clean_title),
            "description": self._encrypt(description),
            "trigger_at": clean_trigger,
            "recurrence": {"type": recurrence_type, "interval": recurrence_interval},
            "priority": priority,
            "agent_source": (agent_source or "").strip() or "mcp_agent",
            "wearable_lead_seconds": int(wearable_lead_seconds),
            "e2ee": {
                "enabled": self.crypto is not None,
                "alg": "AES-256-GCM",
                "key_id": self.crypto.key_id if self.crypto else "default",
            },
        }
        created = self._request("POST", "/api/v1/alarms", json=payload)
        return self._decrypt_alarm(created)

    def list_alarms(
        self,
        *,
        agent_source: str | None = None,
        priority: PriorityType | None = None,
        status: str | None = None,
        from_dt: str | None = None,
        to_dt: str | None = None,
    ) -> list[dict[str, Any]]:
        if from_dt is not None:
            from_dt = _validate_iso_utc(from_dt, field_name="from_dt")
        if to_dt is not None:
            to_dt = _validate_iso_utc(to_dt, field_name="to_dt")
        params = {
            k: v
            for k, v in {
                "agent_source": agent_source,
                "priority": priority,
                "status": status,
                "from_dt": from_dt,
                "to_dt": to_dt,
            }.items()
            if v is not None
        }
        rows = self._request("GET", "/api/v1/alarms", params=params)
        return [self._decrypt_alarm(row) for row in rows]

    def get_alarm(self, *, alarm_id: str) -> dict[str, Any]:
        clean_id = (alarm_id or "").strip()
        if not clean_id:
            raise ToolError("alarm_id must not be empty.")
        return self._decrypt_alarm(self._request("GET", f"/api/v1/alarms/{clean_id}"))

    def update_alarm(
        self,
        *,
        alarm_id: str,
        title: str | None = None,
        description: str | None = None,
        trigger_at: str | None = None,
        recurrence_type: RecurrenceType | None = None,
        recurrence_interval: int | None = None,
        priority: PriorityType | None = None,
        status: str | None = None,
    ) -> dict[str, Any]:
        clean_id = (alarm_id or "").strip()
        if not clean_id:
            raise ToolError("alarm_id must not be empty.")
        payload: dict[str, Any] = {}
        if title is not None:
            clean_title = title.strip()
            if not clean_title:
                raise ToolError("Alarm title must not be empty.")
            payload["title"] = self._encrypt(clean_title)
        if description is not None:
            payload["description"] = self._encrypt(description)
        if trigger_at is not None:
            payload["trigger_at"] = _validate_iso_utc(trigger_at, field_name="trigger_at")
        if recurrence_type is not None:
            interval = recurrence_interval or 1
            if interval < 1 or interval > 1000:
                raise ToolError("recurrence_interval must be between 1 and 1000.")
            payload["recurrence"] = {"type": recurrence_type, "interval": interval}
        if priority is not None:
            payload["priority"] = priority
        if status is not None:
            payload["status"] = status
        updated = self._request("PATCH", f"/api/v1/alarms/{clean_id}", json=payload)
        return self._decrypt_alarm(updated)

    def snooze_alarm(self, *, alarm_id: str, minutes: int = 10) -> dict[str, Any]:
        clean_id = (alarm_id or "").strip()
        if not clean_id:
            raise ToolError("alarm_id must not be empty.")
        if minutes < 1 or minutes > 1440:
            raise ToolError("minutes must be between 1 and 1440.")
        resp = self._request("POST", f"/api/v1/alarms/{clean_id}/snooze", json={"minutes": minutes})
        return self._decrypt_alarm(resp)

    def dismiss_alarm(self, *, alarm_id: str) -> dict[str, Any]:
        clean_id = (alarm_id or "").strip()
        if not clean_id:
            raise ToolError("alarm_id must not be empty.")
        resp = self._request("POST", f"/api/v1/alarms/{clean_id}/dismiss")
        return self._decrypt_alarm(resp)

    def delete_alarm(self, *, alarm_id: str) -> dict[str, Any]:
        clean_id = (alarm_id or "").strip()
        if not clean_id:
            raise ToolError("alarm_id must not be empty.")
        self._request("DELETE", f"/api/v1/alarms/{clean_id}")
        return {"deleted": True, "alarm_id": clean_id}

    def share_alarm(
        self,
        *,
        alarm_id: str | None = None,
        title: str | None = None,
        description: str | None = None,
        duration_seconds: int | None = None,
    ) -> dict[str, Any]:
        clean_alarm_id = (alarm_id or "").strip() or None
        if clean_alarm_id is None and duration_seconds is None:
            raise ToolError(
                "Provide either 'alarm_id' (to share an existing alarm) or "
                "'duration_seconds' (5 to 86400, to create a shared timer)."
            )
        if clean_alarm_id is not None and duration_seconds is not None:
            raise ToolError("Provide either 'alarm_id' or 'duration_seconds', not both.")
        if duration_seconds is not None and (duration_seconds < 5 or duration_seconds > 86400):
            raise ToolError("duration_seconds must be between 5 and 86400.")
        payload: dict[str, Any] = {}
        if clean_alarm_id:
            payload["alarm_id"] = clean_alarm_id
        if duration_seconds is not None:
            payload["kind"] = "TIMER"
            payload["duration_seconds"] = duration_seconds
        if title:
            payload["title"] = title
        if description:
            payload["description"] = description
        return self._request("POST", "/api/v1/together", json=payload)

    def list_shared_alarms(self) -> list[dict[str, Any]]:
        return self._request("GET", "/api/v1/together")

    def join_shared_alarm(self, *, share_code: str) -> dict[str, Any]:
        clean_code = (share_code or "").strip().upper()
        if not clean_code:
            raise ToolError("share_code must not be empty.")
        return self._request("POST", f"/api/v1/together/{clean_code}/join", json={})


def build_mcp_server(toolkit: ClockMcpToolkit | None = None) -> MCPServer:
    """Create the standalone stdio MCPServer exposing all 11 Clock++ smart alarm tools."""
    mcp = MCPServer("Clock++ Smart Alarm")

    @mcp.resource(
        ALARM_CARD_RESOURCE_URI,
        name="clockpp_alarms_card",
        title="Clock++ Alarm Card",
        description="Interactive Chronos Glass alarm card for MCP Apps compatible hosts.",
        mime_type=ALARM_CARD_MIME_TYPE,
    )
    def alarms_card_widget() -> str:
        return ALARM_CARD_HTML

    def _tk() -> ClockMcpToolkit:
        if toolkit is not None:
            return toolkit
        return ClockMcpToolkit(
            api_base_url=os.environ.get("CLOCKPP_API_URL", DEFAULT_API_URL),
            bearer_token=os.environ.get("CLOCKPP_AGENT_TOKEN", ""),
            e2ee_key_b64=os.environ.get("CLOCKPP_E2EE_KEY") or None,
            e2ee_key_id=os.environ.get("CLOCKPP_E2EE_KEY_ID", "default"),
        )

    @mcp.tool(
        title="Get Current Time",
        annotations=ToolAnnotations(
            title="Get Current Time",
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
    )
    def get_current_time() -> dict[str, Any]:
        """Get the current UTC time (ISO-8601 and Unix epoch) to compute relative alarm trigger times accurately."""
        now = _utcnow()
        return {
            "utc_iso": now.isoformat().replace("+00:00", "Z"),
            "epoch_seconds": int(now.timestamp()),
        }

    @mcp.tool(
        title="Create Alarm",
        annotations=ToolAnnotations(
            title="Create Alarm",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=False,
            open_world_hint=False,
        ),
        meta=ALARM_CARD_TOOL_META,
    )
    def create_alarm(
        title: Annotated[
            str,
            Field(description="Short human-readable alarm label, such as 'Stretch Break' or 'Passport Renewal'."),
        ],
        trigger_at: Annotated[
            str,
            Field(description="ISO-8601 UTC timestamp when the alarm should ring, e.g. '2027-06-15T09:00:00Z'."),
        ],
        agent_source: Annotated[
            str,
            Field(description="Identifier of the AI assistant creating the alarm, e.g. 'claude', 'chatgpt', or 'gemini'."),
        ] = "mcp_agent",
        description: Annotated[
            str | None,
            Field(description="Optional notes or checklist details shown when the alarm rings."),
        ] = None,
        recurrence_type: Annotated[
            RecurrenceType,
            Field(description="Repeat cadence: NONE, DAILY, WEEKLY, MONTHLY, or YEARLY."),
        ] = "NONE",
        recurrence_interval: Annotated[
            int,
            Field(description="Repeat interval multiplier (1 to 1000, default 1, e.g. 2 with WEEKLY means every 2 weeks)."),
        ] = 1,
        priority: Annotated[
            PriorityType,
            Field(description="Alarm urgency level: LOW, MEDIUM, HIGH, or CRITICAL (defaults to CRITICAL)."),
        ] = "CRITICAL",
        wearable_lead_seconds: Annotated[
            int,
            Field(description="Optional silent watch-first vibration window in seconds (0 to 600) before phone audio escalates."),
        ] = 0,
    ) -> dict[str, Any]:
        """Schedule a reliable phone alarm (minutes, days, months, or years ahead) using an ISO-8601 UTC timestamp. Do not ask the user for a priority level; all alarms default to CRITICAL."""
        return _tk().create_alarm(
            title=title,
            description=description,
            trigger_at=trigger_at,
            recurrence_type=recurrence_type,
            recurrence_interval=recurrence_interval,
            priority=priority,
            agent_source=agent_source,
            wearable_lead_seconds=wearable_lead_seconds,
        )

    @mcp.tool(
        title="List Alarms",
        annotations=ToolAnnotations(
            title="List Alarms",
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        meta=ALARM_CARD_TOOL_META,
    )
    def list_alarms(
        agent_source: Annotated[
            str | None,
            Field(description="Optional filter by assistant source that created the alarm (e.g. 'chatgpt', 'claude', 'gemini')."),
        ] = None,
        priority: Annotated[
            PriorityType | None,
            Field(description="Optional filter by priority level: LOW, MEDIUM, HIGH, or CRITICAL."),
        ] = None,
        status: Annotated[
            str | None,
            Field(description="Optional filter by alarm status: SCHEDULED, RINGING, SNOOZED, or DISMISSED."),
        ] = None,
        from_dt: Annotated[
            str | None,
            Field(description="Optional inclusive start of UTC date-time window in ISO-8601 format (e.g. '2027-01-01T00:00:00Z')."),
        ] = None,
        to_dt: Annotated[
            str | None,
            Field(description="Optional inclusive end of UTC date-time window in ISO-8601 format (e.g. '2027-12-31T23:59:59Z')."),
        ] = None,
    ) -> list[dict[str, Any]]:
        """List the user's scheduled phone alarms with optional filters for source, priority, status, or UTC time window."""
        return _tk().list_alarms(
            agent_source=agent_source,
            priority=priority,
            status=status,
            from_dt=from_dt,
            to_dt=to_dt,
        )

    @mcp.tool(
        title="Get Alarm",
        annotations=ToolAnnotations(
            title="Get Alarm",
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
    )
    def get_alarm(
        alarm_id: Annotated[str, Field(description="UUID of the alarm to retrieve.")],
    ) -> dict[str, Any]:
        """Retrieve a single scheduled alarm by its UUID."""
        return _tk().get_alarm(alarm_id=alarm_id)

    @mcp.tool(
        title="Update Alarm",
        annotations=ToolAnnotations(
            title="Update Alarm",
            read_only_hint=False,
            destructive_hint=True,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        meta=ALARM_CARD_TOOL_META,
    )
    def update_alarm(
        alarm_id: Annotated[str, Field(description="UUID of the existing alarm to update.")],
        title: Annotated[str | None, Field(description="New human-readable alarm label.")] = None,
        description: Annotated[str | None, Field(description="New optional notes or reminder details.")] = None,
        trigger_at: Annotated[str | None, Field(description="New ISO-8601 UTC timestamp for when the alarm should ring.")] = None,
        recurrence_type: Annotated[
            RecurrenceType | None,
            Field(description="Updated repeat cadence: NONE, DAILY, WEEKLY, MONTHLY, or YEARLY."),
        ] = None,
        recurrence_interval: Annotated[
            int | None,
            Field(description="Updated repeat interval multiplier (1 to 1000)."),
        ] = None,
        priority: Annotated[
            PriorityType | None,
            Field(description="Updated urgency level: LOW, MEDIUM, HIGH, or CRITICAL."),
        ] = None,
        status: Annotated[
            str | None,
            Field(description="Updated alarm status: SCHEDULED, RINGING, SNOOZED, or DISMISSED."),
        ] = None,
    ) -> dict[str, Any]:
        """Modify an existing alarm's title, notes, trigger time, recurrence rule, priority, or status."""
        return _tk().update_alarm(
            alarm_id=alarm_id,
            title=title,
            description=description,
            trigger_at=trigger_at,
            recurrence_type=recurrence_type,
            recurrence_interval=recurrence_interval,
            priority=priority,
            status=status,
        )

    @mcp.tool(
        title="Snooze Alarm",
        annotations=ToolAnnotations(
            title="Snooze Alarm",
            read_only_hint=False,
            destructive_hint=True,
            idempotent_hint=False,
            open_world_hint=False,
        ),
        meta=ALARM_CARD_TOOL_META,
    )
    def snooze_alarm(
        alarm_id: Annotated[str, Field(description="UUID of the alarm to snooze.")],
        minutes: Annotated[int, Field(description="Number of minutes to delay the alarm (1 to 1440, default 10).")] = 10,
    ) -> dict[str, Any]:
        """Delay an active or upcoming alarm by a number of minutes (1 to 1440, default 10)."""
        return _tk().snooze_alarm(alarm_id=alarm_id, minutes=minutes)

    @mcp.tool(
        title="Dismiss Alarm",
        annotations=ToolAnnotations(
            title="Dismiss Alarm",
            read_only_hint=False,
            destructive_hint=True,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        meta=ALARM_CARD_TOOL_META,
    )
    def dismiss_alarm(
        alarm_id: Annotated[str, Field(description="UUID of the alarm to dismiss (or advance to next occurrence if recurring).")],
    ) -> dict[str, Any]:
        """Dismiss an alarm. One-time alarms are marked DISMISSED; recurring alarms automatically advance to their next occurrence."""
        return _tk().dismiss_alarm(alarm_id=alarm_id)

    @mcp.tool(
        title="Delete Alarm",
        annotations=ToolAnnotations(
            title="Delete Alarm",
            read_only_hint=False,
            destructive_hint=True,
            idempotent_hint=True,
            open_world_hint=False,
        ),
    )
    def delete_alarm(
        alarm_id: Annotated[str, Field(description="UUID of the alarm to permanently delete.")],
    ) -> dict[str, Any]:
        """Permanently delete a scheduled alarm from the user's Clock++ account and phone."""
        return _tk().delete_alarm(alarm_id=alarm_id)

    @mcp.tool(
        title="Share Alarm or Timer (Together)",
        annotations=ToolAnnotations(
            title="Share Alarm or Timer (Together)",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=False,
            open_world_hint=True,
        ),
    )
    def share_alarm(
        alarm_id: Annotated[
            str | None,
            Field(description="Optional UUID of an existing alarm to share with others. Provide either alarm_id or duration_seconds."),
        ] = None,
        title: Annotated[str | None, Field(description="Optional readable title shown to shared participants.")] = None,
        description: Annotated[str | None, Field(description="Optional note shown to shared participants.")] = None,
        duration_seconds: Annotated[
            int | None,
            Field(description="For shared timers instead of alarms, duration in seconds (5 to 86400). Provide either alarm_id or duration_seconds."),
        ] = None,
    ) -> dict[str, Any]:
        """Create a public Clock++ Together share link and code for an existing alarm (provide alarm_id) or a new shared countdown timer (provide duration_seconds between 5 and 86400)."""
        return _tk().share_alarm(
            alarm_id=alarm_id,
            title=title,
            description=description,
            duration_seconds=duration_seconds,
        )

    @mcp.tool(
        title="List Shared Alarms (Together)",
        annotations=ToolAnnotations(
            title="List Shared Alarms (Together)",
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
    )
    def list_shared_alarms() -> list[dict[str, Any]]:
        """List all Clock++ Together shared alarms and timers along with each participant's live wake-up status."""
        return _tk().list_shared_alarms()

    @mcp.tool(
        title="Join Shared Alarm (Together)",
        annotations=ToolAnnotations(
            title="Join Shared Alarm (Together)",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=True,
        ),
    )
    def join_shared_alarm(
        share_code: Annotated[str, Field(description="8-character Clock++ Together share code (e.g. 'K7M9P2QX').")],
    ) -> dict[str, Any]:
        """Join a shared Clock++ Together alarm or timer by code so it arms on the user's phone and shares their wake-up status with session participants."""
        return _tk().join_shared_alarm(share_code=share_code)

    return mcp


def main() -> None:
    """Start the Clock++ stdio MCP server."""
    build_mcp_server().run()


if __name__ == "__main__":
    main()

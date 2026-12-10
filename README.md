# Clock++ Remote MCP Connector (`com.superdefaults/clockpp`)

[![mcptry](https://mcptry.com/badge/com.superdefaults/clockpp)](https://mcptry.com/servers/com.superdefaults/clockpp) [![M8ven Score](https://m8ven.ai/badge/mcp/ash007osh-clockpp-mcp-xu6kgg?v=45f007caf7924b755b7fad929c53aaa9)](https://m8ven.ai/mcp/ash007osh-clockpp-mcp-xu6kgg?s=readme)

Official Model Context Protocol (MCP) connector, OpenAPI contracts, and AI extension manifests for **Clock++ Smart Alarm** by [SuperDefaults](https://superdefaults.com).

Schedule, list, update, snooze, dismiss, and delete reliable short-term and multi-year recurring phone alarms directly from **Claude**, **ChatGPT**, **Gemini**, **Cursor**, **VS Code**, or any MCP-compatible client — complete with interactive **Chronos Glass MCP Apps Alarm Cards** (`ui://clockpp/alarms`).

---

## Endpoints

| Resource | URL |
| :--- | :--- |
| **Remote MCP (Streamable HTTP)** | `https://clock.superdefaults.com/mcp` |
| **Versioned MCP (Gemini Connected Apps)** | `https://clock.superdefaults.com/mcp/v1` |
| **One-Click Connect Hub** | `https://clock.superdefaults.com/connect` |
| **Connector Documentation** | `https://clock.superdefaults.com/docs/connectors` |
| **OAuth Protected Resource (RFC 9728)** | `https://clock.superdefaults.com/.well-known/oauth-protected-resource` |
| **OAuth Authorization Server (RFC 8414)** | `https://clock.superdefaults.com/.well-known/oauth-authorization-server` |
| **Privacy Policy** | `https://clock.superdefaults.com/privacy` |
| **Terms of Service** | `https://clock.superdefaults.com/terms` |

---

## Quick Install

### Claude (Web, Desktop & Mobile — 1-Click)
Open our [One-Click Connect Hub](https://clock.superdefaults.com/connect) or add directly in Claude Code CLI:
```bash
claude mcp add --transport http clockpp https://clock.superdefaults.com/mcp
```

### Gemini CLI Extension
```bash
gemini extensions install https://github.com/ash007osh/clockpp-mcp
```

### ChatGPT, Cursor, VS Code & Any MCP Client
Connect a Streamable HTTP MCP server at:
```text
https://clock.superdefaults.com/mcp
```
Authentication uses **OAuth 2.1 + PKCE (S256)** with Dynamic Client Registration (RFC 7591), Client ID Metadata Documents (CIMD), Resource Indicators (RFC 8707), and Token Revocation (RFC 7009).

---

## Available MCP Tools (8)

| Tool | Purpose | Safety Annotations |
| :--- | :--- | :--- |
| `get_current_time` | Read current UTC timestamp & Unix epoch to compute relative alarms | Read-only, Idempotent |
| `create_alarm` | Schedule short-term or multi-year recurring phone alarms (`NONE`, `DAILY`, `WEEKLY`, `MONTHLY`, `YEARLY`) | Write, Non-destructive, Alarm Card UI |
| `list_alarms` | List scheduled alarms ordered chronologically with status, priority, source, or UTC window filters | Read-only, Idempotent, Alarm Card UI |
| `get_alarm` | Fetch a single alarm by UUID | Read-only, Idempotent |
| `update_alarm` | Reschedule or edit an alarm's title, notes, time, recurrence, priority, or status | Write, Destructive, Idempotent, Alarm Card UI |
| `snooze_alarm` | Delay an active or upcoming alarm by 1–1440 minutes (default 10) | Write, Non-destructive, Alarm Card UI |
| `dismiss_alarm` | Dismiss a one-shot alarm or advance a recurring alarm to its next occurrence | Write, Destructive, Idempotent, Alarm Card UI |
| `delete_alarm` | Permanently delete a scheduled alarm from Clock++ | Write, Destructive, Idempotent |

---

## Security & Privacy
- **Granular OAuth 2.1 Scopes:** `alarms:read` and `alarms:write` only.
- **Instant Revocation:** Revoke any connected assistant inside the Clock++ app under **Settings → Connect Your AI Assistant** or via `POST /oauth/revoke`.
- **Optional E2EE:** Alarm titles and notes support client-side AES-256-GCM encryption.
- **Support:** `support@superdefaults.com`

---

## Included Contracts & Manifests
- [`server.json`](./server.json) — Official MCP Registry manifest (`com.superdefaults/clockpp`)
- [`gemini-extension.json`](./gemini-extension.json) — Gemini CLI extension manifest
- [`specs/mcp_tools.schema.json`](./specs/mcp_tools.schema.json) — MCP tool contracts
- [`specs/openapi.yaml`](./specs/openapi.yaml) — Clock++ REST & OAuth 2.1 OpenAPI 3.1 specification
- [`specs/alarm_payload.schema.json`](./specs/alarm_payload.schema.json) — Alarm JSON Schema contracts

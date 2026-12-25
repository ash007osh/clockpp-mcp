# Clock++ MCP Server & Connector (`com.superdefaults/clockpp`)

[![mcptry](https://mcptry.com/badge/com.superdefaults/clockpp)](https://mcptry.com/servers/com.superdefaults/clockpp) [![M8ven Score](https://m8ven.ai/badge/mcp/ash007osh/clockpp-mcp)](https://m8ven.ai/mcp/ash007osh/clockpp-mcp?s=readme) [![Clock++ Smart Alarm MCP on mcprush](https://mcprush.com/badge/clock-smart-alarm-mcp/score.svg)](https://mcprush.com/to/clock-smart-alarm-mcp?ref=badge)

Open-source **Model Context Protocol (MCP) server**, **client-side AES-256-GCM E2EE toolkit**, **interactive MCP Apps Alarm Card UI (`ui://clockpp/alarms`)**, and OpenAPI / connector contracts for **Clock++ Smart Alarm** by [SuperDefaults](https://superdefaults.com).

Schedule, list, update, snooze, dismiss, delete, and share reliable short-term and multi-year recurring phone alarms directly from **Claude**, **ChatGPT**, **Gemini**, **Cursor**, **VS Code**, or any MCP-compatible client—synced straight to the Clock++ mobile app.

> **Open-Core Scope:** This repository contains the open-source MCP server (`src/clockpp_mcp/`), client-side AES-256-GCM E2EE envelope engine, interactive Chronos Glass MCP Apps HTML card, and OpenAPI/JSON schemas. The Android/iOS Flutter mobile app and hosted backend are maintained separately.

---

## Hosted Remote MCP (Fastest — Zero Local Setup)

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

### Claude (Web, Desktop, Mobile & Claude Code)
Add `https://clock.superdefaults.com/mcp` in **Claude → Plugins → Add → Add custom connector** (or via [Connect Hub](https://clock.superdefaults.com/connect)), or run:
```bash
claude mcp add --transport http clockpp https://clock.superdefaults.com/mcp
```

### Gemini CLI Extension
```bash
gemini extensions install https://github.com/ash007osh/clockpp-mcp
```
Or add the HTTP server directly:
```bash
gemini mcp add --transport http clockpp https://clock.superdefaults.com/mcp
```

### ChatGPT, Cursor, VS Code & Any MCP Client
Connect a Streamable HTTP MCP server at `https://clock.superdefaults.com/mcp`. Authentication uses **OAuth 2.1 + PKCE (S256)** with Dynamic Client Registration (RFC 7591), Client ID Metadata Documents (CIMD), Resource Indicators (RFC 8707), and Token Revocation (RFC 7009).

---

## Run Locally via Stdio (With Client-Side AES-256-GCM E2EE)

Want zero-knowledge encryption where alarm titles and notes are encrypted locally before leaving your machine? Run the open-source stdio MCP server directly from this repo:

```bash
pip install -e ".[dev]"
pytest
```

Mint an agent token and copy your E2EE key inside the Clock++ app (**Account & Assistants**), then add this to your MCP client config (e.g., `claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "clockpp": {
      "command": "clockpp-mcp",
      "env": {
        "CLOCKPP_API_URL": "https://clock.superdefaults.com",
        "CLOCKPP_AGENT_TOKEN": "ckpp_ag_...",
        "CLOCKPP_E2EE_KEY": "<base64url-256-bit-key>"
      }
    }
  }
}
```

When `CLOCKPP_E2EE_KEY` is set, [`AesGcmEngine`](./src/clockpp_mcp/crypto.py) encrypts `title` and `description` locally into `e2ee:v1:<key_id>:<base64url(nonce || ciphertext || tag)>` envelopes before calling the API, and decrypts responses locally.

---

## Available MCP Tools (11)

| Tool | Purpose | Safety Annotations |
| :--- | :--- | :--- |
| `get_current_time` | Read current UTC timestamp & Unix epoch to compute relative alarms | Read-only, Idempotent |
| `create_alarm` | Schedule short-term or multi-year recurring phone alarms (`NONE`, `DAILY`, `WEEKLY`, `MONTHLY`, `YEARLY`) with optional `wearable_lead_seconds` | Write, Non-destructive, Alarm Card UI |
| `list_alarms` | List scheduled alarms ordered chronologically with status, priority, source, or UTC window filters | Read-only, Idempotent, Alarm Card UI |
| `get_alarm` | Fetch a single alarm by UUID | Read-only, Idempotent |
| `update_alarm` | Reschedule or edit an alarm's title, notes, time, recurrence, priority, or status | Write, Destructive, Idempotent, Alarm Card UI |
| `snooze_alarm` | Delay an active or upcoming alarm by 1–1440 minutes (default 10) | Write, Destructive, Alarm Card UI |
| `dismiss_alarm` | Dismiss a one-shot alarm or advance a recurring alarm to its next occurrence | Write, Destructive, Idempotent, Alarm Card UI |
| `delete_alarm` | Permanently delete a scheduled alarm from Clock++ | Write, Destructive, Idempotent |
| `share_alarm` | Create a public Clock++ Together share link & 8-char code for an alarm or shared timer (`5–86400s`) | Write, Non-destructive, Open-world |
| `list_shared_alarms` | List active Clock++ Together shared alarms/timers and each participant's live wake-up status | Read-only, Idempotent |
| `join_shared_alarm` | Join a shared Clock++ Together alarm or timer by its 8-character code | Write, Non-destructive, Idempotent, Open-world |

---

## Android Closed Beta

Clock++ for Android is currently in free Google Play closed beta:
1. Join the open tester Google Group: https://groups.google.com/g/clockpp-testers
2. Opt in & install on Google Play: https://play.google.com/apps/testing/co.clockpp.clock_plus_plus

---

## Repository Structure

- [`src/clockpp_mcp/server.py`](./src/clockpp_mcp/server.py) — Standalone `MCPServer` + `ClockMcpToolkit` exposing all 11 tools
- [`src/clockpp_mcp/crypto.py`](./src/clockpp_mcp/crypto.py) — Client-side AES-256-GCM E2EE envelope engine (`e2ee:v1:`)
- [`src/clockpp_mcp/mcp_ui.py`](./src/clockpp_mcp/mcp_ui.py) — Interactive Chronos Glass Alarm Card (`ui://clockpp/alarms`, SEP-1865 + OpenAI Apps SDK)
- [`tests/`](./tests/) — Unit, E2EE wire-encryption, and contract tests (`pytest`)
- [`server.json`](./server.json) — Official MCP Registry manifest (`com.superdefaults/clockpp`)
- [`gemini-extension.json`](./gemini-extension.json) — Gemini CLI extension manifest
- [`connectors/chatgpt/`](./connectors/chatgpt/) — ChatGPT MCP & plugin manifests
- [`specs/`](./specs/) — Tool schemas, alarm JSON schema, and OpenAPI 3.1 spec

---

## Security & Privacy
- **Granular OAuth 2.1 Scopes:** `alarms:read` and `alarms:write` only.
- **Instant Revocation:** Revoke any connected assistant inside the Clock++ app under **Account & Assistants** or via `POST /oauth/revoke`.
- **Optional Zero-Knowledge E2EE:** Encrypt titles and notes locally with AES-256-GCM via `CLOCKPP_E2EE_KEY`.
- **Support:** `support@superdefaults.com`

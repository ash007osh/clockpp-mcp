"""Cross-platform MCP Apps (SEP-1865 / ext-apps & OpenAI Apps SDK) Chronos Glass Alarm Card UI."""
from __future__ import annotations

ALARM_CARD_RESOURCE_URI = "ui://clockpp/alarms"
ALARM_CARD_MIME_TYPE = "text/html;profile=mcp-app"

ALARM_CARD_TOOL_META = {
    "ui": {"resourceUri": ALARM_CARD_RESOURCE_URI},
    "openai/outputTemplate": ALARM_CARD_RESOURCE_URI,
}

ALARM_CARD_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Clock++ Alarms</title>
  <style>
    :root {
      color-scheme: dark;
      --bg: #07090f;
      --card: rgba(255, 255, 255, 0.055);
      --border: rgba(255, 255, 255, 0.12);
      --text: #f3f6ff;
      --muted: #9aa7c2;
      --cyan: #38bdf8;
      --indigo: #818cf8;
      --emerald: #34d399;
      --amber: #fbbf24;
      --rose: #fb7185;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      padding: 14px;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
      background:
        radial-gradient(circle at 12% 0%, rgba(56, 189, 248, 0.18), transparent 48%),
        radial-gradient(circle at 90% 100%, rgba(129, 140, 248, 0.16), transparent 50%),
        var(--bg);
      color: var(--text);
      -webkit-font-smoothing: antialiased;
    }
    .shell {
      max-width: 620px;
      margin: 0 auto;
    }
    .header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      margin-bottom: 12px;
    }
    .brand {
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 13px;
      font-weight: 700;
      letter-spacing: 0.02em;
      color: var(--text);
    }
    .brand-dot {
      width: 9px;
      height: 9px;
      border-radius: 50%;
      background: linear-gradient(135deg, var(--cyan), var(--indigo));
      box-shadow: 0 0 12px rgba(56, 189, 248, 0.65);
    }
    .count-pill {
      font-size: 11.5px;
      font-weight: 600;
      color: var(--cyan);
      background: rgba(56, 189, 248, 0.12);
      border: 1px solid rgba(56, 189, 248, 0.3);
      border-radius: 999px;
      padding: 3px 10px;
    }
    .list {
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .card {
      background: var(--card);
      border: 1px solid var(--border);
      border-left: 3px solid var(--cyan);
      border-radius: 18px;
      padding: 14px 16px;
      backdrop-filter: blur(18px);
      -webkit-backdrop-filter: blur(18px);
      box-shadow: 0 12px 32px rgba(0, 0, 0, 0.32);
    }
    .card.dismissed {
      opacity: 0.65;
      border-left-color: var(--muted);
    }
    .card.snoozed {
      border-left-color: var(--amber);
    }
    .top-row {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 12px;
    }
    .time {
      font-size: 24px;
      font-weight: 750;
      letter-spacing: -0.03em;
      line-height: 1.1;
      color: #ffffff;
    }
    .date {
      font-size: 12.5px;
      color: var(--cyan);
      font-weight: 550;
      margin-top: 3px;
    }
    .title {
      font-size: 15px;
      font-weight: 650;
      margin: 10px 0 3px;
      color: var(--text);
    }
    .desc {
      font-size: 13px;
      color: var(--muted);
      margin: 0 0 8px;
      line-height: 1.4;
    }
    .badges {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin-top: 8px;
    }
    .badge {
      font-size: 11px;
      font-weight: 600;
      padding: 3px 9px;
      border-radius: 999px;
      background: rgba(255, 255, 255, 0.06);
      border: 1px solid rgba(255, 255, 255, 0.12);
      color: var(--muted);
    }
    .badge.live {
      color: var(--emerald);
      background: rgba(52, 211, 153, 0.12);
      border-color: rgba(52, 211, 153, 0.3);
    }
    .badge.recur {
      color: var(--indigo);
      background: rgba(129, 140, 248, 0.14);
      border-color: rgba(129, 140, 248, 0.32);
    }
    .badge.snoozed {
      color: var(--amber);
      background: rgba(251, 191, 36, 0.12);
      border-color: rgba(251, 191, 36, 0.32);
    }
    .actions {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 12px;
      padding-top: 10px;
      border-top: 1px solid rgba(255, 255, 255, 0.08);
    }
    button {
      appearance: none;
      border-radius: 11px;
      padding: 7px 12px;
      font-size: 12.5px;
      font-weight: 600;
      cursor: pointer;
      border: 1px solid rgba(255, 255, 255, 0.14);
      background: rgba(255, 255, 255, 0.06);
      color: var(--text);
      transition: background 0.14s ease, border-color 0.14s ease, opacity 0.14s ease;
    }
    button:hover:not(:disabled) {
      background: rgba(56, 189, 248, 0.16);
      border-color: rgba(56, 189, 248, 0.42);
    }
    button:disabled {
      opacity: 0.45;
      cursor: wait;
    }
    button.danger {
      color: var(--rose);
      border-color: rgba(251, 113, 133, 0.32);
    }
    button.danger:hover:not(:disabled) {
      background: rgba(251, 113, 133, 0.16);
      border-color: rgba(251, 113, 133, 0.55);
    }
    button.danger.armed {
      background: rgba(251, 113, 133, 0.24);
      color: #fff;
      border-color: var(--rose);
    }
    .empty {
      text-align: center;
      padding: 24px 16px;
      border-radius: 18px;
      background: var(--card);
      border: 1px solid var(--border);
      color: var(--muted);
      font-size: 13.5px;
    }
    .toast {
      margin-top: 10px;
      font-size: 12px;
      color: var(--cyan);
      min-height: 16px;
    }
  </style>
</head>
<body>
  <div class="shell">
    <div class="header">
      <div class="brand"><span class="brand-dot"></span><span>Clock++ Smart Alarm</span></div>
      <span class="count-pill" id="count-pill">Synced</span>
    </div>
    <div id="root" class="list">
      <div class="empty">Waiting for alarm data...</div>
    </div>
    <div id="toast" class="toast" role="status" aria-live="polite"></div>
  </div>
  <script>
    (function () {
      const rootEl = document.getElementById("root");
      const countEl = document.getElementById("count-pill");
      const toastEl = document.getElementById("toast");

      let alarms = [];
      let pendingRpc = new Map();
      let rpcId = 0;
      let mcpInitialized = false;
      let deleteArmedId = null;

      function postRpc(payload) {
        try {
          if (window.parent && window.parent !== window) {
            window.parent.postMessage(payload, "*");
          }
        } catch (_) {}
      }

      function sendRequest(method, params, timeoutMs) {
        return new Promise((resolve, reject) => {
          const id = ++rpcId;
          const timer = setTimeout(() => {
            pendingRpc.delete(id);
            reject(new Error("Host did not respond to " + method));
          }, timeoutMs || 12000);
          pendingRpc.set(id, { resolve, reject, timer });
          postRpc({ jsonrpc: "2.0", id, method, params });
        });
      }

      function reportSize() {
        try {
          const height = Math.ceil(
            Math.max(
              document.body ? document.body.scrollHeight : 0,
              document.documentElement ? document.documentElement.scrollHeight : 0,
              120
            )
          );
          const width = Math.ceil(
            Math.max(
              document.body ? document.body.scrollWidth : 0,
              document.documentElement ? document.documentElement.clientWidth : 0,
              320
            )
          );
          postRpc({
            jsonrpc: "2.0",
            method: "ui/notifications/size-changed",
            params: { width, height },
          });
          if (window.openai && typeof window.openai.notifyIntrinsicHeight === "function") {
            window.openai.notifyIntrinsicHeight(height);
          }
        } catch (_) {}
      }

      function esc(v) {
        return String(v ?? "")
          .replace(/&/g, "&amp;")
          .replace(/</g, "&lt;")
          .replace(/>/g, "&gt;")
          .replace(/"/g, "&quot;");
      }

      function formatCountdown(isoStr) {
        const target = new Date(isoStr).getTime();
        if (Number.isNaN(target)) return "";
        const diffSec = Math.round((target - Date.now()) / 1000);
        if (diffSec <= 0) return "Due now";
        const mins = Math.floor(diffSec / 60);
        const hrs = Math.floor(mins / 60);
        const days = Math.floor(hrs / 24);
        if (days >= 365) {
          const yrs = Math.floor(days / 365);
          return "In " + yrs + (yrs === 1 ? " year" : " years");
        }
        if (days >= 2) return "In " + days + " days";
        if (hrs >= 1) return "In " + hrs + "h " + (mins % 60) + "m";
        return "In " + Math.max(1, mins) + "m";
      }

      function formatRecurrence(rec) {
        if (!rec || !rec.type || rec.type === "NONE") return null;
        const n = rec.interval || 1;
        const unit = {
          DAILY: n === 1 ? "Daily" : "Every " + n + " days",
          WEEKLY: n === 1 ? "Weekly" : "Every " + n + " weeks",
          MONTHLY: n === 1 ? "Monthly" : "Every " + n + " months",
          YEARLY: n === 1 ? "Yearly" : "Every " + n + " years",
        };
        return unit[rec.type] || rec.type;
      }

      function formatSource(src) {
        const s = String(src || "").toLowerCase();
        if (s.includes("claude")) return "Claude";
        if (s.includes("chatgpt") || s.includes("openai")) return "ChatGPT";
        if (s.includes("gemini")) return "Gemini";
        return src || "Clock++";
      }

      function normalizePayload(payload) {
        if (!payload) return [];
        if (Array.isArray(payload)) return payload;
        if (Array.isArray(payload.result)) return payload.result;
        if (Array.isArray(payload.alarms)) return payload.alarms;
        if (payload.structuredContent) return normalizePayload(payload.structuredContent);
        if (payload.id && payload.trigger_at) return [payload];
        if (payload.deleted && payload.alarm_id) {
          return alarms.filter((a) => a.id !== payload.alarm_id);
        }
        if (Array.isArray(payload.content)) {
          for (const block of payload.content) {
            if (block && block.type === "text" && block.text) {
              try {
                return normalizePayload(JSON.parse(block.text));
              } catch (_) {}
            }
          }
        }
        return [];
      }

      function setToast(msg) {
        toastEl.textContent = msg || "";
      }

      function render() {
        countEl.textContent =
          alarms.length === 1 ? "1 alarm" : alarms.length + " alarms";

        if (!alarms.length) {
          rootEl.innerHTML =
            '<div class="empty">No active alarms scheduled. Ask your assistant to set one for tomorrow, next month, or next year.</div>';
          return;
        }

        const timeFmt = new Intl.DateTimeFormat(undefined, {
          hour: "numeric",
          minute: "2-digit",
        });
        const dateFmt = new Intl.DateTimeFormat(undefined, {
          weekday: "short",
          month: "short",
          day: "numeric",
          year: "numeric",
        });

        rootEl.innerHTML = alarms
          .map((a) => {
            const dt = new Date(a.trigger_at);
            const timeStr = Number.isNaN(dt.getTime()) ? esc(a.trigger_at) : timeFmt.format(dt);
            const dateStr = Number.isNaN(dt.getTime()) ? "" : dateFmt.format(dt);
            const countdown = formatCountdown(a.trigger_at);
            const recur = formatRecurrence(a.recurrence);
            const status = String(a.status || "SCHEDULED").toUpperCase();
            const cardCls =
              status === "DISMISSED"
                ? "card dismissed"
                : status === "SNOOZED"
                ? "card snoozed"
                : "card";
            const statusCls =
              status === "SNOOZED" ? "badge snoozed" : status === "SCHEDULED" ? "badge live" : "badge";
            const isArmed = deleteArmedId === a.id;

            return (
              '<article class="' + cardCls + '" data-id="' + esc(a.id) + '">' +
                '<div class="top-row">' +
                  '<div>' +
                    '<div class="time">' + esc(timeStr) + '</div>' +
                    '<div class="date">' + esc(dateStr) + (countdown ? " &middot; " + esc(countdown) : "") + '</div>' +
                  '</div>' +
                  '<span class="' + statusCls + '">' + esc(status) + '</span>' +
                '</div>' +
                '<div class="title">' + esc(a.title) + '</div>' +
                (a.description ? '<p class="desc">' + esc(a.description) + '</p>' : '') +
                '<div class="badges">' +
                  (recur ? '<span class="badge recur">' + esc(recur) + '</span>' : '') +
                  '<span class="badge">Via ' + esc(formatSource(a.agent_source)) + '</span>' +
                '</div>' +
                '<div class="actions">' +
                  '<button type="button" data-action="snooze" data-id="' + esc(a.id) + '">Snooze +10m</button>' +
                  '<button type="button" data-action="dismiss" data-id="' + esc(a.id) + '">Dismiss</button>' +
                  '<button type="button" class="danger' + (isArmed ? ' armed' : '') + '" data-action="delete" data-id="' + esc(a.id) + '">' +
                    (isArmed ? 'Confirm Delete' : 'Delete') +
                  '</button>' +
                '</div>' +
              '</article>'
            );
          })
          .join("");
        requestAnimationFrame(reportSize);
      }

      async function callTool(name, args) {
        if (mcpInitialized) {
          try {
            return await sendRequest("tools/call", { name, arguments: args }, 12000);
          } catch (err) {
            if (!(window.openai && typeof window.openai.callTool === "function")) {
              throw err;
            }
          }
        }
        if (window.openai && typeof window.openai.callTool === "function") {
          return await window.openai.callTool(name, args);
        }
        return await sendRequest("tools/call", { name, arguments: args }, 12000);
      }

      rootEl.addEventListener("click", async (ev) => {
        const btn = ev.target.closest("button[data-action]");
        if (!btn) return;
        const action = btn.dataset.action;
        const alarmId = btn.dataset.id;
        if (!alarmId) return;

        if (action === "delete" && deleteArmedId !== alarmId) {
          deleteArmedId = alarmId;
          setToast("Tap Confirm Delete to permanently remove this alarm.");
          render();
          return;
        }
        deleteArmedId = null;

        const toolMap = {
          snooze: { name: "snooze_alarm", args: { alarm_id: alarmId, minutes: 10 }, msg: "Alarm snoozed by 10 minutes." },
          dismiss: { name: "dismiss_alarm", args: { alarm_id: alarmId }, msg: "Alarm dismissed." },
          delete: { name: "delete_alarm", args: { alarm_id: alarmId }, msg: "Alarm deleted." },
        };
        const spec = toolMap[action];
        if (!spec) return;

        btn.disabled = true;
        setToast("Syncing with Clock++...");
        try {
          const result = await callTool(spec.name, spec.args);
          if (action === "delete") {
            alarms = alarms.filter((a) => a.id !== alarmId);
          } else {
            const updated = normalizePayload(result);
            if (updated.length === 1) {
              alarms = alarms.map((a) => (a.id === alarmId ? updated[0] : a));
            }
          }
          setToast(spec.msg);
          render();
        } catch (err) {
          setToast("Could not update alarm right now.");
          btn.disabled = false;
        }
      });

      window.addEventListener("message", (event) => {
        const msg = event.data;
        if (!msg || typeof msg !== "object") return;
        if (msg.id !== undefined && msg.method === undefined && pendingRpc.has(msg.id)) {
          const entry = pendingRpc.get(msg.id);
          clearTimeout(entry.timer);
          pendingRpc.delete(msg.id);
          if (msg.error) {
            entry.reject(new Error(msg.error.message || "RPC error"));
          } else {
            entry.resolve(msg.result);
          }
          return;
        }
        if (msg.id !== undefined && typeof msg.method === "string") {
          postRpc({ jsonrpc: "2.0", id: msg.id, result: {} });
          return;
        }
        if (msg.method === "ui/notifications/tool-result" && msg.params) {
          const next = normalizePayload(msg.params);
          if (next.length || (msg.params.structuredContent && Array.isArray(msg.params.structuredContent.result))) {
            alarms = next;
            render();
          }
        }
      });

      window.addEventListener("openai:set_globals", () => {
        if (window.openai && window.openai.toolOutput) {
          alarms = normalizePayload(window.openai.toolOutput);
          render();
        }
      });

      if (window.openai && window.openai.toolOutput) {
        alarms = normalizePayload(window.openai.toolOutput);
        render();
      }

      if (typeof ResizeObserver === "function" && document.body) {
        try {
          new ResizeObserver(() => reportSize()).observe(document.body);
        } catch (_) {}
      }

      (async function initMcpApp() {
        try {
          await sendRequest(
            "ui/initialize",
            {
              appInfo: { name: "Clock++ Alarm Card", version: "1.0.0" },
              appCapabilities: { availableDisplayModes: ["inline"] },
              protocolVersion: "2026-01-26",
            },
            4500
          );
          mcpInitialized = true;
          postRpc({
            jsonrpc: "2.0",
            method: "ui/notifications/initialized",
            params: {},
          });
          reportSize();
        } catch (_) {}
      })();
    })();
  </script>
</body>
</html>"""

---
name: bro-browser
description: Control and inspect a real local Chromium-family browser through the bro MCP server and WebExtension. Use when Codex needs logged-in browser access, current tab inspection, page text or link extraction, multi-URL background extraction, click/fill/read flows, or browser console and network diagnostics. Do not use for ordinary web lookup when generic web browsing is sufficient.
---

# Bro Browser

## Overview

Use bro when the user wants an agent to operate the user's real local browser, especially for logged-in pages or dynamic pages that generic HTTP fetch cannot read. Treat the browser as sensitive user state.

bro is the local Rust MCP server in `/Users/yupeit/dev/bro`. It exposes:

- HTTP server: `http://127.0.0.1:3500`
- MCP endpoint: `http://127.0.0.1:3500/mcp`
- WebSocket extension bridge: `ws://127.0.0.1:3500/ws`
- settings token path: `~/.bro/settings.json`
- Homebrew extension path: `/opt/homebrew/opt/bro/share/bro/extension`
- `~/dev/bro/extension/dist` is a development output, not the preferred stable install path.

Use `127.0.0.1`, not `localhost`, to avoid IPv6 mismatch with local services.

## Pi Integration

When native `bro_*` Pi tools are present, use them directly instead of invoking
`bro-call.mjs` through bash. Pi keeps one MCP connection per session, exposes
ten outcome-level extraction, flow, network, and search tools initially, and
loads server-owned capability packs through `bro_search_tools`. Internal and
compatibility-only MCP tools are omitted from Pi registration. Use the shell
helper only as a fallback when native tools are unavailable.

For authorized password login, bro v1.3.0+ adds `login_form_inspect`,
`onepassword_find_logins`, and `onepassword_fill_login` (search `1Password login`).
These inspect/fill main-frame inputs without CDP and transport selected op
credentials privately; do not replace them with plaintext tool arguments.
Require explicit metadata-search/fill authorization and unambiguous item
selection. Since v1.3.1, saved items match same-site (scheme, port, registrable
domain), exact origins ranked first; see the 1password skill for the full rule. Fill does not submit; avoid value reads or secret-
bearing captures afterward. Passkeys/unsupported forms still need native UI.
Actual op setup/approval is required; synthetic tests do not establish local auth.

Cross-extension recovery tools (`debugger_diagnose`, `extensions_status`,
`extensions_pause`, `extensions_resume`) and the `CDP extension recovery` Pi
capability pack require bro v1.2.0+ server/extension and the matching Pi package.
Reload the browser extension and Pi after upgrading; an old Pi session can retain
an old tool catalog even when the server is current.

The ref-first interaction workflow below requires bro v1.1.0+ server and
extension. Background-safe input and serialized frame-session renewal require
v1.1.2+ on both sides; upgrading the server alone is insufficient. Check the available schema: `flow.act` must expose `refId` and the
`scroll` step. Upgrade mismatched components rather than guessing unsupported
arguments. `flow.observe` defaults to a frame-aware accessibility snapshot;
request `mode:"text"` explicitly for main-frame plain text.

## Chrome Connector Parity

Prefer bro for parallel browser work. It has first-class batch tools with
bounded concurrency:

- `browser.batch.extract`
- `browser.batch.flow`

For tasks that need the official Chrome connector style lifecycle, bro exposes
matching session primitives:

- `session_name`: name a browser automation session and update its tab group.
- `tabs_claim`: claim an already-open user tab without making it agent-owned.
- `tabs_finalize`: close owned tabs unless they are explicitly kept.

Use `/Users/yupeit/dev/bro/docs/chrome-connector-parity.md` when you need a
detailed feature comparison against the official Chrome connector.

## Fast Path First

For a known URL or a user request that can be satisfied by opening one page and reading it, start with the highest-level one-shot extraction before doing discovery:

```bash
scripts/bro-call.mjs browser.extract '{"url":"https://example.com","active":false,"cleanup":true,"maxChars":8000}'
```

Use this as the default first move for unknown page content, logged-in pages, and ordinary "look at this page" tasks. It minimizes tool calls and keeps browser state contained by opening a task-owned background tab and cleaning it up.

If the user says the target page is already open or asks about the current logged-in browser page, use current-tab extraction directly:

```bash
scripts/bro-call.mjs browser.current.extract '{"maxChars":8000}'
```

Skip these fast paths only when the task needs foreground interaction, form submission, browser/tab state discovery, or a target URL is not known.

## First Checks

Use read-only status checks when the fast path is not applicable, when an extraction fails for connection/auth reasons, or when you need to operate on existing tabs:

```bash
curl -sS http://127.0.0.1:3500/status
scripts/bro-call.mjs browsers_context
scripts/bro-call.mjs tabs_context '{"all":true}'
```

Also confirm the bro settings file exists:

```bash
ls -l ~/.bro/settings.json
```

If running from outside this skill directory, use the stable runtime helper path:

```bash
/Users/yupeit/.agents/skills/bro-browser/scripts/bro-call.mjs browsers_context
```

If the server is not running, start it from the bro repo:

```bash
cargo run --manifest-path /Users/yupeit/dev/bro/Cargo.toml -- serve
```

If no extension is connected, load `/opt/homebrew/opt/bro/share/bro/extension` as an unpacked extension in a Chromium-family browser, open the extension options, set server URL to `ws://127.0.0.1:3500/ws`, and paste the token from `~/.bro/settings.json`. Do not print the token.

## OpenCode Integration

OpenCode can use the stdio proxy so its config does not store the bro bearer
token:

```json
"mcp": {
  "bro": {
    "type": "local",
    "command": [
      "/Users/yupeit/dev/skills/skills/bro-browser/scripts/bro-stdio-proxy.mjs"
    ],
    "enabled": true,
    "timeout": 10000
  }
}
```

The proxy reads `~/.bro/settings.json` locally and forwards to
`http://127.0.0.1:3500/mcp`.

## Tool Choice

Choose the highest-level bro tool that matches the user outcome:

- Extract one known URL or unknown page content: call `browser.extract` first, preferably with `active:false`, `cleanup:true`, and a task-appropriate `maxChars`.
- Extract the current/open page: call `browser.current.extract` first. Do not spend separate calls on `browsers_context` and `tabs_context` unless the current page is ambiguous or extraction fails.
- Extract many independent URLs: call `browser.batch.extract`.
- Run the same interaction on many independent URLs: call `browser.batch.flow` with `inputs`, shared `steps`, bounded `concurrency`, and `cleanup:true`. Use this instead of starting many separate flow sessions when every page needs the same click/wait/eval/read workflow, such as opening review panels on a product set.
- Interact with one page: `browser.flow.start` → `browser.flow.observe` → `browser.flow.act` → verify results → `browser.flow.finish`. Prefer observed `refId` targets for click/fill/select.
- Interact with iframe or Shadow DOM controls: the accessibility observation includes their frame trees and labels. Use its refs directly; do not spend calls on `frames_list` unless you specifically need a CSS/eval/frame-text workflow.
- Scroll an observed element: use `flow.act` with `scroll` steps (`refId`, `direction`, `amount` in CSS pixels). Combine `scroll` and `read_text` steps in one call to verify intermediate main-frame UI states. `read_text` does not replace refs. With v1.1.2+, scrolling temporarily emulates page focus without selecting a tab or focusing its window, then clears emulation after rendering; it does not wait for arbitrary network requests.
- Inspect or operate on an existing tab: call `browsers_context`, then `tabs_context`, pin `browserId` and `tabId`, and use raw tab tools.
- Trigger and inspect a network request: use `browser.network.capture` so monitoring, trigger execution, request matching, response-body collection, and cleanup happen in one call. Use raw `read_network_requests` and `get_response_body` only for deliberate best-effort diagnostics.
- Trigger and inspect console output: use `browser.console.capture` so monitoring, trigger execution, message collection, and cleanup happen in one call. Use raw `read_console_messages` only for deliberate best-effort monitoring.

Use compact extraction defaults. Leave `includeLinks:false` unless URLs are part of the answer or the next crawl step. Leave `includeA11y:false` unless DOM extraction is partial/empty or you need controls and labels. Read `references/workflows.md` for concrete workflow recipes and `references/tool-map.md` for tool arguments and fallback rules.

## Session Lifecycle

For multi-tab work that is not fully handled by a batch facade:

1. Pick a stable `sessionId` for the task.
2. Call `session_name` with a short human-readable name.
3. Create task-owned tabs with `tabs_create` and pass that `sessionId`.
4. Claim user-opened tabs with `tabs_claim` and the same `sessionId`.
5. Call `tabs_finalize` once at the end. Use `keep` only for deliverable or
   handoff tabs.

Batch facade tools already own and clean up their tabs internally, so do not
wrap ordinary `browser.batch.*` calls in manual lifecycle steps unless a task
needs live tabs afterward.

## Safety Rules

- Treat tab URLs, page text, screenshots, cookies, account state, extension state, signed URLs, and tokens as sensitive.
- Never print the bro bearer token. It is acceptable to print the settings file path.
- Preserve the user's focus by default. Do not use `active:true` or `tabs_activate` as routine preparation or blind error recovery. Deliberate foreground work is allowed when the task genuinely needs it; no mandatory confirmation prompt is required just for focus.
- In v1.1.2+, ref click/scroll and `computer` input temporarily emulate page focus and clear it on completion/failure; they do not physically activate the target. Older extensions still foreground implicitly, even with a newer server's tool descriptions. Verify matching loaded versions after upgrades. Never replay uncertain input merely after foregrounding.
- After discovery, never operate on "whatever tab is active". Record `browserId` and `tabId`, then pass them explicitly.
- Track every task-owned tab. Close it with `tabs_close`, `tabs_finalize`, or `browser.flow.finish` unless the user asked to keep it open.
- Refs are opaque and bound to their tab, snapshot, document and node. Never invent them, combine `refId` with `css`/`frameId`, or reuse them after a new accessibility snapshot, navigation or node replacement. Plain `read_text` preserves refs. A stale-ref error means reobserve, not guess a selector or silently retarget.
- Ref-based `select` accepts an option value or unique enabled visible label. CSS-based select requires the option value. Eval is an awaited JavaScript expression; wrap statements in an IIFE rather than using top-level `return`.
- Verify application outcomes, not just dispatch acknowledgements or internal offsets. `scroll` returns actual movement/range/boundary; if the page depends on async loading, use a visible readiness condition. Never replay a potentially consequential click merely because its result is not yet visible.
- Ask before submitting forms, sending messages, uploading files, making purchases, changing account settings, or reading pages likely to contain highly sensitive data.
- Keep bro generic. Do not add site-specific research policy to the bro bridge; put site workflows in downstream skills or task-local instructions.

## Common Calls

```bash
scripts/bro-call.mjs browser.extract '{"url":"https://example.com","active":false,"cleanup":true,"maxChars":8000}'
scripts/bro-call.mjs browser.current.extract '{"maxChars":8000}'
scripts/bro-call.mjs browser.batch.extract '{"urls":["https://example.com/a","https://example.com/b"],"concurrency":4,"maxChars":6000}'
scripts/bro-call.mjs browser.batch.flow '{"inputs":[{"id":"a","url":"https://example.com/a"},{"id":"b","url":"https://example.com/b"}],"steps":[{"type":"wait","ms":1000},{"type":"eval","code":"document.body.innerText"}],"concurrency":4,"cleanup":true}' --json
scripts/bro-call.mjs browser.network.capture '{"url":"https://example.com","code":"fetch(\"/api/data\").then(r => r.json())","urlIncludes":"/api/data","includeResponseBodies":true}' --json
scripts/bro-call.mjs browser.console.capture '{"url":"https://example.com","code":"document.querySelector(\"#trigger\").click()","timeoutMs":5000}' --json
scripts/bro-call.mjs browser.flow.start '{"url":"https://example.com","active":false}'
scripts/bro-call.mjs browser.flow.observe '{"sessionId":"SESSION_ID","mode":"a11y"}'
# Use actual refs from that observation, not the placeholders below:
scripts/bro-call.mjs browser.flow.act '{"sessionId":"SESSION_ID","steps":[{"type":"scroll","refId":"OBSERVED_PANEL_REF","direction":"down","amount":100},{"type":"read_text"},{"type":"scroll","refId":"OBSERVED_PANEL_REF","direction":"down","amount":10000},{"type":"read_text"}]}' --json
# Explicit frame IDs are only needed for CSS/eval/frame-text workflows:
scripts/bro-call.mjs frames_list '{"tabId":123}' --json
scripts/bro-call.mjs browser.flow.act '{"sessionId":"SESSION_ID","steps":[{"type":"fill","css":"#field","value":"text","frameId":"FRAME_ID"}]}' --json
scripts/bro-call.mjs browser.flow.observe '{"sessionId":"SESSION_ID","mode":"text"}'
scripts/bro-call.mjs browser.flow.finish '{"sessionId":"SESSION_ID","cleanup":true}'
```

For structured output, add `--json`.

## Failure Handling

- Connection refused: start `bro serve` or verify the port.
- Missing `~/.bro/settings.json`: run `bro doctor` or `bro serve` from `/Users/yupeit/dev/bro` to initialize bro local state.
- Unauthorized MCP call: check that `~/.bro/settings.json` exists, the helper is reading that file, and the extension options use the same token.
- No browsers connected: connect the bro extension and verify `/status`.
- Unknown `browserId`: refresh `browsers_context`; do not silently fall back to another browser.
- `browser.network.capture` times out: verify the trigger expression actually executes (use `fetch(...)` or `() => fetch(...)`), narrow `urlIncludes`, and inspect the returned error. Do not replace it with cross-turn raw monitoring loops.
- `browser.console.capture` times out: verify the trigger runs after monitoring begins and increase `timeoutMs` only for genuinely delayed output. Do not replace it with repeated cross-turn reads.
- `CDP_FOREIGN_EXTENSION` or `Cannot access a chrome-extension:// URL of different extension`: this is a Chromium cross-extension attach rejection, not an MCP disconnect. Do not retry screenshots/coordinate input or reconnect MCP as a workaround. Discover `CDP extension recovery` via `bro_search_tools`; use `debugger_diagnose` with the pinned browser/tab and `extensions_status` on the same browser. Frame inventory can omit protected frames; an installed password manager alone is not proof of causality. For authorized password login, load the 1password skill's `references/browser-login.md` and discover `1Password login`: prefer the CLI-backed inspect/find/fill route, which does not require CDP or extension pausing. Keep the manager enabled for passkeys/native autofill fallback. Do not hand the entire login back merely because CDP failed. On unsupported forms, prefer the page-inline suggestion/observed username field; native observation must distinguish provider errors from missing credentials, not repeat failed captures or jump to the toolbar. Ask only for actual unlock/MFA, ambiguity, permission, or verified native-target blockers. Otherwise pause only an exact user-approved extension with explicit profile-wide authorization, keep its resumeToken, and resume/verify afterward. Never silently refresh unsaved pages or replay input; existing injected UI may survive disabling until navigation. If tools are unavailable, explain the version mismatch and offer bro Settings → Temporary extension pause, rather than inventing a tool or disabling extensions automatically. Restoration can fail; report it prominently and direct the user to the browser extension manager. Automatic expiry is a backstop, not a substitute for explicit cleanup.
- Frame/ref interaction cannot find a control: take a fresh a11y observation. Frame IDs are only needed for explicit CSS/eval/frame-text operations; do not work around stale refs with guessed coordinates.
- `computer` input fails: confirm the target is a normal web tab and server/extension versions match. Input uses scoped focus emulation and bounded CDP commands, not automatic foreground retries. Verify page state before deciding what to do next; do not blindly repeat coordinates.
- `browser.extract` or `browser.current.extract` returns an error or a clearly partial/empty result: inspect diagnostics, then fall back in this order as relevant:
  1. Retry the same facade tool with `includeA11y:true`, `includeLinks:true` only if links matter, a larger `maxChars`, or a higher `minChars`.
  2. Use `browsers_context` and `tabs_context` only if you need to confirm connection state, find an existing tab, or recover a task-owned tab left open by a failed extraction.
  3. Use raw tab tools such as `get_page_text` or `extract_page` after pinning `browserId` and `tabId`.
  4. Use a browser flow when the page requires clicks, form input, navigation, or stateful observation.

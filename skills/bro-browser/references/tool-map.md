# Bro Tool Map

Prefer facade tools before raw extension tools. They encode bro's cleanup, bounded concurrency, and readiness policy.

## Facade Tools

`browser.extract`

- Use for one URL.
- Required: `url`.
- Useful options: `id`, `minChars`, `maxChars`, `maxLinks`, `includeA11y`, `includeLinks`, `cleanup`, `active`, `browserId`.
- Defaults: `maxChars:8000`, `includeLinks:false`, `includeA11y:false`, `cleanup:true`, `active:false`.
- Output includes status, text, optional links, and diagnostics.

`browser.current.extract`

- Use for the current/default active tab when the user says the page is already open.
- Useful options: `id`, `minChars`, `maxChars`, `maxLinks`, `includeA11y`, `includeLinks`, `browserId`.
- Defaults: `maxChars:8000`, `includeLinks:false`, `includeA11y:false`.
- Prefer this over `browsers_context` + `tabs_context` + raw text reads when the current page is unambiguous.

`browser.batch.extract`

- Use for multiple independent URLs when links or diagnostics matter.
- Provide either `urls` or `inputs`; do not provide both.
- Defaults: `concurrency:6`, `maxChars:8000`, `includeLinks:false`, `cleanup:true`, `active:false`.
- Use `inputs` with `{id,url}` when stable IDs matter.

`browser.batch.flow`

- Use for multiple independent URLs that need the same ordered interaction, such as opening the same modal on every product page and reading structured page data.
- Provide either `urls` or `inputs`; do not provide both.
- Required: `steps`.
- Step types: `goto`, `eval`, CSS-based `click`/`fill`/`select`, `wait`, and `read_text`. These newly created tabs have no prior snapshot refs; do not pass `refId` or ref-only `scroll` steps.
- Defaults: `concurrency:6`, `timeoutMs:12000` per URL, `cleanup:true`, `active:false`.
- Prefer this over many separate `browser.flow.start` + `browser.flow.act` + `browser.flow.finish` calls when the per-page workflow is identical.

`browser.console.capture`

- Use when an action or JavaScript expression should emit console logs or exceptions.
- Required: `url`, `code`.
- Monitoring, trigger execution, collection, and cleanup remain inside one call.

`browser.network.capture`

- Use when an action or JavaScript expression should trigger inspectable requests.
- Required: `url`, `code`.
- Matching requests, optional headers/post data, bounded response bodies, and cleanup remain inside one call.

`browser.flow.start`

- Use for a single stateful page interaction.
- Required: `url`.
- Defaults: `active:false`, `cleanup:true`.
- Save `sessionId`.

`browser.flow.observe`

- Required: `sessionId`.
- v1.1.0+: `mode:"a11y"` by default, including iframe trees and Shadow DOM labels. Use `mode:"text"` explicitly for main-frame plain text.
- A new a11y observation replaces previous refs for this tab.

`browser.flow.act`

- Required: `sessionId`, `steps`.
- Step types: `goto`, `eval`, `click`, `fill`, `select`, ref-only `scroll`, `wait`, `read_text`.
- Prefer latest-snapshot `refId` for click/fill/select; refs identify their own frame. Do not combine with CSS/frameId. Ref select accepts an option value or unique visible label.
- `scroll` requires `refId`, with direction up/down/left/right and amount 1–10000 CSS pixels (defaults: down/400). In v1.1.2+ it uses scoped page-focus emulation without physical activation and synchronizes rendering; the result includes actual before/after offsets, delta, moved and boundary.
- Batch `scroll → read_text → scroll → read_text` when stages are known. `read_text` does not replace refs, so no new discovery/observation call is needed between these steps.
- Use `frames_list` only for deliberate CSS/eval/frame-text workflows. `read_text` without frameId reads the main frame.
- Stops at first failed step and returns prior step results plus failure location.

`browser.flow.finish`

- Required: `sessionId`.
- Use `cleanup:true` unless the user asked to keep the tab.

## Raw Browser Tools

Use raw tools when operating on an existing tab, debugging, uploading, or using page primitives unavailable through flow.

- `browsers_context`: list connected browser instances and browser IDs.
- `tabs_context`: list tabs; pass `all:true` for a full listing.
- `session_name`: name a multi-tab automation session.
- `tabs_claim`: attach an existing tab to a session without marking it owned.
- `tabs_finalize`: close owned session tabs not listed in `keep`.
- `tabs_create`: create a tab; default to `active:false`; pass `sessionId` to make it session-owned.
- `tabs_close`: close a known tab ID.
- `navigate`: navigate a known tab.
- `get_page_text`: compatibility/internal text primitive; prefer extraction or flow tools.
- `read_page`: native frame-aware accessibility snapshot; default all/compact, depth 20, 16000 chars. A new snapshot replaces old refs.
- `find`: find accessible elements by description; also creates a new snapshot.
- `click_element`: trusted click at the exact ref; uses scoped page-focus emulation without physical activation and checks actionability (v1.1.2+). Observe the application result.
- `fill_element` / `form_input`: native setters and composed events using the document-bound ref; select values or unique visible labels are supported.
- `scroll_element`: measured ref scrolling with scoped focus emulation/render preparation (v1.1.2+); prefer flow scroll/read_text batching for multi-step tasks.
- `get_element_info`: bounded JSON details and actual scroll offsets; geometry is frame-local, not top-level computer coordinates.
- `frames_list`: list frame IDs for frame-aware flow steps.
- `javascript_tool`: evaluate page JavaScript, optionally in a frame ID.
- `read_console_messages`: best-effort cross-turn console primitive; prefer `browser.console.capture`.
- `read_network_requests` and `get_response_body`: compatibility primitives; prefer `browser.network.capture`.
- `file_upload`: after confirmation, choose files through the control a user clicks (`refId` of the upload button, drop zone, or input, even when the input is hidden; or `coordinate` when the control has no ref). Pass absolute local paths in `paths`; bro catches the chooser, so no OS dialog opens. Use `drop: true` for drop-only zones or when it reports `showOpenFilePicker`. Never `browser_click` an upload button to "open" a picker: the chooser is cancelled. To upload a screenshot or generated content, save it to a file first.
- `computer`: screenshot and low-level input when DOM primitives are insufficient. Screenshots report CSS viewport/device-scale coordinate guidance. Real input temporarily emulates page focus without activating the target tab/window, then clears it (v1.1.2+). Screenshots and zoom do not require emulation. Physical foregrounding remains an explicit `tabs_activate` operation.

For tab-targeted raw tools, pass `browserId` and `tabId` explicitly. Do not depend on the active tab.

## Helper Script

The bundled helper calls bro's Streamable HTTP MCP endpoint and reads the bearer token from `~/.bro/settings.json`.

```bash
scripts/bro-call.mjs <tool-name> [json-arguments]
scripts/bro-call.mjs --list
scripts/bro-call.mjs --status
scripts/bro-call.mjs browser.extract '{"url":"https://example.com"}' --json
scripts/bro-call.mjs browser.batch.flow '{"urls":["https://example.com/a","https://example.com/b"],"steps":[{"type":"wait","ms":1000},{"type":"eval","code":"document.title"}],"concurrency":4}' --json
```

Use `--json` when you need `sessionId`, structured diagnostics, or exact result fields.

## Error Interpretation

- `No browsers connected`: the server is up but no extension authenticated over `/ws`.
- `Browser ... not found`: refresh `browsers_context`; never silently retarget.
- `requires tabId`: choose a tab first with `tabs_context` or create one with `tabs_create`.
- Stale/unknown ref or frame element not found: reobserve a11y; do not guess replacement refs. Use frames_list only when explicitly targeting CSS/eval/frame-text contexts.
- Scroll moved=false with boundary=true: no movement was needed/possible at that boundary. boundary=null means an unsupported writing-mode origin; do not invent a limit.
- Internal scroll offsets are not a substitute for visible application state. Rendering synchronization does not settle arbitrary network requests; use a task-specific visible condition.
- CDP input timeout: do not repeat identical coordinates; confirm the target is a normal web tab and account for the screenshot's CSS-pixel/device-scale guidance.
- `partial`: extraction produced some data but readiness did not meet quality thresholds; inspect diagnostics and retry with a better method.
- Missing `~/.bro/settings.json`: bro has not initialized local state.
- HTTP 401 or unauthorized: token mismatch between the helper, server, or extension options.

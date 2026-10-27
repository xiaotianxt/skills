# Browser login through the 1Password extension

Use this workflow for a user-authorized login to a specific website using the
installed 1Password UI or the scoped CLI-backed bro tools. Credentials should
pass locally from 1Password to the site, not through model-visible tool
arguments/results, clipboard, plaintext argv or temporary files.

## Browser content versus native browser UI

Use `$bro-browser` for ordinary logged-in page reading and verification. Pin
`browserId` and `tabId`; confirm the destination origin and any expected identity
provider before filling or submitting. A request to develop this skill alone is
not authorization to log into unrelated sites.

The bro source distinguishes two boundaries:

- `extension/src/background/debug-target.ts` rejects browser-internal URLs and
  pages belonging to another extension.
- `extension/src/background/cdp.ts` calls `chrome.debugger.attach`; Chrome itself
  can also refuse attachment. An attach error mentioning another extension does
  **not** prove the main tab navigated there. Check `tabs_context` separately.
- `extension/src/background/tools/computer.ts` uses CDP for both screenshots and
  input. Switching from bro DOM tools to bro `computer` does not avoid the same
  attachment restriction, nor does it give access to toolbar popups.

Do not remove these checks, disable 1Password, change extension isolation flags,
or scrape extension storage to get credentials. Native macOS UI interaction is
an alternate supported interaction surface, not a repair to Chrome's CDP limits.

## Preferred password-login route: bro v1.3.0+

Search `1Password login` via `bro_search_tools`. Pin browserId/tabId and call
`login_form_inspect`: it does not depend on CDP and returns the real origin,
documentId, short-lived formToken and visible input indices/types, without values.
Use that origin in `onepassword_find_logins` with user-approved
`confirmMetadataSearch:true` and the narrowest known account/vault scope. The
server filters Login metadata locally; only matching item/vault IDs and titles
are returned. No candidate does not prove no related account exists.

Choose an exact candidate; ask when multiple candidates are ambiguous. Call
`onepassword_fill_login` with the returned IDs/token, expectedOrigin, selected
usernameIndex and/or passwordIndex, and `confirmFill:true` within the authorized
site login. Do not put credentials into ordinary browser tools or call raw
`op item get`/`op read` in model-visible output. The broker fetches the selected
item locally, rechecks its saved origin and target document, and returns only
an allowlisted outcome. No password/OTP/passkey fields are exposed to the agent.

Filling is not submitting or proof of login. Inspect non-secret navigation/status
before a separately authorized submit; website input handlers can autosubmit.
Avoid screenshots, network/console capture, or reading field values on the
credential-bearing tab. On uncertain results, do not replay. Stop revokes a
pending fill while op authorization is outstanding, but cannot undo a mutation
already authorized at execution time.

Matching is same-site: equal scheme and port on the same registrable domain
(Public Suffix List), so `secure.chase.com` finds an item saved as `chase.com`.
Bare saved hosts count as HTTPS. No cross-site SSO guess. Candidates carry
`username`; use it when the user names an account. Zero candidates is final for
this path: do not run `op item list`/`op item get` in bash, filter by title, or
switch to Peekaboo/native UI to get around it. Ask the user to add the URL to
the item (or fill it themselves). If the tool reply still says
`"matching":"exact-origin"`, the installed bro is older than this behavior;
report that instead of working around it. Main-frame
inputs only; Shadow DOM/iframe controls, passkeys, and MFA are not implemented by
this path. The extension need not be paused for inspect/fill. If CLI is not
configured or access approval times out, ask for that specific setup/unlock step;
do not change authentication settings or create service accounts automatically.
The local real-op integration was not verified at release time because auth and
metadata retrieval did not complete; only the synthetic-provider pipeline passed.
Details and reproducible tests: `/Users/yupeit/dev/bro/docs/onepassword-login.md`.

## Required branch after CDP attach rejection

A request to log into a named website with 1Password already authorizes scoped
login for that site. Do not terminate the flow and tell the user to perform the
entire login merely because CDP attach failed. First try the CLI-backed
inspect/find/fill route above for password login. Use the native route below only
for unsupported forms, passkeys or a deliberate fallback; announce necessary
foreground interaction. Keep the pinned
browser/tab and flow alive until success or a concrete user-only blocker. If an
older extension returns only the raw cross-extension error, take the same branch;
the `CDP_FOREIGN_EXTENSION` marker is helpful, not a prerequisite.

Do not substitute `extensions_pause` when the next step requires 1Password to
fill a password or use a passkey. Do not use the toolbar as the first fallback.
A sparse AX tree or failed screenshot is not proof that no saved login exists.
Ask the user only for the specific blocking action: unlock/MFA, choose between
accounts, enable a required OS permission, or identify a safe target after the
bounded native observation path actually failed.

## Native UI route (Peekaboo)

Check the installed version's help before using these commands. The observation
helper below targets the Peekaboo 4.5.0 output shape; runtime failures remain
explicit and are not treated as empty page results. This requires a graphical
macOS session.

```bash
peekaboo permissions --json
peekaboo app list --json
peekaboo window list --app "$BROWSER_BUNDLE_ID" --json
```

Discover the actual browser rather than assuming Google Chrome, Arc, or Chrome
for Testing. Include Helium (`net.imput.helium`); a hardcoded browser-name filter
previously missed the user's real browser and incorrectly reported no windows.
Pin its app/PID and exact window ID and reconcile the visible tab
with bro's target. Native window IDs and bro tab IDs are different namespaces.
If inventory is empty/partial or the intended window is not identifiable, stop
and ask the user to bring the target browser window onscreen. Do not click an
unrelated window or guess coordinates. Never grant OS permissions automatically.

Tell the user before foreground interaction. Prefer an exact-window AX snapshot
without screenshots. Snapshot output can still contain usernames or secrets:
inspect locally and expose only the necessary non-secret labels, element IDs,
roles, and snapshot ID. Do not dump the full tree or JSON into the conversation.
Do not inspect password/OTP field values, reveal controls, or unrelated items.

Use the bundled helper instead of writing ad hoc JSON filters. Resolve `HELPER`
relative to this skill directory (`scripts/observe-login.py`). Verify the target
is the authorized public login page before passing `--public-login`; do not use
it on a vault, item detail, or authenticated account view.

```bash
python3 "$HELPER" --app "$BROWSER_BUNDLE_ID" --window-id "$WINDOW_ID" --public-login --stage ax
# Only when AX is sparse: opt into web-content focus, not another identical AX read.
python3 "$HELPER" --app "$BROWSER_BUNDLE_ID" --window-id "$WINDOW_ID" --public-login --stage web-focus
# Only if controls are still missing: exact-window, host-local Vision OCR.
python3 "$HELPER" --app "$BROWSER_BUNDLE_ID" --window-id "$WINDOW_ID" --public-login --stage ocr
```

The helper emits canonical control kinds, fresh IDs/bounds and a snapshot, never
field values or arbitrary AX/OCR text. It handles null/error payloads and deletes
its caller-owned screenshot. It does not click, choose an account, infer that a
`sign_in` label belongs to 1Password rather than the bank, or guarantee a complete
inventory. Exact label matching is deliberately conservative. All later input
must preserve the same window and explicit Bridge/local route as the snapshot.

- `no_allowlisted_login_controls` after `ax`: use `web-focus`; do not jump to the toolbar.
- Still sparse after `web-focus`: use `ocr` on the same verified public page.
- `provider_evidence_mismatch`: the observation is invalid. Rediscover the exact
  window and inspect `peekaboo bridge status --json`; recapture once only after
  correcting/revalidating target or host state. If it persists, report a native
  observation/provider blocker. Do not re-run the same failed OCR command,
  claim that the popup has no items, or loosen evidence validation.
- `web_focus_receipt_required`: the host refused the focus action before dispatch.
  A fresh exact-window observation is required; if it cannot be obtained, report
  a native-provider blocker. Do not claim `--web-focus` worked or keep repeating it.
- `capture_target_changed`: discard the observation. Rediscover and revalidate
  the exact window/host, then recapture once. Never reuse coordinates from the
  invalid capture. Persistent failure belongs to the native provider, not the
  password manager's item inventory.
- `controls_observed`: identify the intended control before input. OCR entries
  are non-actionable; never pass their IDs to `click --on`. For a deliberate OCR
  click, use its global bounds with the exact snapshot/window receipt and the
  installed CLI's `click --at ... --global --snapshot ...` syntax. Multiple
  `Sign in` labels require identifying the overlay versus the site's submit.

For an actionable AX control only:

```bash
peekaboo click --app "$BROWSER_BUNDLE_ID" --window-id "$WINDOW_ID" \
  --snapshot "$SNAPSHOT_ID" --on "$ELEMENT_ID" --foreground
```

If additional raw observation is necessary beyond the helper, set `PRIVATE_TMP` to a mode-0700 directory made with
`mktemp -d "${TMPDIR:-/tmp}/1password-ui.XXXXXX"` and install an EXIT trap to
remove it. Process the raw AX JSON locally without printing field values. If
sanitization cannot confidently exclude sensitive values, ask the user to select
the matching login manually. Use explicit cleanup. Do not use Peekaboo `--analyze`, remote AI, screen-wide captures, or vault/item-detail screenshots. For an explicitly authorized login test, if AX cannot expose the inline button, an exact-window login-page capture may be processed entirely locally with macOS Vision OCR. Emit only allowlisted control labels and coordinates, never the raw screenshot, usernames, passwords, or OTPs. Delete captures immediately and stop capturing once navigation leaves the public login page. If a native popup appears as a separate window, rediscover its owner and window ID; do not reuse the page's element IDs. If no unique safe target is found, stop rather than guessing.

1. Identify the exact login origin (including the legitimate SSO redirect).
2. Prefer the existing inline/top-of-page 1Password suggestion, not the toolbar popup. First use the AX → web-focus → local OCR observation path as needed. If the suggestion is absent but the username field is uniquely identified, physically click that observed Username input to trigger it. DOM `.focus()`/`.click()` did not reliably reproduce the trusted-input behavior in the local test. Distinguish the top 1Password `Sign in` from the site's form `Sign in`; use its fresh geometry and surrounding UI. Keep browser activation, input click, observation, and overlay click in one serialized native interaction where possible: losing focus can dismiss the overlay. Only use the toolbar when the inline route is unavailable. Do not assume shortcuts or invoke unrelated Quick Access.
3. If locked, ask the user to unlock 1Password with Touch ID/master password.
   Never request, type, recover, or capture the master password. Do not approve
   biometric/security prompts on the user's behalf.
4. Select only the matching site's suggested login. If multiple accounts match,
   ask which account. Do not search all vaults or open item details to discover
   secrets; if no match is suggested, ask the user to select the intended item.
5. Let 1Password autofill. Autofill may also submit depending on user settings;
   observe before clicking Sign in so login is not dispatched twice. Do not
   change autofill/autosubmit settings. Submit only within the authorized login.
6. Leave MFA/push/security-key approval to the user. An ordinary site OTP may be
   autofilled by 1Password in an authorized login, but never read or log its value.
7. Recheck the pinned tab's final origin and the requested authenticated page
   through bro. Successful clicking, disappeared password fields, or a closed
   popup do not establish login success. If attachment remains blocked, report
   native UI observations separately rather than asserting bro access is restored.

Never save a new password, overwrite an item, trust a new device, disable MFA,
change account settings, or export credentials without separate authorization.

## Verification status and handoff

Report one of: authenticated target verified; waiting for user unlock/MFA;
matching login ambiguous; native UI unavailable; login attempted but unverified.
Keep operation logs to origin, action names, and outcome; no item contents,
credentials, full SSO query strings, screenshots, or network auth payloads.

## Current regression findings (2026-10-17)

The PNC session `01a1484f-4a44-71cd-b8a1-4ce0aa545bd7` ended its first flow
immediately after attach rejection. Its later native attempt repeatedly read a
sparse AX tree, encountered an inconsistent-window-title OCR error, and clicked
the toolbar without evidence of trying the page-inline/username route. A null
AX payload also crashed an ad hoc filter. These observations do not establish
that the account is absent, locked, or closed.

The actual bro extension was still a 1.1.2 development runtime despite installed
1.2.0 files. Reloading it and querying the live manifest confirmed 1.2.0; a new
Google login test then returned the complete `CDP_FOREIGN_EXTENSION` guidance.

The new helper's parser regression tests pass. An isolated, credential-free
Chrome window on Peekaboo 4.5.0 still exposed native-provider blockers:
`inspectAccessibilityTree requires an exact process-generation window receipt`
and `Exact window changed while ScreenCaptureKit prepared its capture plan`.
They are classified separately; native autofill is **not** claimed fixed by
these documentation/parser changes. Do not disable receipt validation or silently
switch hosts to mask them. This installation uses `steipete/tap/peekaboo` 4.5.0;
Homebrew core reports a newer distribution, but switching distributions/hosts
needs its own permissions and compatibility verification, not a manual binary
replacement or an assumption that upgrading guarantees a working login.

## Verified local behavior (2026-09-17)

- **Successful authorized Chase login in Helium:** trusted/native click on Username → top 1Password suggestion → local OCR locating the unique top `Sign in` → native mouse click → bro confirmed `https://secure.chase.com/web/auth/dashboard` and a Sign out control. No password was read, no CLI credential was used, and no balances or transactions were inspected. The task-owned tab was closed afterward.
- Native coordinates came from an exact, no-shadow window capture and its current logical bounds; account for Retina scaling and window origin. Never reuse the test's coordinates or confuse page CSS coordinates (which exclude sidebars/toolbars) with screen points.
- Inspecting the installed 1Password 8.12.37.1 public code identified `com-1password-uso` → closed shadow root → `iframe#op-universal-sign-on` → extension-origin `inline/universal-sign-on/universal-sign-on.html`. Ordinary page selectors cannot reach the inner button.
- Chromium `chrome/browser/extensions/api/debugger/debugger_api.cc`, functions `ExtensionMayAttachToRenderFrameHost` and `ExtensionMayAttachToURL`, checks descendant frames and rejects foreign extension origins. This is a browser permission decision, not a 1Password API that disables all CDP.
- bro `service-worker.ts` detaches idle debugger sessions after calls. An experiment retaining the connection using a console listener still encountered the same attach error after reload and overlay appearance. Keeping CDP attached is **not a verified solution**; no claim is made about the exact browser detach event without a trace.
- Local AX inspection alone did not expose the top inline suggestion. Earlier 'no browser windows' findings were caused by selecting Chrome for Testing instead of Helium, not by a proven absence of native UI.

This verifies one inline-autofill path, not arbitrary sites, vault unlock, MFA, or CLI-based login. For experiments that enable monitoring, close the task-owned tab or explicitly stop the monitor afterward; do not leave banking-page instrumentation running.

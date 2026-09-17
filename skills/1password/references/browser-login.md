# Browser login through the 1Password extension

Use this workflow for a user-authorized login to a specific website using the
installed 1Password UI. Prefer autofill: credentials should pass from 1Password
to the site, not through the agent, clipboard, shell, or tool output.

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

## Native UI route (Peekaboo)

Check the installed version's help before using these commands; examples below
were checked against Peekaboo 4.3.0. This requires a graphical macOS session.

```bash
peekaboo permissions --json
peekaboo app list --json
peekaboo window list --app "$BROWSER_BUNDLE_ID" --json
```

Discover the actual browser rather than assuming Google Chrome, Arc, or Chrome
for Testing. Pin its app/PID and exact window ID and reconcile the visible tab
with bro's target. Native window IDs and bro tab IDs are different namespaces.
If inventory is empty/partial or the intended window is not identifiable, stop
and ask the user to bring the target browser window onscreen. Do not click an
unrelated window or guess coordinates. Never grant OS permissions automatically.

Tell the user before foreground interaction. Prefer an exact-window AX snapshot
without screenshots. Snapshot output can still contain usernames or secrets:
inspect locally and expose only the necessary non-secret labels, element IDs,
roles, and snapshot ID. Do not dump the full tree or JSON into the conversation.
Do not inspect password/OTP field values, reveal controls, or unrelated items.

```bash
# Capture output locally; do not stream raw AX data to model/tool logs.
peekaboo see --app "$BROWSER_BUNDLE_ID" --window-id "$WINDOW_ID" \
  --tree --no-screenshot --json > "$PRIVATE_TMP/ax.json"

# Use IDs from the latest scoped snapshot, never invented or stale IDs.
peekaboo click --app "$BROWSER_BUNDLE_ID" --window-id "$WINDOW_ID" \
  --snapshot "$SNAPSHOT_ID" --on "$ELEMENT_ID" --foreground
```

Before that capture, set `PRIVATE_TMP` to a mode-0700 directory made with
`mktemp -d "${TMPDIR:-/tmp}/1password-ui.XXXXXX"` and install an EXIT trap to
remove it. Process the raw AX JSON locally without printing field values. If
sanitization cannot confidently exclude sensitive values, ask the user to select
the matching login manually. Use explicit cleanup. Do not use Peekaboo `--analyze`, remote AI, screen-wide
captures, or password-manager screenshots. If a safe AX label cannot be obtained,
ask the user to open/select the extension UI rather than exporting vault content.
If a native popup appears as a separate window, rediscover its owner and window
ID; do not reuse the page's element IDs. If it is not exposed, report that boundary.

1. Identify the exact login origin (including the legitimate SSO redirect).
2. Open the observed 1Password toolbar button or inline suggestion. Prefer a
   visible button over assuming a keyboard shortcut or invoking Quick Access,
   which is a different UI. Read the current UI again after opening.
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

Local investigation on 2026-09-17 confirmed the bro CDP boundary and installed
Peekaboo command syntax. Peekaboo reported screen/accessibility permissions, but
its browser window inventory contained no renderable windows. Consequently the
native extension selection/autofill path has **not been end-to-end verified**.
Do not describe this workflow as a tested automatic-login capability until an
actual authorized login reaches and verifies the target page.

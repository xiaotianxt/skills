---
name: edstem
description: Download and incrementally update downloadable files from an authenticated EdStem course's Lessons and Resources pages. Use when the user wants a local archive or refresh of EdStem slides, PDFs, attachments, or other course materials; do not use for discussions, submissions, or lesson completion.
---

# EdStem Course Materials

Run the bundled sync script:

```bash
python3 scripts/sync_edstem.py "<course URL or ID>" "<destination>"
```

The browser must be logged into EdStem and connected through bro. Authentication stays in memory; the script uses read-only lesson endpoints and closes its tab. Resource file downloads follow Ed's form POST (`/resources/{id}/download?dl=1`, `_token` in the body); this retrieves a file without changing course state. GET requests to that route can return 404 even when the browser downloads successfully.

Rerun the command to update. `.edstem-manifest.json` skips unchanged files; the script never deletes local files.

## Course-wide Collection Workflow

- Reuse the course's existing destination and manifest for incremental refreshes. Do not restrict collection to lectures: enumerate every published lesson, including recitations, labs, project walkthroughs, activities, and solutions, plus Resources.
- Inspect each lesson's slide list and the manifest's `links`. A successful file sync does not mean linked materials have been archived.
- Hand Panopto Viewer links to `$panopto`. For Google Slides/Drive links, use the authenticated browser or a correctly scoped Google Workspace profile to export locally; anonymous export failures do not establish that the user lacks access. Keep a failed export explicitly pending.
- If collecting assigned textbook webpages, save them under the course's external-readings directory and state whether images/assets were mirrored. Do not imply HTML-only copies are complete offline books.
- Record downloaded, unchanged, failed, and link-only items separately in a concise course-local collection status note. Report recitation coverage explicitly. Preserve older files; do not silently remove stale entries or renamed lesson directories.
- When a user can download a file but the script cannot, inspect the actual browser request or frontend implementation through bro. Fix the script's request method/authentication at the source rather than treating a guessed endpoint's 404 as a missing file. Never log authentication bodies, tokens, or signed URLs.

## Completion Check

- Require a zero exit status and `failed: 0` before calling the file sync complete.
- Inspect `.edstem-manifest.json`: `files` are local; `links` still need handling.
- For **all** materials, pass that manifest to `$panopto`, then report any remaining protected links.
- Do not append `view=1` to lesson API calls: it can alter lesson progress.
- Do not scrape discussions or download submissions unless the user separately asks for them.

Run the local check after changing the script:

```bash
python3 scripts/sync_edstem.py --self-test
```

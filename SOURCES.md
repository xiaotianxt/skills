# Sources

## Included

This repo contains only user-owned skills authored here. Third-party skills
are installed separately via skills.sh and not vendored in this repo.

| Skill | Source |
| --- | --- |
| `1password` | Created in this repo for scoped secret management and browser-extension autofill; includes a verified Helium inline-autofill login, Chromium/bro boundary research, and explicit verification limits |
| `bro-browser` | Created in this repo for the local bro browser MCP workflow |
| `canvas` | Created in this repo as the local source of truth, including its bundled Canvas API and incremental course-sync CLI |
| `edstem` | Created in this repo for authenticated EdStem course-material archives |
| `ghc-offload` | Created in this repo for bounded offloading of heavy jobs to CMU GHC cluster machines over reused SSH connections |
| `gh-review-workflow` | Created in this repo as local GitHub review workflow guidance (originally collected from `~/.codex/skills/gh-review-workflow`) |
| `google-slides` | Created in this repo as adaptive presentation workflow guidance, informed by official Google Slides documentation; not benchmarked or tied to a single tool route |
| `gradescope` | Created in this repo for read-only inspection of authenticated Gradescope pages |
| `gws` | Created in this repo as Google Workspace CLI (Calendar, Gmail, Drive, Docs) governance guidance |
| `gws-shared` | Created in this repo as shared auth and safety guidance for upstream `gws-*` skills |
| `learn` | Created in this repo as evidence-based learning workflow guidance; local semantic event logger, shared Typst views, and evidence-preserving full-migration guidance added 2026-09-09 (stdlib-only, no imported code). See `skills/learn/references/logging.md`. |
| `memory` | Created in this repo as local agent history search guidance across pi, codex, and opencode |
| `ocr` | Created in this repo as OCR routing guidance |
| `panopto` | Created in this repo for authenticated Panopto lecture archives |
| `rust-systems-style` | Created here; narrowed to Rust types, unsafe/FFI, async/concurrency, and scoped verification |
| `telegram-mtproto-session` | Created in this repo as local Telegram MTProto session guidance (disabled from autonomous model invocation) |
| `things3` | Created in this repo for local Things 3 automation |

## Removed (previously vendored, now installed upstream)

The generated Google Workspace skills were previously vendored here and are now
installed directly from `googleworkspace/cli` via skills.sh:

- `gws-calendar`, `gws-calendar-agenda`, `gws-calendar-insert`
- `gws-docs`, `gws-docs-write`
- `gws-drive`, `gws-drive-upload`
- `gws-gmail`, `gws-gmail-forward`, `gws-gmail-reply`,
  `gws-gmail-reply-all`, `gws-gmail-send`, `gws-gmail-triage`,
  `gws-gmail-watch`

The following skills have their own project repos and are no longer vendored
here:

- `cx` -> `~/dev/cx/SKILL.md` (repo: xiaotianxt/cx)
- `mon` -> `~/dev/mon/SKILL.md` (repo: xiaotianxt/mon)
- `tg` -> `~/dev/tg/SKILL.md` (repo: xiaotianxt/tg)

## Retired

- `exam-review` was merged into `learn/references/exam-planning.md`, with
  scope-first collection and no mandatory full-course archive.
- `ship-ai-native-cli` was retired. Optional release/Homebrew knowledge lives
  in `docs/cli-release.md`; the former product templates remain in Git history.

- `apple-calendar-event` was merged into `calendar`, which now owns the bundled local Calendar.app audit and explicit-write helpers.
- `helium-browser-mcp` was replaced by the narrower `bro-browser` skill.
- `github`, `yeet`, and `gh-fix-ci` were removed: routing and routine `gh`/`git`
  workflow added no knowledge an agent lacks. `gh-fix-ci/scripts/inspect_pr_checks.py`
  remains in Git history.
- `design-decisions` was removed: generic decision-structure guidance that turned
  engineering judgment into form-filling. Its ADR template remains in Git history.
- `web-artifacts-builder` is upstream-owned and should be installed from
  `anthropics/skills` when needed.

## Normalization

- `learn` was added to the Included table (previously missing from SOURCES.md).
- `gh-review-workflow` source updated: originally collected from
  `~/.codex/skills/`, now authored in this repo (no upstream GitHub source).
- Backup files, `.DS_Store`, `.git`, build output, local databases, local keys,
  and generated cache data were excluded.

## Installation

Install skills using skills.sh:

```bash
npx skills@latest add xiaotianxt/skills --global --agent opencode --skill <name> -y
npx skills@latest update -g
```

For local development (no commit needed):

```bash
npx skills@latest add ~/dev/skills --global --agent opencode --skill <name> -y
```

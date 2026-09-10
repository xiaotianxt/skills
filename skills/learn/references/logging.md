# Semantic learning logs

Independent verification, regression command, and measurement limits: [logging-verification.md](logging-verification.md).

## Why

A scored response is one event, not two unrelated document edits. `scripts/learning_log.py` saves its shared evidence once; `tasklog.typ` and `errorlog.typ` read the same JSON at compile time. No dependencies beyond Python's standard library (macOS/Linux). No generated duplicate history, database server, automatic scoring, or automatic mastery inference.

## Adopt an existing workspace

```bash
python3 /path/to/learn/scripts/learning_log.py --root /exact/study/workspace attach
```

This preserves existing Typst content as a legacy baseline and adds live views backed by `learning-log/events.json` and `learning-log/view.typ`. It is safe to repeat. Do not use on the project parent when learning lives in a subdirectory. Do not delete legacy records: they remain historical evidence, not structured events. `context` explicitly reminds you to consult them. Import a legacy error only when you need to update it: use its existing ID, supply correction/action, and cite the baseline. Never invent original quotes, review dates, or scores from a summary.

For a user-authorized full migration, first archive original logs byte-for-byte under `learning-log/legacy/` with hashes and a `learning-log/README.md` source map. Import only evidenced history, labeling summaries, unknown dates/session boundaries, and old closure-rule conflicts explicitly. Thin Typst entrypoints may then replace the inline legacy baseline; retain the `// learn-log: managed view` marker so repeated attach does not rewrap them. Keep teaching notes separate from personal assessment events. Never treat an import as a new learner attempt or independent review.

New workspaces are attached by the initializer. Old workspaces are opt-in. Keep the `learning-log/` directory with the Typst files when copying or compiling; there are no runtime links to the installed skill.

## Record one meaningful learning event

```bash
python3 /path/to/learn/scripts/learning_log.py --root /exact/study/workspace record <<'JSON'
{"id":"a1","date":"2026-09-09","session":"study-1","unit":"L002","source":"Human Error PDF p2","question":"Is repeating training enough?","answer":"No; investigate why the teacher left the door open.","score":"2/3","feedback":"Assisted transfer: separates behavior from cause; specific factual questions still weak.","next":"Ask two non-leading factual questions.","errors":[{"id":"E001","status":"review","correction":"Observe behavior, investigate causes, then select an intervention.","action":"Practice specific factual questions."}]}
JSON
```

`--json '{...}'` is equivalent. Record only new information. Required: `id`, `date` (ISO local date), `session` (actual study session, not a new ID for every question), `unit`, `source`, `next`. Optional:

- `question`, `answer`, `score`, `feedback`: all required together for an attempt. Preserve the actual answer; explicitly label summaries and assisted attempts. Scores remain rubric text, not machine-inferred mastery.
- `status`: `todo|doing|review|done`; omit when unchanged. `done` requires `evidence` explaining demonstrated explanation/application/trap avoidance. The script checks evidence presence, **not its truth**.
- `errors`: only meaningful weaknesses or updates, each with `id` and `status` (`open|review|closed`). First use also requires `correction` and `action`; later updates inherit them. Optional `category` and `evidence`. No placeholder errors for unasked/unanswered questions. “I don't know” means no demonstrated skill, not endorsement of a misconception.
- Closing an error requires `evidence` citing two consecutive correct independent reviews in distinct study sessions. The agent must verify this against history; the script does not assess correctness or spacing. An assisted success within the teaching session does not qualify.
- `supersedes`: existing event ID plus explanatory `feedback` for an append-only correction. Both original and correction remain visible; context's latest state is an operational summary, not a rewritten transcript. Include the corrected state fields explicitly (including errors to reopen); supersedes alone does not undo prior fields.

Identical IDs/payloads are no-ops; conflicting reuse is rejected. Use a stable ID for a retry. Validation occurs before mutation. Directory locking serializes writers; atomic replacement commits the one JSON store. On malformed data the tool fails without rewriting it. It does not repair corrupt history silently.

## Resume cheaply

```bash
python3 /path/to/learn/scripts/learning_log.py --root /exact/study/workspace context --unit L002 --limit 2
```

Returns current unit summaries, active errors, and bounded recent events. Read older exact evidence only when needed (e.g. closing a review, correcting a score). `--limit 0` omits recent events; unit/error summaries are not truncated. Do not repeatedly read both full Typst files or rewrite their historical tables. The views are chronological evidence, not continuously rewritten dashboards. Use `context` for operational current state.

Compile PDFs only when requested or when validating a renderer change—not after every answer. `workbook.typ` remains for teaching notes/examples, not a third copy of the event. Never log maintenance work as learner progress or automatically count it as project hours.

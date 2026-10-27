---
name: learn
description: Run a persistent, evidence-based study workspace. Use only when the user asks to start or continue structured study of a course, book, technical topic, exam, or career prep, such as building a study workspace, collecting materials, quizzing and scoring, keeping an error log, or spaced review. Not for one-off explanations or answering a question about a topic.
---

# Learn

Use this skill to turn a topic into a source-grounded, interactive learning system.

## Core Principles

- Start from a learning goal, but allow it to change as evidence of the learner's needs emerges.
- Prefer source-grounded teaching over generic explanation. Identify the exact source chunk before teaching.
- Teach in small units, then ask retrieval questions before marking progress.
- Treat mistakes as the main signal. Log wrong, vague, overconfident, or ungrounded answers.
- Use spaced review, but usually only when the user asks to review or when resuming after a noticeable gap.
- Avoid material hoarding. Collect enough sources to cover the goal; do not delay learning indefinitely.

Read `references/learning-science.md` when designing a new workflow, defending the method, or revising the learning loop.

For exam preparation plans, read `references/exam-planning.md`: establish the
official scope before gathering materials, then target practice to evidence
and available time. A planning-only request does not require a new workspace
or the teaching/logging loops below.

## New Learning Workspace

When creating a new study workspace, use:

```bash
python3 /path/to/learn/scripts/init_learning_workspace.py TOPIC --path /target/parent --goal "..."
```

The script creates:

- `materials/` for source files and web caches
- `notes/` for lesson plans and ordinary notes
- `cases/` for worked examples or problem traces
- `outputs/` for compiled PDFs or exports
- `AGENTS.md` for local study rules
- `tasklog.typ` for progress, scores, and next steps
- `errorlog.typ` for misconceptions and review actions
- `workbook.typ` for worked examples, section notes, verification questions, and corrections
- `materials/source-index.md` for collected sources
- `notes/reading-sequence.md` for the first pass route

If the workspace already exists, inspect `AGENTS.md`. If `learning-log/events.json` exists, run `scripts/learning_log.py --root WORKSPACE context --limit 3` before teaching; consult legacy logs and older evidence as needed. Otherwise read `tasklog.typ` and `errorlog.typ`, then offer/adopt semantic logging before repeated updates. Read `references/logging.md` for the command schema and legacy boundary.

## Source Collection

For each topic, build a source index before deep teaching:

1. Gather likely authoritative materials: books, official docs, papers, syllabi, lectures, slides, assignments, transcripts, examples, and prior notes.
2. Prefer primary sources: official docs, textbook chapters, course pages, papers, source code, specs.
3. Convert materials into AI-readable form:
   - PDFs/books: text extraction or OCR as needed.
   - Videos/audio: transcripts with timestamps when possible.
   - Slides/images: OCR plus image references.
   - Web pages: URL plus local cache or concise source notes.
4. Record every source in `materials/source-index.md` with purpose, priority, and local path.
5. Do not copy large copyrighted texts into notes. Store local references and write original summaries.

Use specialized skills when appropriate, for example OCR/document skills for PDFs or screenshots.

## Tracking Files

For routine updates, record **one learning event** with `scripts/learning_log.py`; both Typst logs read the same store. Do not emit paired exact-text edits, rewrite summary tables, or duplicate the answer in both logs. The script handles storage, not scoring or mastery decisions. Read `references/logging.md` on first use. Preserve existing histories as legacy baselines; do not fabricate a structured backfill.

Use `tasklog.typ` for:

- learning goal and current assumptions
- scoring rubric
- lesson/chapter table
- session log
- next action

Use `errorlog.typ` for:

- misconception category
- original question
- learner answer, preserving the error
- correction
- domain-specific consequence or rule
- review action and status

Use `workbook.typ` for:

- section-level notes
- worked examples
- verification questions
- corrected explanations
- drills or transfer exercises

## Teaching Loop

For each section, chapter, lecture, or case:

1. Select a small unit from the reading sequence.
2. Read the relevant source material first.
3. Explain in the learner's language with all essential knowledge points for that unit.
4. Include at least one concrete example or system mapping.
5. Name common wrong interpretations before the quiz.
6. Ask verification questions that require retrieval and transfer, not just recognition.
7. Stop and wait for the learner's answer in the chat. Do not imply that the agent is watching a file or background channel unless the user explicitly asked for that workflow.
8. Score answers using the local rubric.
9. Record the scored response once with its source, question, learner answer, feedback, and next action.
10. Include error deltas in that same event for meaningful weak answers; both log views update together. Do not log every stylistic imperfection.
11. Only mark a unit `done` when the learner can explain, apply, and avoid the key trap.

## Review Loop

When the user asks to review, or resumes after a meaningful gap:

1. Query active errors with `learning_log.py context`; consult `errorlog.typ` for legacy errors and older review evidence.
2. Ask questions that test the old misconception without showing the correction first.
3. Only after two consecutive correct independent reviews in distinct study sessions, record `closed` with evidence citing both reviews. Assisted in-session transfer is progress, not a qualifying spaced review.
4. If still weak, keep it `review` and add a sharper review action.

Avoid unsolicited heavy review sessions; offer a brief review option when stale errors are visible.

## Failure Modes To Avoid

- Turning learning into passive summaries.
- Collecting too many materials before starting.
- Rigid goals that ignore what the learner discovers.
- Overly broad lessons with no retrieval.
- Marking progress without questions.
- Logging every tiny imperfection until the workflow becomes maintenance-heavy.
- Letting AI answer from memory when source grounding is available.

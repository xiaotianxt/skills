# Logging verification — 2026-09-09

## Independent reviews

- Design subagent challenged JSON-store complexity and unconditional token-saving claims; required preservation of legacy evidence and distinction between assisted transfer and independent review.
- Verification subagent ran isolated Python/Typst checks and found a real rendering defect: `par(block(...))` compiled but omitted evidence text. Replaced it with `block(...)`; visible PDF text is now asserted, not merely compilation success.
- The same review found CRLF normalization, missing correction feedback validation, and ambiguous/stale context provenance. Fixed with newline-preserving writes, explicit correction feedback, per-field event provenance, and removal of stale closure evidence on reopening.
- Independent follow-up: all four committed regression tests passed without skips. Temporary-only checks also verified Unicode/literal output in both PDFs, initializer idempotence/force protection, supersedes rejection without feedback, and reopening behavior. No blocking issues found in that scope.

Run maintained checks:

```bash
python3 skills/learn/scripts/test_learning_log.py
```

Python stdlib only. The PDF test requires installed `typst` and `pdftotext`; it explicitly skips otherwise. No model calls in the test suite.

## What improved—and what is not claimed

An inspected two-answer workflow used four exact-text edits. Its serialized tool arguments occupied 1,283 Unicode characters, including 195 characters of old-text matching and 710 of replacement text (JSON serialization with Python defaults and `ensure_ascii=False`). This is a character count, **not tokenizer or billing evidence**; the private transcript is not included in this skill.

With the logger, the corresponding operation is one event write per answer (two rather than four calls if invoked separately), no old-text matching, and one persisted evidence source rather than two independently maintained documents. New JSON metadata can outweigh savings on very short edits. No universal percentage or net token saving is claimed. `context --unit ... --limit ...` avoids mandatory full-history reads after adoption; legacy evidence still needs consulting until relevant items are adopted.

The implementation does not verify the truth of scores/mastery/closure evidence. It validates the storage contract; the teaching agent retains pedagogical responsibility. Concurrency is serialized with a directory flock and the store is atomically replaced; fault-injection/power-loss guarantees have not been tested. Existing learning history was preserved rather than heuristically backfilled.

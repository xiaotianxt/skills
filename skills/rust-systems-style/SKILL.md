---
name: rust-systems-style
description: Rust-specific implementation and review guidance for Rust code, async runtimes, unsafe abstractions, and FFI. Use for Rust engineering tasks, not general non-Rust work or CLI product planning.
---

# Rust Systems Style

Follow the repository's conventions and configured checks. This skill adds
Rust-specific guidance, not another general engineering policy or release
workflow. Apply only the sections relevant to the change.

## Types and APIs

- Use domain enums/newtypes when primitive arguments obscure a meaningful
  invariant; do not wrap every primitive mechanically.
- Use `From`, `TryFrom`, `AsRef`, and `AsMut` when their contracts fit.
- Return `Result` for recoverable failures. Keep production `unwrap`/`expect`
  limited to locally evident invariants; explain non-obvious invariants.
- Match closed enums exhaustively. Respect intentionally open or
  `#[non_exhaustive]` types.
- Review public re-exports, dependency types, and feature flags as API changes.
- Store canonical roots in path/layout types and derive named child paths
  through methods, rather than keeping duplicate derived fields in sync.

## Unsafe and FFI

- Keep necessary unsafe operations behind a safe interface whose invariants
  can be checked. Performance-motivated unsafe needs evidence.
- Honor `unsafe_op_in_unsafe_fn`: an unsafe function still needs explicit
  unsafe blocks for its unsafe operations.
- Put a `// SAFETY:` explanation before unsafe blocks and impls, and document
  unsafe functions/traits with a `# Safety` caller or implementor contract.
- Check ownership transfer, pointer validity, aliasing, alignment,
  initialization, lifetimes, and cleanup on each relevant failure path.
- Treat manual `Send`/`Sync` implementations as promises about all uses of the
  type. Review safe code that can affect an unsafe invariant, not only the
  edited unsafe block.

## Async and Concurrency

- Check guards held across `.await` or blocking calls and whether the chosen
  lock/runtime permits the intended behavior.
- Review cancellation and drop paths for partially completed operations and
  resource ownership. Do not add generic retry/timeout layers by default.
- Check shared-state synchronization and task lifetime at their owning types.

## Verification

Use existing project commands and select checks by the changed behavior:

- Formatting for Rust source edits; relevant compilation, tests, and configured
  Clippy checks for code changes. Do not impose stricter flags than the project.
- Exercise affected feature combinations when the change touches conditional
  compilation; do not assume all features are mutually compatible.
- Consider Miri, loom, fuzzing, or benchmarks for a specific unsafe, concurrency,
  parser, or performance risk, not as default setup work.
- Read-only reviews and prose-only edits do not automatically require a full
  build/test run. Report what was and was not verified.

For deeper review, load [rust-review-checklist.md](references/rust-review-checklist.md).
For rationale or conflicting conventions, consult [style-sources.md](references/style-sources.md).

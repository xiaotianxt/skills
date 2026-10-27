# Rust Review Checklist

Use only the sections relevant to the code under review. General engineering
and security rules remain owned by the repository and global instructions.

## Types and Compatibility

- Do newtypes/enums enforce a meaningful invariant rather than add ceremony?
- Do standard conversion traits express the actual fallibility and ownership?
- Do public signatures expose dependency types or change trait bounds?
- Are exhaustive matches and open enums handled intentionally?
- Do feature changes affect supported targets, MSRV, or downstream callers?
- Are production panics justified by a local invariant?

## Unsafe and FFI

- Is each unsafe operation necessary and its preconditions documented?
- Do safe callers preserve the unsafe implementation's invariants?
- Are pointer validity, aliasing, alignment, initialization, and lifetimes sound?
- Who owns and releases each foreign allocation, handle, or callback context?
- Are cleanup and unwinding behavior correct at the FFI boundary?
- Do manual `Send`/`Sync` impls remain valid for every allowed use of the type?
- Could nearby safe code invalidate an unsafe assumption?

## Async and Concurrency

- Can a guard survive across `.await` or block a runtime worker?
- What happens if a future is cancelled after partial progress?
- Can spawned tasks outlive resources they use?
- Are synchronization and drop behavior consistent with the ownership model?

## Targeted Evidence

- Which existing tests exercise the changed invariant or observed regression?
- Which supported feature/target combinations are affected?
- Would Miri, loom, fuzzing, or a benchmark resolve a concrete open risk?
- Are the project's existing lint settings being honored rather than expanded
  as an unrelated part of the change?

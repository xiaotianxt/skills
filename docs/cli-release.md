# CLI Release Notes

Optional reference for an explicitly requested CLI release, GitHub release
setup, or Homebrew distribution. This is not a skill or a default product
workflow. Keep the existing language, build system, and project conventions.
Adding CI or a formula does not require new commands, a rewrite, or publishing.

## Match the Requested Deliverable

- For configuration-only work, inspect the resulting workflow/formula and run
  relevant local checks. Do not create tags, push, or release unless authorized.
- For a release, inspect the project's release script, artifact naming,
  supported platforms, version source, and tap before changing them.
- Use the project's existing validation commands. Reuse results for unchanged
  code. A real-service smoke test needs a specific unresolved integration risk;
  it is not a release ritual.

## Release Assets and Homebrew

- Prefer prebuilt assets for normal installs when the project distributes
  binaries. Match the formula's OS/architecture constraints to the actual
  artifacts; do not assume a runner label guarantees an architecture.
- Make the archive layout match `bin.install` and compute the checksum from
  the exact published asset. Do not update a formula before its asset exists.
- Keep source-build dependencies confined to source builds such as `--HEAD`
  when supported, rather than requiring a compiler for a binary install.
- Inspect current project workflows and action versions instead of copying a
  fixed-version template. Do not hide deprecation warnings with runtime flags.
- Check that a release script will not include unrelated changes or publish
  unexpected branches/tags. Use the normal signed-commit flow.

## Verify the Claimed Outcome

For an authorized publish: wait for the release job, confirm the expected
assets, then update the intended tap using their exact URLs and checksums.
For an authorized local install/update: use the normal Homebrew flow and
verify the installed version and relevant formula test. Do not replace a
Homebrew-managed executable by copying a local build over it.

Report configuration prepared, release published, and local installation
verified as separate outcomes. A successful build alone proves neither of
the latter two. Do not claim end-to-end functionality from a `--help` test.

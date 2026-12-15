# Changelog

## v1.2.0-beta.1 — 2026-12-15

- Distinguish malformed hook stdin from damaged project state; parse UTF-8 bytes with BOM support.
- Explicit event arguments make PostToolUse diagnostics advisory even for malformed payloads; strict push and task checks remain.
- Add locked, atomic state CLI, previous-valid backup, explicit recovery and repair, and metadata-only diagnostics.
- Preserve existing project state and the one-command global upgrade.
- Add malformed input, Unicode, event mismatch, concurrent updates and recovery tests.

## v1.1.0-beta.1 — 2026-12-15

First public beta, packaged from the ADEP v1.1 Final local distribution.

- Add bilingual project READMEs, MIT license, architecture/workflow documentation, contribution and security guidelines, issue/PR templates, and a GitHub Actions platform matrix.
- Preserve the original v1.1 protocol, hook implementation, installer, templates, and regression tests.
- Retain one-time global installation, Leader-owned project initialization, worktree isolation, and no-exception handoff checks before authorized pushes.
- Document rollback, limitations, local security boundaries and unverified host integrations.

This is a packaging release, not a claim of new runtime features or full cross-platform validation. The existing protocol version remains v1.1.

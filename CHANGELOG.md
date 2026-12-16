# Changelog

## v1.4.0-beta.1 — 2026-12-16

- Add mandatory core-flow protection, multi-workflow architecture records, extension classification and configurable plug-in behavior.
- Integrate architecture decisions and regression evidence into S0–S9, G2/G3/G7/G8/G9, existing design records and handoff.
- Require actual enable/disable, replacement and failure-path checks where applicable; retain minimal design and security invariants.
- Preserve all previous normative rules, executable hooks, installer, settings, templates and tests. No new runtime gate or state migration.

## v1.3.0-beta.1 — 2026-12-16

- Require evidence-based reasoning and decision discipline (R0–R7) for substantial technical questions and development designs.
- Require independent pre-implementation critique for complex/high-risk decisions when subagents are available; document actual findings and resolution.
- Add classified-task design record CLI and G3 structural checks on stage updates and final delivery; invalidate stale records on rollback, level changes and recovery.
- Strengthen Worktree isolation policy, retaining explicit permission and safe serial fallback.
- Preserve v1.2 concurrency-safe state handling, existing hook configuration, project initialization and all push/handoff checks.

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

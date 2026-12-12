---
name: commit-wiki
description: Use when maintaining durable cross-session memory with a dated, commit-pinned markdown wiki, or preventing documentation from drifting from code via deterministic generation, link/test checks, and git-diff provenance gates.
---

# Commit-Pinned Wiki & Anti-Drift Documentation

## Overview

Chat context vanishes at compaction and session boundaries, and hand-maintained "current state" docs silently rot as code moves. A **commit-pinned wiki** keeps cross-session decisions, subsystem lessons, and friction accurate **without locking into a brittle external spec or lying about current code**.

## Anti-Drift Hierarchy (Push Every Doc as High as Possible)

Never rely on prose reminders ("remember to update docs") or calendar expiry dates (`stale_after`) — code rots on **git diffs**, not clock time. Place every doc at the highest enforceable level:

0. **Generated (0% drift by construction):** Derive APIs, schemas, CLI `--help`, config tables, and proof/test counts from code; CI re-runs the generator and fails on `git diff --exit-code`.
1. **Executable Claims (0% silent breakage):** Run doc code fences in CI (`doctest`/scripts) and verify every relative file link and cited symbol still exists.
2. **Git-Pinned Provenance (100% drift detection):** For high-level subsystem docs that cannot be generated, pin the page to a commit SHA and its watched source paths so CI runs `git diff <sha>..HEAD -- <paths>` and flags stale pages mechanically.
3. **Immutable History (cannot drift):** Record decisions, trade-offs, and friction in the past tense with `YYYY-MM-DD` and `repo@SHA`. When things change, append a new entry and mark the old one `[superseded by YYYY-MM-DD / <sha>]` — never erase history.

See [anti-drift-gates.md](references/anti-drift-gates.md) for deterministic CI gate patterns and a zero-dependency git-provenance checker template.

## Format-Agnostic Structure

Work with any existing repo docs/wiki folder (e.g., `docs/wiki/`, `.wiki/`, `docs/adr/`) using plain Markdown — no pre-1.0 schema lock-in:
- **`index.md`:** One-line link + summary for every page, grouped by category (`Decisions`, `Subsystems`, `Friction`, `Preferences`).
- **`log.md` (optional):** Newest-first `YYYY-MM-DD` append-only changelog so agents check recent shifts cheaply instead of scanning every page.
- **Focused topic pages:** One page per decision area, subsystem, or failure class; **cite, never copy** (link commits, PRs, issues, or transcripts by pointer rather than pasting logs).

## Three Operations

1. **Query (Before Deciding or Briefing Subagents):** Read `index.md` (and `log.md` if present), then only the relevant topic pages. Pass page paths as sparse **context pointers** to subagents rather than retyping history.
2. **Ingest (After Durable Findings):** Record non-trivial design choices, user corrections, proof boundaries, or recurring workarounds with date + `repo@SHA`; update `index.md` (and `log.md`).
3. **Lint (Deterministic + Periodic Hygiene):** Run the repo's doc-drift gates (generated diff, broken links, `git diff <sha>..HEAD -- <paths>` staleness), fix orphan pages missing from `index.md`, mark superseded claims, and delete resolved friction once eliminated mechanically via `harden-repo`.

## Friction-to-Structure Loop

When an autonomous run hits friction (retries, awkward workarounds, missing checks), log it in the wiki **and** check whether the root gap can be removed structurally via `harden-repo` (types, lint, generator, or narrower seam) instead of adding more prose.

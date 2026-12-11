---
name: commit-wiki
description: Use when maintaining durable cross-session memory for multi-session autonomous projects using a dated, commit-pinned markdown wiki that records historical decisions, friction, and subsystem facts without stale "current state" claims.
---

# Commit-Pinned Wiki Memory

## Overview

Chat context vanishes at compaction and session boundaries. A **commit-pinned wiki** is a small folder of interlinked markdown pages that carries durable decisions, subsystem lessons, and friction across autonomous sessions **without ever lying about current code**.

## Core Principle: Write History, Never the Present

Code moves faster than prose. A doc saying "X currently works this way" silently rots into a trap.
- **Date every claim:** `"On 2026-12-11, decided to retain SQLite WAL for concurrent invoice writes."`
- **Pin every code claim to a commit SHA and repo:** `"As of crstack@a1b2c3d, validate_skills.py enforces <=1024-char descriptions."`
- **Never edit history away:** When a decision or implementation changes, append a new dated/pinned claim and mark the old one `[superseded by YYYY-MM-DD / <sha>]`.
- **Cite, never copy:** Link issues, PRs, commits, transcripts, or subagent reports by pointer; do not paste raw logs into wiki pages.

## Structure

Look for an existing project wiki first (e.g., `docs/wiki/` or `.wiki/`). If none exists, create one in the agreed location with:
- **`index.md`:** One-line link + summary for every page, grouped by category (`Decisions`, `Subsystems`, `Friction`, `Preferences`).
- **Focused topic pages:** One page per decision area, subsystem, or recurring failure class, cross-linked to related pages.

## Three Operations

1. **Query (Before Deciding or Briefing Subagents):** Read `index.md` and only the relevant topic pages. Pass page paths as sparse **context pointers** to subagents rather than retyping history.
2. **Ingest (After Durable Findings):** Whenever a run yields a non-trivial design choice, user correction, formal proof boundary, or recurring workaround, update the touched topic page(s) AND `index.md` with date + commit SHA.
3. **Lint (Periodic Hygiene):** Scan for contradictions, orphan pages missing from `index.md`, broken links, and claims superseded by newer commits — mark superseded claims cleanly and remove stale friction once fixed mechanically via `harden-repo`.

## Friction-to-Structure Loop

When an autonomous run hits friction (retries, awkward workarounds, missing verification tools), log the friction in the wiki AND check whether the underlying gap can be eliminated structurally via `harden-repo` (better types, lint, script, or narrow seam) instead of adding more prose.

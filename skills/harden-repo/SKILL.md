---
name: harden-repo
description: Use when agents repeat mistakes in a repo, agent instructions (AGENTS.md/CLAUDE.md/skills) accumulate bloat or drift, or enforceable prose rules should be replaced with types, lints, CI checks, and tests and surviving prose pruned by blinded ablation.
---

# Harden Repo & Eliminate Context Pollution

## Overview

Prose instructions are the **weakest** defense against agent mistakes — nothing fails when an agent skips a paragraph, and bloated `AGENTS.md`/skill files degrade attention on every turn.

Assume every future contributor is an autonomous agent seeing only the files it opened. Make bad states impossible structurally, delete dead prose, and keep only concise instructions that earn their context budget.

## Step 1: Inventory Mistakes & Classify Every Prose Claim

1. Inspect recent commits, reverts, review corrections, and every agent-facing doc (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, rules, skills). Record byte counts before editing.
2. Group repeated mistakes into classes (any mistake occurring twice is a class).
3. Classify every individual prose claim into one of four buckets:
   - **Dead / redundant:** Restates code, types, `package.json`/Makefile scripts, or already-enforced lints, or generic platitudes ("write clean code", "be thorough"). → **Delete immediately.**
   - **Mechanically enforceable:** Can be guaranteed by architecture, types, lint/AST checks, or tests. → **Encode at the highest level (Step 2), prove it fails, then delete the prose.**
   - **External operational / security guardrail:** Real policy that code cannot yet enforce (e.g., manual prod-deploy sign-off, billing limits). → **Keep concise until code enforces it.**
   - **Irreducible judgment call:** Design taste or routing pointer that code cannot check. → **Keep only if compact, positive-framed, and justified under ablation (Step 4).**

## Step 2: Fix Each Class at the Highest Level That Works

Apply this strict hierarchy — stop at the highest level that makes the mistake impossible:

1. **Architecture:** Give each state one owner, hide internals behind deep module seams (`dependency-chop-shop`), remove legacy/dead patterns an agent could copy, replace hand-synced lists with one source of truth.
2. **Types:** Make illegal states unrepresentable via strict type signatures, branded primitives, exhaustive unions, and boundary parsing.
3. **Lints / AST / CI Checks:** When bad code still compiles, add a fast deterministic check (running identically locally and in CI) whose **error message explicitly names the approved replacement** (e.g., `"Forbidden eval() in src/calc.py:7 — use json.loads() or ast.literal_eval()"`). If legacy violations exist, ratchet so CI fails on any *new* occurrence.
   - For greenfield repos or first hardening passes, enable the language's **Day-1 Safety Lint Baseline** ([references/ablation-and-hygiene.md](references/ablation-and-hygiene.md) §3 — e.g., Rust `clippy::unwrap_used` / `undocumented_unsafe_blocks` / `await_holding_lock` + Miri, TS `strict` / `no-floating-promises`, Python strict typing + `crstack-gates test hygiene`, Go `errcheck` / `-race`) rather than waiting for the first production crash.
   - Tag every temporary compatibility shim, migration glue or workaround inline with `compat: expires: YYYY-MM-DD (#N)`. In CI, grep for these sites and reject missing or malformed tags, invalid dates and dates on or before today (UTC).
4. **Behavioral Tests:** Add targeted negative/invariant tests at public seams (`prove-behavior`).
5. **Prose (Last Resort):** Write a single crisp positive rule only when Levels 1–4 cannot catch it.

**Contract preservation guard:** When fixing existing violations while hardening, check callers and tests before altering runtime behavior or error types — never silently change a function's public contract without documenting and verifying it.

## Step 3: Prove Every New Check Fails & Maintain the Enforcement Table

1. **Able-to-fail proof:** Run every newly added lint/AST/type/test check against a real violation (historical buggy commit or deliberate scratch violation) and confirm non-zero exit with the actionable replacement message, then confirm exit `0` on the clean repo.
2. **Delete replaced prose completely:** Never leave prose instructions sitting next to the check that now enforces them.
3. **Keep a compact Rule-to-Enforcement Table in `AGENTS.md`:** Pair each active repo invariant with what enforces it (`Invariant | Enforced By`), so future agents never re-add prose for already-enforced rules — and delete the row once architecture makes the violation impossible.

## Step 4: Prune Surviving Prose (No-Ops & Blinded Ablation)

Load [references/ablation-and-hygiene.md](references/ablation-and-hygiene.md) when auditing large `AGENTS.md` files or skill suites:
- Cut **no-ops** (rules the model already obeys by default), convert **negations** into **positive** target behaviors, and collapse repeated multi-sentence concepts into crisp **leading words** and **context pointers**.
- For non-trivial surviving prose, run a pre-registered **blinded ablation** (Full vs. Domain-only vs. Minimal root) and delete any doc or skill that fails to beat the smaller baseline.

## Report

Report: byte counts before/after, each mistake class with the enforcement level picked (and why higher levels didn't apply), proof that every new check caught a real violation, and surviving prose justified by operational need or ablation.

## Reference Files

- [references/ablation-and-hygiene.md](references/ablation-and-hygiene.md) — Context-load vs. cognitive-load hygiene, positive-framing rules, blinded ablation eval protocol, and Day-1 language safety lint baselines.

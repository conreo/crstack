---
name: spec-grill
description: Use when requirements, architecture, domain ontology, or scope are ambiguous or involve irreversible decisions (schema, wire protocol, auth boundary, migrations) — resolving one-way doors via max-information questioning into an executable exit spec before coding.
---

# Spec Grill & Reversibility Triage

## Overview

Writing code against an underspecified irreversible contract wastes more time than any coding mistake. Resolve **one-way doors** upfront with minimal, high-information questions and emit a compact executable spec — then hand straight off to autonomous execution (`autopilot`).

## 1. Reversibility Triage (Skip Ceremony on Reversible Work)

Classify every open design choice before asking anything:
- **Two-way doors (decide autonomously, do not ask):** Internal module layout, helper signatures, naming, local data structures, reversible implementation details. Pick the cleanest default and state it in the spec.
- **One-way doors (must resolve before coding):** Persistent DB schemas/migrations, public API/wire/CLI contracts, auth/security trust boundaries, billing/money semantics, destructive data flows, or mutually exclusive product behaviors where no cheap experiment settles intent.

If **zero** one-way doors are ambiguous, skip interrogation entirely and proceed directly to implementation.

## 2. Maximum-Information Interrogation

When one-way doors are unresolved:
1. **Explore codebase reality first:** Read existing schemas, callers, and git history so you never ask a question the repository already answers.
2. **Ask 1–3 highest-entropy questions:** Every question must materially change the architecture or contract. Present concrete trade-offs and lead with a **(Recommended)** default so the user can approve in one word.
3. **One crisp pass (max 2):** Converge quickly — never drag the user through an endless interview or ask about two-way doors.

## 3. Executable Exit Spec

Once one-way doors are settled, write a compact spec (≤ 30 lines; file or inline) directly consumable by `autopilot` and `adversarial-review`'s Spec Axis. For multi-entity or cross-boundary domains, also emit or incrementally merge a canonical `ontology.json` (`schema_version: 1`: entities, nominal `value_types`/units, relations, roles, lifecycles, canonical derived `metrics`, `draft`/`certified` status, and physical `mappings`), gate it with `python3 -m crstack_gates ontology check` (and non-destructive `ontology merge` when updating from auto-drafted schemas), and verify coverage before coding via `ontology answerable`. When the task crosses a **UI ↔ Backend** or **Mobile ↔ API** boundary, also emit a transport-agnostic `contract.json` (`schema_version: 1`: roles, operations, idempotency, error set, response/request bounds, `cold_start_ms`/`max_p95_ms`, UI bindings) and gate it via `python3 -m crstack_gates contract check` (and `contract compat old.json new.json` for rolling/mobile clients) before coding:

```markdown
## Spec: <short name>
- **Intent:** <1–2 sentences stating exact user-visible outcome>
- **One-Way Doors Decided:** <schema / API / trust-boundary commitments>
- **Invariants (Must Never Break):** <checkable safety/correctness properties>
- **Non-Goals (Out of Scope):** <explicit exclusions to block scope creep>
- **Vertical Slices:** <2–5 ordered, independently verifiable end-to-end slices>
- **Exit Predicate:** <exact commands / assertions proving completion>
```

## Guardrails

- Never block reversible coding tasks with mandatory brainstorming ceremony.
- Never silently guess a one-way door (e.g., auth model, migration drop vs. backfill, wire breaking change) when user intent is genuinely ambiguous.

## Reference Files

- [references/reversibility-and-spec-template.md](references/reversibility-and-spec-template.md) — One-way vs. two-way door decision matrix and worked executable spec example.

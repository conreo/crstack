# Append-Only Decision Trail (`decisions.tsv`)

For long-running, multi-phase, or unattended runs, maintain one append-only TSV file (`decisions.tsv` in scratch/work dir, or `.audit/<task-slug>.tsv`; commit only when reviewers need the trail to trust the result).

## Columns

```tsv
ts	phase	decision	why	evidence	result
```

- **`ts`:** ISO8601 UTC timestamp.
- **`phase`:** Workstream/phase name (`frame`, `design`, `impl`, `verify`, `review`, `ship`, or `start` when resuming a log written by a prior run).
- **`decision`:** Concrete choice or action, one plain-English line.
- **`why`:** Plain-English rationale (no jargon tags).
- **`evidence`:** Concrete pointer (commit SHA, `file:line`, test/script command, PR URL, artifact path — never prose).
- **`result`:** Checkable outcome (`tests green`, `reverted`, `counterexample found`, `INCONCLUSIVE`, `blocked`).

## Rules

1. **Append-only:** Never edit or delete prior rows. Supersede a wrong decision with a new row citing what actually happened.
2. **Log inflection points, not noise:** Record forks chosen, verified units, pivots/reverts, blockers, and gate outcomes. Skip trivial edits.
3. **Use the sanitizer script:** Run `scripts/log-decision.sh <logfile> <phase> <decision> <why> <evidence> <result>` to strip tabs/newlines and neutralize spreadsheet formula prefixes (`=`, `+`, `-`, `@`).

## Pre-Handoff Truth Audit & Optional Second Read

Before handing back a long unattended run:
1. **Self-audit against actual commands/transcript:** Confirm every logged row maps to a real action, every evidence pointer resolves, and no abandoned pivot was omitted. Append superseding rows for any discrepancy.
2. **Attention pass:** Scan `decisions.tsv` + diff yourself for weak evidence, skipped verification, or risky assumptions. For a long or high-risk run you may instead hand that scan to a fresh read-only reviewer (a different vendor's model if one is available) — optional, never a precondition for handing back. End your report with:
   ```markdown
   ### Attention
   reviewed by <self | model>
   - <flag pointing to specific row/file, or "No flags">
   ```

# Deterministic Anti-Drift Gates (Levels 0–3)

Prose instructions ("keep docs updated") decay across sessions and contributors. Enforce doc-to-code alignment mechanically in CI or pre-commit, pushing every document to the highest level it qualifies for.

## Level 0 — Generated Docs (0% Drift by Construction)

Anything mechanically derivable from source code, schemas, proofs, or test suites must be generated, never hand-edited:
- CLI flags (`--help`), OpenAPI/JSON schemas, DB ER diagrams, metric/config tables, proof/test counts.
- **CI Gate:**
  ```bash
  ./scripts/generate_docs.sh
  git diff --exit-code -- docs/ README.md
  ```
  If a code change alters generated output without regenerating docs, CI fails immediately.

## Level 1 — Executable Claims & Link/Symbol Integrity

For guides and tutorials that include examples, file paths, or symbol names:
- Execute runnable code blocks in CI (`python -m doctest`, `cargo test --doc`, `pytest --doctest-modules`, or fenced-block harness).
- Fail CI on broken relative Markdown links (`[label](path/to/file.ext)`) and missing referenced source files.
- When a code graph tool (LSP, AST parser, or Gortex) is available, assert cited symbol names still resolve.

## Level 2 — Git-Pinned Provenance (Zero-Spec-Churn Staleness Gate)

For conceptual subsystem docs that cannot be generated from code, attach a plain, tool-agnostic provenance header (HTML comment or minimal key-value block — readable by any Markdown viewer, immune to external spec churn):

```markdown
<!-- doc-pin: commit=2516fda paths=axiomatic-ui/axiomatic_ui/dom_auditor.py,axiomatic-ui/axiomatic_ui/cli.py -->
```

A zero-dependency CI check detects **100% of potential drift** with zero false alarms on untouched files (unlike calendar `stale_after` dates):

```python
#!/usr/bin/env python3
"""Fail or warn when any watched source path changed since a doc's pinned commit."""
import re, subprocess, sys
from pathlib import Path

PIN_RE = re.compile(r"<!--\s*doc-pin:\s*commit=([0-9a-f]{7,40})\s+paths=([^\s>]+)\s*-->")

stale = []
for md in sorted(Path("docs").rglob("*.md")):
    text = md.read_text(encoding="utf-8")
    for commit, raw_paths in PIN_RE.findall(text):
        paths = [p.strip() for p in raw_paths.split(",") if p.strip()]
        missing = [p for p in paths if not Path(p).exists()]
        if missing:
            stale.append(f"{md}: missing pinned path(s): {missing}")
            continue
        diff = subprocess.run(
            ["git", "diff", "--name-only", f"{commit}..HEAD", "--", *paths],
            capture_output=True, text=True, check=False,
        )
        if diff.returncode != 0:
            stale.append(f"{md}: invalid commit pin {commit}")
        elif diff.stdout.strip():
            changed = ", ".join(diff.stdout.strip().splitlines())
            stale.append(f"{md}: watched file(s) changed since {commit}: {changed}")

if stale:
    print("DOC DRIFT DETECTED:\n  - " + "\n  - ".join(stale), file=sys.stderr)
    sys.exit(1)
print("OK: all git-pinned docs match watched sources.")
```

**Repair flow when CI flags a doc:**
1. Inspect `git diff <old-commit>..HEAD -- <paths>`.
2. Update the doc prose if semantics changed (or verify it still holds).
3. Bump `commit=<new-HEAD-sha>` in the pin (and record the change in `log.md` if notable).

## Level 3 — Immutable History (`Decisions` & `log.md`)

- Write decisions in the **past tense** with date + `repo@SHA`:
  > `On 2026-12-13 (crstack@d405447), split security-audit and perf-profile into standalone skills.`
- When a later commit reverses or replaces a decision, **never delete the old entry** — append the new dated/pinned entry and tag the old one `[superseded by YYYY-MM-DD / <sha>]`.
- Keep `log.md` newest-first by `YYYY-MM-DD` so agents catch up in O(recent changes) tokens rather than reading every page.

## Anti-Patterns to Avoid

- **Calendar-only TTLs (`stale_after`):** Cry wolf on stable code while missing breaking refactors that happened 5 minutes ago.
- **Unpinned present-tense prose ("X currently does Y"):** Silently rots into hallucination bait after compaction.
- **Copying raw logs/transcripts into wiki pages:** Bloats context; link by file path, commit, PR, or issue URL instead.

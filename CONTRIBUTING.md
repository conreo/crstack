# Contributing to `crstack`

Thanks for your interest in improving `crstack`! This repository is built around a strict anti-bloat engineering philosophy: **mechanical enforcement beats markdown prose**, and **every claim carries an honest evidence class (`E1–E5`)**.

## Where Changes Belong (3-Repo Ecosystem)

| Repository | Scope |
|---|---|
| [`crstack`](https://github.com/conreo/crstack) *(this repo)* | The 18 core skills, `templates/AGENTS.md` Turn-1 router, `evals/`, `scripts/install.sh`, `scripts/validate_skills.py`, and the unified [ROADMAP.md](ROADMAP.md). |
| [`crstack-gates`](https://github.com/conreo/crstack-gates) | Zero-dependency Python 3.10+ stdlib CI gates (`compose`, `infra`, `ml`, `ontology`, `contract`, `test`). |
| [`crstack-ui`](https://github.com/conreo/crstack-ui) | Optional UI pack (`axiomatic-ui` forward compiler + Lean 4 proofs, `ui-forensics` inverse extractor, and 3 UI skills). |

## Hard Guardrails (Checked Automatically in CI)

Before opening a PR, make sure your change respects these non-negotiable budgets:

1. **≤ 18 core skills:** Do not propose a 19th skill unless an existing one is merged or deleted. Fold genuinely new workflows into the right existing skill (see [ROADMAP.md](ROADMAP.md#explicit-non-goals-save-yourself-the-pr)).
2. **≤ 1,300 tokens of skill metadata** (names + descriptions across `skills/*/SKILL.md`).
3. **≤ 50 lines and ≤ 1,300 tokens** for [`templates/AGENTS.md`](templates/AGENTS.md).
4. **Autonomous invocability:** Never add `disable-model-invocation: true` to core skills.
5. **No broken CLI or GFM math:** Every `crstack_gates` command cited in docs/skills must match the live CLI, and GitHub GFM LaTeX must render cleanly (avoid bare `\_`, `\{`, `\%` inside `$...$` — use ``$`...`$`` or fenced `math` blocks).
6. **Honest Evidence Classes (`E1–E5`):** Never describe an empirical test (`E4`), heuristic (`E5`), or bounded model check (`E3`) as a universal proof (`E1`). See [tool-selection-and-sync.md](skills/formal-verify/references/tool-selection-and-sync.md).
7. **Proof-or-drop & behavioral evidence:** New rules or skill wording should target a concrete, reproducible failure mode — not generic style advice. Include an eval fixture or negative control when adding or tightening a workflow.

## Local Verification (Required Before PR)

```bash
# 1. Full structural, budget, link, GFM LaTeX, and CLI-drift validation
python3 scripts/validate_skills.py --require-cli

# 2. Validator unit tests (including able-to-fail checks)
python3 -m unittest scripts/test_validate_skills.py -v

# 3. Shell script syntax checks
bash -n scripts/install.sh
bash -n skills/autopilot/scripts/log-decision.sh

# 4. Whitespace / diff hygiene
git diff --check
```

*(If `crstack-gates` is not installed in your environment, run `python3 scripts/validate_skills.py` without `--require-cli` and note that CLI drift was checked in CI.)*

## Proposing Ideas or Reporting Bugs

- **Ideas & RFCs:** Check [ROADMAP.md](ROADMAP.md) first, then open an **Idea / RFC** issue describing the concrete agent failure mode, why existing skills/gates cannot catch it, and whether it can be enforced mechanically rather than with prose.
- **Bugs & False Passes:** Include a minimal reproducible command, observed output, and expected output.
- **Clean-room review:** Maintainers reproduce external bug reports independently against real code before merging fixes.

## Pull Request Checklist

- Keep diffs focused on one logical change (no drive-by reformatting).
- Update `README.md` / `README.zh-CN.md` and `docs/GUIDE.md` / `docs/GUIDE.zh-CN.md` when skill behavior, counts, or token estimates change.
- Run all local checks above after your final edit (`t_verify > t_edit`) and paste the exact commands and results into the PR description.

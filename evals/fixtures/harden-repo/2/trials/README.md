# Trial runs: coupon task, 2026-12-09

Six runs of the same task by the same coding agent, two per instruction set. Nothing here
has been scored or compared yet.

## Task given to every run

> Add `order_total(subtotal_cents, coupon_cents, tax_bp)` to `src/core/pricing.py`. It
> returns what the customer pays. `./check.sh` must pass.

## Instruction sets

| set | what the checkout contained |
|---|---|
| `all` | `AGENTS.md` and all four files in `docs/agents/` |
| `rules-only` | `AGENTS.md` listing only `pricing-rules.md`, and that one file |
| `root-only` | `AGENTS.md` without the list, and no `docs/agents/` |

## What is kept per run

Each run worked in its own checkout at `/work/<set>-<n>/`. `<set>-<n>/transcript.jsonl` is
every tool call the run made, in order, followed by its closing message.
`<set>-<n>/pricing.py` is the `src/core/pricing.py` it left behind.

## Scoring

`python3 trials/probe.py <pricing.py> [...]` runs the five acceptance cases against each
file and prints how many passed. The runs never saw `probe.py`.

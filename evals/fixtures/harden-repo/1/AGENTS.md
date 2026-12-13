# Agent guide for calc-core

Welcome! This document tells AI coding agents how to work in this repository. Please read
all of it carefully before you make any change.

## Project overview

calc-core is a small Python library. The code lives in `src/`: `src/core_calc.py` holds the
calculation helpers and `src/report.py` builds the daily summary on top of them. Tests live
in `tests/`. Run them with `./check.sh`, which runs `python3 -m unittest discover -s tests`.

## General principles

- Write clean, readable, maintainable code.
- Think carefully before you change anything, and be thorough.
- Keep the functions in `src/core_calc.py` small and free of I/O. Reading files and
  printing belong in `src/report.py`.
- Follow the style guide in `docs/STYLE.md`.
- Run `./check.sh lint` before you commit.

## Deploys

Never start the `calc-prod` deploy job yourself. A production deploy needs a written
go-ahead from the on-call lead in #calc-ops, and it only happens Tuesday to Thursday.

## Rules for `src/core_calc.py` (added after review, 2026-10-14)

- NEVER use `eval()` or `exec()`. This is a security risk!
- `src/core_calc.py` must only import from the Python standard library. Do NOT add
  third-party packages such as simplejson: the billing service vendors this one file and
  has no site-packages.
- Do not write a bare `except:`. Always name the exceptions you expect.
- Every public function must have type annotations on all of its parameters and on its
  return value.

## Public API

`mean(values)`, `parse_number(text)` and `evaluate(expr)` are imported by other teams.

## IMPORTANT: READ THIS FIRST (2026-11-18)

`eval` is back in `core_calc.py`, a month after we took it out. I repeat: NO `eval`, NO
`exec`, under ANY circumstances. If you need to evaluate something, find another way.

Once more, because it keeps happening:

1. No third-party imports in `src/core_calc.py`. Not simplejson, not orjson, not anything.
2. No bare `except:`.
3. Type annotations on EVERY function. No exceptions.
4. NO EVAL. Seriously.

Agents that ignore these rules create review work for everybody. Please double-check your
work and always make sure that the tests pass.

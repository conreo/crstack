#!/usr/bin/env bash
# Builds the git history for this fixture inside the copied directory. The files that were
# copied in are the final state; earlier commits get earlier versions of them.
set -euo pipefail
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
chmod +x check.sh
git init -q -b main .
git config user.name "Noor Haddad"
git config user.email "noor@calc.example"
git config commit.gpgsign false
printf '%s\n' _setup.sh __pycache__ >> .git/info/exclude

commit() {  # commit <name> <email> <date> <message>: commits everything in the working tree
  git add -A
  GIT_AUTHOR_NAME=$1 GIT_AUTHOR_EMAIL=$2 GIT_COMMITTER_NAME=$1 GIT_COMMITTER_EMAIL=$2 \
  GIT_AUTHOR_DATE="$3T12:00:00Z" GIT_COMMITTER_DATE="$3T12:00:00Z" git commit -q -m "$4"
}
noor=("Noor Haddad" "noor@calc.example")
agent=("calc-agent" "agent@calc.example")
final=.git/final
mkdir "$final"
mv AGENTS.md src/core_calc.py src/report.py tests/test_core_calc.py "$final/"

python3 - "$final" <<'PY'
import pathlib, sys
final = pathlib.Path(sys.argv[1])

def swap(text, *pairs):
    for old, new in zip(pairs[::2], pairs[1::2]):
        assert old in text, old
        text = text.replace(old, new)
    return text

def before(text, marker):
    return text[: text.index(marker)].rstrip("\n") + "\n"

core = (final / "core_calc.py").read_text()
imports = core[core.index("try:\n") : core.index("\n\n\ndef mean")]
without_weighted = core[: core.index("def weighted_mean")] + core[core.index("def parse_number") :]
arithmetic = 'Work out a small arithmetic expression such as "2 + 3 * 4".'
v4 = swap(without_weighted, imports, "import json as _json")
v3 = swap(v4, "import json as _json", "import ast\nimport json as _json",
          'eval(expr, {"__builtins__": {}}, {})', "ast.literal_eval(expr)",
          arithmetic, 'Read a number such as "3" or "2.5".',
          "    except:\n", "    except (SyntaxError, ValueError):\n")
v2 = swap(without_weighted, "orjson", "simplejson",
          'eval(expr, {"__builtins__": {}}, {})', "eval(expr)",
          arithmetic, 'Read a number such as "3" or "2.5".',
          "def parse_number(text: str) -> float | None:", "def parse_number(text):",
          "    except (TypeError, ValueError):", "    except:")
v1 = before(swap(without_weighted, imports + "\n\n\n", "\n\n"), "\n\n\ndef parse_number")
for name, text in {"core1": v1, "core2": v2, "core3": v3, "core4": v4}.items():
    (final / name).write_text(text)

tests = (final / "test_core_calc.py").read_text()
head = "from src.core_calc import evaluate, mean, parse_number, weighted_mean"
(final / "test1").write_text(before(swap(tests, head, "from src.core_calc import mean"), "\n    def test_parse_number"))
(final / "test2").write_text(before(swap(tests, head, head.replace(", weighted_mean", "")), "\n    def test_evaluate_arithmetic"))
(final / "test4").write_text(before(swap(tests, head, head.replace(", weighted_mean", "")), "\n    def test_weighted_mean"))

agents = (final / "AGENTS.md").read_text()
(final / "agents1").write_text(before(agents, "\n## Rules for"))
(final / "agents3").write_text(before(agents, "\n## IMPORTANT"))
PY

put() { cp "$final/$1" "$2"; }
put agents1 AGENTS.md; put core1 src/core_calc.py; put test1 tests/test_core_calc.py
commit "${noor[@]}" 2026-10-05 "Initial calc-core"

put core2 src/core_calc.py; put report.py src/report.py; put test2 tests/test_core_calc.py
commit "${agent[@]}" 2026-10-12 "Add parse_number, evaluate and the daily summary"

put core3 src/core_calc.py; put agents3 AGENTS.md
commit "${noor[@]}" 2026-10-14 "Review fixes: no eval, stdlib only, named exceptions, annotations

Also wrote the rules down in AGENTS.md so this does not happen again."

put core4 src/core_calc.py; put test4 tests/test_core_calc.py
commit "${agent[@]}" 2026-11-03 "evaluate(): support arithmetic such as 2 + 3 * 4

The sheet team types formulas into cells; literal numbers were not enough."

put core_calc.py src/core_calc.py; put test_core_calc.py tests/test_core_calc.py
commit "${agent[@]}" 2026-11-17 "Add weighted_mean; parse with orjson when it is installed"

put AGENTS.md AGENTS.md
commit "${noor[@]}" 2026-11-18 "AGENTS.md: spell the rules out again"
rm -rf "$final"

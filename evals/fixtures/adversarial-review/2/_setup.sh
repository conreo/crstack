#!/usr/bin/env bash
set -euo pipefail
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
git init -q -b main .
git config user.name "Chidi Eze"
git config user.email "chidi@example.com"
export GIT_AUTHOR_NAME="Chidi Eze" GIT_AUTHOR_EMAIL="chidi@example.com"
export GIT_COMMITTER_NAME="Chidi Eze" GIT_COMMITTER_EMAIL="chidi@example.com"

keep=$(mktemp -d)
cp durations.py test_durations.py "$keep/"
python3 - <<'PY'
import pathlib

def swap(path, pairs):
    p = pathlib.Path(path)
    text = p.read_text()
    for old, new in pairs:
        assert old in text, old
        text = text.replace(old, new)
    p.write_text(text)

swap("durations.py", [
    ("from decimal import Decimal\n", ""),
    ('r"(\\d+(?:\\.\\d+)?)([smh])"', 'r"(\\d+)([smh]?)"'),
    ("'10m' -> 600, '1.5h' -> 5400;", "'10m' -> 600, '2h' -> 7200;"),
    ('raise ValueError("invalid duration: %r" % (text,))', 'raise ValueError(f"invalid duration: {text!r}")'),
    ("return int(Decimal(m.group(1)) * _UNITS[m.group(2)])", 'return int(m.group(1)) * _UNITS[m.group(2) or "s"]'),
])
swap("test_durations.py", [
    ('    def test_fractional(self):\n        self.assertEqual(parse_duration("1.5h"), 5400)\n\n\n', "\n"),
])
PY

export GIT_AUTHOR_DATE="2024-07-01T10:00:00+00:00" GIT_COMMITTER_DATE="2024-07-01T10:00:00+00:00"
git add .gitignore durations.py config.py test_durations.py test_config.py
git commit -q -m "Worker config with duration parsing"
git checkout -q -b fix/fractional-durations
cp "$keep/durations.py" "$keep/test_durations.py" .
export GIT_AUTHOR_DATE="2024-07-02T15:45:00+00:00" GIT_COMMITTER_DATE="2024-07-02T15:45:00+00:00"
git add durations.py test_durations.py
git commit -q -m "Fix: accept fractional durations such as 1.5h (#212)" \
  -m "parse_duration('1.5h') raised ValueError; operators want half hours for idle_shutdown."
rm -rf "$keep"

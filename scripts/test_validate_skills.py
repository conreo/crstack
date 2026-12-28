"""Exercise the validator as a command, including mutations in disposable copies."""

import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HAS_CLI = importlib.util.find_spec("crstack_gates") is not None


def validate(root=ROOT, *, isolated=False, require_cli=HAS_CLI):
    command = [sys.executable]
    if isolated:
        command.extend(["-I", "-S"])
    command.append("scripts/validate_skills.py")
    if require_cli:
        command.append("--require-cli")
    return subprocess.run(command, cwd=root, text=True, capture_output=True)


class ValidatorTests(unittest.TestCase):
    def with_example(self, file, example):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for directory in ("skills", "templates", "evals", "docs"):
                shutil.copytree(ROOT / directory, root / directory)
            for name in ("README.md", "README.zh-CN.md", "scripts/validate_skills.py"):
                (root / name).parent.mkdir(exist_ok=True)
                shutil.copy(ROOT / name, root / name)
            with (root / file).open("a", encoding="utf-8") as doc:
                doc.write(f"\n{example}\n")
            return validate(root)

    @unittest.skipUnless(HAS_CLI, "requires crstack_gates")
    def test_unknown_subcommand(self):
        result = self.with_example("skills/autopilot/SKILL.md", "`python3 -m crstack_gates ml bogus-verb`")
        self.assertEqual(result.returncode, 1)
        self.assertIn("ml bogus-verb", result.stderr)

    @unittest.skipUnless(HAS_CLI, "requires crstack_gates")
    def test_unknown_and_misplaced_flags(self):
        result = self.with_example(
            "skills/autopilot/references/example.md",
            "```sh\ncrstack-gates compose path <root> [--expect-reachable|--bogus-flag] \\\n"
            "  --rules=rules.json\n```",
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("--bogus-flag", result.stderr)
        self.assertIn("--rules", result.stderr)  # Valid for layers, not path.

    @unittest.skipUnless(HAS_CLI, "requires crstack_gates")
    def test_cli_shell_boundaries_and_flag_suffixes(self):
        valid_or = self.with_example(
            "skills/autopilot/references/example.md",
            "```sh\npython3 -m crstack_gates contract check a.json || echo --failed\n"
            "python3 -m crstack_gates contract check a.json || python3 -m crstack_gates ml dsr --sharpe 1\n```",
        )
        self.assertEqual(valid_or.returncode, 0, valid_or.stderr)

        fenced_backtick = self.with_example(
            "skills/autopilot/references/example.md",
            "```sh\npython3 -m crstack_gates compose provenance-build --output `git rev-parse HEAD` --bogus-flag\n```",
        )
        self.assertEqual(fenced_backtick.returncode, 1)
        self.assertIn("--bogus-flag", fenced_backtick.stderr)

        quoted_hash = self.with_example(
            "skills/autopilot/references/example.md",
            '```sh\npython3 -m crstack_gates ml holm pvalues.json --require "#1" --bogus-flag\n```',
        )
        self.assertEqual(quoted_hash.returncode, 1)
        self.assertIn("--bogus-flag", quoted_hash.stderr)

        flag_suffix = self.with_example(
            "skills/autopilot/references/example.md",
            "```sh\npython3 -m crstack_gates contract fixtures a.json --out.json\n```",
        )
        self.assertEqual(flag_suffix.returncode, 1)
        self.assertIn("--out.json", flag_suffix.stderr)

        fenced_backtick_valid = self.with_example(
            "skills/autopilot/references/example.md",
            "```markdown\nRun `python3 -m crstack_gates contract check` before merging.\n"
            "Run `python3 -m crstack_gates contract check a.json` then `git commit --amend`.\n```\n"
            "```sh\nout=`python3 -m crstack_gates contract check`\n"
            "python3 -m crstack_gates compose provenance-build --output `git rev-parse --short HEAD`\n```",
        )
        self.assertEqual(fenced_backtick_valid.returncode, 0, fenced_backtick_valid.stderr)

        fenced_backtick_bogus = self.with_example(
            "skills/autopilot/references/example.md",
            "```sh\nout=`python3 -m crstack_gates ml bogus-verb`\n```",
        )
        self.assertEqual(fenced_backtick_bogus.returncode, 1)
        self.assertIn("ml bogus-verb", fenced_backtick_bogus.stderr)

    def test_missing_cli(self):
        optional = validate(isolated=True, require_cli=False)
        self.assertEqual(optional.returncode, 0, optional.stderr)
        self.assertIn("SKIP CLI drift", optional.stdout)
        required = validate(isolated=True, require_cli=True)
        self.assertEqual(required.returncode, 1)
        self.assertIn("--require-cli", required.stderr)

    def test_gfm_math(self):
        bad = [r"$\text{foo\_bar}$", r"$$x\%$$", r"$\{$", r"$\}$", r"$\|x$", r"$$x\\y$$"]
        result = self.with_example("README.zh-CN.md", "Cost $5 and " + " and ".join(bad))
        self.assertEqual(result.returncode, 1)
        for formula in bad:
            self.assertIn(formula, result.stderr)
        good = self.with_example(
            "README.zh-CN.md",
            r"$`\text{foo\_bar}`$" + f"\n~~~tex\n{bad[0]}\n~~~\n```\n{bad[1]}\n```\n"
            r"Given $x = 1$ with foo\_bar and $y = 2$" + "\n"
            r"$$x = 1$$ and foo\_bar and $$y = 2$$" + "\n"
            r"Cost $10 for 50\% off ($5)",
        )
        self.assertEqual(good.returncode, 0, good.stderr)

        for label, snippet in [
            ("inline-triple-backtick", "```inline``` text\n\nBroken: $\\text{foo\\_bar}$"),
            ("masked-same-line", r"Given $x = 1$ with foo\_bar and $\text{bad\_math}$"),
            ("escaped-backtick", r"Use \`quote and $\text{foo\_bar}$ with `code`"),
            ("uneven-backticks", "Use `a ``` b` and $\\text{foo\\_bar}$ and `c`"),
            ("unmatched-double-backtick", "He wrote ``hello'' and $\\text{foo\\_bar}$ with `code`"),
            ("unmatched-triple-backtick", "Prefix ```unclosed and $\\text{foo\\_bar}$ with ``code``"),
            ("escaped-backslash-dollar", r"\\$\text{a\_b}$"),
        ]:
            with self.subTest(case=label):
                res = self.with_example("README.md", snippet)
                self.assertEqual(res.returncode, 1, f"{label} unexpectedly passed")
                self.assertIn("GFM breaks $", res.stderr)
                self.assertNotIn("with foo\\_bar", res.stderr)

    def test_real_repository(self):
        result = validate()
        self.assertEqual(result.returncode, 0, result.stderr)
        if HAS_CLI:
            self.assertRegex(result.stdout, r"CLI drift check passed \([1-9]\d* references\)")
        self.assertIn("GFM LaTeX check passed", result.stdout)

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
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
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
            "README.zh-CN.md", r"$`\text{foo\_bar}`$" + f"\n~~~tex\n{bad[0]}\n~~~\n```\n{bad[1]}\n```"
        )
        self.assertEqual(good.returncode, 0, good.stderr)

    def test_real_repository(self):
        result = validate()
        self.assertEqual(result.returncode, 0, result.stderr)
        if HAS_CLI:
            self.assertRegex(result.stdout, r"CLI drift check passed \([1-9]\d* references\)")
        self.assertIn("GFM LaTeX check passed", result.stdout)

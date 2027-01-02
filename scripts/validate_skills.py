#!/usr/bin/env python3
"""Zero-dependency validator for the 18-skill autonomous Agent Skills stack.

Checks skill structure, links, permissions, eval coverage, autonomous invocability,
metadata budgets, CLI drift and GitHub math formatting.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / "skills"
EVALS_DIR = REPO_ROOT / "evals"
ROUTER_TEMPLATE = REPO_ROOT / "templates" / "AGENTS.md"

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
FORCE_AT_REF_RE = re.compile(r"(?:^|\s)@skills/[^\s]+")
CLI_RE = re.compile(r"(?<![\w-])(?:python3[ \t]+-m[ \t]+crstack_gates|crstack-gates)[ \t]+")
FLAG_RE = re.compile(r"(?<![\w-])--[\w][^\s=|)\],;`\"']*")
FENCE_RE = re.compile(r"\s*(`{3,}|~{3,})(.*)")
GFM_ESC_RE = re.compile(r"\\[_{}%|\\]")
MATH_TOKEN_RE = re.compile(
    r"\\."
    r"|(?<!`)(?P<code>`+)(?!`).*?(?<!`)(?P=code)(?!`)"
    r"|\$`[^`]*`\$"
    r"|(?P<display>\$\$)(?P<dbody>(?:[^$\\]|\\.)*?)\$\$"
    r"|(?P<inline>\$)(?!\$|\s)(?P<ibody>(?:[^$\\]|\\.)*?(?:[^$\s\\]|\\.))\$(?!\d)"
)
CLI_FENCE_SPLIT_RE = re.compile(r"\|\||(?:^|\s)#|[;&\n]|\s\|\s+(?!-)")
CLI_PROSE_SPLIT_RE = re.compile(r"`|\|\||(?:^|\s)#|[;&\n]|\s\|\s+(?!-)")

MAX_SKILLS = 18
MAX_NAME_LEN = 64
MAX_DESC_LEN = 1024
MAX_SKILL_LINES = 500
MAX_TOTAL_METADATA_TOKENS = 1300  # strict anti-pollution ceiling (~4 chars/token)
MAX_ROUTER_LINES = 50
MAX_ROUTER_TOKENS = 1300  # strict anti-pollution ceiling (~4 chars/token)
ALLOWED_FRONTMATTER_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}


def parse_frontmatter(text: str) -> tuple[dict[str, str] | None, str, list[str]]:
    errors: list[str] = []
    if not text.startswith("---\n"):
        return None, text, ["Missing opening YAML frontmatter delimiter '---'"]
    end_idx = text.find("\n---\n", 4)
    if end_idx == -1:
        return None, text, ["Missing closing YAML frontmatter delimiter '---'"]

    raw_fm = text[4:end_idx]
    body = text[end_idx + 5 :]
    fields: dict[str, str] = {}

    current_key: str | None = None
    for lineno, line in enumerate(raw_fm.splitlines(), start=2):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith((" ", "\t")) and current_key is not None:
            fields[current_key] = (fields[current_key] + " " + line.strip()).strip()
            continue
        if ":" not in line:
            errors.append(f"Line {lineno}: invalid frontmatter syntax: {line!r}")
            continue
        key, val = line.split(":", 1)
        key = key.strip()
        val = val.strip()
        if val in {">", ">-", "|", "|-"}:
            val = ""
        elif len(val) >= 2 and val[0] == val[-1] and val[0] in {"'", '"'}:
            val = val[1:-1]
        fields[key] = val
        current_key = key

    return fields, body, errors


def validate_openai_yaml(skill_dir: Path) -> list[str]:
    """Validate Codex/OpenAI agents/openai.yaml metadata using zero third-party deps."""
    yaml_path = skill_dir / "agents" / "openai.yaml"
    if not yaml_path.is_file():
        return [f"{skill_dir.name}: missing agents/openai.yaml"]

    errors: list[str] = []
    sections: dict[str, dict[str, str]] = {}
    current_section: str | None = None
    for lineno, line in enumerate(yaml_path.read_text(encoding="utf-8").splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if not line.startswith((" ", "\t")):
            if not stripped.endswith(":"):
                errors.append(f"{skill_dir.name}: agents/openai.yaml:{lineno}: expected section header, got {line!r}")
                current_section = None
                continue
            current_section = stripped[:-1].strip()
            sections.setdefault(current_section, {})
            continue
        if current_section is None or ":" not in stripped:
            errors.append(f"{skill_dir.name}: agents/openai.yaml:{lineno}: invalid key/value line {line!r}")
            continue
        key, val = stripped.split(":", 1)
        key = key.strip()
        val = val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in {"'", '"'}:
            val = val[1:-1]
        sections[current_section][key] = val

    iface = sections.get("interface", {})
    for req in ("display_name", "short_description", "default_prompt"):
        if not iface.get(req):
            errors.append(f"{skill_dir.name}: agents/openai.yaml missing interface.{req}")
    default_prompt = iface.get("default_prompt", "")
    if default_prompt and not re.search(rf"\${re.escape(skill_dir.name)}(?![a-z0-9-])", default_prompt):
        errors.append(
            f"{skill_dir.name}: agents/openai.yaml interface.default_prompt must reference '${skill_dir.name}'"
        )

    policy = sections.get("policy", {})
    if policy.get("allow_implicit_invocation") != "true":
        errors.append(
            f"{skill_dir.name}: agents/openai.yaml requires policy.allow_implicit_invocation: true"
        )
    return errors


def validate_skill_dir(skill_dir: Path) -> tuple[list[str], int]:
    errors: list[str] = []
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        return [f"{skill_dir.name}: missing SKILL.md"], 0

    text = skill_md.read_text(encoding="utf-8")
    lines = text.splitlines()
    if len(lines) > MAX_SKILL_LINES:
        errors.append(f"{skill_dir.name}: SKILL.md has {len(lines)} lines (limit {MAX_SKILL_LINES})")

    fields, body, fm_errors = parse_frontmatter(text)
    errors.extend(f"{skill_dir.name}: {e}" for e in fm_errors)
    if fields is None:
        return errors, 0

    if "disable-model-invocation" in fields:
        errors.append(f"{skill_dir.name}: autonomous stack forbids 'disable-model-invocation'")

    unknown_keys = set(fields) - ALLOWED_FRONTMATTER_KEYS
    if unknown_keys:
        errors.append(f"{skill_dir.name}: unsupported frontmatter keys: {sorted(unknown_keys)}")

    name = fields.get("name", "")
    if not name:
        errors.append(f"{skill_dir.name}: missing required 'name' field")
    else:
        if name != skill_dir.name:
            errors.append(f"{skill_dir.name}: frontmatter name {name!r} does not match directory name")
        if len(name) > MAX_NAME_LEN:
            errors.append(f"{skill_dir.name}: name exceeds {MAX_NAME_LEN} chars")
        if not NAME_RE.match(name):
            errors.append(f"{skill_dir.name}: name {name!r} must match [a-z0-9-] with no leading/trailing/double hyphens")

    desc = fields.get("description", "")
    if not desc:
        errors.append(f"{skill_dir.name}: missing required 'description' field")
    else:
        if len(desc) > MAX_DESC_LEN:
            errors.append(f"{skill_dir.name}: description is {len(desc)} chars (limit {MAX_DESC_LEN})")
        if not desc.startswith("Use when"):
            errors.append(f"{skill_dir.name}: description must start with 'Use when' for reliable triggering")

    if FORCE_AT_REF_RE.search(body):
        errors.append(f"{skill_dir.name}: contains '@skills/...' force-loading link; use bare skill names")

    if "## Overview" not in body:
        errors.append(f"{skill_dir.name}: missing '## Overview' section")

    for match in MD_LINK_RE.finditer(body):
        target = match.group(1).strip()
        if target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        target_path = (skill_dir / target.split("#", 1)[0]).resolve()
        if not target_path.exists():
            errors.append(f"{skill_dir.name}: broken relative link {target!r}")

    scripts_dir = skill_dir / "scripts"
    if scripts_dir.is_dir():
        for script in scripts_dir.iterdir():
            if script.is_file() and script.suffix in {".sh", ".py"} and not os.access(script, os.X_OK):
                errors.append(f"{skill_dir.name}: script {script.name} is not executable")

    errors.extend(validate_openai_yaml(skill_dir))

    return errors, len(name) + len(desc)


def validate_evals(skill_names: set[str]) -> list[str]:
    errors: list[str] = []
    if not EVALS_DIR.is_dir():
        return ["Missing evals/ directory"]

    covered: set[str] = set()
    for eval_file in sorted(EVALS_DIR.glob("*.evals.json")):
        try:
            data = json.loads(eval_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"{eval_file.name}: invalid JSON ({exc})")
            continue

        sname = data.get("skill_name")
        if sname not in skill_names:
            errors.append(f"{eval_file.name}: unknown skill_name {sname!r}")
        else:
            covered.add(sname)

        triggers = data.get("trigger_evals", [])
        if not isinstance(triggers, list) or len(triggers) < 6:
            errors.append(f"{eval_file.name}: expected at least 6 trigger_evals")
        else:
            pos = sum(1 for t in triggers if t.get("should_trigger") is True)
            neg = sum(1 for t in triggers if t.get("should_trigger") is False)
            if pos < 3 or neg < 3:
                errors.append(f"{eval_file.name}: trigger_evals need >=3 positive and >=3 negative cases")

        app_evals = data.get("evals", [])
        if not isinstance(app_evals, list) or len(app_evals) < 2:
            errors.append(f"{eval_file.name}: expected at least 2 application evals")

    missing_evals = sorted(skill_names - covered)
    if missing_evals:
        errors.append(f"Skills missing eval suites in evals/: {missing_evals}")

    return errors


def validate_router(skill_names: set[str]) -> tuple[list[str], int]:
    errors: list[str] = []
    if not ROUTER_TEMPLATE.is_file():
        return ["Missing templates/AGENTS.md autonomous router"], 0
    text = ROUTER_TEMPLATE.read_text(encoding="utf-8")
    lines = text.splitlines()
    if len(lines) > MAX_ROUTER_LINES:
        errors.append(f"templates/AGENTS.md has {len(lines)} lines (limit {MAX_ROUTER_LINES})")
    est_tokens = (len(text) + 3) // 4
    if est_tokens > MAX_ROUTER_TOKENS:
        errors.append(f"templates/AGENTS.md is ~{est_tokens} tokens (limit {MAX_ROUTER_TOKENS})")
    for name in sorted(skill_names):
        if f"`{name}`" not in text:
            errors.append(f"templates/AGENTS.md missing routing entry for `{name}`")
    return errors, len(text)


def _iter_fence_segments(text: str) -> list[tuple[bool, str]]:
    """Split markdown text into (in_fence, chunk) segments honoring CommonMark backtick fence rules."""
    segments: list[tuple[bool, str]] = []
    buf: list[str] = []
    fence = ""
    for line in text.splitlines(keepends=True):
        marker = FENCE_RE.match(line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                segments.append((True, "".join(buf)))
                buf = []
                fence = ""
            else:
                buf.append(line)
            continue
        if marker and not (marker[1].startswith("`") and "`" in marker[2]):
            if buf:
                segments.append((False, "".join(buf)))
                buf = []
            fence = marker[1]
            continue
        buf.append(line)
    if buf:
        segments.append((bool(fence), "".join(buf)))
    return segments


def validate_cli(require_cli: bool) -> list[str]:
    try:
        from crstack_gates.cli import build_parser
    except ModuleNotFoundError as exc:
        if exc.name != "crstack_gates":
            raise
        if require_cli:
            return ["CLI drift: --require-cli needs crstack_gates installed"]
        print("SKIP CLI drift (crstack_gates not installed)")
        return []

    root = build_parser()
    errors = []
    count = 0
    paths = [*SKILLS_DIR.rglob("SKILL.md"), *SKILLS_DIR.rglob("references/*.md"), ROUTER_TEMPLATE]
    for path in sorted(paths):
        if not path.is_file():
            continue  # Missing required files are reported by the structural checks.
        raw_text = path.read_text(encoding="utf-8")
        for in_fence, chunk in _iter_fence_segments(raw_text):
            chunk_text = chunk.replace("\\\n", " ")
            for match in CLI_RE.finditer(chunk_text):
                count += 1
                line_start = chunk_text.rfind("\n", 0, match.start()) + 1
                in_backticks = chunk_text[line_start:match.start()].count("`") % 2 == 1
                split_re = CLI_FENCE_SPLIT_RE if (in_fence and not in_backticks) else CLI_PROSE_SPLIT_RE
                # Keep synopsis alternatives like [--a|--b] and (--a | --b).
                command = split_re.split(chunk_text[match.end():], maxsplit=1)[0]
                if in_fence and not in_backticks:
                    command = re.sub(r"`[^`]*`", " ", command)
                parser = root
                # Examples can name a group alone or omit required arguments.
                # Walk argparse's choices without parsing placeholders as real inputs.
                for word in command.split():
                    choices = next(
                        (a.choices for a in parser._actions if isinstance(a, argparse._SubParsersAction)), None
                    )
                    if choices is None or word.startswith("-"):
                        break
                    if word not in choices:
                        errors.append(f"{path.relative_to(REPO_ROOT)}: unknown subcommand {parser.prog} {word}")
                        break
                    parser = choices[word]
                for flag in FLAG_RE.findall(command):
                    if flag not in parser._option_string_actions:
                        errors.append(f"{path.relative_to(REPO_ROOT)}: unknown flag {flag} for {parser.prog}")
    if not errors:
        print(f"OK  CLI drift check passed ({count} references)")
    return errors


def validate_gfm() -> list[str]:
    errors = []
    paths = [
        REPO_ROOT / "README.md", REPO_ROOT / "README.zh-CN.md",
        *(REPO_ROOT / "docs").glob("*.md"), *SKILLS_DIR.rglob("*.md"),
    ]
    for path in sorted(paths):
        if not path.is_file():
            errors.append(f"Missing {path.relative_to(REPO_ROOT)}")
            continue
        fence = ""
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            marker = FENCE_RE.match(line)
            if fence:
                if marker and marker[1].startswith(fence) and not marker[2].strip():
                    fence = ""
                continue
            if marker and not (marker[1].startswith("`") and "`" in marker[2]):
                fence = marker[1]
                continue
            for match in MATH_TOKEN_RE.finditer(line):
                body = match["dbody"] if match["display"] else match["ibody"]
                if body and GFM_ESC_RE.search(body):
                    errors.append(
                        f"{path.relative_to(REPO_ROOT)}:{lineno}: GFM breaks {match[0]} "
                        "— use $`...`$ or a fenced math block"
                    )
    if not errors:
        print(f"OK  GFM LaTeX check passed ({len(paths)} files)")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-cli", action="store_true", help="fail if crstack_gates is unavailable")
    args = parser.parse_args()
    if not SKILLS_DIR.is_dir():
        print("ERROR: skills/ directory not found", file=sys.stderr)
        return 1

    skill_dirs = sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir())
    if not skill_dirs:
        print("ERROR: no skill directories found under skills/", file=sys.stderr)
        return 1

    all_errors: list[str] = []
    skill_names: set[str] = set()
    total_meta_chars = 0

    if len(skill_dirs) > MAX_SKILLS:
        all_errors.append(f"Skill count {len(skill_dirs)} exceeds anti-pollution ceiling of {MAX_SKILLS}")

    for sdir in skill_dirs:
        skill_names.add(sdir.name)
        errs, meta_chars = validate_skill_dir(sdir)
        total_meta_chars += meta_chars
        all_errors.extend(errs)
        if not errs:
            md_lines = len((sdir / "SKILL.md").read_text(encoding="utf-8").splitlines())
            refs = sorted(p.name for p in (sdir / "references").glob("*.md")) if (sdir / "references").is_dir() else []
            print(f"OK  {sdir.name:24s} ({md_lines:3d}L, {meta_chars:3d}c meta, refs: {', '.join(refs) or 'none'})")

    est_meta_tokens = (total_meta_chars + 3) // 4
    if est_meta_tokens > MAX_TOTAL_METADATA_TOKENS:
        all_errors.append(
            f"Total always-on skill metadata ~{est_meta_tokens} tokens exceeds ceiling {MAX_TOTAL_METADATA_TOKENS}"
        )

    all_errors.extend(validate_evals(skill_names))
    router_errs, router_chars = validate_router(skill_names)
    all_errors.extend(router_errs)
    all_errors.extend(validate_cli(args.require_cli))
    all_errors.extend(validate_gfm())

    if all_errors:
        print("\nVALIDATION FAILED:", file=sys.stderr)
        for err in all_errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    est_router_tokens = (router_chars + 3) // 4
    print(
        f"\nALL CHECKS PASSED ({len(skill_dirs)} skills, {len(list(EVALS_DIR.glob('*.evals.json')))} eval suites; "
        f"metadata ~{est_meta_tokens} tok + router ~{est_router_tokens} tok = ~{est_meta_tokens + est_router_tokens} tok total always-on)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

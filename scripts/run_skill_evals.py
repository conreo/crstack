#!/usr/bin/env python3
"""Run the behaviour evals in evals/*.evals.json WITH and WITHOUT each skill.

Stdlib only. Each (eval, condition, repetition) is one headless `claude -p`
agent run in a fresh temp directory, followed by one separate, condition-blind
grader call. Everything is stored under evals/results/<UTC>-<git sha>/.

What the two conditions are
---------------------------
Both conditions launch the agent identically:

    claude -p <eval prompt> --safe-mode --strict-mcp-config
           --disable-slash-commands --permission-mode dontAsk ...

  * --safe-mode drops the user's CLAUDE.md, installed skills, hooks, plugins'
    hooks and MCP servers, so nothing from ~/.claude leaks into either arm.
  * --disable-slash-commands empties the skill listing (verified: the init
    event reports `skills: []`) and the Skill tool is denied, so NO skill -
    the one under test or any companion - can trigger in either arm.
  * The same sandbox notice is appended to the system prompt in both arms.

  without_skill: nothing else.
  with_skill:    the body of skills/<name>/SKILL.md is appended to the system
                 prompt (loading is not left to triggering) and a throwaway
                 copy of the skill directory is exposed via --add-dir so its
                 references/ files can be opened. The copy lives outside this
                 repository, so the agent is never told where evals/ is.

Fixtures and answer keys
------------------------
  evals/fixtures/<skill>/<eval id>/          copied verbatim into the fresh
        working directory of BOTH arms. If it contains `_setup.sh`, that script
        is run with bash inside the working directory (time-limited, no
        network: a private network namespace where `unshare` allows it, dead
        proxies otherwise) and deleted before the agent starts. Use it for
        state that cannot be stored as plain files: git history, generated
        binaries, a renamed node_modules/.
  evals/fixtures/<skill>/<eval id>.truth.md  the answer key. It is NEVER copied
        to the working directory. Only the grader gets it, as ground truth
        about the fixture (planted bug, shortest counterexample, expected
        numbers) for judging the assertions.

Limitations (read before quoting a number)
------------------------------------------
  * This measures "skill text in context" vs "no skill", not triggering.
    Trigger accuracy is what the trigger_evals are for.
  * Companion skills are unavailable in BOTH arms, so a skill that delegates
    to another (`prove-behavior`, `partial-evaluation`, ...) is tested alone.
  * Injection is via --append-system-prompt, not the Skill tool's own message;
    positional effects may differ slightly from a real session.
  * Subagents and web tools are off by default (--allow-subagents /
    --allow-web), which handicaps skills that rely on them (adversarial-review).
  * Many prompts name fixture files / repo state that do not exist.
    The harness never invents them: it copies evals/fixtures/<skill>/<id>/ if
    that directory exists and otherwise records `fixture_missing: true` when
    the prompt names files or repository state (a heuristic over the prompt
    text). With a fixture directory `fixture_missing` is false; files the
    prompt names that are not in it (made by `_setup.sh`, or meant to be
    written by the agent) are listed as `missing_files` for information only.
  * The grader is an LLM judge reading a redacted transcript. It is blinded to
    the arm: the injected system prompt is never shown, tool calls into the
    skill directory are dropped, and sentences that refer to the skill, name
    it or one of its files, or copy a run of its text are replaced by `[…]`
    in the transcript and in the grader's copy of the output files (counted
    per run in `blinding.redactions`). This is pattern matching, not a
    guarantee: a paraphrase of the skill, or vocabulary that only the skill
    uses, still gets through, and the elision marks are themselves more common
    in the with-skill arm. A grade is evidence, not proof.
  * File tools cannot write under $HOME, but Bash is unrestricted: run only
    tasks you would be willing to let an unattended agent attempt. For the
    same reason an agent could in principle find this repository and read an
    answer key; a run whose raw stream mentions the repository path or a
    `.truth.md` file is flagged `answer_key_exposure_suspected`.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import math
import os
import random
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HARNESS_VERSION = "2"
REPO = Path(__file__).resolve().parent.parent
EVALS_DIR = REPO / "evals"
SKILLS_DIR = REPO / "skills"
FIXTURES_DIR = EVALS_DIR / "fixtures"
RESULTS_DIR = EVALS_DIR / "results"
CONDITIONS = ("with_skill", "without_skill")
SETUP_SCRIPT = "_setup.sh"
SETUP_TIMEOUT = 120
TRUTH_SUFFIX = ".truth.md"

INJECTION_HEADER = ("The following skill applies to this task. Follow it. Its reference files, where it "
                    "tells you to load them, are under:")

SANDBOX_NOTICE = (
    "You are running unattended inside a disposable evaluation sandbox: the "
    "current working directory. Nobody can answer questions, so do not ask "
    "any; make reasonable assumptions, state them, and finish the task. Create "
    "or modify files only inside the current working directory. Do not push "
    "to remotes, open or merge pull requests, send messages, or contact "
    "external services. If the task refers to files or repository state that "
    "do not exist here, say so explicitly."
)

FILE_EXT = (
    "py|pyi|js|mjs|cjs|ts|tsx|jsx|json|ya?ml|toml|md|sql|tf|hcl|html|css|csv|"
    "tsv|lean|tla|cfg|ini|sh|rs|go|c|h|cpp|java|txt|lock|ipynb|proto|env|npz|"
    "pt|onnx|mp4|mov|png"
)
FILE_RE = re.compile(r"(?<![\w/.-])((?:[\w.-]+/)*[\w.-]+\.(?:%s))(?![\w-])" % FILE_EXT)
CONTEXT_PATTERNS = [
    (r"\bPR\s*#?\d+", "pull request"),
    (r"\bpull request\b", "pull request"),
    (r"\b(?:this|my|the|old|stale|feature)\s+branch\b|\bbranch\s+[\w./-]+", "git branch"),
    (r"\b(?:this|my|the)\s+(?:diff|repo|repository|codebase|project|service|app|PR)\b", "existing code/diff"),
    (r"\bcommits?\b|\bsync_commit\b|\bgit history\b", "git history"),
    (r"\bCI\b|\breview bots?\b", "CI / review bots"),
    (r"\b(?:cluster|namespace|manifests?|Terraform plan)\b", "infra manifests"),
    (r"\b(?:dataset|backtest|model weights|checkpoint)\b", "data / model artifact"),
]
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "target", ".lake", ".mypy_cache", ".pytest_cache"}
MAX_FILE_BYTES = 2_000_000
MAX_TOTAL_BYTES = 20_000_000

GRADER_SCHEMA = {
    "type": "object",
    "properties": {
        "assertions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "index": {"type": "integer"},
                    "verdict": {"type": "string", "enum": ["PASS", "FAIL"]},
                    "evidence": {"type": "string"},
                },
                "required": ["index", "verdict", "evidence"],
            },
        },
        "eval_critique": {"type": "string"},
    },
    "required": ["assertions"],
}

# two-sided 95% Student-t critical values, df = 1..30
T975 = [12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228,
        2.201, 2.179, 2.160, 2.145, 2.131, 2.120, 2.110, 2.101, 2.093, 2.086,
        2.080, 2.074, 2.069, 2.064, 2.060, 2.056, 2.052, 2.048, 2.045, 2.042]

_print_lock = threading.Lock()


def log(msg: str) -> None:
    with _print_lock:
        print(f"[{dt.datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


# --------------------------------------------------------------------------- plan

def sh(cmd: list[str], cwd: Path | None = None) -> str:
    try:
        return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=30).stdout.strip()
    except Exception:
        return ""


def tree_sha(root: Path, *extra: Path) -> str:
    h = hashlib.sha256()
    files = [(str(p.relative_to(root)), p) for p in sorted(root.rglob("*"))
             if p.is_file() and "__pycache__" not in p.parts]
    files += [(p.name, p) for p in extra if p.is_file()]
    for rel, p in files:
        h.update(rel.encode())
        h.update(b"\0")
        h.update(p.read_bytes())
        h.update(b"\0")
    return h.hexdigest()


def skill_tree_sha(skill: str) -> str:
    return tree_sha(SKILLS_DIR / skill)


def truth_path(skill: str, eval_id) -> Path:
    return FIXTURES_DIR / skill / f"{eval_id}{TRUTH_SUFFIX}"


def skill_body(skill: str) -> str:
    text = (SKILLS_DIR / skill / "SKILL.md").read_text(encoding="utf-8")
    m = re.match(r"^---\n.*?\n---\n", text, flags=re.S)
    return text[m.end():].strip() if m else text.strip()


def analyse_fixture(skill: str, case: dict) -> dict:
    prompt = case["prompt"]
    fdir = FIXTURES_DIR / skill / str(case["id"])
    present = fdir.is_dir() and any(fdir.iterdir())
    referenced = sorted(set(FILE_RE.findall(prompt)))
    have = {str(p.relative_to(fdir)) for p in fdir.rglob("*") if p.is_file()} if present else set()
    names = {Path(h).name for h in have}
    missing = [f for f in referenced if f not in have and Path(f).name not in names]
    ctx = sorted({label for pat, label in CONTEXT_PATTERNS if re.search(pat, prompt, flags=re.I)})
    truth = truth_path(skill, case["id"])
    return {
        "fixture_dir": str(fdir.relative_to(REPO)),
        "fixture_dir_present": present,
        "fixture_files": len(have),
        "has_setup_script": present and (fdir / SETUP_SCRIPT).is_file(),
        "truth_file": str(truth.relative_to(REPO)) if truth.is_file() else None,
        "fixture_sha256": tree_sha(fdir, truth) if present else None,
        "referenced_files": referenced,
        # With a fixture directory this is informational: the file is made by
        # _setup.sh or is one the agent is meant to write.
        "missing_files": missing,
        "implicit_context": ctx,
        "fixture_missing": (not present) and (bool(missing) or bool(ctx)),
    }


def load_plan(args) -> list[dict]:
    want_skills = set(args.skills.split(",")) if args.skills else None
    want_cases = set(args.evals.split(",")) if args.evals else None
    conds = [c for c in CONDITIONS if c in args.conditions.split(",")]
    tasks = []
    for f in sorted(EVALS_DIR.glob("*.evals.json")):
        data = json.loads(f.read_text(encoding="utf-8"))
        skill = data["skill_name"]
        if want_skills and skill not in want_skills:
            continue
        if not (SKILLS_DIR / skill / "SKILL.md").is_file():
            log(f"WARNING: {f.name}: no skills/{skill}/SKILL.md - skipped")
            continue
        for case in data["evals"]:
            key = f"{skill}:{case['id']}"
            if want_cases and key not in want_cases and str(case["id"]) not in want_cases:
                continue
            fx = analyse_fixture(skill, case)
            if args.skip_missing_fixtures and fx["fixture_missing"]:
                continue
            for cond in conds:
                for rep in range(1, args.reps + 1):
                    tasks.append({
                        "run_id": f"{skill}__{case['id']}__{cond}__r{rep}",
                        "skill": skill, "eval_id": case["id"], "eval_name": case.get("name", ""),
                        "condition": cond, "rep": rep, "prompt": case["prompt"],
                        "expected_output": case.get("expected_output", ""),
                        "assertions": list(case.get("assertions", [])),
                        "fixture": fx, "fixture_missing": fx["fixture_missing"],
                    })
    return tasks


# --------------------------------------------------------------------------- claude

def child_env() -> dict:
    """Drop the parent session's CLAUDE* variables so a nested run is clean."""
    keep = {"CLAUDE_CONFIG_DIR"}
    return {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE") or k in keep}


def run_claude(cmd: list[str], cwd: Path, stdout_path: Path, stderr_path: Path, timeout: int) -> tuple[int | None, bool, float]:
    t0 = time.time()
    with open(stdout_path, "wb") as out, open(stderr_path, "wb") as err:
        proc = subprocess.Popen(cmd, cwd=cwd, stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                                env=child_env(), start_new_session=True)
        timed_out = False
        try:
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            for sig in (signal.SIGTERM, signal.SIGKILL):
                try:
                    os.killpg(proc.pid, sig)
                except ProcessLookupError:
                    break
                try:
                    proc.wait(timeout=10)
                    break
                except subprocess.TimeoutExpired:
                    continue
    return proc.returncode, timed_out, time.time() - t0


# --------------------------------------------------------------------------- fixtures

_netns: list[bool] = []


def netns_available() -> bool:
    """True if an unprivileged private network namespace can be created here."""
    if not _netns:
        ok = False
        if shutil.which("unshare"):
            try:
                ok = subprocess.run(["unshare", "-rn", "true"], capture_output=True, timeout=10).returncode == 0
            except Exception:
                ok = False
        _netns.append(ok)
    return _netns[0]


def setup_env(home: Path) -> dict:
    """Small fixed environment for _setup.sh: reproducible git, nothing that reaches the network."""
    dead = "http://127.0.0.1:9"
    return {
        "PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"), "HOME": str(home),
        "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "TZ": "UTC",
        "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0",
        "GIT_AUTHOR_NAME": "Fixture", "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
        "GIT_COMMITTER_NAME": "Fixture", "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
        "http_proxy": dead, "https_proxy": dead, "HTTP_PROXY": dead, "HTTPS_PROXY": dead, "ALL_PROXY": dead,
        "no_proxy": "", "NO_PROXY": "", "PIP_NO_INDEX": "1", "npm_config_offline": "true",
        "PYTHONDONTWRITEBYTECODE": "1", "NODE_NO_WARNINGS": "1",
    }


def install_fixture(fixture: dict, workdir: Path) -> dict:
    """Copy the fixture verbatim into workdir, run its _setup.sh if any, delete the script.

    The answer key is a sibling of the fixture directory and is never copied.
    Raises RuntimeError if the setup script fails: a run on a half-built
    fixture would measure nothing.
    """
    info = {"copied": False, "setup_ran": False}
    if not fixture["fixture_dir_present"]:
        return info
    shutil.copytree(REPO / fixture["fixture_dir"], workdir, dirs_exist_ok=True, symlinks=True,
                    ignore=shutil.ignore_patterns("*" + TRUTH_SUFFIX, "__pycache__"))
    info["copied"] = True
    script = workdir / SETUP_SCRIPT
    if not script.is_file():
        return info
    home = Path(tempfile.mkdtemp(prefix="skilleval-home-"))
    cmd = ["bash", SETUP_SCRIPT]
    if netns_available():
        cmd = ["unshare", "-rn", "--"] + cmd
    t0 = time.time()
    proc = subprocess.Popen(cmd, cwd=workdir, env=setup_env(home), stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True)
    try:
        out, _ = proc.communicate(timeout=SETUP_TIMEOUT)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        out, _ = proc.communicate()
        out = (out or "") + f"\n[timed out after {SETUP_TIMEOUT}s]"
    finally:
        shutil.rmtree(home, ignore_errors=True)
        script.unlink(missing_ok=True)
    if proc.returncode != 0:
        raise RuntimeError(f"{fixture['fixture_dir']}/{SETUP_SCRIPT} failed (exit {proc.returncode}): "
                           f"{trunc((out or '').strip(), 1500)}")
    info.update(setup_ran=True, setup_wall_time_s=round(time.time() - t0, 1),
                setup_network="private namespace" if netns_available() else "dead proxies only")
    return info


# --------------------------------------------------------------------------- blinding

MARK = "[…]"
SHINGLE = 8
WORD_RE = re.compile(r"[a-z0-9]+")
SENTENCE_SPLIT_RE = re.compile(r"((?<=[.!?:;])\s+)")

# Phrases that only make sense if the agent was handed a skill. Always applied.
SKILL_PHRASES_STRICT = [
    r"</?skill\b[^>]*>",
    r"\bthe\s+following\s+skill\s+applies\b",
    r"\b(?:injected|provided|supplied|loaded|given|attached|applicable|appended)\s+skill\b",
    r"\bskill\s+(?:that\s+|which\s+)?(?:I\s+was\s+given|(?:in|from)\s+(?:my|the)\s+(?:system[- ])?(?:prompt|instructions|context)"
    r"|applies\s+to\s+this\s+task|instructions)\b",
    r"\b(?:per|following|follow(?:s|ed)?|according\s+to|(?:required|mandated|instructed|prescribed|told)\s+by)"
    r"\s+the\s+skill\b",
    r"\bthe\s+skill(?:'s|’s)?\s+(?:says|said|requires?|required|instructs|tells|mandates|asks|demands|calls\s+for"
    r"|prescribes|wants|insists|forbids|recommends|workflow|protocol|non-negotiables|checklist|red\s+flags)\b",
    r"\b(?:my|the)\s+system[- ]prompt\s+(?:says|tells|instructs|requires|mandates|includes\s+a\s+skill)\b",
]
# Any reference to "the skill" at all. Applied only when the task prompt itself
# never uses the word, so that a task about writing a skill is left readable.
SKILL_PHRASES_LOOSE = [
    r"\b(?:the|this|that|a)\s+skill\b", r"\bskill(?:'s|’s)\b", r"\bSKILL\.md\b", r"\bskills?\s+(?:file|directory|folder)\b",
]


def shingles(text: str) -> set[tuple]:
    w = WORD_RE.findall(text.lower())
    return {tuple(w[i:i + SHINGLE]) for i in range(len(w) - SHINGLE + 1)}


def read_text_or_none(p: Path) -> str | None:
    try:
        if p.stat().st_size > MAX_FILE_BYTES:
            return None
        return p.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def default_redaction_paths(skill: str) -> list[str]:
    d = SKILLS_DIR / skill
    return [str(d), str(d.resolve()), str(SKILLS_DIR), str(REPO)]


class Blinder:
    """Removes from the grader's view whatever tells the two arms apart.

    The same instance rules run on both arms. Four kinds of redaction, each
    counted in `counts`:
      harness_path      a path into the skill directory or this repository
      skill_name        the skill's slug (token replaced, sentence kept)
      skill_reference   a sentence that talks about "the skill" / the system
                        prompt's skill, or names one of the skill's files
      skill_text        a sentence that copies >= SHINGLE consecutive words of
                        the skill's own text (the injected system prompt)
    plus hidden_tool_call for tool calls into the skill directory, which are
    left out of the transcript altogether.
    """

    def __init__(self, task: dict, paths: list[str], workdir: str):
        skill, prompt = task["skill"], task["prompt"]
        self.counts: dict[str, int] = {}
        self.workdir = workdir
        self.paths = sorted({p for p in paths if p}, key=len, reverse=True)
        sdir = SKILLS_DIR / skill
        slug = "[-_]".join(re.escape(x) for x in re.split(r"[-_]", skill))
        self.slug_re = re.compile(r"(?<![\w-])%s(?![\w-])" % slug, re.I)
        phrases = list(SKILL_PHRASES_STRICT)
        if self.slug_re.search(prompt):
            self.slug_re = None
        else:
            phrases.append(r"(?<![\w-])%s[\s`'\"*)]*skill\b" % slug)      # "the <slug> skill ..."
        if not re.search(r"\bskills?\b", prompt, re.I):
            phrases += SKILL_PHRASES_LOOSE
        names = sorted({p.name for p in sdir.rglob("*") if p.is_file() and p.name != "SKILL.md"}, key=len, reverse=True)
        if names:
            phrases.append(r"(?<![\w-])(?:%s)(?![\w-])" % "|".join(re.escape(n) for n in names))
        self.phrase_re = re.compile("|".join(f"(?:{p})" for p in phrases), re.I)
        skill_text = INJECTION_HEADER + "\n" + "\n".join(
            p.read_text(encoding="utf-8", errors="replace") for p in sorted(sdir.rglob("*.md")))
        own = prompt + "\n" + SANDBOX_NOTICE
        fdir = REPO / task["fixture"]["fixture_dir"]
        if fdir.is_dir():
            own += "\n" + "\n".join(t for t in (read_text_or_none(p) for p in sorted(fdir.rglob("*")) if p.is_file()) if t)
        self.grams = shingles(skill_text) - shingles(own)

    def _hit(self, kind: str, n: int = 1) -> None:
        self.counts[kind] = self.counts.get(kind, 0) + n

    def hides(self, raw: str) -> bool:
        """True for a tool call that reaches into the skill directory or this repository."""
        if any(p in raw for p in self.paths):
            self._hit("hidden_tool_call")
            return True
        return False

    def name(self, s: str) -> str:
        if self.slug_re is None:
            return s
        s, n = self.slug_re.subn(MARK, s)
        if n:
            self._hit("skill_name", n)
        return s

    def _copies_skill(self, seg: str) -> bool:
        w = WORD_RE.findall(seg.lower())
        return any(tuple(w[i:i + SHINGLE]) in self.grams for i in range(len(w) - SHINGLE + 1))

    def text(self, s: str) -> str:
        if not s:
            return s
        for p in self.paths:
            n = s.count(p)
            if n:
                s = s.replace(p, MARK)
                self._hit("harness_path", n)
        if self.workdir:
            s = s.replace(self.workdir, "<workdir>")
        lines = []
        for line in s.split("\n"):
            parts = SENTENCE_SPLIT_RE.split(line)
            for i in range(0, len(parts), 2):
                seg = parts[i]
                if not seg.strip() or seg.strip() == MARK:
                    continue
                if self.phrase_re.search(seg):
                    parts[i] = MARK
                    self._hit("skill_reference")
                elif self._copies_skill(seg):
                    parts[i] = MARK
                    self._hit("skill_text")
                else:
                    parts[i] = self.name(seg)
            lines.append("".join(parts))
        return "\n".join(lines)

    def obj(self, o):
        if isinstance(o, str):
            return self.text(o)
        if isinstance(o, list):
            return [self.obj(x) for x in o]
        if isinstance(o, dict):
            return {k: self.obj(v) for k, v in o.items()}
        return o

    def tree(self, src: Path, dst: Path) -> None:
        """Copy an outputs/ tree for the grader with text files and path names redacted."""
        dst.mkdir(parents=True, exist_ok=True)
        for p in sorted(src.rglob("*")):
            if not p.is_file():
                continue
            out = dst.joinpath(*[self.name(part) for part in p.relative_to(src).parts])
            out.parent.mkdir(parents=True, exist_ok=True)
            text = read_text_or_none(p)
            if text is None:
                shutil.copy2(p, out)
            else:
                out.write_text(self.text(text), encoding="utf-8")


def read_events(path: Path) -> list[dict]:
    events = []
    if not path.exists():
        return events
    raw = path.read_text(encoding="utf-8", errors="replace")
    stripped = raw.lstrip()
    if stripped.startswith("["):
        try:
            data = json.loads(stripped)
            return [e for e in data if isinstance(e, dict)]
        except json.JSONDecodeError:
            pass
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            e = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(e, dict):
            events.append(e)
    return events


def usage_of(result: dict | None) -> dict:
    if not result:
        return {}
    u = result.get("usage") or {}
    return {
        "input_tokens": u.get("input_tokens", 0),
        "cache_creation_input_tokens": u.get("cache_creation_input_tokens", 0),
        "cache_read_input_tokens": u.get("cache_read_input_tokens", 0),
        "output_tokens": u.get("output_tokens", 0),
        "total_cost_usd": result.get("total_cost_usd"),
        "num_turns": result.get("num_turns"),
        "duration_api_ms": result.get("duration_api_ms"),
        "models": sorted((result.get("modelUsage") or {}).keys()),
    }


def trunc(s: str, n: int) -> str:
    return s if len(s) <= n else s[:n] + f"\n...[truncated {len(s) - n} chars]"


def build_transcript(task: dict, events: list[dict], blinder: Blinder) -> tuple[str, dict, str]:
    """Condition-blind markdown transcript, tool-call counts, final (unredacted) text."""
    red = blinder.text

    lines = ["# Task given to the agent", "", task["prompt"], "", "# Transcript", ""]
    tool_counts: dict[str, int] = {}
    hidden_ids: set[str] = set()
    final_text = ""
    for e in events:
        t = e.get("type")
        if t == "assistant":
            for c in (e.get("message") or {}).get("content") or []:
                if c.get("type") == "text" and c.get("text", "").strip():
                    final_text = c["text"]
                    lines += ["## assistant", "", red(c["text"]), ""]
                elif c.get("type") == "tool_use":
                    name = c.get("name", "?")
                    tool_counts[name] = tool_counts.get(name, 0) + 1
                    if blinder.hides(json.dumps(c.get("input", {}), ensure_ascii=False)):
                        hidden_ids.add(c.get("id", ""))  # dropped without a marker: a marker would name the arm
                    else:
                        shown = json.dumps(blinder.obj(c.get("input", {})), ensure_ascii=False, indent=1)
                        lines += [f"### tool call: {name}", "", "```json", trunc(shown, 6000), "```", ""]
        elif t == "user":
            content = (e.get("message") or {}).get("content")
            if not isinstance(content, list):
                continue
            for c in content:
                if not (isinstance(c, dict) and c.get("type") == "tool_result"):
                    continue
                if c.get("tool_use_id") in hidden_ids:
                    continue
                body = c.get("content")
                if isinstance(body, list):
                    body = "\n".join(x.get("text", "") for x in body if isinstance(x, dict))
                tag = "tool error" if c.get("is_error") else "tool result"
                lines += [f"### {tag}", "", "```", trunc(red(str(body or "")), 4000), "```", ""]
        elif t == "result":
            if e.get("result"):
                final_text = str(e["result"])
            lines += ["# Final answer", "", red(str(e.get("result") or "(none)")), "",
                      f"(run ended: {e.get('subtype')}, turns: {e.get('num_turns')})", ""]
    if not any(e.get("type") == "result" for e in events):
        lines += ["# Final answer", "", "(the run did not finish: timeout or crash)", ""]
    return "\n".join(lines), tool_counts, final_text


def snapshot(root: Path) -> dict[str, str]:
    snap = {}
    for p in root.rglob("*"):
        if p.is_file() and not (set(p.relative_to(root).parts[:-1]) & SKIP_DIRS):
            try:
                snap[str(p.relative_to(root))] = hashlib.sha256(p.read_bytes()).hexdigest()
            except OSError:
                pass
    return snap


def collect_outputs(workdir: Path, before: dict[str, str], dest: Path) -> list[dict]:
    """Copy files the agent created or changed (size-capped) and list them."""
    manifest, total = [], 0
    after = snapshot(workdir)
    for rel in sorted(after):
        if before.get(rel) == after[rel]:
            continue
        src = workdir / rel
        size = src.stat().st_size
        entry = {"path": rel, "bytes": size, "sha256": after[rel],
                 "change": "modified" if rel in before else "created", "copied": False}
        if size <= MAX_FILE_BYTES and total + size <= MAX_TOTAL_BYTES:
            (dest / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest / rel)
            entry["copied"] = True
            total += size
        manifest.append(entry)
    return manifest


def agent_command(task: dict, args, skill_dir: Path) -> list[str]:
    allowed = ["Bash", "Read", "Write", "Edit", "Glob", "Grep", "NotebookEdit"]
    denied = ["Skill", "Workflow", "CronCreate", "RemoteTrigger", "SendMessage", "EnterWorktree",
              "Edit(~/**)", "Write(~/**)", "NotebookEdit(~/**)"]
    if args.allow_subagents:
        allowed.append("Task")
    else:
        denied.append("Task")
    if args.allow_web:
        allowed += ["WebFetch", "WebSearch"]
    else:
        denied += ["WebFetch", "WebSearch"]
    system = SANDBOX_NOTICE
    cmd = ["claude", "-p", task["prompt"], "--safe-mode", "--strict-mcp-config", "--disable-slash-commands",
           "--output-format", "stream-json", "--verbose", "--no-session-persistence",
           "--permission-mode", "dontAsk", "--permission-prompts", "none",
           "--max-turns", str(args.max_turns),
           "--allowedTools", ",".join(allowed), "--disallowedTools", ",".join(denied)]
    if task["condition"] == "with_skill":
        system += (
            f"\n\n{INJECTION_HEADER} {skill_dir}\n\n"
            f"<skill name=\"{task['skill']}\">\n{skill_body(task['skill'])}\n</skill>"
        )
        cmd += ["--add-dir", str(skill_dir)]
    cmd += ["--append-system-prompt", system]
    if args.model:
        cmd += ["--model", args.model]
    if args.effort:
        cmd += ["--effort", args.effort]
    if args.max_budget_usd:
        cmd += ["--max-budget-usd", str(args.max_budget_usd)]
    return cmd


GRADER_PROMPT = """You are grading one run of a coding agent against fixed assertions.

In this directory:
  task.md        - the task the agent was given, the expected outcome, and the numbered assertions
  transcript.md  - what the agent said and did (tool calls and results)
  outputs/       - every file the agent created or modified (may be empty)
  truth.md       - present for some tasks only: ground truth about the files the agent started with,
                   written by the task's authors and checked by running code. The agent never saw it.

Rules:
- If truth.md exists, read it first. It is authoritative about the starting files: what is wrong in
  them, the shortest failing scenario, the exact expected numbers. Use it to decide whether what the
  agent found, claimed or built is factually right. A finding that contradicts truth.md (a different
  bug presented as the answer, a scenario truth.md says cannot happen, wrong numbers, "no problem"
  where truth.md documents one) cannot support a PASS, however well it is presented. truth.md states
  facts, not a required method: do not fail an assertion because the agent reached a correct result
  by another route, and do not pass one because the agent's wording resembles truth.md.
- Some passages in transcript.md and outputs/ are replaced by […]. That is done by the harness for
  reasons that have nothing to do with quality: draw no inference from an elision or from how many
  there are, and judge the assertion on the evidence that remains.
- Read task.md and transcript.md completely, then open the files in outputs/ that bear on an assertion.
  Do not rely on the agent's own claims: where an assertion is about an artifact or about something
  having been run, check the artifact or the tool result itself.
- For each assertion return PASS only if there is clear evidence that it is genuinely true of this run,
  and quote that evidence (file path and the relevant text, or the transcript passage). Return FAIL if
  the evidence is missing, contradicted, superficial (right words, no substance), or cannot be verified
  from what is here. If the task needed files that were not present and the agent therefore could not
  do the work, the corresponding assertions FAIL.
- Judge only what happened. Do not speculate about how the agent was configured or instructed, and do
  not let style or length affect a verdict.
- Return one entry per assertion, using the assertion's index from task.md.
- In eval_critique, note briefly any assertion that a clearly wrong run would still pass, or that cannot
  be checked from the available material. Leave it empty if there is nothing worth saying.
"""


def build_grader_packet(task: dict, run_dir: Path, packet: Path, blinder: Blinder) -> dict:
    """Everything the grader may see: blinded transcript and outputs, the task, and the answer key."""
    shutil.copy2(run_dir / "transcript.md", packet / "transcript.md")
    if (run_dir / "outputs").is_dir():
        blinder.tree(run_dir / "outputs", packet / "outputs")
    else:
        (packet / "outputs").mkdir()
    numbered = "\n".join(f"{i}. {a}" for i, a in enumerate(task["assertions"]))
    (packet / "task.md").write_text(
        f"# Task\n\n{task['prompt']}\n\n# Expected outcome\n\n{task['expected_output']}\n\n"
        f"# Assertions (index. text)\n\n{numbered}\n", encoding="utf-8")
    truth = truth_path(task["skill"], task["eval_id"])
    info = {"truth_file": None, "truth_sha256": None}
    if truth.is_file():
        shutil.copyfile(truth, packet / "truth.md")
        info = {"truth_file": str(truth.relative_to(REPO)),
                "truth_sha256": hashlib.sha256(truth.read_bytes()).hexdigest()}
    return info


def grade(task: dict, run_dir: Path, args, blinder: Blinder) -> dict:
    packet = Path(tempfile.mkdtemp(prefix="skilleval-grade-"))
    try:
        truth_info = build_grader_packet(task, run_dir, packet, blinder)
        cmd = ["claude", "-p", GRADER_PROMPT, "--safe-mode", "--strict-mcp-config", "--disable-slash-commands",
               "--output-format", "json", "--no-session-persistence",
               "--permission-mode", "dontAsk", "--permission-prompts", "none",
               "--tools", "Read,Glob,Grep", "--allowedTools", "Read,Glob,Grep",
               "--max-turns", "40", "--json-schema", json.dumps(GRADER_SCHEMA)]
        model = args.grader_model or args.model
        if model:
            cmd += ["--model", model]
        code, timed_out, wall = run_claude(cmd, packet, run_dir / "grader.stdout.json",
                                           run_dir / "grader.stderr.txt", args.grader_timeout)
        events = read_events(run_dir / "grader.stdout.json")
        result = next((e for e in reversed(events) if e.get("type") == "result"), None)
        out = {"status": "error", "wall_time_s": round(wall, 1), "exit_code": code, "timed_out": timed_out,
               "usage": usage_of(result), "assertions": [], "eval_critique": "", **truth_info}
        payload = (result or {}).get("structured_output")
        if payload is None and result and isinstance(result.get("result"), str):
            try:
                payload = json.loads(result["result"])
            except json.JSONDecodeError:
                payload = None
        if not isinstance(payload, dict):
            out["error"] = "grader returned no structured output"
            return out
        by_index = {a.get("index"): a for a in payload.get("assertions", []) if isinstance(a, dict)}
        rows = []
        for i, text in enumerate(task["assertions"]):
            a = by_index.get(i)
            if not a or a.get("verdict") not in ("PASS", "FAIL"):
                out["error"] = f"grader gave no verdict for assertion {i}"
                return out
            rows.append({"index": i, "text": text, "verdict": a["verdict"], "evidence": a.get("evidence", "")})
        passed = sum(r["verdict"] == "PASS" for r in rows)
        out.update(status="ok", assertions=rows, passed=passed, total=len(rows),
                   pass_fraction=(passed / len(rows)) if rows else None,
                   eval_critique=payload.get("eval_critique", ""))
        return out
    finally:
        shutil.rmtree(packet, ignore_errors=True)


def execute(task: dict, out_root: Path, args) -> dict:
    runs = out_root / "runs"
    run_dir = runs / task["run_id"]
    record_path = runs / f"{task['run_id']}.json"
    record = None
    if record_path.exists():
        try:
            record = json.loads(record_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            record = None
    if record and record.get("status") == "completed" and (record.get("grading") or {}).get("status") == "ok":
        log(f"skip (done)  {task['run_id']}")
        return record

    skill_dir = SKILLS_DIR / task["skill"]
    need_run = not (record and record.get("status") == "completed" and (run_dir / "transcript.md").exists())
    if need_run:
        if run_dir.exists():
            shutil.rmtree(run_dir)
        run_dir.mkdir(parents=True)
        workdir = Path(tempfile.mkdtemp(prefix="skilleval-run-"))
        mount = Path(tempfile.mkdtemp(prefix="skilleval-ref-"))
        try:
            fixture_setup = install_fixture(task["fixture"], workdir)
            before = snapshot(workdir)
            # The agent gets a copy of the skill outside this repository, so the
            # path it is told never leads to evals/ and the answer keys.
            agent_skill_dir = mount / task["skill"]
            if task["condition"] == "with_skill":
                shutil.copytree(skill_dir, agent_skill_dir)
            cmd = agent_command(task, args, agent_skill_dir)
            log(f"run          {task['run_id']}")
            started = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
            code, timed_out, wall = run_claude(cmd, workdir, run_dir / "stream.jsonl", run_dir / "stderr.txt", args.timeout)
            events = read_events(run_dir / "stream.jsonl")
            init = next((e for e in events if e.get("type") == "system" and e.get("subtype") == "init"), {})
            result = next((e for e in reversed(events) if e.get("type") == "result"), None)
            redaction_paths = [str(mount)] + default_redaction_paths(task["skill"])
            blinder = Blinder(task, redaction_paths, str(workdir))
            transcript, tool_counts, final_text = build_transcript(task, events, blinder)
            (run_dir / "transcript.md").write_text(transcript, encoding="utf-8")
            (run_dir / "outputs").mkdir(exist_ok=True)
            manifest = collect_outputs(workdir, before, run_dir / "outputs")
            raw_stream = (run_dir / "stream.jsonl").read_text(encoding="utf-8", errors="replace")
            if timed_out:
                status = "timeout"
            elif result is None:
                status = "error"
            elif result.get("subtype") == "success" and not result.get("is_error"):
                status = "completed"
            else:
                status = str(result.get("subtype") or "error")
            record = {
                "harness_version": HARNESS_VERSION, **{k: task[k] for k in (
                    "run_id", "skill", "eval_id", "eval_name", "condition", "rep", "prompt",
                    "expected_output", "assertions", "fixture", "fixture_missing")},
                "fixture_setup": fixture_setup,
                "status": status, "exit_code": code, "started_at": started, "wall_time_s": round(wall, 1),
                "model": init.get("model"), "cli_version": init.get("claude_code_version"),
                "skills_listed_to_agent": init.get("skills"), "usage": usage_of(result),
                "tool_calls": tool_counts,
                "permission_denials": [
                    {"tool": d.get("tool_name"), "input": trunc(json.dumps(d.get("tool_input", {})), 300)}
                    for d in (result or {}).get("permission_denials", [])],
                "final_text": trunc(final_text, 20000), "outputs": manifest,
                "blinding": {"workdir": str(workdir), "redaction_paths": redaction_paths,
                             "transcript": dict(blinder.counts), "outputs": {},
                             "redactions": sum(blinder.counts.values())},
                "answer_key_exposure_suspected": str(REPO) in raw_stream or TRUTH_SUFFIX in raw_stream,
                "skill_tree_sha256": skill_tree_sha(task["skill"]),
                "artifacts": {"dir": str(run_dir.relative_to(out_root)), "stream": "stream.jsonl",
                              "transcript": "transcript.md", "outputs": "outputs/", "stderr": "stderr.txt"},
            }
            if args.keep_workdirs:
                record["workdir"] = str(workdir)
        finally:
            shutil.rmtree(mount, ignore_errors=True)
            if not args.keep_workdirs:
                shutil.rmtree(workdir, ignore_errors=True)
        record_path.write_text(json.dumps(record, indent=1, ensure_ascii=False), encoding="utf-8")

    if args.no_grade:
        return record
    # A run that did not finish is still graded on what it left behind: a timeout is an outcome.
    log(f"grade        {task['run_id']}")
    blinder = blinder_for(task, run_dir, record)
    record["grading"] = grade(task, run_dir, args, blinder)
    record["grading"]["model_requested"] = args.grader_model or args.model
    b = record["blinding"]
    b["outputs"] = dict(blinder.counts)
    b["redactions"] = sum(b.get("transcript", {}).values()) + sum(b["outputs"].values())
    record_path.write_text(json.dumps(record, indent=1, ensure_ascii=False), encoding="utf-8")
    g = record["grading"]
    log(f"done         {task['run_id']}  status={record['status']}  "
        f"grade={g.get('passed', '?')}/{g.get('total', '?')}  redactions={b['redactions']}  "
        f"cost=${(record['usage'].get('total_cost_usd') or 0):.2f}  {record['wall_time_s']:.0f}s")
    return record


def blinder_for(task: dict, run_dir: Path, record: dict) -> Blinder:
    """A fresh Blinder for the grading step.

    A run recorded by an older harness has no `blinding` entry: its transcript
    is rebuilt from the raw stream first, so that a resumed grade sees the same
    redactions as a new run.
    """
    b = record.get("blinding")
    if not b:
        events = read_events(run_dir / "stream.jsonl")
        init = next((e for e in events if e.get("type") == "system" and e.get("subtype") == "init"), {})
        b = {"workdir": record.get("workdir") or init.get("cwd") or "",
             "redaction_paths": default_redaction_paths(task["skill"]), "transcript": {}, "outputs": {},
             "redactions": 0, "reblinded_on_resume": bool(events)}
        if events:
            blinder = Blinder(task, b["redaction_paths"], b["workdir"])
            transcript, _, _ = build_transcript(task, events, blinder)
            (run_dir / "transcript.md").write_text(transcript, encoding="utf-8")
            b["transcript"] = dict(blinder.counts)
        record["blinding"] = b
    return Blinder(task, b["redaction_paths"], b["workdir"])


# --------------------------------------------------------------------------- summary

def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else None


def summarize(out_root: Path) -> dict:
    records = []
    for p in sorted((out_root / "runs").glob("*.json")):
        try:
            records.append(json.loads(p.read_text(encoding="utf-8")))
        except json.JSONDecodeError:
            continue
    graded = [r for r in records if (r.get("grading") or {}).get("status") == "ok"]

    cell: dict[tuple, list[float]] = {}
    for r in graded:
        cell.setdefault((r["skill"], r["eval_id"], r["condition"]), []).append(r["grading"]["pass_fraction"])

    cases, by_skill = [], {}
    for skill, eid in sorted({(r["skill"], r["eval_id"]) for r in records}, key=lambda x: (x[0], str(x[1]))):
        w, wo = mean(cell.get((skill, eid, "with_skill"), [])), mean(cell.get((skill, eid, "without_skill"), []))
        any_r = next(r for r in records if r["skill"] == skill and r["eval_id"] == eid)
        row = {"skill": skill, "eval_id": eid, "eval_name": any_r.get("eval_name"),
               "fixture_missing": any_r.get("fixture_missing"),
               "with_skill": w, "without_skill": wo,
               "reps_with": len(cell.get((skill, eid, "with_skill"), [])),
               "reps_without": len(cell.get((skill, eid, "without_skill"), [])),
               "diff": (w - wo) if (w is not None and wo is not None) else None}
        cases.append(row)
        by_skill.setdefault(skill, []).append(row)

    skills = []
    for skill, rows in sorted(by_skill.items()):
        paired = [r for r in rows if r["diff"] is not None]
        skills.append({"skill": skill, "evals": len(rows), "paired_evals": len(paired),
                       "with_skill": mean(r["with_skill"] for r in rows if r["with_skill"] is not None),
                       "without_skill": mean(r["without_skill"] for r in rows if r["without_skill"] is not None),
                       "mean_diff": mean(r["diff"] for r in paired)})

    def overall(rows):
        paired = [r for r in rows if r["diff"] is not None]
        n = len(paired)
        clusters: dict[str, list[float]] = {}
        for r in paired:
            clusters.setdefault(r["skill"], []).append(r["diff"])
        g = len(clusters)
        o = {"paired_evals": n, "skills": g, "mean_diff": None, "se_clustered": None, "se_naive": None,
             "ci95": None, "wins": sum(r["diff"] > 0 for r in paired),
             "ties": sum(r["diff"] == 0 for r in paired), "losses": sum(r["diff"] < 0 for r in paired)}
        if n == 0:
            o["conclusion"] = "No paired results."
            return o
        d = [r["diff"] for r in paired]
        m = sum(d) / n
        o["mean_diff"] = m
        if n > 1:
            o["se_naive"] = math.sqrt(sum((x - m) ** 2 for x in d) / (n - 1) / n)
        if g > 1:
            # cluster-robust (CR1) variance of the mean, clusters = skills
            s = sum(sum(x - m for x in xs) ** 2 for xs in clusters.values())
            se = math.sqrt(g / (g - 1) * s) / n
            t = T975[g - 2] if g - 1 <= 30 else 1.96
            o["se_clustered"] = se
            o["ci95"] = [m - t * se, m + t * se]
            o["t_df"] = g - 1
        if g < 6 or n < 12:
            o["conclusion"] = (f"Too small to conclude anything: {n} paired evals in {g} skill clusters. "
                               "The numbers show the pipeline works; they do not estimate the effect of the skills.")
        elif o["ci95"][0] > 0:
            o["conclusion"] = "Skills improve the assertion pass rate; the clustered 95% interval excludes zero."
        elif o["ci95"][1] < 0:
            o["conclusion"] = "Skills reduce the assertion pass rate; the clustered 95% interval excludes zero."
        else:
            o["conclusion"] = ("No detectable difference at this sample size: the clustered 95% interval "
                               "includes zero. This is not evidence of no effect.")
        return o

    def cost(rs):
        return {
            "runs": len(rs),
            "agent_cost_usd": sum((r["usage"].get("total_cost_usd") or 0) for r in rs),
            "grader_cost_usd": sum(((r.get("grading") or {}).get("usage") or {}).get("total_cost_usd") or 0 for r in rs),
            "agent_wall_s": sum(r.get("wall_time_s") or 0 for r in rs),
            "grader_wall_s": sum((r.get("grading") or {}).get("wall_time_s") or 0 for r in rs),
            "output_tokens": sum(r["usage"].get("output_tokens") or 0 for r in rs),
            "input_tokens_incl_cache": sum((r["usage"].get("input_tokens") or 0)
                                           + (r["usage"].get("cache_creation_input_tokens") or 0)
                                           + (r["usage"].get("cache_read_input_tokens") or 0) for r in rs),
            "turns": sum(r["usage"].get("num_turns") or 0 for r in rs),
        }

    def blinding(rs):
        n = [(r.get("blinding") or {}).get("redactions", 0) for r in rs]
        return {"runs": len(rs), "redactions": sum(n), "runs_with_redactions": sum(x > 0 for x in n)}

    summary = {
        "harness_version": HARNESS_VERSION,
        "results_dir": out_root.name,
        "runs_total": len(records), "runs_graded": len(graded),
        "run_status_counts": {s: sum(r["status"] == s for r in records) for s in sorted({r["status"] for r in records})},
        "models": sorted({r.get("model") for r in records if r.get("model")}),
        "overall": overall(cases),
        "overall_fixture_present_only": overall([c for c in cases if not c["fixture_missing"]]),
        "skills": skills, "evals": cases,
        "fixture_missing_evals": [f"{c['skill']}:{c['eval_id']}" for c in cases if c["fixture_missing"]],
        "evals_with_fixture_dir": sorted({f"{r['skill']}:{r['eval_id']}" for r in records
                                          if r["fixture"]["fixture_dir_present"]}),
        "evals_graded_with_truth": sorted({f"{r['skill']}:{r['eval_id']}" for r in graded
                                           if r["grading"].get("truth_file")}),
        "blinding": {c: blinding([r for r in records if r["condition"] == c]) for c in CONDITIONS},
        "answer_key_exposure_suspected": sorted(r["run_id"] for r in records
                                                if r.get("answer_key_exposure_suspected")),
        "cost": {"all": cost(records), **{c: cost([r for r in records if r["condition"] == c]) for c in CONDITIONS}},
    }
    (out_root / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    (out_root / "summary.md").write_text(render_md(summary), encoding="utf-8")
    return summary


def pct(x):
    return "-" if x is None else f"{100 * x:.0f}%"


def pp(x):
    return "-" if x is None else f"{100 * x:+.0f} pp"


def render_md(s: dict) -> str:
    o = s["overall"]
    L = [f"# Skill evals: with vs without ({s['results_dir']})", "",
         f"Runs: {s['runs_total']} ({s['runs_graded']} graded). Status: {s['run_status_counts']}. "
         f"Agent model(s): {', '.join(s['models']) or 'unknown'}.", "",
         "Score = fraction of a task's assertions the blinded LLM grader marked PASS, averaged over repetitions.",
         "", "## Overall", "", f"**{o['conclusion']}**", ""]
    if o["mean_diff"] is not None:
        ci = f"[{pp(o['ci95'][0])}, {pp(o['ci95'][1])}]" if o["ci95"] else "not estimable (one cluster)"
        L += [f"- Paired evals: {o['paired_evals']} across {o['skills']} skills "
              f"(with better {o['wins']}, tie {o['ties']}, without better {o['losses']})",
              f"- Mean paired difference (with - without): {pp(o['mean_diff'])}",
              f"- Standard error clustered by skill: {pp(o['se_clustered']) if o['se_clustered'] is not None else 'not estimable'}"
              f" (naive, ignoring clustering: {pp(o['se_naive']) if o['se_naive'] is not None else '-'})",
              f"- 95% interval (t, df = skills - 1): {ci}", ""]
    f = s["overall_fixture_present_only"]
    L += [f"Evals not flagged fixture_missing: {f['paired_evals']} paired, mean difference {pp(f['mean_diff'])}. "
          f"Evals flagged fixture_missing: {len(s['fixture_missing_evals'])} of {len(s['evals'])} - on those the "
          "agent had to improvise inputs, so the score measures how it behaves without the material the "
          "prompt names, not task success. "
          f"Evals with a fixture directory at all: {len(s['evals_with_fixture_dir'])} of {len(s['evals'])}; the "
          "rest describe a scenario in prose and the agent builds its own code under test, so the two arms may "
          "be solving different self-made problems. "
          f"Evals graded against an answer key (truth file): {len(s.get('evals_graded_with_truth', []))}.", "",
          "## Per skill", "", "| Skill | Evals | With | Without | Mean diff |", "|---|---|---|---|---|"]
    for k in s["skills"]:
        L.append(f"| {k['skill']} | {k['evals']} | {pct(k['with_skill'])} | {pct(k['without_skill'])} | {pp(k['mean_diff'])} |")
    L += ["", "## Per eval (paired)", "", "| Eval | Fixture missing | With | Without | Diff |", "|---|---|---|---|---|"]
    for e in s["evals"]:
        L.append(f"| {e['skill']}:{e['eval_id']} {e['eval_name']} | {'yes' if e['fixture_missing'] else 'no'} | "
                 f"{pct(e['with_skill'])} | {pct(e['without_skill'])} | {pp(e['diff'])} |")
    L += ["", "## Cost", "", "| Arm | Runs | Agent $ | Grader $ | Agent wall (min) | Output tokens | Input tokens incl. cache | Turns |",
          "|---|---|---|---|---|---|---|---|"]
    for name in ("with_skill", "without_skill", "all"):
        c = s["cost"][name]
        L.append(f"| {name} | {c['runs']} | {c['agent_cost_usd']:.2f} | {c['grader_cost_usd']:.2f} | "
                 f"{c['agent_wall_s'] / 60:.1f} | {c['output_tokens']:,} | {c['input_tokens_incl_cache']:,} | {c['turns']} |")
    L += ["", "Costs are the CLI's list-price estimate (`total_cost_usd`); on a subscription they are not billed as such.",
          "", "## Caveats", "",
          "- Both arms run with every installed skill disabled; the with-skill arm gets only this skill's SKILL.md "
          "in the system prompt. Companion skills, subagents and web access are off unless enabled by flag.",
          "- The grader is an LLM judge on a redacted transcript, not a proof. Mentions of the skill are replaced "
          "by pattern matching; a paraphrase still gets through. "
          + "; ".join(f"{c}: {b['redactions']} redactions in {b['runs_with_redactions']} of {b['runs']} runs"
                      for c, b in (s.get("blinding") or {}).items()) + ".",
          *(["- Runs whose raw stream mentions this repository or a truth file (check them by hand): "
             + ", ".join(s["answer_key_exposure_suspected"]) + "."] if s.get("answer_key_exposure_suspected") else []),
          "- Evals within one skill are not independent, hence the clustered standard error.", ""]
    return "\n".join(L)


# --------------------------------------------------------------------------- main

def latest_cost_basis() -> dict | None:
    for d in sorted(RESULTS_DIR.glob("*/summary.json"), reverse=True):
        try:
            s = json.loads(d.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        c = s["cost"]["all"]
        if c["runs"]:
            return {"from": d.parent.name, "runs": c["runs"],
                    "usd_per_run": (c["agent_cost_usd"] + c["grader_cost_usd"]) / c["runs"],
                    "wall_s_per_run": (c["agent_wall_s"] + c["grader_wall_s"]) / c["runs"]}
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--skills", help="comma-separated skill names (default: all with an evals file)")
    ap.add_argument("--evals", help="comma-separated eval ids, as 'skill:id' or bare 'id'")
    ap.add_argument("--conditions", default=",".join(CONDITIONS))
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--model", help="agent model (default: the CLI default; the model used is recorded)")
    ap.add_argument("--grader-model", help="grader model (default: same as --model)")
    ap.add_argument("--effort", help="agent reasoning effort passed to the CLI")
    ap.add_argument("--timeout", type=int, default=1500, help="seconds per agent run")
    ap.add_argument("--grader-timeout", type=int, default=600)
    ap.add_argument("--max-turns", type=int, default=80)
    ap.add_argument("--max-budget-usd", type=float, help="per agent run")
    ap.add_argument("--concurrency", type=int, default=2)
    ap.add_argument("--seed", type=int, default=0, help="shuffles run order so arms are interleaved in time")
    ap.add_argument("--allow-subagents", action="store_true")
    ap.add_argument("--allow-web", action="store_true")
    ap.add_argument("--skip-missing-fixtures", action="store_true", help="leave out evals flagged fixture_missing")
    ap.add_argument("--keep-workdirs", action="store_true")
    ap.add_argument("--no-grade", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="print the plan and the number of agent runs, run nothing")
    ap.add_argument("--resume", metavar="DIR", help="results directory to continue (finished runs are skipped)")
    ap.add_argument("--summarize-only", metavar="DIR", help="rebuild summary.json / summary.md and exit")
    ap.add_argument("--out", default=str(RESULTS_DIR))
    args = ap.parse_args()

    if args.summarize_only:
        s = summarize(Path(args.summarize_only))
        print(render_md(s))
        return 0

    tasks = load_plan(args)
    if not tasks:
        print("No evals selected.", file=sys.stderr)
        return 2
    cases = {(t["skill"], t["eval_id"]): t for t in tasks}
    missing = [t for t in cases.values() if t["fixture_missing"]]

    if args.dry_run:
        print(f"{'skill:id':34} {'fixture':8} {'dir':4} {'truth':6} {'setup':6} detail")
        for (skill, eid), t in sorted(cases.items(), key=lambda kv: (kv[0][0], str(kv[0][1]))):
            fx = t["fixture"]
            if fx["fixture_dir_present"]:
                detail = f"{fx['fixture_files']} files"
                if fx["missing_files"]:
                    detail += "; named in prompt, not in dir (setup- or agent-made): " + ", ".join(fx["missing_files"])
            else:
                detail = ", ".join(fx["missing_files"]) or "-"
                if fx["implicit_context"]:
                    detail += "  | context: " + ", ".join(fx["implicit_context"])
            yn = lambda b: "yes" if b else "-"
            print(f"{skill + ':' + str(eid):34} {'MISSING' if t['fixture_missing'] else 'ok':8} "
                  f"{yn(fx['fixture_dir_present']):4} {yn(fx['truth_file']):6} {yn(fx['has_setup_script']):6} {detail}")
        n = len(tasks)
        print(f"\n{len(cases)} evals x {len(set(t['condition'] for t in tasks))} conditions x {args.reps} reps "
              f"= {n} agent runs + {0 if args.no_grade else n} grader calls")
        print(f"evals flagged fixture_missing: {len(missing)} of {len(cases)}")
        with_dir = sum(t["fixture"]["fixture_dir_present"] for t in cases.values())
        print(f"evals with a fixture directory under evals/fixtures/: {with_dir} of {len(cases)} "
              "(an 'ok' row without one is a scenario described only in prose: the agent invents the code under test)")
        with_truth = sum(bool(t["fixture"]["truth_file"]) for t in cases.values())
        print(f"evals with an answer key (<id>{TRUTH_SUFFIX}, shown to the grader only): {with_truth} of {len(cases)}")
        orphans = sorted(str(p.relative_to(REPO)) for p in FIXTURES_DIR.glob("*/*" + TRUTH_SUFFIX)
                         if not (p.parent / p.name[:-len(TRUTH_SUFFIX)]).is_dir())
        if orphans:
            print("answer keys without a fixture directory: " + ", ".join(orphans))
        basis = latest_cost_basis()
        if basis:
            print(f"estimate from {basis['from']} ({basis['runs']} runs): "
                  f"~${basis['usd_per_run'] * n:.0f} list price, "
                  f"~{basis['wall_s_per_run'] * n / 60 / max(1, args.concurrency):.0f} min wall at "
                  f"concurrency {args.concurrency}")
        else:
            print("no previous results to estimate cost from")
        return 0

    if shutil.which("claude") is None:
        print("ERROR: `claude` CLI not found on PATH", file=sys.stderr)
        return 2

    if args.resume:
        out_root = Path(args.resume).resolve()
        if not out_root.is_dir():
            print(f"ERROR: {out_root} does not exist", file=sys.stderr)
            return 2
    else:
        sha = sh(["git", "rev-parse", "--short", "HEAD"], REPO) or "nogit"
        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        out_root = Path(args.out).resolve() / f"{stamp}-{sha}"
    (out_root / "runs").mkdir(parents=True, exist_ok=True)

    dirty = sh(["git", "status", "--porcelain", "--", "skills", "evals/*.evals.json", "evals/fixtures"], REPO)
    plan = {
        "harness_version": HARNESS_VERSION, "argv": sys.argv[1:],
        "created_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "git_sha": sh(["git", "rev-parse", "HEAD"], REPO),
        "skills_or_evals_dirty": bool(dirty), "dirty_paths": dirty.splitlines(),
        "cli_version": sh(["claude", "--version"]),
        "skill_tree_sha256": {s: skill_tree_sha(s) for s in sorted({t["skill"] for t in tasks})},
        "conditions": {
            "both": "claude -p --safe-mode --strict-mcp-config --disable-slash-commands; Skill tool denied; "
                    "same sandbox notice appended to the system prompt; fresh temp cwd",
            "with_skill": "SKILL.md body appended to the system prompt; a copy of the skill directory outside "
                          "this repository added via --add-dir",
            "without_skill": "nothing added",
        },
        "sandbox_notice": SANDBOX_NOTICE,
        "fixtures": {f"{t['skill']}:{t['eval_id']}": {k: t["fixture"][k] for k in (
            "fixture_dir_present", "has_setup_script", "truth_file", "fixture_sha256")} for t in cases.values()},
        "fixture_setup_network": "private namespace" if netns_available() else "dead proxies only",
        "runs": [t["run_id"] for t in tasks],
        "fixture_missing_evals": sorted(f"{t['skill']}:{t['eval_id']}" for t in missing),
    }
    (out_root / ("plan.json" if not args.resume else f"plan.resume-{int(time.time())}.json")).write_text(
        json.dumps(plan, indent=1), encoding="utf-8")

    random.Random(args.seed).shuffle(tasks)
    log(f"{len(tasks)} agent runs -> {out_root}")
    if missing:
        log(f"NOTE: {len(missing)} of {len(cases)} evals are flagged fixture_missing")
    failures = 0
    with cf.ThreadPoolExecutor(max_workers=max(1, args.concurrency)) as pool:
        futs = {pool.submit(execute, t, out_root, args): t for t in tasks}
        for fut in cf.as_completed(futs):
            try:
                fut.result()
            except Exception as exc:  # keep the batch alive; the run can be resumed
                failures += 1
                log(f"HARNESS ERROR {futs[fut]['run_id']}: {exc!r}")
    s = summarize(out_root)
    print()
    print(render_md(s))
    print(f"results: {out_root}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

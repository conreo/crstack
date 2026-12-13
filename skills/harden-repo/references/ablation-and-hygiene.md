# Agent-Doc Hygiene & Blinded Ablation Protocol

## 1. Anti-Pollution Writing Rules (for `AGENTS.md` & Skills)

- **Context load vs. cognitive load:** Every word in an always-loaded file (`AGENTS.md`, `CLAUDE.md`, skill `description`) costs tokens and attention on every turn. Move task-specific procedures behind crisp **context pointers** (`skills/<name>/SKILL.md`), and push deep tables/templates into `references/`.
- **Single source of truth:** Never copy-paste environment facts (`package.json` scripts, file trees, function signatures) into prose — the environment is the live source of truth; copies become stale sediment.
- **Positive framing over negation:** Saying "don't write bloated wrappers" activates the concept of bloated wrappers. State the positive target ("put behavior in one deep module behind a minimal seam"); reserve prohibitions strictly for hard guardrails paired with the positive alternative.
- **Hunt no-ops sentence by sentence:** Delete generic platitudes ("write clean code", "think carefully", "be thorough") that do not change default model behavior.
- **Binary completion criteria:** End steps on checkable outcomes (`check_policy.py exits 0`, `all 10 skills pass validate_skills.py`) rather than vague bounds (`code looks clean`).

## 2. Blinded Ablation Protocol (for Surviving Prose)

When non-trivial prose survives Step 2 (mechanical enforcement) and you want proof it earns its tokens:

1. **Pick 1–2 realistic repo tasks** with automated probe tests and an objective rubric.
2. **Pre-register the prune rule** before running (e.g., drop the larger prose set unless its median rubric score beats the smaller set by `>= 2` points with zero probe regressions).
3. **Run isolated replicates** (ideally 3 per arm) on clean checkouts differing only in the text under test:
   - **Arm A:** Full current instructions + skills.
   - **Arm B:** Domain-only / trimmed instructions.
   - **Arm C:** Minimal root instructions only (zero extra prose/skills).
4. **Audit transcripts for actual reads & leaks:** Check which docs/skills agents actually opened vs. ignored, and reject any run that read sibling branches or git history.
5. **Grade blinded artifacts only:** Strip branch names, commit SHAs, and self-reports; grade with automated probes plus an independent different-vendor judge model.
6. **Prune ruthlessly:** Delete every doc, section, or skill that misses the pre-registered bar, and convert recurring replicate failures into types, lints, or tests instead of new prose.

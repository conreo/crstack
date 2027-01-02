## Summary
<!-- 1-3 sentences: what problem does this solve, and why? -->

## Verification
<!-- Paste exact commands run AFTER your final edit and observed outcomes -->
- [ ] `python3 scripts/validate_skills.py --require-cli` (or without `--require-cli` if `crstack-gates` is unavailable)
- [ ] `python3 -m unittest scripts/test_validate_skills.py -v`
- [ ] `bash -n scripts/install.sh && bash -n skills/autopilot/scripts/log-decision.sh`
- [ ] `git diff --check`

## Budget & Docs Check
- [ ] Skill count remains ≤ 18, metadata ≤ 1,300 tokens, `templates/AGENTS.md` ≤ 50 lines / ≤ 1,300 tokens
- [ ] Claims use honest Evidence Classes (`E1–E5`) with no overclaiming
- [ ] `README.md` / `README.zh-CN.md` / `docs/GUIDE*.md` updated if user-facing behavior or counts changed

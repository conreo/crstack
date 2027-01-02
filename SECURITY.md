# Security Policy

## Scope

`crstack` ships Markdown skill instructions, JSON eval fixtures, a Python validator (`scripts/validate_skills.py`), and shell installation helpers (`scripts/install.sh`, `skills/autopilot/scripts/log-decision.sh`).

Security-relevant areas in this repository include:
- Path handling, symlink traversal, and ownership checks in `scripts/install.sh` (must never overwrite or delete files not verifiably owned by this repository).
- Command/shell injection or TSV escaping in `skills/autopilot/scripts/log-decision.sh`.
- Prompt-injection hygiene in skill instructions (e.g., treating external GitHub issues, PR comments, and third-party patches as untrusted data).

## Reporting a Vulnerability

Please **do not** open a public issue for an unpatched security vulnerability.

1. Use **GitHub Private Vulnerability Reporting** ("Security" → "Advisories" → "Report a vulnerability") on this repository, **or**
2. Contact the maintainer privately via the repository owner's GitHub profile.

Include a minimal reproduction (command/script, observed behavior, and expected behavior). Verified reports will be acknowledged and patched promptly with credit if desired.

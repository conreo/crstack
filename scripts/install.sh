#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
SKILLS_SRC="${REPO_ROOT}/skills"
ROUTER_SRC="${REPO_ROOT}/templates/AGENTS.md"

TARGET=""
MODE="symlink"
PROJECT_DIR="."
WITH_ROUTER=0
DRY_RUN=0
FORCE=0
UNINSTALL=0

usage() {
  cat <<'EOF'
Usage: scripts/install.sh --target <claude|antigravity|pi|codex|agents|project|all> [options]

Options:
  --target <name>       Target harness: claude, antigravity, pi, codex, agents, project, or all
  --mode <symlink|copy> Installation mode (default: symlink)
  --project-dir <path>  Project root when --target project (default: current directory)
  --with-router         Also install the compact autonomous router (AGENTS.md / CLAUDE.md)
  --dry-run             Print planned actions without modifying files
  --force               Overwrite existing skill directories/links/router at destination
  --uninstall           Remove skills belonging to this repository from target
  -h, --help            Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target)      TARGET="${2:-}"; shift 2 ;;
    --mode)        MODE="${2:-}"; shift 2 ;;
    --project-dir) PROJECT_DIR="${2:-}"; shift 2 ;;
    --with-router) WITH_ROUTER=1; shift ;;
    --dry-run)     DRY_RUN=1; shift ;;
    --force)       FORCE=1; shift ;;
    --uninstall)   UNINSTALL=1; shift ;;
    -h|--help)     usage; exit 0 ;;
    *) echo "Error: unknown argument '$1'" >&2; usage >&2; exit 2 ;;
  esac
done

if [[ -z "${TARGET}" ]]; then
  echo "Error: --target is required." >&2
  usage >&2
  exit 2
fi

if [[ "${MODE}" != "symlink" && "${MODE}" != "copy" ]]; then
  echo "Error: --mode must be 'symlink' or 'copy'." >&2
  exit 2
fi

CODEX_HOME_DIR="${CODEX_HOME:-${HOME}/.codex}"

resolve_dest_dirs() {
  case "$1" in
    claude)      printf '%s\n' "${HOME}/.claude/skills" ;;
    antigravity) printf '%s\n' "${HOME}/.gemini/config/skills" ;;
    pi)          printf '%s\n' "${HOME}/.pi/agent/skills" ;;
    codex)       printf '%s\n' "${CODEX_HOME_DIR}/skills" ;;
    agents)      printf '%s\n' "${HOME}/.agents/skills" ;;
    project)     printf '%s\n' "$(cd "${PROJECT_DIR}" && pwd)/.agents/skills" ;;
    all)
      printf '%s\n' \
        "${HOME}/.claude/skills" \
        "${HOME}/.gemini/config/skills" \
        "${HOME}/.pi/agent/skills" \
        "${CODEX_HOME_DIR}/skills" \
        "${HOME}/.agents/skills"
      ;;
    *)
      echo "Error: unsupported --target '$1'" >&2
      exit 2
      ;;
  esac
}

resolve_router_path() {
  case "$1" in
    claude)      printf '%s\n' "${HOME}/.claude/CLAUDE.md" ;;
    antigravity) printf '%s\n' "${HOME}/.gemini/config/AGENTS.md" ;;
    pi)          printf '%s\n' "${HOME}/.pi/agent/AGENTS.md" ;;
    codex)       printf '%s\n' "${CODEX_HOME_DIR}/AGENTS.md" ;;
    agents)      printf '%s\n' "${HOME}/.agents/AGENTS.md" ;;
    project)     printf '%s\n' "$(cd "${PROJECT_DIR}" && pwd)/AGENTS.md" ;;
    all)
      printf '%s\n' \
        "${HOME}/.claude/CLAUDE.md" \
        "${HOME}/.gemini/config/AGENTS.md" \
        "${HOME}/.pi/agent/AGENTS.md" \
        "${CODEX_HOME_DIR}/AGENTS.md" \
        "${HOME}/.agents/AGENTS.md"
      ;;
  esac
}

run_cmd() {
  if [[ "${DRY_RUN}" -eq 1 ]]; then
    echo "[dry-run] $*"
  else
    "$@"
  fi
}

mapfile -t DEST_DIRS < <(resolve_dest_dirs "${TARGET}")

for dest_dir in "${DEST_DIRS[@]}"; do
  echo "==> Target: ${dest_dir}"
  if [[ "${UNINSTALL}" -eq 0 ]]; then
    run_cmd mkdir -p "${dest_dir}"
  fi

  for skill_path in "${SKILLS_SRC}"/*; do
    [[ -d "${skill_path}" && -f "${skill_path}/SKILL.md" ]] || continue
    skill_name="$(basename "${skill_path}")"
    dest_path="${dest_dir}/${skill_name}"

    if [[ "${UNINSTALL}" -eq 1 ]]; then
      if [[ -L "${dest_path}" || -d "${dest_path}" ]]; then
        run_cmd rm -rf "${dest_path}"
        echo "  removed ${skill_name}"
      else
        echo "  not present: ${skill_name}"
      fi
      continue
    fi

    if [[ -e "${dest_path}" || -L "${dest_path}" ]]; then
      if [[ "${FORCE}" -eq 1 ]]; then
        run_cmd rm -rf "${dest_path}"
      else
        echo "  skipped ${skill_name} (already exists at ${dest_path}; pass --force to replace)"
        continue
      fi
    fi

    if [[ "${MODE}" == "symlink" ]]; then
      run_cmd ln -s "${skill_path}" "${dest_path}"
      echo "  linked ${skill_name} -> ${skill_path}"
    else
      run_cmd cp -R "${skill_path}" "${dest_path}"
      echo "  copied ${skill_name} -> ${dest_path}"
    fi
  done
done

if [[ "${WITH_ROUTER}" -eq 1 ]]; then
  mapfile -t ROUTER_PATHS < <(resolve_router_path "${TARGET}")
  for rpath in "${ROUTER_PATHS[@]}"; do
    echo "==> Router: ${rpath}"
    if [[ "${UNINSTALL}" -eq 1 ]]; then
      if [[ -L "${rpath}" || -f "${rpath}" ]]; then
        run_cmd rm -f "${rpath}"
        echo "  removed router ${rpath}"
      fi
      continue
    fi
    run_cmd mkdir -p "$(dirname "${rpath}")"
    if [[ -e "${rpath}" || -L "${rpath}" ]]; then
      if [[ "${FORCE}" -eq 1 ]]; then
        run_cmd rm -f "${rpath}"
      else
        echo "  skipped router (already exists at ${rpath}; merge manually or pass --force)"
        continue
      fi
    fi
    if [[ "${MODE}" == "symlink" ]]; then
      run_cmd ln -s "${ROUTER_SRC}" "${rpath}"
      echo "  linked router -> ${ROUTER_SRC}"
    else
      run_cmd cp "${ROUTER_SRC}" "${rpath}"
      echo "  copied router -> ${rpath}"
    fi
  done
fi

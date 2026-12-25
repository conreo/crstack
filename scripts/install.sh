#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd -P)"
SKILLS_SRC="${REPO_ROOT}/skills"
ROUTER_SRC="${REPO_ROOT}/templates/AGENTS.md"
ORIGIN_MARKER=".crstack-origin"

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
  --force               Overwrite existing destination on install, or remove a modified
                        crstack-owned copy on uninstall (never removes unowned files)
  --uninstall           Remove only skills/router verifiably installed by this repository
  -h, --help            Show this help message
EOF
}

require_arg() {
  if [[ $# -lt 2 || -z "$2" ]]; then
    echo "Error: option '$1' requires a non-empty value." >&2
    usage >&2
    exit 2
  fi
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target)      require_arg "$@"; TARGET="$2"; shift 2 ;;
    --mode)        require_arg "$@"; MODE="$2"; shift 2 ;;
    --project-dir) require_arg "$@"; PROJECT_DIR="$2"; shift 2 ;;
    --with-router) WITH_ROUTER=1; shift ;;
    --dry-run)     DRY_RUN=1; shift ;;
    --force)       FORCE=1; shift ;;
    --uninstall)   UNINSTALL=1; shift ;;
    -h|--help)     usage; exit 0 ;;
    *) echo "Error: unknown argument '$1'" >&2; usage >&2; exit 2 ;;
  esac
done

case "${TARGET}" in
  claude|antigravity|pi|codex|agents|project|all) ;;
  "")
    echo "Error: --target is required." >&2
    usage >&2
    exit 2
    ;;
  *)
    echo "Error: unsupported --target '${TARGET}'." >&2
    usage >&2
    exit 2
    ;;
esac

if [[ "${MODE}" != "symlink" && "${MODE}" != "copy" ]]; then
  echo "Error: --mode must be 'symlink' or 'copy'." >&2
  exit 2
fi

if [[ "${TARGET}" == "project" ]]; then
  if [[ ! -d "${PROJECT_DIR}" ]]; then
    echo "Error: --project-dir '${PROJECT_DIR}' does not exist or is not a directory." >&2
    exit 2
  fi
  RESOLVED_PROJECT_DIR="$(cd "${PROJECT_DIR}" && pwd -P)"
  if [[ -z "${RESOLVED_PROJECT_DIR}" || "${RESOLVED_PROJECT_DIR}" == "/" ]]; then
    echo "Error: refusing invalid resolved --project-dir '${RESOLVED_PROJECT_DIR}'." >&2
    exit 2
  fi
fi

CODEX_HOME_DIR="${CODEX_HOME:-${HOME}/.codex}"
if [[ "${TARGET}" == "codex" || "${TARGET}" == "all" ]]; then
  if [[ -z "${CODEX_HOME_DIR}" || "${CODEX_HOME_DIR}" == "/" ]]; then
    echo "Error: refusing invalid CODEX_HOME '${CODEX_HOME_DIR}'." >&2
    exit 2
  fi
  if [[ -d "${CODEX_HOME_DIR}" ]]; then
    CODEX_HOME_DIR="$(cd "${CODEX_HOME_DIR}" && pwd -P)"
  fi
fi

realpath_existing() {
  python3 -c 'import os, sys; print(os.path.realpath(sys.argv[1]))' "$1"
}

realpath_slot() {
  python3 -c '
import os, sys
p = os.path.abspath(sys.argv[1])
parent, base = os.path.split(p)
if not base:
    print(os.path.realpath(p))
else:
    print(os.path.normpath(os.path.join(os.path.realpath(parent), base)))
' "$1"
}

is_same_or_inside() {
  python3 -c '
import os, sys
a = os.path.normpath(sys.argv[1])
b = os.path.normpath(sys.argv[2])
sys.exit(0 if (a == b or a.startswith(b + os.sep)) else 1)
' "$1" "$2"
}

hash_tree() {
  python3 -c '
import hashlib, os, sys
root = os.path.abspath(sys.argv[1])
skip = sys.argv[2]
h = hashlib.sha256()
for dirpath, dirnames, filenames in os.walk(root):
    dirnames.sort()
    for fname in sorted(filenames):
        if dirpath == root and fname == skip:
            continue
        full = os.path.join(dirpath, fname)
        rel = os.path.relpath(full, root).replace(os.sep, "/")
        h.update(rel.encode("utf-8") + b"\0")
        with open(full, "rb") as fh:
            h.update(fh.read())
        h.update(b"\0")
print(h.hexdigest())
' "$1" "$2"
}

hash_file() {
  python3 -c '
import hashlib, sys
with open(sys.argv[1], "rb") as fh:
    print(hashlib.sha256(fh.read()).hexdigest())
' "$1"
}

read_marker_field() {
  local marker="$1" key="$2"
  grep -m1 "^${key}=" "${marker}" 2>/dev/null | cut -d= -f2- || true
}

guard_no_source_alias() {
  local dest="$1" src="$2" label="$3"
  local rdest rsrc
  rdest="$(realpath_slot "${dest}")"
  rsrc="$(realpath_existing "${src}")"
  if [[ "${rdest}" == "${rsrc}" ]] || is_same_or_inside "${rdest}" "${rsrc}" || is_same_or_inside "${rsrc}" "${rdest}"; then
    echo "Error: refusing ${label} destination '${dest}' because it aliases source '${src}'." >&2
    exit 2
  fi
}

run_cmd() {
  if [[ "${DRY_RUN}" -eq 1 ]]; then
    echo "[dry-run] $*"
  else
    "$@"
  fi
}

DEST_DIRS=()
ROUTER_PATHS=()
case "${TARGET}" in
  claude)
    DEST_DIRS=("${HOME}/.claude/skills")
    ROUTER_PATHS=("${HOME}/.claude/CLAUDE.md")
    ;;
  antigravity)
    DEST_DIRS=("${HOME}/.gemini/config/skills")
    ROUTER_PATHS=("${HOME}/.gemini/config/AGENTS.md")
    ;;
  pi)
    DEST_DIRS=("${HOME}/.pi/agent/skills")
    ROUTER_PATHS=("${HOME}/.pi/agent/AGENTS.md")
    ;;
  codex)
    DEST_DIRS=("${CODEX_HOME_DIR}/skills")
    ROUTER_PATHS=("${CODEX_HOME_DIR}/AGENTS.md")
    ;;
  agents)
    DEST_DIRS=("${HOME}/.agents/skills")
    ROUTER_PATHS=("${HOME}/.agents/AGENTS.md")
    ;;
  project)
    DEST_DIRS=("${RESOLVED_PROJECT_DIR}/.agents/skills")
    ROUTER_PATHS=("${RESOLVED_PROJECT_DIR}/AGENTS.md")
    ;;
  all)
    DEST_DIRS=(
      "${HOME}/.claude/skills"
      "${HOME}/.gemini/config/skills"
      "${HOME}/.pi/agent/skills"
      "${CODEX_HOME_DIR}/skills"
      "${HOME}/.agents/skills"
    )
    ROUTER_PATHS=(
      "${HOME}/.claude/CLAUDE.md"
      "${HOME}/.gemini/config/AGENTS.md"
      "${HOME}/.pi/agent/AGENTS.md"
      "${CODEX_HOME_DIR}/AGENTS.md"
      "${HOME}/.agents/AGENTS.md"
    )
    ;;
esac

# Pre-flight alias checks before making any filesystem change.
for dest_dir in "${DEST_DIRS[@]}"; do
  guard_no_source_alias "${dest_dir}" "${SKILLS_SRC}" "skills directory"
done
if [[ "${WITH_ROUTER}" -eq 1 ]]; then
  for rpath in "${ROUTER_PATHS[@]}"; do
    guard_no_source_alias "${rpath}" "${ROUTER_SRC}" "router"
  done
fi

for dest_dir in "${DEST_DIRS[@]}"; do
  echo "==> Target: ${dest_dir}"
  if [[ "${UNINSTALL}" -eq 0 ]]; then
    run_cmd mkdir -p "${dest_dir}"
  fi

  for skill_path in "${SKILLS_SRC}"/*; do
    [[ -d "${skill_path}" && -f "${skill_path}/SKILL.md" ]] || continue
    skill_name="$(basename "${skill_path}")"
    dest_path="${dest_dir}/${skill_name}"
    guard_no_source_alias "${dest_path}" "${skill_path}" "skill '${skill_name}'"

    if [[ "${UNINSTALL}" -eq 1 ]]; then
      if [[ -L "${dest_path}" ]]; then
        link_target="$(realpath_existing "${dest_path}")"
        expected_target="$(realpath_existing "${skill_path}")"
        if [[ "${link_target}" == "${expected_target}" ]]; then
          run_cmd rm -f "${dest_path}"
          echo "  removed ${skill_name}"
        else
          echo "  skipped ${skill_name} (symlink points to ${link_target}, not this repository)"
        fi
      elif [[ -d "${dest_path}" ]]; then
        marker="${dest_path}/${ORIGIN_MARKER}"
        if [[ ! -f "${marker}" ]]; then
          echo "  skipped ${skill_name} (directory is not owned by this repository; refusing to delete)"
          continue
        fi
        owner_repo="$(read_marker_field "${marker}" "repo")"
        expected_hash="$(read_marker_field "${marker}" "sha256")"
        if [[ "${owner_repo}" != "${REPO_ROOT}" ]]; then
          echo "  skipped ${skill_name} (owned by ${owner_repo:-unknown}, not this repository)"
          continue
        fi
        actual_hash="$(hash_tree "${dest_path}" "${ORIGIN_MARKER}")"
        if [[ -n "${expected_hash}" && "${actual_hash}" == "${expected_hash}" ]] || [[ "${FORCE}" -eq 1 ]]; then
          run_cmd rm -rf "${dest_path}"
          echo "  removed ${skill_name}"
        else
          echo "  skipped ${skill_name} (copied skill was modified; pass --force to remove)"
        fi
      elif [[ -e "${dest_path}" ]]; then
        echo "  skipped ${skill_name} (unexpected file at ${dest_path}; not owned by this repository)"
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
      if [[ "${DRY_RUN}" -eq 0 ]]; then
        digest="$(hash_tree "${dest_path}" "${ORIGIN_MARKER}")"
        printf 'repo=%s\nsha256=%s\n' "${REPO_ROOT}" "${digest}" > "${dest_path}/${ORIGIN_MARKER}"
      else
        echo "[dry-run] write ownership marker ${dest_path}/${ORIGIN_MARKER}"
      fi
      echo "  copied ${skill_name} -> ${dest_path}"
    fi
  done
done

if [[ "${WITH_ROUTER}" -eq 1 ]]; then
  for rpath in "${ROUTER_PATHS[@]}"; do
    rdir="$(dirname "${rpath}")"
    rbase="$(basename "${rpath}")"
    rmarker="${rdir}/.${rbase}.crstack-origin"
    echo "==> Router: ${rpath}"

    if [[ "${UNINSTALL}" -eq 1 ]]; then
      if [[ -L "${rpath}" ]]; then
        link_target="$(realpath_existing "${rpath}")"
        expected_target="$(realpath_existing "${ROUTER_SRC}")"
        if [[ "${link_target}" == "${expected_target}" ]]; then
          run_cmd rm -f "${rpath}"
          echo "  removed router ${rpath}"
        else
          echo "  skipped router (symlink points to ${link_target}, not this repository)"
        fi
      elif [[ -f "${rpath}" ]]; then
        if [[ ! -f "${rmarker}" ]]; then
          echo "  skipped router (file is not owned by this repository; refusing to delete)"
          continue
        fi
        owner_repo="$(read_marker_field "${rmarker}" "repo")"
        expected_hash="$(read_marker_field "${rmarker}" "sha256")"
        if [[ "${owner_repo}" != "${REPO_ROOT}" ]]; then
          echo "  skipped router (owned by ${owner_repo:-unknown}, not this repository)"
          continue
        fi
        actual_hash="$(hash_file "${rpath}")"
        if [[ -n "${expected_hash}" && "${actual_hash}" == "${expected_hash}" ]] || [[ "${FORCE}" -eq 1 ]]; then
          run_cmd rm -f "${rpath}" "${rmarker}"
          echo "  removed router ${rpath}"
        else
          echo "  skipped router (copied router was modified; pass --force to remove)"
        fi
      elif [[ -f "${rmarker}" ]]; then
        owner_repo="$(read_marker_field "${rmarker}" "repo")"
        if [[ "${owner_repo}" == "${REPO_ROOT}" ]]; then
          run_cmd rm -f "${rmarker}"
        fi
        echo "  not present: ${rpath}"
      else
        echo "  not present: ${rpath}"
      fi
      continue
    fi

    run_cmd mkdir -p "${rdir}"
    if [[ -e "${rpath}" || -L "${rpath}" ]]; then
      if [[ "${FORCE}" -eq 1 ]]; then
        run_cmd rm -f "${rpath}" "${rmarker}"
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
      if [[ "${DRY_RUN}" -eq 0 ]]; then
        digest="$(hash_file "${rpath}")"
        printf 'repo=%s\nsha256=%s\n' "${REPO_ROOT}" "${digest}" > "${rmarker}"
      else
        echo "[dry-run] write ownership marker ${rmarker}"
      fi
      echo "  copied router -> ${rpath}"
    fi
  done
fi

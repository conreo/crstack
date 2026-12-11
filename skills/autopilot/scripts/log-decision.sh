#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 6 ]]; then
  echo "Usage: log-decision.sh <logfile> <phase> <decision> <why> <evidence> <result>" >&2
  exit 2
fi

LOGFILE="$1"
shift

sanitize() {
  local s="$1"
  s="${s//$'\t'/ }"
  s="${s//$'\r'/ }"
  s="${s//$'\n'/ }"
  case "$s" in
    =*|+*-*|@*|+*|-*) s="'${s}" ;;
  esac
  printf '%s' "$s"
}

mkdir -p "$(dirname "${LOGFILE}")"
if [[ ! -f "${LOGFILE}" ]]; then
  printf 'ts\tphase\tdecision\twhy\tevidence\tresult\n' > "${LOGFILE}"
fi

TS="$(date -u +"%Y-%m-%dT%H:%M:%SZ")"
PHASE="$(sanitize "$1")"
DECISION="$(sanitize "$2")"
WHY="$(sanitize "$3")"
EVIDENCE="$(sanitize "$4")"
RESULT="$(sanitize "$5")"

printf '%s\t%s\t%s\t%s\t%s\t%s\n' \
  "${TS}" "${PHASE}" "${DECISION}" "${WHY}" "${EVIDENCE}" "${RESULT}" >> "${LOGFILE}"

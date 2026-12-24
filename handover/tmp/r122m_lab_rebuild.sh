#!/usr/bin/env bash
# Run 122 (main session): rebuild the AMC lab after «Reset to factory defaults» of Docker Desktop (2026-12-16 13:18:29)
# wiped it. PRE-LOCK, from the REAL repository at the committed HEAD, no write to the repo: `up` (amc-auto-pg from
# postgres:16-alpine; the secrets stay in the env file), the fingerprint check of the real tree (must say APPROVED before
# any migrate: rule of the ledger), `migrate` (the whole chain on an empty database — the designed path of migrations/apply.py),
# the versions of every line, the status. The env file is passed by path or sourced in a subshell only and never printed.
# The logs carry NO run-label prefix (a closing script scans $W/logs/AD-59h-*): $W/logs/labrebuild-<n>-*.out.
# Refuses when amc-auto-pg already runs, when the repo is not clean on main, or when the label was used.
# Usage: r122m_lab_rebuild.sh <n>
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
R="$W/main"; T="$W/tmp"; L="$W/logs"; N="${1:?n}"; LB="labrebuild-$N"
[ -e "$L/$LB-head.out" ] && { echo "LABEL USED: $LB"; exit 1; }
timeout 15 docker ps --format '{{.Names}}' > "$L/$LB-docker-ps.out" 2>&1 || { echo "ENGINE DOWN"; cut -c1-200 "$L/$LB-docker-ps.out"; exit 1; }
if grep -qx "amc-auto-pg" "$L/$LB-docker-ps.out"; then echo "AMC-AUTO-PG ALREADY RUNNING: inspect, do not rebuild"; cut -c1-120 "$L/$LB-docker-ps.out"; exit 1; fi
echo "containers before the rebuild: $(grep -c . "$L/$LB-docker-ps.out")"
cd "$R" || exit 1
[ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] && [ -z "$(git status --porcelain)" ] || { echo "REPO NOT CLEAN ON MAIN"; git status --short | head -5; exit 1; }
echo "tree $(git rev-parse --short HEAD) clean | rebuild start $(date '+%Y-%m-%d %H:%M:%S')" | tee "$L/$LB-head.out"
"$PY" scripts/auto_lab.py up --env-file "$W/lab/auto.env" > "$L/$LB-up.out" 2>&1; U=$?
echo "up exit $U"; tail -n 2 "$L/$LB-up.out" | cut -c1-200
[ "$U" -eq 0 ] || { echo "UP FAILED"; grep -v -i "password\|secret\|postgres://" "$L/$LB-up.out" | cut -c1-240 | tail -n 12; exit 1; }
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$L/$LB-fp-check.out" 2>&1; F=$?
echo "fingerprint check exit $F: $(grep -E '^RESULT' "$L/$LB-fp-check.out" | head -n 1)"
[ "$F" -eq 0 ] && grep -q "RESULT: APPROVED" "$L/$LB-fp-check.out" || { echo "FINGERPRINT NOT APPROVED: NO MIGRATE"; tail -n 4 "$L/$LB-fp-check.out" | cut -c1-200; exit 1; }
"$PY" scripts/auto_lab.py migrate --env-file "$W/lab/auto.env" > "$L/$LB-migrate.out" 2>&1; M=$?
echo "migrate exit $M: $(tail -n 1 "$L/$LB-migrate.out" | cut -c1-120)"
[ "$M" -eq 0 ] && grep -q "Migrations and releases are current." "$L/$LB-migrate.out" || { echo "MIGRATE FAILED"; grep -v -i "password\|secret\|postgres://" "$L/$LB-migrate.out" | cut -c1-240 | tail -n 14; exit 1; }
( set -a; . "$W/lab/auto.env"; set +a; "$PY" -X utf8 "$T/r122m_laball.py" "$L/$LB-versions.out" ) || { echo "VERSION READ FAILED"; exit 1; }
cut -c1-400 "$L/$LB-versions.out"
"$PY" scripts/auto_lab.py status --env-file "$W/lab/auto.env" > "$L/$LB-status.out" 2>&1; cut -c1-200 "$L/$LB-status.out"
echo "rebuild end $(date '+%Y-%m-%d %H:%M:%S')"

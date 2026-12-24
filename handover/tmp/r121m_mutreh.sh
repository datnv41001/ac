#!/usr/bin/env bash
# Run 121 (main session): PRE-LOCK rehearsal of the mutation measurement on the lab, from the code clone (no lock taken; the
# real measurement runs under the lock on the real tree). Each attempt gets its own log number. The env file is sourced in a
# subshell and never printed.
# Usage: r121m_mutreh.sh <attempt number>
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; C="$T/r121-clone"; N="${1:?attempt number}"
L="$T/r121-w0/logs/AD-59g-mut-lab-rehearsal-$N.log"
[ ! -e "$L" ] || { echo "LOG EXISTS: $L"; exit 1; }
[ ! -e "$W/lab/RUN.lock" ] || { echo "LOCK PRESENT: no rehearsal"; exit 1; }
cd "$C" || exit 1
FIRST="tree $(git rev-parse --short HEAD)+tests uncommitted=$(git status --porcelain | wc -l | tr -d ' ') | mutations of part two, PRE-LOCK rehearsal $N on the clone, on the lab (probe_mutate.py, in memory), started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')"
( set -a; . "$W/lab/auto.env"; set +a; export AMC_TEST_PG=1 PYTHONPATH=.; "$PY" -X utf8 "$T/q121_mutate.py" "$C" "$W" --control --label="AD-59g-reh$N" ) > "$T/r121m-mutreh-$N-body.log" 2>&1
MX=$?
{ echo "$FIRST"; cat "$T/r121m-mutreh-$N-body.log"; echo "exit=$MX"; } > "$L"
echo "mutation rehearsal $N exit $MX at $(date '+%H:%M:%S')"
grep -a -E '^(mutation|control|RESULT|tree before)' "$L" | tr -d '\r' | cut -c1-190
exit "$MX"

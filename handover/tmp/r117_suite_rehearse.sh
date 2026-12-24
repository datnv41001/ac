#!/usr/bin/env bash
# Run 117: rehearsal of the default suite BEFORE the lock, on a copy of the page clone with the runtime fingerprint recorded in the
# copy (app/billing.py changed, so six test_adapter_fingerprint tests are red until the copy records it). No lock, no lab, no env
# file. Output: $T/r117-w2/logs/AD-59c-rehearsal-default-1.log (+ .done), the fingerprint check logs of the copy.
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; S="$T/r117-suite-clone"; L="$T/r117-w2/logs"
date '+rehearsal start %H:%M:%S'
rm -rf "$T/r117-suite-clone" "$T/r117-w2"
mkdir -p "$L"
cp -r "$T/r117-clone" "$S" || { echo "COPY FAILED"; exit 1; }
cd "$S" || exit 1
REASON="$(tr -d '\r\n' < "$T/r117-fp-reason.txt")"
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$L/fp-check.out" 2>&1
grep -E "^fingerprint|^RESULT" "$L/fp-check.out" | cut -c1-120
grep -q "RESULT: APPROVABLE" "$L/fp-check.out" || { echo "NOT APPROVABLE IN THE COPY"; tail -3 "$L/fp-check.out" | cut -c1-200; exit 1; }
"$PY" -X utf8 scripts/auto_runtime_lock.py append --reason "$REASON" > "$L/fp-append.out" 2>&1 || { echo "APPEND FAILED IN THE COPY"; exit 1; }
grep -E "^recorded|^RESULT" "$L/fp-append.out" | cut -c1-160
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$L/fp-check-committed.out" 2>&1
grep "^RESULT" "$L/fp-check-committed.out"
git status --short | cut -c1-100
R="$S" L="$L" LB=AD-59c-rehearsal bash "$T/r116_default.sh"
tail -c 400 "$L/AD-59c-rehearsal-default-1.log"
date '+rehearsal end %H:%M:%S'

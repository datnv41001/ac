#!/usr/bin/env bash
# Run 130 (main session), post-release, FIRST step after the release: the token scan of the whole W (model: the post driver of run 126,
# whose scan took about twenty minutes) — run in the BACKGROUND, its two stdout lines go to the evidence file; the post driver is then
# run with «after-scan». The token itself is never printed. Refuses to overwrite an existing scan file of this run.
set -u
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
OUT="$W/evidence/AD-61/token-scan-130.txt"
[ -e "$W/lab/RUN.lock" ] && { echo "LOCK STILL PRESENT — the scan waits for the release"; exit 1; }
[ -e "$OUT" ] && { echo "SCAN FILE ALREADY THERE: $OUT"; exit 1; }
date '+SCAN start %H:%M:%S'
mkdir -p "$W/evidence/AD-61"  # run 130 opens the folder of its item
"$PY" -X utf8 "$W/tmp/r52_token_scan.py" "$(cygpath -m "$W")" "$(cygpath -m "$W/logs/AD-61a-run-begin.out")" > "$OUT" 2> "$W/tmp/r130m-scan.err"
RC=$?
echo "$(date '+%H:%M:%S') token scan exit $RC" > "$W/tmp/r130m-scan.done"
tail -n 2 "$OUT" | cut -c1-240
[ -s "$W/tmp/r130m-scan.err" ] && { echo "--- stderr:"; head -c 600 "$W/tmp/r130m-scan.err"; }
date '+SCAN end %H:%M:%S'
exit $RC

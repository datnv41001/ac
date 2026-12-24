#!/usr/bin/env bash
# Run 128 (main session), BEFORE the lock, read-only on the real repo: on a fresh shared clone at b17a914, the collect-only lists the
# measurement arms need to name a skip or a failure by its position (the tools r113_progress.py / r113_skips.py of run 113):
#  (1) the full suite with AMC_TEST_PG=1 and the lab environment (collection does not connect to the database): tmp/r128-full-collected.txt
#  (2) the journey arm: the same file selection as tmp/r128_labjourneys.sh: tmp/r128-journey-collected.txt
#  (3) the eight excluded files collected WITHOUT AMC_BROWSER_TEST_URL: tmp/r128-server-files-collect.txt (expect eight import errors)
# The env file is sourced inside a subshell of the clone and never printed. Nothing is written into the real repo.
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; C="$T/r128-collect-clone"; EXCLUDED="$T/r128-journey-excluded.txt"
[ -e "$C" ] && { echo "CLONE EXISTS: $C"; exit 1; }
git clone -q --shared "$W/main" "$C" || { echo "CLONE FAILED"; exit 1; }
git -C "$C" reset -q --hard b17a914 && git -C "$C" clean -fdq && [ "$(git -C "$C" rev-parse --short HEAD)" = "b17a914" ] && [ -z "$(git -C "$C" status --porcelain)" ] || { echo "CLONE NOT AT b17a914 CLEAN"; exit 1; }
cd "$C" || exit 1
date '+COLLECT start %H:%M:%S'
( set -a; . "$W/lab/auto.env"; set +a; export AMC_TEST_PG=1 PYTHONPATH=.
  "$PY" -X utf8 -m pytest --collect-only -q -p no:cacheprovider > "$T/r128-full-collected.txt" 2>&1; echo "collect exit $?" >> "$T/r128-full-collected.txt" )
date '+COLLECT full done %H:%M:%S'
tail -n 3 "$T/r128-full-collected.txt" | cut -c1-200
FILES=""
for f in tests/browser_*.py; do b="${f#tests/}"; grep -q -x "$b" "$EXCLUDED" || FILES="$FILES $f"; done
echo "journey files selected: $(echo "$FILES" | wc -w)"
( set -a; . "$W/lab/auto.env"; set +a; export AMC_TEST_PG=1 PYTHONPATH=.
  "$PY" -X utf8 -m pytest --collect-only -q -p no:cacheprovider $FILES > "$T/r128-journey-collected.txt" 2>&1; echo "collect exit $?" >> "$T/r128-journey-collected.txt" )
tail -n 2 "$T/r128-journey-collected.txt" | cut -c1-200
SERVER=""
while read -r b; do [ -n "$b" ] && SERVER="$SERVER tests/$b"; done < "$EXCLUDED"
env -u AMC_BROWSER_TEST_URL "$PY" -X utf8 -m pytest --collect-only -q -p no:cacheprovider $SERVER > "$T/r128-server-files-collect.txt" 2>&1; echo "collect exit $?" >> "$T/r128-server-files-collect.txt"
echo "server files: $(echo "$SERVER" | wc -w) | import errors: $(grep -c "^ERROR " "$T/r128-server-files-collect.txt") | KeyError AMC_BROWSER_TEST_URL: $(grep -c "KeyError: 'AMC_BROWSER_TEST_URL'" "$T/r128-server-files-collect.txt")"
tail -n 1 "$T/r128-server-files-collect.txt"
echo "clone uncommitted lines after the collect: $(git status --porcelain | wc -l | tr -d ' ')"
date '+COLLECT end %H:%M:%S'

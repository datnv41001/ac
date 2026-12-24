#!/usr/bin/env bash
# Run 128 (main session), after the release: a FUNCTIONAL test of the control flow of tmp/r128_labjourneys.sh (arm 2) in a sandbox —
# the fixed script must reach the lines AFTER its redirect group (the move of knowledge-browser-evidence/ and the status lines).
# The sandbox is a temporary folder under tmp with its own fake W (logs/, lab/, tmp/, main/ = a tiny git repository), the arm-1 exit file
# and a fake lock already in place, and the pytest command replaced by a stub that writes an evidence folder into the root and exits 1.
# Nothing of the real repository, the real lab or the real lock is touched.
set -uo pipefail
REAL=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
S="$REAL/tmp/r128m-armtest"; SB="$(cygpath -m "$S")"
[ -e "$S" ] && { echo "SANDBOX EXISTS: $S"; exit 1; }
mkdir -p "$S/logs" "$S/lab" "$S/tmp" "$S/main/tests" && : > "$S/lab/auto.env" && echo "exit 1" > "$S/logs/AD-59n-pg-full-1.exit" && echo "fake lock of the sandbox" > "$S/lab/RUN.lock"
cp "$REAL/tmp/r128-journey-excluded.txt" "$S/tmp/"
git -C "$S/main" init -q && for f in a b c; do echo "# stub journey $f" > "$S/main/tests/browser_$f.py"; done && git -C "$S/main" add -A && git -C "$S/main" -c user.name=t -c user.email=t@t commit -q -m "stub tree"
STUB='  "$PY" -X utf8 -c "import os, sys; os.makedirs(os.path.join('"'"'knowledge-browser-evidence'"'"', '"'"'x'"'"'), exist_ok=True); print('"'"'stub pytest: no test run'"'"'); sys.exit(1)"'
sed -e "s#^W=.*#W=$SB#" -e "s#^  \"\$PY\" -X utf8 -m pytest .*#${STUB}#" "$REAL/tmp/r128_labjourneys.sh" > "$S/r128_labjourneys.sh"
grep -c "stub pytest" "$S/r128_labjourneys.sh" | sed 's/^/stub lines in the sandbox copy: /'
grep -n "^W=" "$S/r128_labjourneys.sh" | cut -c1-120
bash "$S/r128_labjourneys.sh" > "$S/run.out" 2>&1; RC=$?
echo "--- sandbox run exit $RC"; cut -c1-200 "$S/run.out"
echo "--- the sandbox log"; cat "$S/logs/AD-59n-journeys-lab-1.log" | cut -c1-160
echo "--- moved folder present in the sandbox logs: $([ -d "$S/logs/AD-59n-knowledge-browser-evidence-lab/x" ] && echo yes || echo NO)"
echo "--- the script after the group ran: $(grep -c 'tree after arm 2' "$S/run.out") status line(s)"
[ "$RC" -eq 0 ] && [ -d "$S/logs/AD-59n-knowledge-browser-evidence-lab/x" ] && [ -z "$(git -C "$S/main" status --porcelain)" ] && grep -q 'tree after arm 2' "$S/run.out" && echo "ARM-2 CONTROL FLOW OK" || echo "ARM-2 CONTROL FLOW NOT OK"
date '+arm-2 control flow test end %H:%M:%S'

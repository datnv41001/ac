#!/usr/bin/env bash
# Run 128 (main session), label AD-59n, the MEASUREMENT run of the closing of AD-59: the pre-lock read-only checks, then
# run-begin --item AD-59 (the lock record with its token goes to logs/AD-59n-run-begin.out and is NEVER printed; the release
# tool reads the token from that file), then the masked copy of the lock for the records (r116_lockcopy.py: item, started,
# token masked). Exit 0 only when the lock is this run's. An exit 3 of run-begin means another run holds the lock: nothing
# else is done (no run-status, no run-end).
# After a 0: `date`, then bash tmp/r128_a.sh (real mode), then tmp/r128_pg.sh in the background, then tmp/r128_labjourneys.sh
# in the background (it waits for the exit file of arm 1), then — after «journeys end» — tmp/r128_c.sh (dry, preview, WRITE=1).
# The tools must be the ones the main session read after the records agent's report: tmp/r128m-tools-read.txt hashes them.
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; L="$W/logs"; LB=AD-59n; HEAD0=b17a914; FLOOR=b850d68
cd "$W/main" || exit 1
[ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] || { echo "NOT ON MAIN"; exit 1; }
[ "$(git rev-parse --short HEAD)" = "$HEAD0" ] || { echo "HEAD MOVED"; git log -1 --format='%h %s' | cut -c1-120; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
[ ! -e "$W/lab/RUN.lock" ] || { echo "LOCK PRESENT — read it with run-status only, never touch it"; exit 1; }
[ -f "$W/lab/auto.env" ] || { echo "ENVFILE MISSING"; exit 1; }
[ -z "$(ls "$L" | grep "^$LB-")" ] || { echo "LOGS OF THIS LABEL ALREADY EXIST (run 128 started before?)"; ls "$L" | grep "^$LB-" | head -n 8; exit 1; }
docker ps --filter name=amc-auto-pg --format '{{.Names}} {{.Status}}' | grep -q "^amc-auto-pg Up" || { echo "LAB CONTAINER amc-auto-pg IS NOT UP"; exit 1; }
# the code tree is the tree of the floor: only the two record documents may differ from it
DIFF="$(git diff --name-only "$FLOOR" "$HEAD0" | sort | tr '\n' ' ')"
[ "$DIFF" = "docs/AMC-AUTO-DEV-ARCHIVE.md docs/AMC-AUTO-DEV-LEDGER.md " ] || { echo "THE TREE IS NOT THE TREE OF THE FLOOR $FLOOR: $DIFF"; exit 1; }
[ ! -e knowledge-browser-evidence ] || { echo "knowledge-browser-evidence/ IS IN THE REPO ROOT"; exit 1; }
[ ! -e "$L/$LB-knowledge-browser-evidence-lab" ] || { echo "MOVE TARGET EXISTS: $L/$LB-knowledge-browser-evidence-lab"; exit 1; }
for f in r128.py r128_a.sh r128_c.sh r128_messages.py r128_title.py r128_spotcheck.py r128_evidence.py r128_pg.sh r128_labjourneys.sh r128-journey-excluded.txt r128-full-collected.txt r128-journey-collected.txt r116_lockcopy.py r116_model.py automation_check.py r116_labversions.py r72_guard.py release_text.py run_release.py r117_dupecheck.py doc_shape_check.py run_close.py; do
  [ -s "$T/$f" ] || { echo "TOOL OR INPUT MISSING: tmp/$f"; exit 1; }
done
[ -s "$T/r128m-tools-read.txt" ] || { echo "MARKER MISSING (tmp/r128m-tools-read.txt): read the tools first, then hash them"; exit 1; }
N=0
while read -r sha f rest; do
  case "$sha" in *[!0-9a-f]*) continue;; esac
  f="${f#\*}"  # sha256sum of Git Bash marks binary hashes with «*name»
  [ -f "$T/$f" ] && [ "$(sha256sum "$T/$f" | cut -d' ' -f1)" = "$sha" ] || { echo "A TOOL CHANGED SINCE THE MAIN SESSION READ IT: $f"; exit 1; }
  N=$((N + 1))
done < "$T/r128m-tools-read.txt"
[ "$N" -ge 20 ] || { echo "THE MARKER NAMES TOO FEW TOOLS ($N)"; exit 1; }
echo "pre-lock checks ok at $(date '+%H:%M:%S') (main at $HEAD0 clean, no lock, env file present, lab container up, no log of $LB yet, the tree equals the floor tree $FLOOR except the two record documents, $N tools and inputs unchanged since they were read)"
"$PY" scripts/auto_lab.py run-begin --env-file "$W/lab/auto.env" --item AD-59 > "$L/$LB-run-begin.out" 2> "$L/$LB-run-begin.err"; RB=$?
echo "run-begin exit $RB"
if [ "$RB" -ne 0 ]; then
  if [ "$RB" -eq 3 ]; then echo "ANOTHER RUN HOLDS THE LOCK (exit 3) — STOP"; else echo "run-begin failed ($RB); STALE lines: $(grep -c STALE "$L/$LB-run-begin.out")"; fi
  exit 1
fi
date '+lock taken %H:%M:%S'
"$PY" -X utf8 "$T/r116_lockcopy.py" "$W/lab/RUN.lock" "$L/$LB-lock.txt" AD-59 || { echo "LOCK COPY FAILED — the lock IS held: release it with run_release.py before doing anything else"; exit 1; }
[ -e "$W/lab/RUN.lock" ] || { echo "LOCK FILE GONE AFTER THE COPY"; exit 1; }
date '+lock step end %H:%M:%S'

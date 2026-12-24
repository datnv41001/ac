#!/usr/bin/env bash
# Run 127 (main session): the pre-lock read-only checks, then run-begin --item AD-59 (the lock record with its token goes to
# logs/AD-59m-run-begin.out and is NEVER printed; the release tool reads the token from that file), then the masked copy of
# the lock for the records (r116_lockcopy.py: item, started, token masked). Exit 0 only when the lock is this run's.
# An exit 3 of run-begin means another run holds the lock: nothing else is done (no run-status, no run-end).
# After a 0: read `date`, then bash tmp/r127_a.sh (real mode), then tmp/r127_sheet.sh, then tmp/r127_copy.sh, then tmp/r127_journey.sh,
# then the default suite in the background (tmp/r127_default.sh), then tmp/r127_c.sh (dry, preview, WRITE=1).
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; L="$W/logs"; LB=AD-59m; HEAD0=38ab5ce
cd "$W/main" || exit 1
[ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] || { echo "NOT ON MAIN"; exit 1; }
[ "$(git rev-parse --short HEAD)" = "$HEAD0" ] || { echo "HEAD MOVED"; git log -1 --format='%h %s' | cut -c1-120; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
[ ! -e "$W/lab/RUN.lock" ] || { echo "LOCK PRESENT — read it with run-status only, never touch it"; exit 1; }
[ -f "$W/lab/auto.env" ] || { echo "ENVFILE MISSING"; exit 1; }
[ -z "$(ls "$L" | grep "^$LB-")" ] || { echo "LOGS OF THIS LABEL ALREADY EXIST (run 127 started before?)"; ls "$L" | grep "^$LB-" | head -n 8; exit 1; }
docker ps --filter name=amc-auto-pg --format '{{.Names}} {{.Status}}' | grep -q "^amc-auto-pg Up" || { echo "LAB CONTAINER amc-auto-pg IS NOT UP"; exit 1; }
for f in r127-item-files.txt r127_copy.sh r127m_doccheck.py r127_item_message.py r127_journey.sh r127_default.sh r127.py r127_a.sh r127_sheet.sh r127_sheet.py r127_c.sh r127_messages.py r127_title.py r127_spotcheck.py r127_evidence.py r127-texts.json r127-page/texts.json r127-item-ready.txt r127-journey-red.log; do
  [ -s "$T/$f" ] || { echo "TOOL OR INPUT MISSING: tmp/$f"; exit 1; }
done
# the five item files of the working clone and the red log are the ones the marker hashed
N=0
while read -r sha f rest; do
  case "$sha" in *[!0-9a-f]*) continue;; esac
  src="$T/r127-clone/${f#tmp/}"; [ "$f" = "tmp/r127-journey-red.log" ] && src="$T/r127-journey-red.log"
  [ -f "$src" ] && [ "$(sha256sum "$src" | cut -d' ' -f1)" = "$sha" ] || { echo "A FILE OF THE WORKING CLONE CHANGED SINCE THE MARKER: $f"; exit 1; }
  N=$((N + 1))
done < "$T/r127-item-ready.txt"
[ "$N" = "6" ] || { echo "THE MARKER DOES NOT NAME FIVE FILES AND THE RED LOG ($N)"; exit 1; }
[ "$(git -C "$T/r127-clone" status --porcelain | wc -l | tr -d ' ')" = "5" ] || { echo "THE WORKING CLONE HOLDS ANOTHER CHANGE THAN THE FIVE FILES"; git -C "$T/r127-clone" status --short; exit 1; }
[ ! -e "$T/r127-item-commit.txt" ] || { echo "A REAL ITEM COMMIT FILE OF THIS RUN EXISTS ALREADY (part DOC ran before?)"; exit 1; }
[ ! -e "$T/r127-sheet-commit.txt" ] || { echo "A REAL SHEET COMMIT FILE OF THIS RUN EXISTS ALREADY (the sheet step ran before?)"; exit 1; }
echo "pre-lock checks ok at $(date '+%H:%M:%S') (main at $HEAD0 clean, no lock, env file present, lab container up, no log of $LB yet, the tools and inputs present, the five files and the red log match the marker)"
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

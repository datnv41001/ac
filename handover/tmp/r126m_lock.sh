#!/usr/bin/env bash
# Run 126 (main session): the pre-lock read-only checks, then run-begin --item AD-59 (the lock record with its token goes to
# logs/AD-59l-run-begin.out and is NEVER printed; the release tool reads the token from that file), then the masked copy of
# the lock for the records (r116_lockcopy.py: item, started, token masked). Exit 0 only when the lock is this run's.
# An exit 3 of run-begin means another run holds the lock: nothing else is done (no run-status, no run-end).
# After a 0: read `date`, then bash tmp/r126_a.sh (real mode), then bash tmp/r126_doc.sh, then bash tmp/r126_c.sh.
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; L="$W/logs"; LB=AD-59l; HEAD0=44506d8
cd "$W/main" || exit 1
[ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] || { echo "NOT ON MAIN"; exit 1; }
[ "$(git rev-parse --short HEAD)" = "$HEAD0" ] || { echo "HEAD MOVED"; git log -1 --format='%h %s' | cut -c1-120; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
[ ! -e "$W/lab/RUN.lock" ] || { echo "LOCK PRESENT — read it with run-status only, never touch it"; exit 1; }
[ -f "$W/lab/auto.env" ] || { echo "ENVFILE MISSING"; exit 1; }
[ -z "$(ls "$L" | grep "^$LB-")" ] || { echo "LOGS OF THIS LABEL ALREADY EXIST (run 126 started before?)"; ls "$L" | grep "^$LB-" | head -n 8; exit 1; }
docker ps --filter name=amc-auto-pg --format '{{.Names}} {{.Status}}' | grep -q "^amc-auto-pg Up" || { echo "LAB CONTAINER amc-auto-pg IS NOT UP"; exit 1; }
for f in r126-item-files.txt r126_doc.sh r126m_doccheck.py r126_item_message.py r126.py r126_a.sh r126_c.sh r126_messages.py r126_title.py r126_spotcheck.py r126_evidence.py r126-texts.json r126-doc-ready.txt; do
  [ -s "$T/$f" ] || { echo "TOOL OR INPUT MISSING: tmp/$f"; exit 1; }
done
# the three documents of the document clone are the ones the marker hashed
while read -r sha f rest; do
  [ -f "$T/r126-clone/$f" ] && [ "$(sha256sum "$T/r126-clone/$f" | cut -d' ' -f1)" = "$sha" ] || { echo "THE DOCUMENT CLONE FILE CHANGED SINCE THE MARKER: $f"; exit 1; }
done < <(grep -E '^[0-9a-f]{64}  docs/' "$T/r126-doc-ready.txt")
[ "$(grep -c -E '^[0-9a-f]{64}  docs/' "$T/r126-doc-ready.txt")" = "3" ] || { echo "THE MARKER DOES NOT NAME THREE DOCUMENTS"; exit 1; }
[ ! -e "$T/r126-item-commit.txt" ] || { echo "A REAL ITEM COMMIT FILE OF THIS RUN EXISTS ALREADY (part DOC ran before?)"; exit 1; }
[ -z "$(git -C "$T/r126-clone" status --porcelain)" ] || { echo "THE DOCUMENT CLONE IS DIRTY"; exit 1; }
echo "pre-lock checks ok at $(date '+%H:%M:%S') (main at $HEAD0 clean, no lock, env file present, lab container up, no log of $LB yet, twelve tools and inputs present, the three documents match the marker)"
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

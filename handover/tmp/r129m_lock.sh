#!/usr/bin/env bash
# Run 129 (main session): the pre-lock read-only checks, then run-begin --item AD-59 (the lock record with its token goes to
# logs/AD-59o-run-begin.out and is NEVER printed; the release tool reads the token from that file), then the masked copy of
# the lock for the records (r116_lockcopy.py: item, started, token masked). Exit 0 only when the lock is this run's.
# An exit 3 of run-begin means another run holds the lock: nothing else is done (no run-status, no run-end).
# After a 0: read `date`, then bash tmp/r129_a.sh (real mode), then bash tmp/r129_doc.sh, then bash tmp/r129_c.sh (dry),
# read the preview, then WRITE=1 bash tmp/r129_c.sh.
# Model: tmp/r126m_lock.sh (run 126) with the marker check of run 128 (sha256 of every tool read in full by the main session).
# R129_CHECK_ONLY=1 stops after the pre-lock checks (before run-begin): for a rehearsal of the checks in a sandbox W (R129_W).
set -uo pipefail
W="${R129_W:-/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01}"
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; L="$W/logs"; LB=AD-59o; HEAD0=253e07b; FLOOR=b850d68
TOOLS="${R129_TOOLS:?the list of tools is not set (R129_TOOLS)}"
cd "$W/main" || exit 1
[ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] || { echo "NOT ON MAIN"; exit 1; }
[ "$(git rev-parse --short HEAD)" = "$HEAD0" ] || { echo "HEAD MOVED"; git log -1 --format='%h %s' | cut -c1-120; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
[ ! -e "$W/lab/RUN.lock" ] || { echo "LOCK PRESENT — read it with run-status only, never touch it"; exit 1; }
[ -f "$W/lab/auto.env" ] || { echo "ENVFILE MISSING"; exit 1; }
[ -z "$(ls "$L" | grep "^$LB-")" ] || { echo "LOGS OF THIS LABEL ALREADY EXIST (run 129 started before?)"; ls "$L" | grep "^$LB-" | head -n 8; exit 1; }
docker ps --filter name=amc-auto-pg --format '{{.Names}} {{.Status}}' | grep -q "^amc-auto-pg Up" || { echo "LAB CONTAINER amc-auto-pg IS NOT UP"; exit 1; }
for f in $TOOLS; do
  [ -s "$T/$f" ] || { echo "TOOL OR INPUT MISSING: tmp/$f"; exit 1; }
done
# the code tree must still equal the tree of the floor (only the record documents may differ)
SINCE="$(git diff --name-only "$FLOOR" HEAD | grep -v -E '^docs/AMC-AUTO-DEV-(LEDGER|ARCHIVE|LESSONS)\.md$')"
[ -z "$SINCE" ] || { echo "THE CODE TREE IS NOT THE TREE OF THE FLOOR:"; echo "$SINCE"; exit 1; }
# every tool the main session read in full must be byte-identical to the marker (sha256sum prints a star before the name in Git Bash)
MARK="$T/r129m-tools-read.txt"
[ -s "$MARK" ] || { echo "MARKER MISSING: tmp/r129m-tools-read.txt"; exit 1; }
NM=0
while read -r sha f rest; do
  f="${f#\*}"
  case "$f" in docs/*) continue ;; esac  # the lines «docs/...» name the documents of the clone: checked below against the clone
  [ -f "$T/$f" ] || { echo "THE MARKER NAMES A TOOL THAT IS GONE: $f"; exit 1; }
  [ "$(sha256sum "$T/$f" | cut -d' ' -f1)" = "$sha" ] || { echo "A TOOL CHANGED AFTER THE MAIN SESSION READ IT: $f"; exit 1; }
  NM=$((NM + 1))
done < "$MARK"
for f in $TOOLS; do
  grep -q -E "^[0-9a-f]{64}  \*?$f\$" "$MARK" || { echo "NOT IN THE MARKER (never read in full): $f"; exit 1; }  # the marker lines read «<sha>  <name>»
done
# the three documents of the document clone are the ones the marker hashed
NDOC=0
while read -r sha f rest; do
  [ -f "$T/r129-clone/$f" ] && [ "$(sha256sum "$T/r129-clone/$f" | cut -d' ' -f1)" = "$sha" ] || { echo "THE DOCUMENT CLONE FILE CHANGED SINCE THE MARKER: $f"; exit 1; }
  NDOC=$((NDOC + 1))
done < <(grep -E '^[0-9a-f]{64}  \*?docs/' "$MARK")
[ "$NDOC" = "3" ] || { echo "THE MARKER DOES NOT NAME THREE DOCUMENTS ($NDOC)"; exit 1; }
[ ! -e "$T/r129-item-commit.txt" ] || { echo "A REAL ITEM COMMIT FILE OF THIS RUN EXISTS ALREADY (part DOC ran before?)"; exit 1; }
git -C "$T/r129-clone" rev-parse --is-inside-work-tree > /dev/null 2>&1 || { echo "THE DOCUMENT CLONE IS NOT A GIT REPOSITORY"; exit 1; }  # else the next check would pass vacuously
[ "$(git -C "$T/r129-clone" rev-parse --short HEAD)" = "$HEAD0" ] || { echo "THE DOCUMENT CLONE IS NOT AT $HEAD0"; exit 1; }
[ "$(git -C "$T/r129-clone" status --porcelain | grep -c -v -E '^ M docs/(BILLING-OPERATIONS|IMPLEMENTATION_STATUS|PR9-TRACEABILITY)\.md$')" = "0" ] || { echo "THE DOCUMENT CLONE HOLDS CHANGES OTHER THAN THE THREE DOCUMENTS (or an untracked file)"; git -C "$T/r129-clone" status --short | head -n 8; exit 1; }  # porcelain: «XY path» — an unstaged change reads « M »
echo "pre-lock checks ok at $(date '+%H:%M:%S') (main at $HEAD0 clean, no lock, env file present, lab container up, no log of $LB yet, $(echo $TOOLS | wc -w | tr -d ' ') tools and inputs present and equal to the marker of $NM lines, the three documents match the marker, the code tree equals the tree of $FLOOR)"
if [ "${R129_CHECK_ONLY:-0}" = "1" ]; then echo "CHECK ONLY: stopping before run-begin"; exit 0; fi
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

#!/usr/bin/env bash
# Run 131 (main session): the pre-lock read-only checks, then run-begin --item AD-61 (the lock record with its token goes to
# logs/AD-61b-run-begin.out and is NEVER printed; the release tool reads the token from that file), then the masked copy of
# the lock for the records (r116_lockcopy.py: item, started, token masked). Exit 0 only when the lock is this run's.
# An exit 3 of run-begin means another run holds the lock: nothing else is done (no run-status, no run-end).
# After a 0: bash tmp/r131_a.sh (the checks of the head of the run and the review facts), then the staged steps of the run
# (r131_item.sh, r131_lab.sh, r131_mutate.sh, r131_default.sh — each its own foreground or background step), then bash
# tmp/r131_c.sh (dry run: it stops after the preview), read the preview, then WRITE=1 bash tmp/r131_c.sh.
# Model: tmp/r130m_lock.sh (run 130) — written FRESH for run 131 because a generated copy carried the old anchors (HEAD0=7dbd3be
# and a docstring saying «records only»): run 131 = review 8 no. 16 + the fourth ra 32 + part one of AD-61 (tests only, an item
# commit of three test files copied from the clone of the tests agent; no file under app/ or migrations/ changes).
# The three test files stand in the marker as tmp/r131-clone/tests/<name> (read in full by the main session); r131_item.sh
# checks them again against the freeze marker of the tests agent when it copies them.
# R131_CHECK_ONLY=1 stops after the pre-lock checks (before run-begin): for a rehearsal of the checks in a sandbox W (R131_W).
set -uo pipefail
W="${R131_W:-/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01}"
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; L="$W/logs"; LB=AD-61b; HEAD0=88b5a33; FLOOR=b850d68
TOOLS="${R131_TOOLS:?the list of tools is not set (R131_TOOLS)}"
cd "$W/main" || exit 1
[ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] || { echo "NOT ON MAIN"; exit 1; }
[ "$(git rev-parse --short HEAD)" = "$HEAD0" ] || { echo "HEAD MOVED"; git log -1 --format='%h %s' | cut -c1-120; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
[ ! -e "$W/lab/RUN.lock" ] || { echo "LOCK PRESENT — read it with run-status only, never touch it"; exit 1; }
[ -f "$W/lab/auto.env" ] || { echo "ENVFILE MISSING"; exit 1; }
[ -z "$(ls "$L" | grep "^$LB-")" ] || { echo "LOGS OF THIS LABEL ALREADY EXIST (run 131 started before?)"; ls "$L" | grep "^$LB-" | head -n 8; exit 1; }
docker ps --filter name=amc-auto-pg --format '{{.Names}} {{.Status}}' | grep -q "^amc-auto-pg Up" || { echo "LAB CONTAINER amc-auto-pg IS NOT UP"; exit 1; }
for f in $TOOLS; do
  [ -s "$T/$f" ] || { echo "TOOL OR INPUT MISSING: tmp/$f"; exit 1; }
done
# everything outside docs/ must still equal the tree of the floor (measured on b850d68; since then only documents changed —
# verified by command at the head of run 131: `git diff --name-only b850d68 88b5a33` lists docs only)
SINCE="$(git diff --name-only "$FLOOR" HEAD | grep -v '^docs/')"
[ -z "$SINCE" ] || { echo "THE CODE TREE IS NOT THE TREE OF THE FLOOR:"; echo "$SINCE"; exit 1; }
# every tool the main session read in full must be byte-identical to the marker (sha256sum prints a star before the name in Git Bash)
MARK="$T/r131m-tools-read.txt"
[ -s "$MARK" ] || { echo "MARKER MISSING: tmp/r131m-tools-read.txt"; exit 1; }
NM=0
while read -r sha f rest; do
  f="${f#\*}"
  case "$f" in docs/*) echo "A DOCUMENT LINE STANDS IN THE MARKER OF THIS RUN ($f): run 131 has no document clone"; exit 1 ;; esac
  [ -f "$T/$f" ] || { echo "THE MARKER NAMES A TOOL THAT IS GONE: $f"; exit 1; }
  [ "$(sha256sum "$T/$f" | cut -d' ' -f1)" = "$sha" ] || { echo "A TOOL CHANGED AFTER THE MAIN SESSION READ IT: $f"; exit 1; }
  NM=$((NM + 1))
done < "$MARK"
[ "$NM" -ge 1 ] || { echo "THE MARKER IS EMPTY"; exit 1; }
for f in $TOOLS; do
  grep -q -E "^[0-9a-f]{64}  \*?$f\$" "$MARK" || { echo "NOT IN THE MARKER (never read in full): $f"; exit 1; }  # the marker lines read «<sha>  <name>»
done
echo "pre-lock checks ok at $(date '+%H:%M:%S') (main at $HEAD0 clean, no lock, env file present, lab container up, no log of $LB yet, $(echo $TOOLS | wc -w | tr -d ' ') tools and inputs present and equal to the marker of $NM lines, the code tree outside docs/ equals the tree of $FLOOR)"
if [ "${R131_CHECK_ONLY:-0}" = "1" ]; then echo "CHECK ONLY: stopping before run-begin"; exit 0; fi
"$PY" scripts/auto_lab.py run-begin --env-file "$W/lab/auto.env" --item AD-61 > "$L/$LB-run-begin.out" 2> "$L/$LB-run-begin.err"; RB=$?
echo "run-begin exit $RB"
if [ "$RB" -ne 0 ]; then
  if [ "$RB" -eq 3 ]; then echo "ANOTHER RUN HOLDS THE LOCK (exit 3) — STOP"; else echo "run-begin failed ($RB); STALE lines: $(grep -c STALE "$L/$LB-run-begin.out")"; fi
  exit 1
fi
date '+lock taken %H:%M:%S'
"$PY" -X utf8 "$T/r116_lockcopy.py" "$W/lab/RUN.lock" "$L/$LB-lock.txt" AD-61 || { echo "LOCK COPY FAILED — the lock IS held: release it with run_release.py before doing anything else"; exit 1; }
[ -e "$W/lab/RUN.lock" ] || { echo "LOCK FILE GONE AFTER THE COPY"; exit 1; }
date '+lock step end %H:%M:%S'

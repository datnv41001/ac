#!/usr/bin/env bash
# Run 121, part C (under the lock, AFTER the default suite finished — or in the mode «suite still running»): the model
# «after» measure FIRST (once per run), then the TRUE dry run (--dry MUST be on the command line: run 118's early
# records were only restored by git checkout), the preview read by the main session happens between this script's
# stages, then the real write, the shape check of the three record documents, the guard (counters of run 121:
# 121 locked, 119 with progress, 2 failed, 27 without lock, 6 since review 14, 22 since ra 32 #3, 62 items, 25 DONE),
# the records commit message from r121_messages.py, the records commit, the backup, the release with the token of this
# run (never printed). The dry run runs to its own numbered log and the script stops after it: the main session reads
# the preview (and the dupe check) before re-running this script with WRITE=1. Never calls r121.py without --dry from
# this dry path. Both item shapes are supported: the item commit (HEAD names it) or no item commit (HEAD == e10d011,
# the item-commit file says «none»).
# Rehearsal on the clone with the temporary W, without backup and release:
#   R="$T/r121-records-clone" WS="$T/r121-w" REHEARSAL=1 WRITE=1 bash r121_c.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
R="${R:-$W/main}"; WS="${WS:-$W}"
T="$W/tmp"; L="$WS/logs"; E="$WS/evidence/AD-59"; LB=AD-59g; RUN=121
WM="$(cygpath -m "$WS")"; RM="$(cygpath -m "$R")"; TM="$(cygpath -m "$T")"
cd "$R" || exit 1
[ -e "$WS/lab/RUN.lock" ] || { echo "LOCK MISSING"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
ITEMCOMMIT_FILE="$T/r121-item-commit.txt"; [ "${REHEARSAL:-0}" = "1" ] && ITEMCOMMIT_FILE="$WS/tmp/r121-item-commit-rehearsal.txt"
ITEMCOMMIT="$(tr -d '[:space:]' < "$ITEMCOMMIT_FILE" 2>/dev/null || echo MISSING)"
if [ "${REHEARSAL:-0}" = "1" ]; then
  if [ "$ITEMCOMMIT" = "none" ]; then
    case "$(git log -1 --format=%s)" in "AD-59 run 120 records:"*) ;; *) echo "REHEARSAL HEAD IS NOT THE RECORDS OF RUN 120"; exit 1;; esac
  else
    case "$(git log -1 --format=%s)" in "AD-59 part two tests and mutations:"*) ;; *) echo "REHEARSAL HEAD IS NOT THE ITEM COMMIT"; exit 1;; esac
    case "$(git log -1 --format=%s HEAD~1)" in "AD-59 run 120 records:"*) ;; *) echo "REHEARSAL PARENT IS NOT THE RECORDS OF RUN 120"; exit 1;; esac
  fi
else
  HEAD7="$(git rev-parse --short HEAD)"
  if [ "$ITEMCOMMIT" = "none" ]; then
    [ "$HEAD7" = "e10d011" ] || { echo "NO ITEM COMMIT BUT HEAD IS NOT e10d011: $HEAD7"; exit 1; }
  else
    [ "$HEAD7" = "$ITEMCOMMIT" ] || { echo "HEAD IS NOT THE ITEM COMMIT: $HEAD7 vs $ITEMCOMMIT"; exit 1; }
  fi
fi
STARTED="$(sed -n 's/^started=//p' "$L/$LB-lock.txt" | tr -d '\r')"
date "+C start %H:%M:%S | lock started $STARTED"
if [ "${REHEARSAL:-0}" = "1" ]; then
  echo "REHEARSAL: the model after-measure is NOT taken (its tool lists Docker containers; off limits in the records rehearsal); the placeholder of the setup stands"
elif [ ! -e "$L/$LB-model-after.txt" ]; then
  "$PY" -X utf8 "$T/r116_model.py" "$WM" after "$LB" > /dev/null || echo "MODEL TOOL EXIT NON-ZERO"  # the «after» measure comes FIRST, before the records are written (once per run)
else
  echo "model after-measure already taken this run: $L/$LB-model-after.txt"
fi
MODEARG=""; [ "${MODE:-finished}" = "running" ] && MODEARG="--suite-running"
# ---- the TRUE dry run: --dry MUST be on the command line; the script stops after it for the preview reading
N=1; while [ -e "$L/$LB-dry-$N.out" ]; do N=$((N + 1)); done
MT="$T"; [ "${REHEARSAL:-0}" = "1" ] && MT="$WS/tmp"
if [ "${WRITE:-0}" != "1" ]; then
  "$PY" -X utf8 "$MT/r121.py" "$RM" "$WM" --dry $MODEARG > "$L/$LB-dry-$N.out" 2> "$T/r121-write-err.txt"; DR=$?
  echo "dry run exit $DR (log $L/$LB-dry-$N.out)"
  tail -2 "$L/$LB-dry-$N.out" | cut -c1-300; tail -4 "$T/r121-write-err.txt" | cut -c1-400
  [ "$DR" -eq 0 ] || { echo "DRY RUN FAILED ($DR)"; exit 1; }
  grep -q "dry run complete" "$L/$LB-dry-$N.out" || { echo "THE DRY RUN DID NOT PRINT dry run complete"; exit 1; }
  grep -q "problems 0" "$L/$LB-dry-$N.out" || { echo "THE DRY RUN HAS PROBLEMS: read $L/$LB-dry-$N.out"; exit 1; }
  [ -z "$(git status --porcelain)" ] || { echo "THE DRY RUN WROTE SOMETHING"; git status --short; exit 1; }
  echo "STOP HERE: the main session reads $WS/tmp/r121_preview.txt span by span, then re-runs with WRITE=1"
  date '+C end %H:%M:%S'
  exit 0
fi
MT="$T"; [ "${REHEARSAL:-0}" = "1" ] && MT="$WS/tmp"
[ -e "$L/$LB-dry-1.out" ] || { echo "NO DRY RUN LOG — the dry run MUST come before the write"; exit 1; }
grep -q "dry run complete" "$(ls "$L"/"$LB"-dry-*.out | tail -1)" || { echo "THE LATEST DRY RUN DID NOT COMPLETE"; exit 1; }
"$PY" -X utf8 "$T/r117_dupecheck.py" "$RM" "$(git rev-parse --short HEAD)" > "$L/$LB-dupecheck.log" 2>&1 || echo "dupecheck exit $?"
tail -3 "$L/$LB-dupecheck.log" | cut -c1-200
# ---- the real write of the records
"$PY" -X utf8 "$MT/r121.py" "$RM" "$WM" $MODEARG > "$L/$LB-write.out" 2> "$T/r121-write-err.txt"; WR=$?
tail -3 "$L/$LB-write.out" | cut -c1-300
[ "$WR" -eq 0 ] || { echo "WRITE FAILED ($WR)"; tail -6 "$T/r121-write-err.txt" | cut -c1-400; exit 1; }
grep -q "^written$" "$L/$LB-write.out" || { echo "THE WRITE DID NOT COMPLETE"; tail -4 "$L/$LB-write.out" | cut -c1-200; exit 1; }
"$PY" -X utf8 "$T/doc_shape_check.py" "$RM" docs/AMC-AUTO-DEV-LEDGER.md docs/AMC-AUTO-DEV-ARCHIVE.md docs/AMC-AUTO-DEV-LESSONS.md > "$L/$LB-docshape.out"
echo "record documents with 0 unterminated rows: $(grep -c "unterminated': 0" "$L/$LB-docshape.out")"
[ "$(grep -c "unterminated': 0" "$L/$LB-docshape.out")" = "3" ] || { echo "DOC SHAPE"; cut -c1-300 "$L/$LB-docshape.out"; exit 1; }
mkdir -p "$E"
"$PY" -X utf8 "$T/r72_guard.py" "$RM" "$WS/lab/RUN.lock" 121 119 2 27 6 22 62 25 > "$E/guard-$RUN.log" 2>&1; GD=$?
tail -6 "$E/guard-$RUN.log" | cut -c1-300
[ "$GD" -eq 0 ] || { echo "GUARD FAILED ($GD)"; exit 1; }
"$PY" -X utf8 "$MT/r121_messages.py" records "$RM" "$L/$LB-write.out" || { echo "MESSAGES FAILED"; exit 1; }
git add docs/AMC-AUTO-DEV-LEDGER.md docs/AMC-AUTO-DEV-ARCHIVE.md docs/AMC-AUTO-DEV-LESSONS.md
git commit -q -F "$MT/r121-commit-msg-records.txt" || { echo "RECORDS COMMIT FAILED"; exit 1; }
git log -4 --format='%h %ci %s' | cut -c1-130
if [ "${REHEARSAL:-0}" = "1" ]; then echo "REHEARSAL END (no backup, no release)"; date '+C end %H:%M:%S'; exit 0; fi
"$PY" scripts/auto_backup.py --folder "$W/backup" > "$L/$LB-backup.log" 2>&1 || { echo "BACKUP FAILED"; tail -3 "$L/$LB-backup.log" | cut -c1-200; exit 1; }
if [ "$(tr -d '[:space:]' < "$W/backup/HEAD.txt")" = "$(git rev-parse HEAD)" ]; then echo "backup == HEAD"; else echo "BACKUP DIFFERS"; exit 1; fi
"$PY" -X utf8 "$MT/r121_title.py" "$WM" > "$T/r121-release-title.txt" || { echo "TITLE FAILED"; exit 1; }
"$PY" -X utf8 "$T/release_text.py" "$RM" "$TM/r121-release-text.txt" $RUN "@$TM/r121-release-title.txt" || { echo "RELEASE TEXT FAILED"; exit 1; }
"$PY" -X utf8 "$T/run_release.py" "$RM" "$WM" AD-59 AD-59 "$TM/r121-release-text.txt" $LB-run-begin.out > "$L/$LB-release.log" 2>&1 || echo "release exit $?"
grep -v "token=" "$L/$LB-release.log" | tail -6 | cut -c1-200
if [ -e "$W/lab/RUN.lock" ]; then echo "LOCK STILL PRESENT"; else echo "lock: none"; fi
date '+C end %H:%M:%S'

#!/usr/bin/env bash
# Run 118, part C (under the lock, after the dry run's preview was read and compared with the rehearsal's): the model «after»
# measure FIRST, the real write of the records (r118.py), the shape check of the three record documents, the guard, the records
# commit message from r118_messages.py, the records commit, the backup, the release with the token of this run (never printed).
# The guard's counters are those of run 118: 118 locked, 116 with progress, 2 failed, 27 without lock, 3 since review 14,
# 19 since ra 32 #3, 62 items, 25 DONE.
# Rehearsal on the clone with the temporary W, without backup and release:
#   R="$T/r118-records-clone" WS="$T/r118-w" REHEARSAL=1 bash r118_c.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
R="${R:-$W/main}"; WS="${WS:-$W}"
T="$W/tmp"; L="$WS/logs"; E="$WS/evidence/AD-59"; LB=AD-59d; RUN=118
WM="$(cygpath -m "$WS")"; RM="$(cygpath -m "$R")"; TM="$(cygpath -m "$T")"
cd "$R" || exit 1
[ -e "$WS/lab/RUN.lock" ] || { echo "LOCK MISSING"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
if [ "${REHEARSAL:-0}" = "1" ]; then
  # the rehearsal clone holds its own item commit with the same subject as the real one, on the records commit of run 117
  case "$(git log -1 --format=%s)" in "AD-59 part one tests:"*) ;; *) echo "REHEARSAL HEAD IS NOT THE ITEM COMMIT"; exit 1;; esac
  case "$(git log -1 --format=%s HEAD~1)" in "AD-59 run 117 records:"*) ;; *) echo "REHEARSAL PARENT IS NOT THE RECORDS OF RUN 117"; exit 1;; esac
else
  ITEMCOMMIT="$(tr -d '[:space:]' < "$T/r118-item-commit.txt")"
  HEAD7="$(git rev-parse --short HEAD)"
  [ "$HEAD7" = "$ITEMCOMMIT" ] || { echo "HEAD IS NOT THE ITEM COMMIT: $HEAD7 vs $ITEMCOMMIT"; exit 1; }
fi
STARTED="$(sed -n 's/^started=//p' "$L/$LB-lock.txt" | tr -d '\r')"
date "+C start %H:%M:%S | lock started $STARTED"
if [ "${REHEARSAL:-0}" = "1" ]; then
  echo "REHEARSAL: the model after-measure is NOT taken (its tool lists Docker containers; off limits in the records rehearsal); the placeholder of the setup stands"
else
  "$PY" -X utf8 "$T/r116_model.py" "$WM" after "$LB" > /dev/null || echo "MODEL TOOL EXIT NON-ZERO"  # the «after» measure is taken before the records are written
fi
MODEARG=""; [ "${MODE:-finished}" = "running" ] && MODEARG="--suite-running"  # MODE=running only when the default suite has not finished
"$PY" -X utf8 "$T/r118.py" "$RM" "$WM" $MODEARG > "$L/$LB-write.out" 2> "$T/r118-write-err.txt"; WR=$?
tail -3 "$L/$LB-write.out" | cut -c1-300
[ "$WR" -eq 0 ] || { echo "WRITE FAILED ($WR)"; tail -6 "$T/r118-write-err.txt" | cut -c1-400; exit 1; }
"$PY" -X utf8 "$T/doc_shape_check.py" "$RM" docs/AMC-AUTO-DEV-LEDGER.md docs/AMC-AUTO-DEV-ARCHIVE.md docs/AMC-AUTO-DEV-LESSONS.md > "$L/$LB-docshape.out"
echo "record documents with 0 unterminated rows: $(grep -c "unterminated': 0" "$L/$LB-docshape.out")"
[ "$(grep -c "unterminated': 0" "$L/$LB-docshape.out")" = "3" ] || { echo "DOC SHAPE"; cat "$L/$LB-docshape.out" | cut -c1-300; exit 1; }
mkdir -p "$E"
MT="$T"; [ "${REHEARSAL:-0}" = "1" ] && MT="$WS/tmp"  # the rehearsal reads the facts file and the tools of its own workspace
"$PY" -X utf8 "$T/r72_guard.py" "$RM" "$WS/lab/RUN.lock" $RUN 116 2 27 3 19 62 25 > "$E/guard-$RUN.log" 2>&1; GD=$?
tail -6 "$E/guard-$RUN.log" | cut -c1-300
[ "$GD" -eq 0 ] || { echo "GUARD FAILED ($GD)"; exit 1; }
"$PY" -X utf8 "$MT/r118_messages.py" records "$RM" "$L/$LB-write.out" || { echo "MESSAGES FAILED"; exit 1; }
git add docs/AMC-AUTO-DEV-LEDGER.md docs/AMC-AUTO-DEV-ARCHIVE.md docs/AMC-AUTO-DEV-LESSONS.md
git commit -q -F "$MT/r118-commit-msg-records.txt" || { echo "RECORDS COMMIT FAILED"; exit 1; }
git log -3 --format='%h %ci %s' | cut -c1-130
if [ "${REHEARSAL:-0}" = "1" ]; then echo "REHEARSAL END (no backup, no release)"; date '+C end %H:%M:%S'; exit 0; fi
"$PY" scripts/auto_backup.py --folder "$W/backup" > "$L/$LB-backup.log" 2>&1 || { echo "BACKUP FAILED"; tail -3 "$L/$LB-backup.log" | cut -c1-200; exit 1; }
if [ "$(tr -d '[:space:]' < "$W/backup/HEAD.txt")" = "$(git rev-parse HEAD)" ]; then echo "backup == HEAD"; else echo "BACKUP DIFFERS"; exit 1; fi
"$PY" -X utf8 "$T/r118_title.py" "$WM" > "$T/r118-release-title.txt" || { echo "TITLE FAILED"; exit 1; }
"$PY" -X utf8 "$T/release_text.py" "$RM" "$TM/r118-release-text.txt" $RUN "@$TM/r118-release-title.txt" || { echo "RELEASE TEXT FAILED"; exit 1; }
"$PY" -X utf8 "$T/run_release.py" "$RM" "$WM" AD-59 AD-59 "$TM/r118-release-text.txt" $LB-run-begin.out > "$L/$LB-release.log" 2>&1 || echo "release exit $?"
grep -v "token=" "$L/$LB-release.log" | tail -6 | cut -c1-200
if [ -e "$W/lab/RUN.lock" ]; then echo "LOCK STILL PRESENT"; else echo "lock: none"; fi
date '+C end %H:%M:%S'

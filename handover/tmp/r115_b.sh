#!/usr/bin/env bash
# Run 115, part B (under the lock, after the dry run's preview was read and compared with the rehearsal's): the real write, the
# shape check of the three record documents, the guard, the records commit, the backup, the release with the token of this run
# (never printed). Rehearsal on the clone with the temporary W, without backup and release:
#   R="$T/r115-clone" WS="$T/r115-w" REHEARSAL=1 bash r115_b.sh
set -euo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
R="${R:-$W/main}"; WS="${WS:-$W}"
T="$W/tmp"; L="$WS/logs"; E="$WS/evidence/AD-59"; PREV=33e1031
WM="$(cygpath -m "$WS")"; RM="$(cygpath -m "$R")"; TM="$(cygpath -m "$T")"
cd "$R"
[ -e "$WS/lab/RUN.lock" ] || { echo "LOCK MISSING"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
HEAD7="$(git rev-parse --short HEAD)"
[ "$HEAD7" = "$PREV" ] || { echo "HEAD MOVED: $HEAD7"; exit 1; }
STARTED="$(sed -n 's/^started=//p' "$L/AD-59a-lock.txt")"
date '+B start %H:%M:%S | lock started '"$STARTED"
set +e
"$PY" -X utf8 "$T/r115.py" "$RM" "$WM" > "$L/AD-59a-write.out" 2> "$T/r115-write-err.txt"
WR=$?
set -e
tail -3 "$L/AD-59a-write.out" | cut -c1-300
tail -4 "$T/r115-write-err.txt" | cut -c1-400
[ "$WR" -eq 0 ] || { echo "WRITE FAILED ($WR)"; exit 1; }
"$PY" -X utf8 "$T/doc_shape_check.py" "$RM" docs/AMC-AUTO-DEV-LEDGER.md docs/AMC-AUTO-DEV-ARCHIVE.md docs/AMC-AUTO-DEV-LESSONS.md > "$L/AD-59a-docshape.out"
echo "record documents with 0 unterminated rows: $(grep -c "unterminated': 0" "$L/AD-59a-docshape.out")"
[ "$(grep -c "unterminated': 0" "$L/AD-59a-docshape.out")" = "3" ] || { echo "DOC SHAPE"; cat "$L/AD-59a-docshape.out"; exit 1; }
mkdir -p "$E"
set +e
"$PY" -X utf8 "$T/r72_guard.py" "$RM" "$WS/lab/RUN.lock" 115 113 2 27 0 16 62 25 > "$E/guard-115.log" 2>&1
GD=$?
set -e
tail -6 "$E/guard-115.log" | cut -c1-300
[ "$GD" -eq 0 ] || { echo "GUARD FAILED ($GD)"; exit 1; }
MT="$T"; [ "${REHEARSAL:-0}" = "1" ] && MT="$WS/tmp"  # the rehearsal reads the facts file of its own workspace
"$PY" -X utf8 "$MT/r115_messages.py" records "$RM" "$L/AD-59a-write.out"
git add docs/AMC-AUTO-DEV-LEDGER.md docs/AMC-AUTO-DEV-ARCHIVE.md docs/AMC-AUTO-DEV-LESSONS.md
git commit -q -F "$MT/r115-commit-msg-records.txt"
git log -2 --format='%h %ci %s' | cut -c1-120
if [ "${REHEARSAL:-0}" = "1" ]; then echo "REHEARSAL END (no backup, no release)"; date '+B end %H:%M:%S'; exit 0; fi
"$PY" scripts/auto_backup.py --folder "$W/backup" > "$L/AD-59a-backup.log"
if [ "$(tr -d '[:space:]' < "$W/backup/HEAD.txt")" = "$(git rev-parse HEAD)" ]; then echo "backup == HEAD"; else echo "BACKUP DIFFERS"; exit 1; fi
"$PY" -X utf8 "$T/release_text.py" "$RM" "$TM/r115-release-text.txt" 115 "@$TM/r115-release-title.txt"
"$PY" -X utf8 "$T/run_release.py" "$RM" "$WM" AD-59 AD-59 "$TM/r115-release-text.txt" AD-59a-run-begin.out > "$L/AD-59a-release.log" 2>&1 || echo "release exit $?"
grep -v "token=" "$L/AD-59a-release.log" | tail -6 | cut -c1-200
if [ -e "$W/lab/RUN.lock" ]; then echo "LOCK STILL PRESENT"; else echo "lock: none"; fi
date '+B end %H:%M:%S'

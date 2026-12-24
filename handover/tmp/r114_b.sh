#!/usr/bin/env bash
# Run 114, part B (under the lock, after the final dry run's preview was read): the checks before the write, the real write, the
# shape check of the three record documents, the guard, the records commit, the backup, the release with the token of this run
# (never printed). Rehearsal on the clone with the temporary W, without backup and release:
#   R="$T/r114-clone" WS="$T/r114-w" REHEARSAL=1 bash r114_b.sh
set -euo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
R="${R:-$W/main}"; WS="${WS:-$W}"
T="$W/tmp"; L="$WS/logs"; E="$WS/evidence/AD-60"; PREV=70830ea
WM="$(cygpath -m "$WS")"; RM="$(cygpath -m "$R")"; TM="$(cygpath -m "$T")"
cd "$R"
[ -e "$WS/lab/RUN.lock" ] || { echo "LOCK MISSING"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
HEAD7="$(git rev-parse --short HEAD)"
STARTED="$(sed -n 's/^started=//p' "$L/AD-60u-lock.txt")"
TALLY="$(grep -c . "$L/run-tally.log")"
FOLDED="$(tr -d '[:space:]' < "$L/run-tally.folded")"
date '+B start %H:%M:%S'
set +e
"$PY" -X utf8 "$T/r114_prewrite.py" "$RM" "$WM" "$HEAD7" "$PREV" "$L/AD-60u-lock.txt" "$STARTED" "$TALLY" "$FOLDED" > "$T/r114-prewrite.out" 2>&1
PW=$?
set -e
cut -c1-400 "$T/r114-prewrite.out" | tail -13
[ "$PW" -eq 0 ] || { echo "PREWRITE FAILED ($PW)"; exit 1; }
set +e
"$PY" -X utf8 "$T/r114.py" "$RM" "$WM" > "$L/AD-60u-write.out" 2> "$T/r114-write-err.txt"
WR=$?
set -e
tail -3 "$L/AD-60u-write.out" | cut -c1-300
tail -4 "$T/r114-write-err.txt" | cut -c1-400
[ "$WR" -eq 0 ] || { echo "WRITE FAILED ($WR)"; exit 1; }
"$PY" -X utf8 "$T/doc_shape_check.py" "$RM" docs/AMC-AUTO-DEV-LEDGER.md docs/AMC-AUTO-DEV-ARCHIVE.md docs/AMC-AUTO-DEV-LESSONS.md > "$L/AD-60u-docshape.out"
echo "record documents with 0 unterminated rows: $(grep -c "unterminated': 0" "$L/AD-60u-docshape.out")"
[ "$(grep -c "unterminated': 0" "$L/AD-60u-docshape.out")" = "3" ] || { echo "DOC SHAPE"; cat "$L/AD-60u-docshape.out"; exit 1; }
set +e
"$PY" -X utf8 "$T/r72_guard.py" "$RM" "$WS/lab/RUN.lock" 114 112 2 27 7 15 62 25 > "$E/guard-114.log" 2>&1
GD=$?
set -e
tail -6 "$E/guard-114.log" | cut -c1-300
[ "$GD" -eq 0 ] || { echo "GUARD FAILED ($GD)"; exit 1; }
MT="$T"; [ "${REHEARSAL:-0}" = "1" ] && MT="$WS/tmp"  # the rehearsal reads the facts file of its own workspace
"$PY" -X utf8 "$MT/r114_messages.py" records "$RM" "$L/AD-60u-write.out"
git add docs/AMC-AUTO-DEV-LEDGER.md docs/AMC-AUTO-DEV-ARCHIVE.md docs/AMC-AUTO-DEV-LESSONS.md
git commit -q -F "$MT/r114-commit-msg-records.txt"
git log -2 --format='%h %ci %s' | cut -c1-120
if [ "${REHEARSAL:-0}" = "1" ]; then echo "REHEARSAL END (no backup, no release)"; date '+B end %H:%M:%S'; exit 0; fi
"$PY" scripts/auto_backup.py --folder "$W/backup" > "$L/AD-60u-backup.log"
if [ "$(tr -d '[:space:]' < "$W/backup/HEAD.txt")" = "$(git rev-parse HEAD)" ]; then echo "backup == HEAD"; else echo "BACKUP DIFFERS"; exit 1; fi
"$PY" -X utf8 "$T/release_text.py" "$RM" "$TM/r114-release-text.txt" 114 "@$TM/r114-release-title.txt"
"$PY" -X utf8 "$T/run_release.py" "$RM" "$WM" AD-60 AD-60 "$TM/r114-release-text.txt" AD-60u-run-begin.out > "$L/AD-60u-release.log" 2>&1 || echo "release exit $?"
grep -v "token=" "$L/AD-60u-release.log" | tail -6 | cut -c1-200
if [ -e "$W/lab/RUN.lock" ]; then echo "LOCK STILL PRESENT"; else echo "lock: none"; fi
date '+B end %H:%M:%S'

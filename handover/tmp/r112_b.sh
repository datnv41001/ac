#!/usr/bin/env bash
# Run 112, part B (under the lock, after the preview of the dry run was read): the checks before the write, the real write, the shape
# check of the three record documents, the guard, the records commit, the backup, the release with the token of this run (never printed).
set -euo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; L="$W/logs"; E="$W/evidence/AD-60"; R="$W/main"
WM="$(cygpath -m "$W")"; RM="$(cygpath -m "$R")"; TM="$(cygpath -m "$T")"
cd "$R"
[ -e "$W/lab/RUN.lock" ] || { echo "LOCK MISSING"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
HEAD7="$(git rev-parse --short HEAD)"
STARTED="$(sed -n 's/^started=//p' "$L/AD-60s-lock.txt")"
TALLY="$(grep -c . "$L/run-tally.log")"
FOLDED="$(tr -d '[:space:]' < "$L/run-tally.folded")"
date '+B start %H:%M:%S'
"$PY" -X utf8 "$T/r112_prewrite.py" "$RM" "$WM" "$HEAD7" 9e87ea2 "$L/AD-60s-lock.txt" "$STARTED" "$TALLY" "$FOLDED" > "$T/r112-prewrite.out"
tail -2 "$T/r112-prewrite.out"
"$PY" -X utf8 "$T/r112.py" "$RM" "$WM" --agent-meta "$TM/r112-agent-meta.json" > "$L/AD-60s-write.out" 2> "$T/r112-write-err.txt"
tail -2 "$L/AD-60s-write.out" | cut -c1-200
"$PY" -X utf8 "$T/doc_shape_check.py" "$RM" docs/AMC-AUTO-DEV-LEDGER.md docs/AMC-AUTO-DEV-ARCHIVE.md docs/AMC-AUTO-DEV-LESSONS.md > "$L/AD-60s-docshape.out"
echo "record documents with 0 unterminated rows: $(grep -c "unterminated': 0" "$L/AD-60s-docshape.out")"
"$PY" -X utf8 "$T/r72_guard.py" "$RM" "$W/lab/RUN.lock" 112 110 2 27 5 13 62 24 > "$E/guard-112.log"
tail -4 "$E/guard-112.log" | cut -c1-200
"$PY" -X utf8 "$T/r112_messages.py" "$RM" "$L/AD-60s-write.out"
git add docs/AMC-AUTO-DEV-LEDGER.md docs/AMC-AUTO-DEV-ARCHIVE.md docs/AMC-AUTO-DEV-LESSONS.md
git commit -q -F "$T/r112-commit-msg-records.txt"
git log -2 --format='%h %ci %s' | cut -c1-110
"$PY" scripts/auto_backup.py --folder "$W/backup" > "$L/AD-60s-backup.log"
if [ "$(tr -d '[:space:]' < "$W/backup/HEAD.txt")" = "$(git rev-parse HEAD)" ]; then echo "backup == HEAD"; else echo "BACKUP DIFFERS"; exit 1; fi
"$PY" -X utf8 "$T/release_text.py" "$RM" "$TM/r112-release-text.txt" 112 "@$TM/r112-release-title.txt"
"$PY" -X utf8 "$T/run_release.py" "$RM" "$WM" AD-60 AD-60 "$TM/r112-release-text.txt" AD-60s-run-begin.out > "$L/AD-60s-release.log" 2>&1 || echo "release exit $?"
grep -v "token=" "$L/AD-60s-release.log" | tail -6 | cut -c1-200
if [ -e "$W/lab/RUN.lock" ]; then echo "LOCK STILL PRESENT"; else echo "lock: none"; fi
date '+B end %H:%M:%S'

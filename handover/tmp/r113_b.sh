#!/usr/bin/env bash
# Run 113, part B (under the lock, after the final dry run's preview was read): the checks before the write, the real write, the shape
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
STARTED="$(sed -n 's/^started=//p' "$L/AD-60t-lock.txt")"
TALLY="$(grep -c . "$L/run-tally.log")"
FOLDED="$(tr -d '[:space:]' < "$L/run-tally.folded")"
date '+B start %H:%M:%S'
"$PY" -X utf8 "$T/r113_prewrite.py" "$RM" "$WM" "$HEAD7" ec7f755 "$L/AD-60t-lock.txt" "$STARTED" "$TALLY" "$FOLDED" > "$T/r113-prewrite.out"
tail -4 "$T/r113-prewrite.out" | cut -c1-220
"$PY" -X utf8 "$T/r113.py" "$RM" "$WM" --agent-meta "$TM/r113-agent-meta.json" --helper-meta "$TM/r113-helper-meta.json" > "$L/AD-60t-write.out" 2> "$T/r113-write-err.txt"
tail -2 "$L/AD-60t-write.out" | cut -c1-200
"$PY" -X utf8 "$T/doc_shape_check.py" "$RM" docs/AMC-AUTO-DEV-LEDGER.md docs/AMC-AUTO-DEV-ARCHIVE.md docs/AMC-AUTO-DEV-LESSONS.md > "$L/AD-60t-docshape.out"
echo "record documents with 0 unterminated rows: $(grep -c "unterminated': 0" "$L/AD-60t-docshape.out")"
"$PY" -X utf8 "$T/r72_guard.py" "$RM" "$W/lab/RUN.lock" 113 111 2 27 6 14 62 24 > "$E/guard-113.log"
tail -4 "$E/guard-113.log" | cut -c1-200
"$PY" -X utf8 "$T/r113_messages.py" "$RM" "$L/AD-60t-write.out"
git add docs/AMC-AUTO-DEV-LEDGER.md docs/AMC-AUTO-DEV-ARCHIVE.md docs/AMC-AUTO-DEV-LESSONS.md
git commit -q -F "$T/r113-commit-msg-records.txt"
git log -2 --format='%h %ci %s' | cut -c1-120
"$PY" scripts/auto_backup.py --folder "$W/backup" > "$L/AD-60t-backup.log"
if [ "$(tr -d '[:space:]' < "$W/backup/HEAD.txt")" = "$(git rev-parse HEAD)" ]; then echo "backup == HEAD"; else echo "BACKUP DIFFERS"; exit 1; fi
"$PY" -X utf8 "$T/release_text.py" "$RM" "$TM/r113-release-text.txt" 113 "@$TM/r113-release-title.txt"
"$PY" -X utf8 "$T/run_release.py" "$RM" "$WM" AD-60 AD-60 "$TM/r113-release-text.txt" AD-60t-run-begin.out > "$L/AD-60t-release.log" 2>&1 || echo "release exit $?"
grep -v "token=" "$L/AD-60t-release.log" | tail -6 | cut -c1-200
if [ -e "$W/lab/RUN.lock" ]; then echo "LOCK STILL PRESENT"; else echo "lock: none"; fi
date '+B end %H:%M:%S'

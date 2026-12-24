#!/usr/bin/env bash
# Run 128, part C (under the lock, AFTER the two arms of the main session have finished): the model «after» measure FIRST
# (real mode only), then the checks that both arms ended (the PostgreSQL exit file and times file exist; the journeys log
# ends with «journeys end HH:MM:SS»; the tree is clean — knowledge-browser-evidence/ moved out), then the TRUE dry run
# (--dry MUST be on the command line: a dry run writes nothing), the preview read by the main session happens between this
# script's stages, then with WRITE=1: the dupe check, the real write, the shape check of the three record documents, the
# guard with the eight expected counters COMPUTED BY r128.py from the ledger rows (printed as its GUARD line, never typed
# here), the records commit message from r128_messages.py, the records commit of exactly the record documents that changed,
# the backup (real mode only, HEAD.txt == HEAD), the title, the release text and the release with the token of this run
# (real mode only; never printed). No default-suite run, no migrate, no fingerprint append in this run.
# Rehearsal on the clone with the temporary W, without backup and release:
#   R="$T/r128-records-clone" WS="$T/r128-agent-w" REHEARSAL=1 WRITE=1 bash r128_c.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
R="${R:-$W/main}"; WS="${WS:-$W}"
T="$W/tmp"; L="$WS/logs"; E="$WS/evidence/AD-59"; LB=AD-59n; RUN=128
WM="$(cygpath -m "$WS")"; RM="$(cygpath -m "$R")"; TM="$(cygpath -m "$T")"
cd "$R" || exit 1
[ -e "$WS/lab/RUN.lock" ] || [ "${REHEARSAL:-0}" = "1" ] || { echo "LOCK MISSING"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
[ "$(git rev-parse --short HEAD)" = "b17a914" ] || { echo "HEAD IS NOT b17a914: $(git rev-parse --short HEAD)"; exit 1; }
STARTED="$(sed -n 's/^started=//p' "$L/$LB-lock.txt" | tr -d '\r')"
date "+C start %H:%M:%S | lock started $STARTED"
if [ "${REHEARSAL:-0}" = "1" ]; then
  echo "REHEARSAL: the model after-measure is NOT taken (its tool lists Docker containers; off limits in the records rehearsal); the placeholder of the setup stands"
elif [ ! -e "$L/$LB-model-after.txt" ]; then
  "$PY" -X utf8 "$T/r116_model.py" "$WM" after "$LB" > /dev/null || echo "MODEL TOOL EXIT NON-ZERO"  # the «after» measure comes FIRST, before the records are written (once per run)
else
  echo "model after-measure already taken this run: $L/$LB-model-after.txt"
fi
MT="$T"; [ "${REHEARSAL:-0}" = "1" ] && MT="$WS/tmp"  # the rehearsal reads the closing and the messages of its own workspace
# ---- both arms must have ended BEFORE anything is measured: the PostgreSQL exit file and times file, the journeys end line, a clean tree
[ -e "$L/$LB-pg-full-1.exit" ] || { echo "THE POSTGRESQL EXIT FILE IS MISSING — the arms are not done"; exit 1; }
[ -e "$L/$LB-pg-full-1.times" ] || { echo "THE POSTGRESQL TIMES FILE IS MISSING"; exit 1; }
tail -1 "$L/$LB-journeys-lab-1.log" | grep -q "^journeys end [0-9][0-9]:[0-9][0-9]:[0-9][0-9]$" || { echo "THE JOURNEYS LOG DOES NOT END WITH journeys end HH:MM:SS"; tail -2 "$L/$LB-journeys-lab-1.log" | cut -c1-200; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "THE TREE IS NOT CLEAN (knowledge-browser-evidence not moved out?)"; git status --short; exit 1; }
# ---- the TRUE dry run: --dry MUST be on the command line; the script stops after it for the preview reading
N=1; while [ -e "$L/$LB-dry-$N.out" ]; do N=$((N + 1)); done
if [ "${WRITE:-0}" != "1" ]; then
  "$PY" -X utf8 "$MT/r128.py" "$RM" "$WM" --dry > "$L/$LB-dry-$N.out" 2> "$MT/r128-write-err.txt"; DR=$?
  echo "dry run exit $DR (log $L/$LB-dry-$N.out)"
  tail -2 "$L/$LB-dry-$N.out" | cut -c1-300; tail -4 "$MT/r128-write-err.txt" | cut -c1-400
  [ "$DR" -eq 0 ] || { echo "DRY RUN FAILED ($DR)"; exit 1; }
  grep -q "dry run complete" "$L/$LB-dry-$N.out" || { echo "THE DRY RUN DID NOT PRINT dry run complete"; exit 1; }
  grep -q "problems 0" "$L/$LB-dry-$N.out" || { echo "THE DRY RUN HAS PROBLEMS: read $L/$LB-dry-$N.out"; exit 1; }
  [ -z "$(git status --porcelain)" ] || { echo "THE DRY RUN WROTE SOMETHING"; git status --short; exit 1; }
  echo "STOP HERE: the main session reads $WS/tmp/r128_preview.txt span by span, then re-runs with WRITE=1"
  date '+C end %H:%M:%S'
  exit 0
fi
[ -e "$L/$LB-dry-1.out" ] || { echo "NO DRY RUN LOG — the dry run MUST come before the write"; exit 1; }
grep -q "dry run complete" "$(ls "$L"/"$LB"-dry-*.out | tail -1)" || { echo "THE LATEST DRY RUN DID NOT COMPLETE"; exit 1; }
"$PY" -X utf8 "$T/r117_dupecheck.py" "$RM" "$(git rev-parse --short HEAD)" > "$L/$LB-dupecheck.log" 2>&1 || echo "dupecheck exit $?"
tail -3 "$L/$LB-dupecheck.log" | cut -c1-200
# ---- the real write of the records (the tally lines not folded are counted by r128.py itself, before its write)
"$PY" -X utf8 "$MT/r128.py" "$RM" "$WM" > "$L/$LB-write.out" 2> "$MT/r128-write-err.txt"; WR=$?
tail -3 "$L/$LB-write.out" | cut -c1-300
[ "$WR" -eq 0 ] || { echo "WRITE FAILED ($WR)"; tail -6 "$MT/r128-write-err.txt" | cut -c1-400; exit 1; }
grep -q "^written$" "$L/$LB-write.out" || { echo "THE WRITE DID NOT COMPLETE"; tail -4 "$L/$LB-write.out" | cut -c1-200; exit 1; }
"$PY" -X utf8 "$T/doc_shape_check.py" "$RM" docs/AMC-AUTO-DEV-LEDGER.md docs/AMC-AUTO-DEV-ARCHIVE.md docs/AMC-AUTO-DEV-LESSONS.md > "$L/$LB-docshape.out"
echo "record documents with 0 unterminated rows: $(grep -c "unterminated': 0" "$L/$LB-docshape.out")"
[ "$(grep -c "unterminated': 0" "$L/$LB-docshape.out")" = "3" ] || { echo "DOC SHAPE"; cut -c1-300 "$L/$LB-docshape.out"; exit 1; }
mkdir -p "$E"
# the guard: the eight expected counters come from r128.py's GUARD line (computed from the ledger rows, never typed here)
GUARDLINE="$(grep '^GUARD ' "$L/$LB-write.out" | tail -1)"
[ -n "$GUARDLINE" ] || { echo "NO GUARD LINE IN THE WRITE LOG"; exit 1; }
echo "guard counters from the closing: $GUARDLINE"
"$PY" -X utf8 "$T/r72_guard.py" "$RM" "$WS/lab/RUN.lock" ${GUARDLINE#GUARD } > "$E/guard-$RUN.log" 2>&1; GD=$?
tail -6 "$E/guard-$RUN.log" | cut -c1-300
[ "$GD" -eq 0 ] || { echo "GUARD FAILED ($GD)"; exit 1; }
# a RED arm log is never copied into evidence: build its redacted summary now (the verdict, the FAILED and SKIPPED lines only)
if [ "$(tr -d ' ' < "$L/$LB-pg-full-1.exit")" != "exit0" ]; then "$PY" -X utf8 "$T/r128_redacted.py" "$WM" "$LB-pg-full-1.log" || exit 1; fi
if ! tail -3 "$L/$LB-journeys-lab-1.log" | grep -q "pytest exit=0"; then "$PY" -X utf8 "$T/r128_redacted.py" "$WM" "$LB-journeys-lab-1.log" || exit 1; fi
"$PY" -X utf8 "$MT/r128_messages.py" records "$RM" "$L/$LB-write.out" || { echo "MESSAGES FAILED"; exit 1; }
git add docs/AMC-AUTO-DEV-LEDGER.md docs/AMC-AUTO-DEV-ARCHIVE.md docs/AMC-AUTO-DEV-LESSONS.md
[ -z "$(git status --porcelain | grep -v "^M  docs/AMC-AUTO-DEV-\(LEDGER\|ARCHIVE\|LESSONS\).md$")" ] || { echo "STAGED SET UNEXPECTED"; git status --short; exit 1; }
CHANGED="$(git diff --cached --name-only | sort | tr '\n' ' ')"
case "$CHANGED" in *"LESSONS"*) echo "THE LESSONS FILE MUST NOT CHANGE IN THIS RUN"; exit 1;; esac
echo "records commit touches: $CHANGED"
git commit -q -F "$MT/r128-commit-msg-records.txt" || { echo "RECORDS COMMIT FAILED"; exit 1; }
git log -2 --format='%h %ci %s' | cut -c1-130
if [ "${REHEARSAL:-0}" = "1" ]; then echo "REHEARSAL END (no backup, no release)"; date '+C end %H:%M:%S'; exit 0; fi
"$PY" scripts/auto_backup.py --folder "$W/backup" > "$L/$LB-backup.log" 2>&1 || { echo "BACKUP FAILED"; tail -3 "$L/$LB-backup.log" | cut -c1-200; exit 1; }
if [ "$(tr -d '[:space:]' < "$W/backup/HEAD.txt")" = "$(git rev-parse HEAD)" ]; then echo "backup == HEAD"; else echo "BACKUP DIFFERS"; exit 1; fi
"$PY" -X utf8 "$MT/r128_title.py" "$WM" > "$T/r128-release-title.txt" || { echo "TITLE FAILED"; exit 1; }
"$PY" -X utf8 "$T/release_text.py" "$RM" "$TM/r128-release-text.txt" $RUN "@$TM/r128-release-title.txt" || { echo "RELEASE TEXT FAILED"; exit 1; }
"$PY" -X utf8 "$T/run_release.py" "$RM" "$WM" AD-59 AD-59 "$TM/r128-release-text.txt" $LB-run-begin.out > "$L/$LB-release.log" 2>&1 || echo "release exit $?"
grep -v "token=" "$L/$LB-release.log" | tail -6 | cut -c1-200
if [ -e "$W/lab/RUN.lock" ]; then echo "LOCK STILL PRESENT"; else echo "lock: none"; fi
date '+C end %H:%M:%S'

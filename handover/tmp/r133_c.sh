#!/usr/bin/env bash
# Run 133, part C (under the lock, AFTER the default suite finished — or, without the item commit, right after part A):
# the model «after» measure FIRST in both modes, then the facts step of the closing (r133.py --facts: measures everything
# the texts may quote and writes tmp/r133-closing-facts.json + tmp/r133-texts-for-fill.json), the TEXT FILL
# (r133_texts_fill.py with the closing facts and the workspace), then the TRUE dry run (--dry MUST be on the command
# line: a dry run writes nothing) to logs/AD-61d-dry-N.out requiring «problems 0»; the preview is read by the main session
# between this script's stages; with WRITE=1: the writing stamp AT is taken from the filled file of the dry run (the texts
# of the write name the same minute as the previewed ones), the matrix rows (item shape only, script keeps CRLF), the real
# write, the dupe check, the shape check of the three record documents AND the matrix, the guard with the eight counters
# from the GUARD line of r133.py (computed from the ledger rows, never typed), the records commit message from
# r133_messages.py, the records commit (ledger, archive, lessons + the matrix in the item shape); real mode: backup == HEAD
# and $W/tmp/run_release.py. NO review at the head of this run. Refuses a dirty tree, a wrong HEAD (a8eaa79 or the item
# commit of this run), an existing write or release log of the label AD-61d (the run must close exactly once), a missing
# lock (real mode).
# Rehearsal on the clone with the temporary W, without backup and release:
#   R=<clone> WS=<temp W> REHEARSAL=1 WRITE=1 bash r133_c.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
R="${R:-$W/main}"; WS="${WS:-$W}"
T="$W/tmp"; L="$WS/logs"; E="$WS/evidence/AD-61"; LB=AD-61d; RUN=133
WM="$(cygpath -m "$WS")"; RM="$(cygpath -m "$R")"; TM="$(cygpath -m "$T")"
cd "$R" || exit 1
[ -e "$WS/lab/RUN.lock" ] || [ "${REHEARSAL:-0}" = "1" ] || { echo "LOCK MISSING"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
if [ "${REHEARSAL:-0}" = "1" ]; then
  case "$(git log -1 --format=%s)" in
    "AD-61 part three tests:"*) HAS_ITEM=1 ;;
    *) HAS_ITEM=0; [ "$(git rev-parse --short HEAD)" = "a8eaa79" ] || { echo "REHEARSAL HEAD IS NEITHER THE ITEM COMMIT NOR a8eaa79"; exit 1; } ;;
  esac
else
  [ -e "$L/$LB-write.out" ] && { echo "A WRITE LOG OF THE LABEL ALREADY EXISTS — the run must close exactly once"; exit 1; }
  [ -e "$L/$LB-release.log" ] && { echo "A RELEASE LOG OF THE LABEL ALREADY EXISTS"; exit 1; }
  if [ -s "$T/r133-item-commit.txt" ]; then
    ITEMCOMMIT="$(tr -d '[:space:]' < "$T/r133-item-commit.txt")"
    [ "$(git rev-parse --short HEAD)" = "$ITEMCOMMIT" ] || { echo "HEAD IS NOT THE ITEM COMMIT: $(git rev-parse --short HEAD) vs $ITEMCOMMIT"; exit 1; }
    HAS_ITEM=1
  else
    [ "$(git rev-parse --short HEAD)" = "a8eaa79" ] || { echo "HEAD MOVED WITHOUT AN ITEM COMMIT"; exit 1; }
    HAS_ITEM=0
  fi
fi
STARTED="$(sed -n 's/^started=//p' "$L/$LB-lock.txt" | tr -d '\r')"
date "+C start %H:%M:%S | lock started $STARTED | shape $HAS_ITEM"
if [ "${REHEARSAL:-0}" = "1" ]; then
  echo "REHEARSAL: the model after-measure is NOT taken (its tool lists Docker containers; off limits in the records rehearsal); the placeholder of the setup stands"
elif [ ! -e "$L/$LB-model-after.txt" ]; then
  "$PY" -X utf8 "$T/r116_model.py" "$WM" after "$LB" > /dev/null || echo "MODEL TOOL EXIT NON-ZERO"  # the «after» measure comes FIRST (once per run)
else
  echo "model after-measure already taken this run: $L/$LB-model-after.txt"
fi
MT="$T"; [ "${REHEARSAL:-0}" = "1" ] && MT="$WS/tmp"  # the rehearsal reads the closing and the messages of its own workspace
# ---- the writing stamp: under WRITE=1 the fill repeats the stamp of the dry run (AT from the filled file of the preview)
if [ "${WRITE:-0}" = "1" ] && [ -s "$MT/r133-texts-filled.json" ]; then
  AT="$(grep -o '"at": "[0-9:]*"' "$MT/r133-texts-filled.json" | head -1 | grep -o '[0-9][0-9]:[0-9][0-9]')"
  [ -n "$AT" ] || { echo "THE FILLED FILE OF THE DRY RUN CARRIES NO STAMP"; exit 1; }
  export AT
  echo "writing stamp of the dry run kept: $AT"
fi
# ---- the facts step and the text fill (both modes)
"$PY" -X utf8 "$MT/r133.py" "$RM" "$WM" --facts > "$L/$LB-facts.out" 2> "$MT/r133-write-err.txt"; FX=$?
tail -3 "$L/$LB-facts.out" | cut -c1-300
[ "$FX" -eq 0 ] || { echo "THE FACTS STEP FAILED ($FX)"; tail -8 "$MT/r133-write-err.txt" | cut -c1-400; exit 1; }
[ -s "$MT/r133-closing-facts.json" ] && [ -s "$MT/r133-texts-for-fill.json" ] || { echo "THE FACTS STEP DID NOT WRITE ITS TWO FILES"; exit 1; }
"$PY" -X utf8 "$MT/r133_texts_fill.py" "$MT/r133-texts-for-fill.json" "$MT/r133-closing-facts.json" "$MT/r133-texts-filled.json" "$WM" || { echo "TEXT FILL REFUSED"; exit 1; }
# ---- the TRUE dry run: --dry MUST be on the command line; the script stops after it for the preview reading
N=1; while [ -e "$L/$LB-dry-$N.out" ]; do N=$((N + 1)); done
if [ "${WRITE:-0}" != "1" ]; then
  "$PY" -X utf8 "$MT/r133.py" "$RM" "$WM" --dry > "$L/$LB-dry-$N.out" 2> "$MT/r133-write-err.txt"; DR=$?
  echo "dry run exit $DR (log $L/$LB-dry-$N.out)"
  tail -2 "$L/$LB-dry-$N.out" | cut -c1-300; tail -4 "$MT/r133-write-err.txt" | cut -c1-400
  [ "$DR" -eq 0 ] || { echo "DRY RUN FAILED ($DR)"; exit 1; }
  grep -q "dry run complete" "$L/$LB-dry-$N.out" || { echo "THE DRY RUN DID NOT PRINT dry run complete"; exit 1; }
  grep -q "problems 0" "$L/$LB-dry-$N.out" || { echo "THE DRY RUN HAS PROBLEMS: read $L/$LB-dry-$N.out"; exit 1; }
  [ -z "$(git status --porcelain)" ] || { echo "THE DRY RUN WROTE SOMETHING"; git status --short; exit 1; }
if [ "$HAS_ITEM" = "1" ]; then
  "$PY" -X utf8 "$MT/r133_matrix.py" "$RM" "$MT/r133-matrix-row.txt" "$(git rev-parse --short HEAD)" --dry || { echo "MATRIX ROWS (DRY) FAILED"; exit 1; }
  [ -z "$(git status --porcelain)" ] || { echo "THE MATRIX DRY RUN WROTE SOMETHING"; git status --short; exit 1; }
fi
  echo "STOP HERE: the main session reads $WS/tmp/r133_preview.txt span by span, then re-runs with WRITE=1"
  date '+C end %H:%M:%S'
  exit 0
fi
[ -e "$L/$LB-dry-1.out" ] || { echo "NO DRY RUN LOG — the dry run MUST come before the write"; exit 1; }
grep -q "dry run complete" "$(ls "$L"/"$LB"-dry-*.out | tail -1)" || { echo "THE LATEST DRY RUN DID NOT COMPLETE"; exit 1; }
# ---- with WRITE=1: the real write first (the closing starts from the clean tree it asserts)
"$PY" -X utf8 "$MT/r133.py" "$RM" "$WM" > "$L/$LB-write.out" 2> "$MT/r133-write-err.txt"; WR=$?
tail -3 "$L/$LB-write.out" | cut -c1-300
[ "$WR" -eq 0 ] || { echo "WRITE FAILED ($WR)"; tail -8 "$MT/r133-write-err.txt" | cut -c1-400; exit 1; }
grep -q "^written$" "$L/$LB-write.out" || { echo "THE WRITE DID NOT COMPLETE"; tail -4 "$L/$LB-write.out" | cut -c1-200; exit 1; }
# ---- then the matrix rows (item shape only): they cite the item commit = HEAD; a stop here leaves the three record documents modified and uncommitted
if [ "$HAS_ITEM" = "1" ]; then
  "$PY" -X utf8 "$MT/r133_matrix.py" "$RM" "$MT/r133-matrix-row.txt" "$(git rev-parse --short HEAD)" || { echo "MATRIX ROWS FAILED (the three record documents stand modified and uncommitted: restore them with git checkout before any release)"; exit 1; }
else
  [ -z "$(git status --porcelain -- docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md)" ] || { echo "THE NO-ITEM SHAPE MUST NOT TOUCH THE MATRIX"; exit 1; }
fi
# ---- the dupe check (r117_dupecheck.py on the commit the records sit on) and the shape check of the record documents (+ the matrix)
"$PY" -X utf8 "$T/r117_dupecheck.py" "$RM" "$(git rev-parse --short HEAD)" > "$L/$LB-dupecheck.log" 2>&1 || echo "dupecheck exit $?"
tail -3 "$L/$LB-dupecheck.log" | cut -c1-200
SHAPEARGS=("$RM" docs/AMC-AUTO-DEV-LEDGER.md docs/AMC-AUTO-DEV-ARCHIVE.md docs/AMC-AUTO-DEV-LESSONS.md)
if [ "$HAS_ITEM" = "1" ]; then SHAPEARGS+=("docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"); fi
"$PY" -X utf8 "$T/doc_shape_check.py" "${SHAPEARGS[@]}" > "$L/$LB-docshape.out"
NDOCS=${#SHAPEARGS[@]}; NDOCS=$((NDOCS - 1))
echo "record documents (+matrix) with 0 unterminated rows: $(grep -c "unterminated': 0" "$L/$LB-docshape.out") of $NDOCS"
[ "$(grep -c "unterminated': 0" "$L/$LB-docshape.out")" = "$NDOCS" ] || { echo "DOC SHAPE"; cut -c1-300 "$L/$LB-docshape.out"; exit 1; }
# ---- the guard with the eight counters from the GUARD line of r133.py
GUARDLINE="$(grep '^GUARD ' "$L/$LB-write.out" | tail -1)"
[ -n "$GUARDLINE" ] || { echo "NO GUARD LINE IN THE WRITE LOG"; exit 1; }
echo "guard counters from the closing: $GUARDLINE"
mkdir -p "$E"
"$PY" -X utf8 "$T/r72_guard.py" "$RM" "$WS/lab/RUN.lock" ${GUARDLINE#GUARD } > "$E/guard-$RUN.log" 2>&1; GD=$?
tail -6 "$E/guard-$RUN.log" | cut -c1-300
[ "$GD" -eq 0 ] || { echo "GUARD FAILED ($GD)"; exit 1; }
# ---- the records commit message, then the commit (ledger, archive, lessons + the matrix in the item shape)
"$PY" -X utf8 "$MT/r133_messages.py" records "$RM" "$L/$LB-write.out" || { echo "MESSAGES FAILED"; exit 1; }
if [ "$HAS_ITEM" = "1" ]; then
  git add docs/AMC-AUTO-DEV-LEDGER.md docs/AMC-AUTO-DEV-ARCHIVE.md docs/AMC-AUTO-DEV-LESSONS.md docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md
else
  git add docs/AMC-AUTO-DEV-LEDGER.md docs/AMC-AUTO-DEV-ARCHIVE.md docs/AMC-AUTO-DEV-LESSONS.md
fi
git commit -q -F "$MT/r133-commit-msg-records.txt" || { echo "RECORDS COMMIT FAILED"; exit 1; }
git log -3 --format='%h %ci %s' | cut -c1-132
if [ "${REHEARSAL:-0}" = "1" ]; then echo "REHEARSAL END (no backup, no release)"; date '+C end %H:%M:%S'; exit 0; fi
# ---- real mode only: the backup, the release text, the release with the token of this run (never printed)
"$PY" scripts/auto_backup.py --folder "$W/backup" > "$L/$LB-backup.log" 2>&1 || { echo "BACKUP FAILED"; tail -3 "$L/$LB-backup.log" | cut -c1-200; exit 1; }
if [ "$(tr -d '[:space:]' < "$W/backup/HEAD.txt")" = "$(git rev-parse HEAD)" ]; then echo "backup == HEAD"; else echo "BACKUP DIFFERS"; exit 1; fi
"$PY" -X utf8 "$MT/r133_messages.py" release-title "$RM" "$L/$LB-write.out" > /dev/null || { echo "TITLE FAILED"; exit 1; }
"$PY" -X utf8 "$T/release_text.py" "$RM" "$TM/r133-release-text.txt" $RUN "@$TM/r133-release-title.txt" || { echo "RELEASE TEXT FAILED"; exit 1; }
"$PY" -X utf8 "$T/run_release.py" "$RM" "$WM" AD-61 AD-61 "$TM/r133-release-text.txt" "$LB-run-begin.out" > "$L/$LB-release.log" 2>&1 || echo "release exit $?"
grep -v "token=" "$L/$LB-release.log" | tail -6 | cut -c1-200
if [ -e "$W/lab/RUN.lock" ]; then echo "LOCK STILL PRESENT"; else echo "lock: none"; fi
date '+C end %H:%M:%S'

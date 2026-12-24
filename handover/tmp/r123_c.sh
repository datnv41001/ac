#!/usr/bin/env bash
# Run 123, part C (under the lock, AFTER the default suite finished — or in the mode «suite still running»): the review texts of
# the head of the run are regenerated with the REAL AT FIRST (r123_review_text.py, the main session's tool — the text is not
# written here), then the TRUE dry run (--dry MUST be on the command line), the preview read by the main session happens between
# this script's stages, then the real write, the dupe check, the shape check of the three record documents, the guard with the
# eight expected counters COMPUTED BY r123.py from the ledger rows (printed as its GUARD line, never typed here), the records
# commit message from r123_messages.py, the records commit, the backup, the release with the token of this run (never printed).
# The dry run runs to its own numbered log and the script stops after it. The review facts JSON goes to the evidence in the
# closing's write step and the evidence tool copies it as review15-facts.json.
# Rehearsal on the clone with the temporary W, without backup and release:
#   R="$T/r123-records-clone-2" WS="$T/r123-recw" REHEARSAL=1 WRITE=1 bash r123_c.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
R="${R:-$W/main}"; WS="${WS:-$W}"
T="$W/tmp"; L="$WS/logs"; E="$WS/evidence/AD-59"; LB=AD-59i; RUN=123
WM="$(cygpath -m "$WS")"; RM="$(cygpath -m "$R")"; TM="$(cygpath -m "$T")"
cd "$R" || exit 1
[ -e "$WS/lab/RUN.lock" ] || [ "${REHEARSAL:-0}" = "1" ] || { echo "LOCK MISSING"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
if [ "${REHEARSAL:-0}" = "1" ]; then
  # the rehearsal clone holds its own sheet and item commits with the same subjects as the real ones, on 5e78f8f
  case "$(git log -1 --format=%s)" in "AD-59 part three page:"*) ;; *) echo "REHEARSAL HEAD IS NOT THE ITEM COMMIT"; exit 1;; esac
  case "$(git log -1 --format=%s HEAD~1)" in "AD-59 run 123 sheet:"*) ;; *) echo "REHEARSAL PARENT IS NOT THE SHEET COMMIT"; exit 1;; esac
  case "$(git log -1 --format=%s HEAD~2)" in "AD-59 run 122 records:"*) ;; *) echo "REHEARSAL GRANDPARENT IS NOT THE RECORDS OF RUN 122"; exit 1;; esac
else
  ITEMCOMMIT="$(tr -d '[:space:]' < "$L/$LB-item-commit.txt")"
  HEAD7="$(git rev-parse --short HEAD)"
  [ "$HEAD7" = "$ITEMCOMMIT" ] || { echo "HEAD IS NOT THE ITEM COMMIT: $HEAD7 vs $ITEMCOMMIT"; exit 1; }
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
AT="$(date '+%H:%M')"
export AT  # the review text and the closing stamp the same minute
# ---- the texts of management review 15, regenerated with the REAL AT right before the dry run (the main session's tool)
if [ -f "$T/r123_review_text.py" ]; then
  "$PY" -X utf8 "$T/r123_review_text.py" "$RM" "$WM" "$AT" > "$L/$LB-review-text.out" 2>&1; RVX=$?
  tail -2 "$L/$LB-review-text.out" | cut -c1-240
  if [ "$RVX" -ne 0 ]; then
    tail -6 "$L/$LB-review-text.out" | cut -c1-300
    if [ "${REHEARSAL:-0}" = "1" ]; then
      echo "REVIEW TEXT FAILED ($RVX) — REHEARSAL CONTINUES ON THE STANDING COPIES of tmp/r123-review.txt (the closing stamps from the text itself); FIX THE TOOL BEFORE THE REAL LOCK PHASE"
    else
      echo "REVIEW TEXT FAILED ($RVX) — STOP (the review must be regenerated with the real AT before the dry run)"; exit 1
    fi
  fi
else
  echo "REVIEW TEXT TOOL ABSENT: the copies of the workspace stand (rehearsal only)"
fi
[ -s "$WS/tmp/r123-review.txt" ] || { echo "REVIEW TEXT MISSING"; exit 1; }
MT="$T"; [ "${REHEARSAL:-0}" = "1" ] && MT="$WS/tmp"  # the rehearsal reads the tools of its own workspace
# ---- the TRUE dry run: --dry MUST be on the command line; the script stops after it for the preview reading
N=1; while [ -e "$L/$LB-dry-$N.out" ]; do N=$((N + 1)); done
if [ "${WRITE:-0}" != "1" ]; then
  "$PY" -X utf8 "$MT/r123.py" "$RM" "$WM" --dry $MODEARG > "$L/$LB-dry-$N.out" 2> "$MT/r123-write-err.txt"; DR=$?
  echo "dry run exit $DR (log $L/$LB-dry-$N.out)"
  tail -2 "$L/$LB-dry-$N.out" | cut -c1-300; tail -4 "$MT/r123-write-err.txt" | cut -c1-400
  [ "$DR" -eq 0 ] || { echo "DRY RUN FAILED ($DR)"; exit 1; }
  grep -q "dry run complete" "$L/$LB-dry-$N.out" || { echo "THE DRY RUN DID NOT PRINT dry run complete"; exit 1; }
  grep -q "problems 0" "$L/$LB-dry-$N.out" || { echo "THE DRY RUN HAS PROBLEMS: read $L/$LB-dry-$N.out"; exit 1; }
  if grep -q "block regex does not read this form" "$L/$LB-dry-$N.out"; then
    echo "THE REVIEW HEADER DOES NOT MATCH THE LIBRARY'S SCHEDULE SHAPE — fix r123_review_text.py (add «viết lúc AT ngày DD/MM/YYYY ở đầu lượt 123» to the header) or run_close.py; see the records report"
    exit 1
  fi
  [ -z "$(git status --porcelain)" ] || { echo "THE DRY RUN WROTE SOMETHING"; git status --short; exit 1; }
  echo "STOP HERE: the main session reads $WS/tmp/r123_preview.txt span by span, then re-runs with WRITE=1"
  date '+C end %H:%M:%S'
  exit 0
fi
[ -e "$L/$LB-dry-1.out" ] || { echo "NO DRY RUN LOG — the dry run MUST come before the write"; exit 1; }
grep -q "dry run complete" "$(ls "$L"/"$LB"-dry-*.out | tail -1)" || { echo "THE LATEST DRY RUN DID NOT COMPLETE"; exit 1; }
"$PY" -X utf8 "$T/r117_dupecheck.py" "$RM" "$(git rev-parse --short HEAD)" > "$L/$LB-dupecheck.log" 2>&1 || echo "dupecheck exit $?"
tail -3 "$L/$LB-dupecheck.log" | cut -c1-200
# ---- the real write of the records (the tally lines not folded are counted by r123.py itself, before its write)
"$PY" -X utf8 "$MT/r123.py" "$RM" "$WM" $MODEARG > "$L/$LB-write.out" 2> "$MT/r123-write-err.txt"; WR=$?
tail -3 "$L/$LB-write.out" | cut -c1-300
[ "$WR" -eq 0 ] || { echo "WRITE FAILED ($WR)"; tail -6 "$MT/r123-write-err.txt" | cut -c1-400; exit 1; }
grep -q "^written$" "$L/$LB-write.out" || { echo "THE WRITE DID NOT COMPLETE"; tail -4 "$L/$LB-write.out" | cut -c1-200; exit 1; }
"$PY" -X utf8 "$T/doc_shape_check.py" "$RM" docs/AMC-AUTO-DEV-LEDGER.md docs/AMC-AUTO-DEV-ARCHIVE.md docs/AMC-AUTO-DEV-LESSONS.md > "$L/$LB-docshape.out"
echo "record documents with 0 unterminated rows: $(grep -c "unterminated': 0" "$L/$LB-docshape.out")"
[ "$(grep -c "unterminated': 0" "$L/$LB-docshape.out")" = "3" ] || { echo "DOC SHAPE"; cut -c1-300 "$L/$LB-docshape.out"; exit 1; }
mkdir -p "$E"
# the guard: the eight expected counters come from r123.py's GUARD line (computed from the ledger rows, never typed here)
GUARDLINE="$(grep '^GUARD ' "$L/$LB-write.out" | tail -1)"
[ -n "$GUARDLINE" ] || { echo "NO GUARD LINE IN THE WRITE LOG"; exit 1; }
echo "guard counters from the closing: $GUARDLINE"
"$PY" -X utf8 "$T/r72_guard.py" "$RM" "$WS/lab/RUN.lock" ${GUARDLINE#GUARD } > "$E/guard-$RUN.log" 2>&1; GD=$?
tail -6 "$E/guard-$RUN.log" | cut -c1-300
[ "$GD" -eq 0 ] || { echo "GUARD FAILED ($GD)"; exit 1; }
"$PY" -X utf8 "$MT/r123_messages.py" records "$RM" "$L/$LB-write.out" || { echo "MESSAGES FAILED"; exit 1; }
git add docs/AMC-AUTO-DEV-LEDGER.md docs/AMC-AUTO-DEV-ARCHIVE.md docs/AMC-AUTO-DEV-LESSONS.md
git commit -q -F "$MT/r123-commit-msg-records.txt" || { echo "RECORDS COMMIT FAILED"; exit 1; }
git log -4 --format='%h %ci %s' | cut -c1-130
if [ "${REHEARSAL:-0}" = "1" ]; then echo "REHEARSAL END (no backup, no release)"; date '+C end %H:%M:%S'; exit 0; fi
"$PY" scripts/auto_backup.py --folder "$W/backup" > "$L/$LB-backup.log" 2>&1 || { echo "BACKUP FAILED"; tail -3 "$L/$LB-backup.log" | cut -c1-200; exit 1; }
if [ "$(tr -d '[:space:]' < "$W/backup/HEAD.txt")" = "$(git rev-parse HEAD)" ]; then echo "backup == HEAD"; else echo "BACKUP DIFFERS"; exit 1; fi
"$PY" -X utf8 "$MT/r123_title.py" "$WM" > "$T/r123-release-title.txt" || { echo "TITLE FAILED"; exit 1; }
"$PY" -X utf8 "$T/release_text.py" "$RM" "$TM/r123-release-text.txt" $RUN "@$TM/r123-release-title.txt" || { echo "RELEASE TEXT FAILED"; exit 1; }
"$PY" -X utf8 "$T/run_release.py" "$RM" "$WM" AD-59 AD-59 "$TM/r123-release-text.txt" $LB-run-begin.out > "$L/$LB-release.log" 2>&1 || echo "release exit $?"
grep -v "token=" "$L/$LB-release.log" | tail -6 | cut -c1-200
if [ -e "$W/lab/RUN.lock" ]; then echo "LOCK STILL PRESENT"; else echo "lock: none"; fi
date '+C end %H:%M:%S'

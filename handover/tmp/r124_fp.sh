#!/usr/bin/env bash
# Run 124, part FP (under the lock, after the sheet commit): copy the SEVEN item files of the note from the code clone (the
# runtime lock record is NOT copied: the append below produces it), check `git status --short` shows exactly the item
# files, then `auto_runtime_lock.py check` (expect APPROVABLE), then `append --reason` from tmp/r124-fp-reason.txt
# (writes migrations/registry-runtime.lock.json, fingerprint no. 222 — expected to equal the clone's record for the same
# item files), then `check` again (expect APPROVED). The targeted tests on SQLite (AMC_TEST_PG unset) run next; the
# migration must come AFTER the fingerprint append, so `auto_lab.py up` and `migrate` run only after the append log
# exists — THIS migrate APPLIES 005_refund_note.sql on the real lab (the lab still stands at [1, 2, 3, 4]) — then the
# billing version is read with ONE SELECT (expect [1, 2, 3, 4, 5]) and the lab arm of the five test files runs with the
# lab environment sourced in a subshell. The env file is sourced or passed by path only, never printed.
# If the lab arm is red because of the migration, the standing rule applies (keep the logs, drop the draft objects of
# that version with $W/tmp/r96_reinstall.py as the model, record the fingerprint again, migrate again): this script only
# STOPS there with a clear message.
# Rehearsal on a clone (REAL fingerprint check/append, REAL targeted tests on SQLite; no lab up/migrate/lab arm — the
# placeholder lab log of the rehearsal workspace stands):
#   R=<clone> WS=<temp W> SRC=<folder with the item files> REHEARSAL=1 bash r124_fp.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; R="${R:-$W/main}"; WS="${WS:-$W}"; SRC="${SRC:-$T/r124-clone}"
L="$WS/logs"; LB=AD-59j
WM="$(cygpath -m "$WS")"; RM="$(cygpath -m "$R")"
cd "$R" || exit 1
[ -e "$WS/lab/RUN.lock" ] || [ "${REHEARSAL:-0}" = "1" ] || { echo "LOCK MISSING"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY"; git status --short; exit 1; }
[ -s "$WS/tmp/r124-sheet-commit.txt" ] || [ "${REHEARSAL:-0}" = "1" ] || { echo "SHEET COMMIT HASH MISSING"; exit 1; }
mapfile -t FILES < "$T/r124-item-files.txt" || exit 1
mapfile -t TESTS < "$T/r124-item-tests.txt" || exit 1
[ -f "$T/r124-fp-reason.txt" ] || { echo "FP REASON MISSING"; exit 1; }
date '+FP start %H:%M:%S'
# ---- the item files of the note, copied from the code clone; the lock record is produced by the append, not copied
for f in "${FILES[@]}"; do
  [ -f "$SRC/$f" ] || { echo "NOT IN $SRC: $f"; exit 1; }
  mkdir -p "$(dirname "$R/$f")"
  cp "$SRC/$f" "$R/$f"
  cmp -s "$SRC/$f" "$R/$f" || { echo "COPY DIFFERS: $f"; exit 1; }
done
git status --short | cut -c1-120
CH="$(git status --short | sed 's/^...//' | sort)"; EXPECTED="$(printf '%s\n' "${FILES[@]}" | sort -u)"
[ "$CH" = "$EXPECTED" ] || { echo "CHANGE SET UNEXPECTED"; diff <(echo "$CH") <(echo "$EXPECTED"); exit 1; }
# ---- the fingerprint: check (APPROVABLE), append (no. 222), check again (APPROVED)
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$L/$LB-fp-check.out" 2>&1 || { echo "runtime lock check exit $?"; tail -3 "$L/$LB-fp-check.out" | cut -c1-200; exit 1; }
grep "RESULT" "$L/$LB-fp-check.out"
grep -q "RESULT: APPROVABLE" "$L/$LB-fp-check.out" || { echo "NOT APPROVABLE — the tree must differ from the recorded fingerprint"; exit 1; }
REASON="$(cat "$T/r124-fp-reason.txt")"
"$PY" -X utf8 scripts/auto_runtime_lock.py append --reason "$REASON" > "$L/$LB-fp-append.out" 2>&1; AP=$?
tail -2 "$L/$LB-fp-append.out" | cut -c1-200
[ "$AP" -eq 0 ] || { echo "FINGERPRINT APPEND FAILED ($AP)"; tail -6 "$L/$LB-fp-append.out" | cut -c1-300; exit 1; }
grep -q "^recorded [0-9a-f]\{64\} for" "$L/$LB-fp-append.out" || { echo "NO RECORDED FINGERPRINT IN THE APPEND LOG"; tail -6 "$L/$LB-fp-append.out" | cut -c1-300; exit 1; }
"$PY" -X utf8 scripts/auto_runtime_lock.py check > "$L/$LB-fp-check-2.out" 2>&1 || echo "second check exit $?"
grep "RESULT" "$L/$LB-fp-check-2.out"
grep -q "RESULT: APPROVED" "$L/$LB-fp-check-2.out" || { echo "THE RECORDED FINGERPRINT IS NOT APPROVED"; exit 1; }
# ---- the targeted tests on SQLite (AMC_TEST_PG unset), before the lab arm
T0="$(date '+%H:%M:%S')"; D0="$(date '+%Y-%m-%d')"
env -u AMC_TEST_PG "$PY" -m pytest -q -p no:cacheprovider --tb=short -rs "${TESTS[@]}" > "$T/r124-sqlite-1-body.log" 2>&1; PX=$?
FIRST="tree $(git rev-parse --short HEAD)+note uncommitted=$(git status --porcelain | wc -l | tr -d ' ') | AD-59 refund decision note, targeted tests on SQLite, AMC_TEST_PG unset, started $T0 on $D0"
{ echo "$FIRST"; cat "$T/r124-sqlite-1-body.log"; echo "pytest exit=$PX"; } > "$L/$LB-sqlite-1.log"
echo "sqlite targeted exit $PX"
tail -3 "$L/$LB-sqlite-1.log" | cut -c1-300
[ "$PX" -eq 0 ] || { echo "SQLITE TARGETED TESTS RED"; exit 1; }
[ "${REHEARSAL:-0}" = "1" ] && { echo "REHEARSAL END (no lab up/migrate, no lab arm; the placeholder lab log stands)"; date '+FP end %H:%M:%S'; exit 0; }
# ---- the lab: up (idempotent) then migrate, strictly AFTER the fingerprint append; THIS migrate APPLIES 005 on the real lab
[ -f "$W/lab/auto.env" ] || { echo "ENVFILE MISSING"; exit 1; }
"$PY" scripts/auto_lab.py up --env-file "$W/lab/auto.env" > "$L/$LB-lab-up.log" 2>&1 || { echo "LAB UP FAILED"; tail -3 "$L/$LB-lab-up.log" | cut -c1-200; exit 1; }
"$PY" scripts/auto_lab.py migrate --env-file "$W/lab/auto.env" > "$L/$LB-lab-migrate.log" 2>&1; MG=$?
echo "lab migrate exit $MG"
tail -3 "$L/$LB-lab-migrate.log" | cut -c1-200
[ "$MG" -eq 0 ] || { echo "LAB MIGRATE FAILED — STOP: keep the logs, drop the draft objects of version 5 (the model is $W/tmp/r96_reinstall.py), record the fingerprint again, migrate again"; exit 1; }
grep -q "Migrations and releases are current." "$L/$LB-lab-migrate.log" || { echo "MIGRATE DID NOT END CURRENT — STOP: drop the draft objects of version 5 (model $W/tmp/r96_reinstall.py), record the fingerprint again, migrate again"; exit 1; }
# ---- the billing version the lab answers after the migrate (one SELECT; the DSN comes from the sourced env and is never printed)
( set -a; . "$W/lab/auto.env"; set +a; "$PY" -X utf8 "$T/r122m_labver.py" "$L/$LB-labver-after-migrate.out" ) || { echo "LAB VERSION READ FAILED"; exit 1; }
grep -q "billing_versions \[1, 2, 3, 4, 5\]" "$L/$LB-labver-after-migrate.out" || { echo "LAB NOT AT BILLING VERSION 5 AFTER THE MIGRATE — STOP"; exit 1; }
# ---- the lab arm of the five test files (env sourced in a subshell; the env file is never printed)
T1="$(date '+%H:%M:%S')"; D1="$(date '+%Y-%m-%d')"
( set -a; . "$W/lab/auto.env"; set +a; export AMC_TEST_PG=1 PYTHONPATH=.; "$PY" -m pytest -q -p no:cacheprovider --tb=short -rs "${TESTS[@]}" ) > "$T/r124-lab-1-body.log" 2>&1
LX=$?
FIRST="tree $(git rev-parse --short HEAD)+note uncommitted=$(git status --porcelain | wc -l | tr -d ' ') | AD-59 refund decision note, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started $T1 on $D1"
{ echo "$FIRST"; cat "$T/r124-lab-1-body.log"; echo "pytest exit=$LX"; } > "$L/$LB-lab-1.log"
echo "lab targeted exit $LX"
tail -4 "$L/$LB-lab-1.log" | cut -c1-300
if [ "$LX" -ne 0 ]; then
  if grep -q "billing_versions" "$T/r124-lab-1-body.log" || grep -qi "migration\|55000\|42501" "$T/r124-lab-1-body.log"; then
    echo "LAB ARM RED ON THE MIGRATION — STOP: keep the logs, drop the draft objects of version 5 (the model is $W/tmp/r96_reinstall.py), record the fingerprint again, migrate again"
  else
    echo "LAB ARM RED — STOP"
  fi
  exit "$LX"
fi
date '+FP end %H:%M:%S'

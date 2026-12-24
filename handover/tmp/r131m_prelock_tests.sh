#!/usr/bin/env bash
# Run 131 (main session), BEFORE the lock: the main session's own reading of the item commit of the tests agent (fe8e5f6 on
# W\tmp\r131-clone) by command, on a fresh shared clone of that clone (R131_OWN_CLONE, default tmp/r131m-own-clone, created
# when absent and reset to fe8e5f6): ruff on the three files, then the three files with pytest — SQLite (AMC_TEST_PG unset)
# and, with the argument «lab», the lab arm (AMC_TEST_PG=1, the lab environment sourced in a subshell exactly as the lock
# phase does; never printed). Nothing is committed and the real repository is not touched. The lab arm writes to the lab
# test database only through the tests themselves (the same pattern every lab arm of the loop uses).
# Logs: tmp/r131m-prelock-<sqlite|lab>-<n>.log (never overwritten). Usage: r131m_prelock_tests.sh [lab]
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; SRC="$T/r131-clone"; C="${R131_OWN_CLONE:-$T/r131m-own-clone}"; FILES="tests/test_commercial.py tests/test_influence.py tests/test_support_desk.py"
if [ ! -d "$C" ]; then git clone -q --shared "$SRC" "$C" || { echo "CLONE FAILED"; exit 1; }; fi
git -C "$C" reset -q --hard fe8e5f6 && git -C "$C" clean -qfd || { echo "RESET FAILED"; exit 1; }
[ "$(git -C "$C" rev-parse --short HEAD)" = "fe8e5f6" ] && [ -z "$(git -C "$C" status --porcelain)" ] || { echo "OWN CLONE NOT CLEAN AT fe8e5f6"; exit 1; }
[ "$(git -C "$C" diff --name-only 88b5a33 HEAD | sort | tr '\n' ' ')" = "$(echo $FILES | tr ' ' '\n' | sort | tr '\n' ' ')" ] || { echo "THE ITEM COMMIT CHANGES OTHER FILES THAN THE THREE"; git -C "$C" diff --name-status 88b5a33 HEAD; exit 1; }
for f in $FILES; do  # the working-tree bytes equal the freeze marker of the tests agent (CRLF working trees on both clones)
  grep -q "^$(sha256sum "$C/$f" | cut -d' ' -f1)  $f\$" "$T/r131-doc-ready.txt" || { echo "SHA256 DIFFERS FROM THE FREEZE MARKER: $f"; exit 1; }
done
echo "own clone $C at $(git -C "$C" rev-parse --short HEAD), clean, three files equal to the freeze marker | $(date '+%H:%M:%S')"
cd "$C" || exit 1
"$PY" -X utf8 -m ruff check $FILES > "$T/r131m-prelock-ruff.log" 2>&1; RR=$?; echo "ruff exit $RR | $(tail -n 1 "$T/r131m-prelock-ruff.log")"
[ "$RR" -eq 0 ] || exit 1
nextlog() { local n=1; while [ -e "$T/r131m-prelock-$1-$n.log" ]; do n=$((n + 1)); done; echo "$T/r131m-prelock-$1-$n.log"; }
SL="$(nextlog sqlite)"
echo "tree $(git rev-parse --short HEAD) uncommitted=0 | three files of AD-61 part one on SQLite (AMC_TEST_PG unset), main session pre-lock reading, started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')" > "$SL"
( env -u AMC_TEST_PG PYTHONPATH=. "$PY" -X utf8 -m pytest $FILES -q -p no:cacheprovider --tb=short >> "$SL" 2>&1; echo "exit=$?" >> "$SL" )
echo "sqlite: $(grep -E '^[0-9]+ passed' "$SL" | tail -n 1) | $(tail -n 1 "$SL") | log $(basename "$SL")"
[ "${1:-}" = "lab" ] || exit 0
LL="$(nextlog lab)"
echo "tree $(git rev-parse --short HEAD) uncommitted=0 | three files of AD-61 part one on the lab (AMC_TEST_PG=1), main session pre-lock reading, started $(date '+%H:%M:%S') on $(date '+%Y-%m-%d')" > "$LL"
( set -a; . "$W/lab/auto.env" 2>/dev/null; rc=$?; set +a; [ $rc -eq 0 ] || exit 9; export AMC_TEST_PG=1 PYTHONPATH=.; "$PY" -X utf8 -m pytest $FILES -q -p no:cacheprovider --tb=short >> "$LL" 2>&1; echo "exit=$?" >> "$LL" )
echo "lab: $(grep -E '^[0-9]+ passed' "$LL" | tail -n 1) | $(tail -n 1 "$LL") | log $(basename "$LL")"
echo "own clone uncommitted lines after the runs: $(git status --porcelain | wc -l | tr -d ' ')"
date '+pre-lock reading end %H:%M:%S'

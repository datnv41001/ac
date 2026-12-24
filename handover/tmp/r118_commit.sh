#!/usr/bin/env bash
# Run 118, part COMMIT (under the lock, after both test arms and the mutations passed): ruff on the whole project, then the item
# commit — exactly the item files (one test file; no migration, no runtime lock record in this run) — and a clean tree after it.
# Writes the short hash to tmp/r118-item-commit.txt (rehearsal: <temp W>/tmp/r118-item-commit-rehearsal.txt).
# Rehearsal on a clone (no lock): R=<clone> WS=<temp W> REHEARSAL=1 bash r118_commit.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; R="${R:-$W/main}"; WS="${WS:-$W}"
L="$WS/logs"; LB=AD-59d; OUT="$T/r118-item-commit.txt"
cd "$R" || exit 1
[ "${REHEARSAL:-0}" = "1" ] && OUT="$WS/tmp/r118-item-commit-rehearsal.txt"
[ -e "$WS/lab/RUN.lock" ] || [ "${REHEARSAL:-0}" = "1" ] || { echo "LOCK MISSING"; exit 1; }
mapfile -t FILES < "$T/r118-item-files.txt"
"$PY" -m ruff check app tests migrations scripts > "$L/$LB-ruff.log" 2>&1; RF=$?
tail -5 "$L/$LB-ruff.log" | cut -c1-200
[ "$RF" -eq 0 ] && grep -q "All checks passed!" "$L/$LB-ruff.log" || { echo "RUFF FAILED ($RF)"; exit 1; }
CHANGED="$(git status --short | sed 's/^...//' | sort)"
EXPECTED="$(printf '%s\n' "${FILES[@]}" | sort -u)"
if [ "$CHANGED" != "$EXPECTED" ]; then echo "CHANGE SET DIFFERS FROM THE ITEM LIST"; diff <(echo "$CHANGED") <(echo "$EXPECTED"); exit 1; fi
git add -A -- "${FILES[@]}"
git diff --cached --stat | tail -4 | cut -c1-120
git commit -q -F "$T/r118-commit-msg-item.txt" || { echo "ITEM COMMIT FAILED"; exit 1; }
git log -2 --format='%h %ci %s' | cut -c1-150
[ -z "$(git status --porcelain)" ] || { echo "TREE DIRTY AFTER THE ITEM COMMIT"; git status --short; exit 1; }
git rev-parse --short HEAD > "$OUT"
date '+COMMIT end %H:%M:%S'

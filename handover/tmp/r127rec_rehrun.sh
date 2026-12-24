#!/usr/bin/env bash
# Run 127: the records agent's rehearsal of the whole lock phase on a scratch clone (a FRESH `git clone --shared` of the real
# repo at 38ab5ce for every attempt: tmp/r127-records-clone, then r127-records-clone-2, -3, ... with a suffix and a note when
# an earlier attempt's folder exists), with the CURRENT item files of tmp/r127-clone (the main session's working clone, copied
# by the main session's r127_copy.sh). The rehearsal: setup of the temporary workspace with the fictitious logs and the
# placeholder journey/screenshots, part A (rehearsal: the REAL fingerprint check at the head on the clone, the red log copied
# byte for byte), the sheet amendment (r127_sheet.sh), the item commit by the main session's r127_copy.sh in REHEARSAL mode
# (copy the five files, document check on the working tree, runtime check on the copied tree, ruff, item commit, document
# check on the committed tree, runtime check on the committed tree), the re-stamp of the placeholder journey and default logs
# with the rehearsal item commit, the dry run of r127.py (part C without WRITE=1, which stops for the preview reading), the
# preview diff, then part C with WRITE=1 (the wait returns at once on the setup's .done, dupecheck, real write, shape check,
# guard, messages, records commit) — then, with the release SIMULATED (backup/HEAD.txt updated, the fictitious lock removed,
# a fictitious release log), the spot check and its seeds (each must go red) and the evidence tool. No lock on the real lab,
# no lab environment, no Docker, no browser, no real release, no migrate anywhere, no suite run anywhere.
# Every attempt writes its own log: tmp/r127rec-reh-<n>-real.log.
# Usage: r127rec_rehrun.sh <attempt n>
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; N="${1:-1}"
exec > >(tee "$T/r127rec-reh-$N-real.log") 2>&1
BASE="$T/r127-records-clone"; C="$BASE"; k=2
while [ -e "$C" ]; do C="$BASE-$k"; k=$((k + 1)); done
[ "$C" = "$BASE" ] || echo "NOTE: $BASE exists from an earlier attempt; this attempt clones into $C"
WS="$T/r127-agent-w"
WM="$(cygpath -m "$W")"; CM="$(cygpath -m "$C")"; SM="$(cygpath -m "$WS")"
case "$C" in *"/tmp/r127-records-clone"*) ;; *) echo "REFUSED: not under tmp"; exit 1;; esac
git clone -q --shared "$W/main" "$C" || { echo "CLONE FAILED"; exit 1; }
cd "$C" || exit 1
git reset -q --hard 38ab5ce && git clean -fdq && [ -z "$(git status --porcelain)" ] || { echo "CLONE NOT CLEAN"; exit 1; }
echo "=== setup (attempt $N, clone $C) ==="
"$PY" -X utf8 "$T/r127_rehearse_setup.py" "$WM" "$CM" > "$WS-setup.log" 2>&1; SETUPEXIT=$?
tail -14 "$WS-setup.log" | cut -c1-220
[ "$SETUPEXIT" -eq 0 ] || { echo "SETUP FAILED"; tail -16 "$WS-setup.log" | cut -c1-220; exit 1; }
rm -f "$WS-setup.log"
SRCDIR="$T/r127-clone"
echo "item files taken from: $SRCDIR (CURRENT, commit $(git -C "$SRCDIR" rev-parse --short HEAD))"
echo "=== part A (rehearsal: the REAL fingerprint check at the head of the clone, the red log copied byte for byte) ==="
R="$C" WS="$WS" SRC="$SRCDIR" REHEARSAL=1 bash "$T/r127_a.sh" 2>&1 | tail -6 | cut -c1-220 || { echo "PART A FAILED"; exit 1; }
echo "=== SHEET (fields 8 and 11 before the page) ==="
R="$C" WS="$WS" REHEARSAL=1 bash "$T/r127_sheet.sh" 2>&1 | tail -6 | cut -c1-220 || { echo "SHEET FAILED"; exit 1; }
echo "=== DOC (the main session's item-commit tool in REHEARSAL mode: five files, two document checks, two runtime checks, ruff, item commit) ==="
R="$C" WS="$WS" SRC="$SRCDIR" REHEARSAL=1 bash "$T/r127_copy.sh" 2>&1 | tail -12 | cut -c1-220 || { echo "PART DOC FAILED"; exit 1; }
CODE7="$(tr -d '[:space:]' < "$WS/tmp/r127-item-commit.txt")"
echo "item commit $CODE7"
echo "=== re-stamp the placeholder journey and default logs with the rehearsal item commit (marked REHEARSAL) ==="
"$PY" -X utf8 - "$SM" "$CODE7" <<'PYEOF'
import sys
from pathlib import Path
ws, code = Path(sys.argv[1]), sys.argv[2]
j = ws / "logs" / "AD-59m-journey-1.log"
lines = j.read_text(encoding="utf-8").split("\n")
assert "REHEARSAL-ITEM-COMMIT-PLACEHOLDER" in lines[0], lines[0]
lines[0] = lines[0].replace("REHEARSAL-ITEM-COMMIT-PLACEHOLDER", code)
j.write_text("\n".join(lines), encoding="utf-8", newline="")
d = ws / "logs" / "AD-59m-default-1.log"
dl = d.read_text(encoding="utf-8").split("\n")
assert dl[0].startswith("tree "), dl[0]
dl[0] = dl[0].replace("tree " + dl[0].split(" ")[1] + " ", f"tree {code} ", 1)
d.write_text("\n".join(dl), encoding="utf-8", newline="")
print("re-stamped: journey-1 and default-1 first lines now carry tree", code)
PYEOF
[ "$?" -eq 0 ] || { echo "RE-STAMP FAILED"; exit 1; }
for n in run_close.py run_docs_lib.py r127.py r127_messages.py r127_spotcheck.py r127_evidence.py r127_title.py r127_previewdiff.py r127_sheet.py; do cmp -s "$T/$n" "$WS/tmp/$n" && echo "tool in workspace identical: $n" || echo "TOOL DIFFERS: $n"; done
echo "=== dry run of r127.py — part C without WRITE=1 stops here for the preview reading ==="
R="$C" WS="$WS" REHEARSAL=1 bash "$T/r127_c.sh" 2>&1 | tail -8 | cut -c1-240 || { echo "PART C (DRY) FAILED"; exit 1; }
grep -c "^" "$WS/tmp/r127_preview.txt" | sed 's/^/preview lines: /'
grep -q "problems 0" "$WS/logs/AD-59m-dry-1.out" || { echo "THE DRY RUN HAS PROBLEMS"; tail -20 "$WS/logs/AD-59m-dry-1.out" | cut -c1-240; exit 1; }
echo "=== preview diff against the records of run 126 (read by the main session in the real run) ==="
"$PY" -X utf8 "$T/r127_previewdiff.py" "$CM" 38ab5ce "$WS/tmp/r127_preview.txt" "$WS/tmp/r127-previewdiff.txt" || { echo "PREVIEWDIFF FAILED"; exit 1; }
echo "=== part C (WRITE=1: the wait on the .done of the setup, dupecheck, real write, shape check, guard, messages, records commit) ==="
R="$C" WS="$WS" REHEARSAL=1 WRITE=1 bash "$T/r127_c.sh" 2>&1 | tail -16 | cut -c1-240 || { echo "PART C (WRITE) FAILED"; exit 1; }
echo "=== release simulated (backup/HEAD updated, fictitious lock removed, fictitious release log) ==="
git -C "$C" rev-parse HEAD > "$WS/backup/HEAD.txt"
rm -f "$WS/lab/RUN.lock"
REL_AT="$(date '+%H:%M:%S')"
printf 'run lock released at %s on %s\nnhả khóa lúc %s\nrun lock released\n(rehearsal placeholder release log)\n' "$REL_AT" "$(date '+%Y-%m-%d')" "$REL_AT" > "$WS/logs/AD-59m-release.log"
echo "=== spot check (REAL item files, CURRENT clone) ==="
"$PY" -X utf8 "$WS/tmp/r127_spotcheck.py" "$CM" "$SM" 2>&1 | tail -40 | cut -c1-240 || { echo "SPOTCHECK RED"; exit 1; }
echo "=== spot check with the seeds (each must go red) ==="
for s in 1 2 3 4 5 6 7; do
  "$PY" -X utf8 "$WS/tmp/r127_spotcheck.py" "$CM" "$SM" --seed=$s > "$WS/logs/AD-59m-spotcheck-seed-$s.out" 2>&1; SE=$?
  tail -1 "$WS/logs/AD-59m-spotcheck-seed-$s.out" | cut -c1-200
  [ "$SE" -eq 0 ] || { echo "SEED $s DID NOT GO RED"; exit 1; }
done
echo "=== evidence (post-release tool on the simulated release) ==="
"$PY" -X utf8 "$WS/tmp/r127_evidence.py" "$CM" "$SM" 2>&1 | tail -4 | cut -c1-400 || { echo "EVIDENCE FAILED"; exit 1; }
date "+rehearsal REAL (attempt $N) end %H:%M:%S"

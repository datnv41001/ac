#!/usr/bin/env bash
# Run 119: the records agent's rehearsal of the whole lock phase on the scratch clone ($W/tmp/r119-records-clone, built with
# `git clone --shared` of the real repo at 046bb7a), with a PLACEHOLDER set of item files ($W/tmp/r119-placehold: the paths the
# code of part two will have; the module, the pure proration arithmetic with the hand numbers of the design, the migration and
# the test shapes; real enough for git, ruff, the real fingerprint check/append and the targeted tests on SQLite), placeholder
# logs in the exact shapes the lock-phase scripts write (the lab arm and the default suite are placeholders; the fingerprint
# checks, the append, the sheet commit, the targeted tests on SQLite, ruff, the item commit, the dry run, the write, the guard,
# the messages and the records commit run REAL on the clone), and the REAL usage file of the reader agent. Runs part A
# (rehearsal), SHEET (real amendment + commit on the clone), FP (real check APPROVABLE + real append + real SQLite tests; no
# lab up/migrate/lab arm), COMMIT (real ruff + real item commit + the committed-tree check), the dry run of r119.py (part C
# without WRITE=1, which stops for the preview reading), then part C with WRITE=1 (real write, dupecheck, shape check, guard,
# messages, records commit) — then, with the release SIMULATED (backup/HEAD.txt updated, the fictitious lock removed, a
# fictitious release log), the spot check with its six seeds, the labels tool and the evidence tool. No lock on the real lab,
# no lab environment, no Docker, no browser, no real release. Docker-touching steps of parts A and C are real-mode only.
# Usage: r119_rehearse.sh <finished|running>
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; MODE="${1:-finished}"
C="$T/r119-records-clone"; WS="$T/r119-w"; PH="$T/r119-placehold"
WM="$(cygpath -m "$W")"; CM="$(cygpath -m "$C")"; SM="$(cygpath -m "$WS")"
case "$C" in *"/tmp/r119-records-clone") ;; *) echo "REFUSED: not under tmp"; exit 1;; esac
[ -d "$PH/app" ] || { echo "THE PLACEHOLDER ITEM FILES ARE MISSING ($PH)"; exit 1; }
if [ ! -e "$C/.git" ]; then
  git clone -q --shared "$W/main" "$C" || { echo "CLONE FAILED"; exit 1; }
fi
cd "$C" || exit 1
git reset -q --hard 046bb7a && git clean -fdq && [ -z "$(git status --porcelain)" ] || { echo "CLONE NOT CLEAN"; exit 1; }
ARGS=()
[ "$MODE" = "running" ] && ARGS+=(--suite-running)
echo "=== setup ($MODE) ==="
"$PY" -X utf8 "$T/r119_rehearse_setup.py" "$WM" "$CM" "${ARGS[@]}" > "$WS-setup.log" 2>&1; SETUPEXIT=$?
tail -6 "$WS-setup.log" | cut -c1-220
[ "$SETUPEXIT" -eq 0 ] || { echo "SETUP FAILED"; exit 1; }
rm -f "$WS-setup.log"
echo "=== part A (rehearsal: the REAL fingerprint check at the head) ==="
R="$C" WS="$WS" SRC="$PH" REHEARSAL=1 bash "$T/r119_a.sh" 2>&1 | tail -5 | cut -c1-220 || { echo "PART A FAILED"; exit 1; }
echo "=== SHEET (real amendment + commit on the clone) ==="
R="$C" WS="$WS" REHEARSAL=1 bash "$T/r119_sheet.sh" 2>&1 | tail -6 | cut -c1-220 || { echo "SHEET FAILED"; exit 1; }
echo "=== FP (real check APPROVABLE + real append + real targeted tests on SQLite) ==="
R="$C" WS="$WS" SRC="$PH" REHEARSAL=1 bash "$T/r119_fp.sh" 2>&1 | tail -12 | cut -c1-220 || { echo "PART FP FAILED"; exit 1; }
echo "=== the lab placeholder takes the REAL numbers of the SQLite run and the sheet commit (before COMMIT reads them) ==="
SHEET7="$(cat "$WS/tmp/r119-sheet-commit.txt")"
SQLPASSED="$(sed -n 's/^\([0-9]*\) passed, \([0-9]*\) skipped.*/\1 \2/p' "$WS/logs/AD-59e-sqlite-1.log" | tail -1)"
LABN=$(( $(echo "$SQLPASSED" | cut -d' ' -f1) + $(echo "$SQLPASSED" | cut -d' ' -f2) ))
"$PY" -X utf8 - "$WS" "$SHEET7" "$LABN" <<'PYEOF'
import sys
from pathlib import Path
WS, SHEET7, LABN = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
lab = WS / "logs" / "AD-59e-lab-1.log"
lines = lab.read_text(encoding="utf-8").split("\n")
assert lines[0].startswith("tree 0000000+part2 uncommitted=12 |"), lines[0]
lines[0] = f"tree {SHEET7}+part2 uncommitted=12 | AD-59 part two, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started " + lines[0].split("started ", 1)[1]
text = "\n".join(lines).replace("collected 50 items", f"collected {LABN} items").replace("50 passed in 40.00s", f"{LABN} passed in 40.00s")
assert f"{LABN} passed in 40.00s" in text
lab.write_text(text, encoding="utf-8", newline="")
print(f"lab placeholder rewritten: tree {SHEET7}+part2, {LABN} passed on the lab arm")
PYEOF
echo "=== COMMIT (real ruff + real item commit + the committed-tree check) ==="
R="$C" WS="$WS" REHEARSAL=1 bash "$T/r119_commit.sh" 2>&1 | tail -6 | cut -c1-220 || { echo "PART COMMIT FAILED"; exit 1; }
# the real logs of this rehearsal are re-stamped in the order of the lock phase (the fictitious lock of the setup starts earlier
# than the real steps run; the ordering assert «the fingerprint is recorded before the migrate» must read a true order)
"$PY" -X utf8 "$T/r119m_restamp.py" "$SM" || { echo "RE-STAMP FAILED"; exit 1; }
for n in run_close.py run_docs_lib.py r119.py r119_messages.py r119_sheet.py; do cmp -s "$T/$n" "$WS/tmp/$n" && echo "tool in workspace identical: $n" || echo "TOOL DIFFERS: $n"; done
CODE7="$(cat "$WS/tmp/r119-item-commit-rehearsal.txt")"
"$PY" -X utf8 - "$WS" "$CODE7" <<'PYEOF'
import sys
from pathlib import Path
WS, CODE7 = Path(sys.argv[1]), sys.argv[2]
defl = WS / "logs" / "AD-59e-default-1.log"
lines = defl.read_text(encoding="utf-8").split("\n")
assert lines[0].startswith("tree 000000000000 uncommitted=0 |"), lines[0]
lines[0] = f"tree {CODE7} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started " + lines[0].split("started ", 1)[1]
defl.write_text("\n".join(lines), encoding="utf-8", newline="")
print(f"default placeholder rewritten: tree {CODE7} uncommitted=0")
PYEOF
echo "lab placeholder rewritten: $LABN passed (SQLite $SQLPASSED); sheet $SHEET7, item $CODE7"
head -1 "$WS/logs/AD-59e-lab-1.log" | cut -c1-160; head -1 "$WS/logs/AD-59e-default-1.log" | cut -c1-160
echo "=== dry run of r119.py ($MODE) — part C without WRITE=1 stops here for the preview reading ==="
MODEARG=""; [ "$MODE" = "running" ] && MODEARG="MODE=running"
env $MODEARG R="$C" WS="$WS" REHEARSAL=1 bash "$T/r119_c.sh" 2>&1 | tail -6 | cut -c1-240 || { echo "PART C (DRY) FAILED"; exit 1; }
grep -c "^" "$WS/tmp/r119_preview.txt" | sed 's/^/preview lines: /'
echo "=== part C (WRITE=1: real write on the clone, dupecheck, shape check, guard, messages, records commit) ==="
env $MODEARG R="$C" WS="$WS" REHEARSAL=1 WRITE=1 bash "$T/r119_c.sh" 2>&1 | tail -14 | cut -c1-240 || { echo "PART C (WRITE) FAILED"; exit 1; }
echo "=== release simulated (backup/HEAD updated, fictitious lock removed, fictitious release log) ==="
git -C "$C" rev-parse HEAD > "$WS/backup/HEAD.txt"
rm -f "$WS/lab/RUN.lock"
REL_AT="$(date '+%H:%M:%S')"
printf 'run lock released at %s on %s\nnhả khóa lúc %s\nrun lock released\n(rehearsal placeholder release log)\n' "$REL_AT" "$(date '+%Y-%m-%d')" "$REL_AT" > "$WS/logs/AD-59e-release.log"
echo "=== spot check ($MODE) ==="
"$PY" -X utf8 "$WS/tmp/r119_spotcheck.py" "$CM" "$SM" 2>&1 | tail -30 | cut -c1-240 || { echo "SPOTCHECK RED"; exit 1; }
echo "=== spot check with the seeds (each must go red; plantability asserted by the tool; seeds 2, 3 and 4 exercise the floor rows and run in the finished mode only) ==="
for s in 1 2 3 4 5 6; do
  if [ "$s" != "1" ] && [ "$s" != "5" ] && [ "$s" != "6" ] && [ "$MODE" != "finished" ]; then echo "seed $s skipped (needs the finished mode)"; continue; fi
  "$PY" -X utf8 "$WS/tmp/r119_spotcheck.py" "$CM" "$SM" --seed=$s > "$WS/logs/AD-59e-spotcheck-seed-$s.out" 2>&1; SE=$?
  tail -1 "$WS/logs/AD-59e-spotcheck-seed-$s.out" | cut -c1-200
  [ "$SE" -eq 0 ] || { echo "SEED $s DID NOT GO RED"; exit 1; }
done
echo "=== labels and evidence (post-release tools on the simulated release) ==="
"$PY" -X utf8 "$WS/tmp/r119_labels.py" "$C/docs/AMC-AUTO-DEV-LEDGER.md" "$WS/logs/AD-59e-release.log" "$WS/logs/AD-59e-lock.txt" || { echo "LABELS FAILED"; exit 1; }
"$PY" -X utf8 "$WS/tmp/r119_evidence.py" "$CM" "$SM" 2>&1 | tail -4 | cut -c1-400 || { echo "EVIDENCE FAILED"; exit 1; }
date "+rehearsal ($MODE) end %H:%M:%S"

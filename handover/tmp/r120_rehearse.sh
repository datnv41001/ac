#!/usr/bin/env bash
# Run 120: the records agent's rehearsal of the whole lock phase on the scratch clone ($W/tmp/r120-records-clone, built with
# `git clone --shared` of the real repo at 24b7299), with the REAL item files of the page by default (SRC=tmp/r120-clone; the placeholder set tmp/r120-placehold only when SRC names it, PLACEHOLDER=1: the four paths
# the page of part two will have; the three static files are minimal valid edits of the committed files, the journey file stays
# the committed one — the journey cannot run in the rehearsal, its logs are placeholders in the exact shapes), placeholder logs
# in the exact shapes the lock-phase scripts write (the journey green log, the lab arm and the default suite are placeholders;
# the three fingerprint checks, the sheet commit, the targeted tests on SQLite, ruff, the item commit, the dry run, the write,
# the guard, the messages and the records commit run REAL on the clone), and the agent usage files (byte copies of the
# real ones when they exist, else the synthetic ones of the first rehearsal — the closing names each accordingly). Runs part A (rehearsal: the REAL
# fingerprint check at the head + the red-log copy), SHEET (real amendment + commit on the clone), COPY (REAL check APPROVED +
# real targeted tests on SQLite), COMMIT (real ruff + real item commit + the committed-tree check), re-stamps the real logs in
# lock-phase order, rewrites the placeholder tree lines with the real hashes and the lab numbers from the real SQLite run, the
# dry run of r120.py (part C without WRITE=1, which stops for the preview reading), then part C with WRITE=1 (real write,
# dupecheck, shape check, guard, messages, records commit) — then, with the release SIMULATED (backup/HEAD.txt updated, the
# fictitious lock removed, a fictitious release log), the spot check with its six seeds, the labels tool and the evidence tool.
# No lock on the real lab, no lab environment, no Docker, no browser, no real release. Docker-touching steps of parts A and C
# are real-mode only. Usage: r120_rehearse.sh <finished|running>
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; MODE="${1:-finished}"
C="$T/r120-records-clone"; WS="$T/r120-w"; PH="$T/r120-placehold"
SRC="${SRC:-$T/r120-clone}"; PLACEHOLDER=0; case "$SRC" in */r120-placehold) PLACEHOLDER=1 ;; esac  # the real page files by default
WM="$(cygpath -m "$W")"; CM="$(cygpath -m "$C")"; SM="$(cygpath -m "$WS")"
case "$C" in *"/tmp/r120-records-clone") ;; *) echo "REFUSED: not under tmp"; exit 1;; esac
[ "$PLACEHOLDER" = 0 ] || [ -d "$PH/app" ] || { echo "THE PLACEHOLDER ITEM FILES ARE MISSING ($PH)"; exit 1; }
if [ ! -e "$C/.git" ]; then
  git clone -q --shared "$W/main" "$C" || { echo "CLONE FAILED"; exit 1; }
fi
cd "$C" || exit 1
git reset -q --hard 24b7299 && git clean -fdq && [ -z "$(git status --porcelain)" ] || { echo "CLONE NOT CLEAN"; exit 1; }
ARGS=()
[ "$MODE" = "running" ] && ARGS+=(--suite-running)
echo "=== setup ($MODE) ==="
"$PY" -X utf8 "$T/r120_rehearse_setup.py" "$WM" "$CM" "${ARGS[@]}" > "$WS-setup.log" 2>&1; SETUPEXIT=$?
tail -8 "$WS-setup.log" | cut -c1-220
[ "$SETUPEXIT" -eq 0 ] || { echo "SETUP FAILED"; tail -12 "$WS-setup.log" | cut -c1-220; exit 1; }
rm -f "$WS-setup.log"
echo "=== part A (rehearsal: the REAL fingerprint check at the head + the red-log copy) ==="
R="$C" WS="$WS" SRC="$SRC" PLACEHOLDER="$PLACEHOLDER" REHEARSAL=1 REDLOG="$WS/tmp/r120-journey-red.log" bash "$T/r120_a.sh" 2>&1 | tail -6 | cut -c1-220 || { echo "PART A FAILED"; exit 1; }
echo "=== SHEET (real amendment + commit on the clone) ==="
R="$C" WS="$WS" REHEARSAL=1 bash "$T/r120_sheet.sh" 2>&1 | tail -6 | cut -c1-220 || { echo "SHEET FAILED"; exit 1; }
echo "=== COPY (REAL check APPROVED + real targeted tests on SQLite) ==="
R="$C" WS="$WS" SRC="$SRC" PLACEHOLDER="$PLACEHOLDER" REHEARSAL=1 bash "$T/r120_copy.sh" 2>&1 | tail -10 | cut -c1-220 || { echo "PART COPY FAILED"; exit 1; }
echo "=== COMMIT (real ruff + real item commit + the committed-tree check) ==="
R="$C" WS="$WS" PLACEHOLDER="$PLACEHOLDER" REHEARSAL=1 bash "$T/r120_commit.sh" 2>&1 | tail -6 | cut -c1-220 || { echo "PART COMMIT FAILED"; exit 1; }
# the real logs of this rehearsal are re-stamped in the order of the lock phase (the fictitious lock of the setup starts
# earlier than the real steps run; the times the closing reads must keep the phase order)
"$PY" -X utf8 "$T/r120_restamp.py" "$SM" || { echo "RE-STAMP FAILED"; exit 1; }
for n in run_close.py run_docs_lib.py r120.py r120_messages.py r120_sheet.py r120_spotcheck.py; do cmp -s "$T/$n" "$WS/tmp/$n" && echo "tool in workspace identical: $n" || echo "TOOL DIFFERS: $n"; done
CODE7="$(cat "$WS/tmp/r120-item-commit-rehearsal.txt")"
SQLPASSED="$(sed -n 's/^\([0-9]*\) passed, \([0-9]*\) skipped.*/\1 \2/p' "$WS/logs/AD-59f-sqlite-1.log" | tail -1)"
LABN=$(( $(echo "$SQLPASSED" | cut -d' ' -f1) + $(echo "$SQLPASSED" | cut -d' ' -f2) ))
"$PY" -X utf8 - "$WS" "$CODE7" "$LABN" "$SQLPASSED" <<'PYEOF' || { echo "PLACEHOLDER REWRITE FAILED"; exit 1; }
import sys
from pathlib import Path
WS, CODE7, LABN, SQLPASSED = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]), sys.argv[4]
def first_line(path, want, new):
    lines = path.read_text(encoding="utf-8").split("\n")
    assert lines[0].startswith(want), (path.name, lines[0][:120])
    lines[0] = new + lines[0].split("started ", 1)[1]
    path.write_text("\n".join(lines), encoding="utf-8", newline="")
    print(f"{path.name}: tree {CODE7} uncommitted=0")
first_line(WS / "logs" / "AD-59f-journey-1.log", "tree 000000000000 uncommitted=0 |", f"tree {CODE7} uncommitted=0 | browser journey tests/browser_billing.py (three journeys), AMC_TEST_PG unset, started ")
first_line(WS / "logs" / "AD-59f-lab-1.log", "tree 000000000000 uncommitted=0 |", f"tree {CODE7} uncommitted=0 | AD-59 part two page, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started ")
first_line(WS / "logs" / "AD-59f-default-1.log", "tree 000000000000 uncommitted=0 |", f"tree {CODE7} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ")
lab = WS / "logs" / "AD-59f-lab-1.log"
text = lab.read_text(encoding="utf-8").replace("collected 41 items", f"collected {LABN} items").replace("41 passed in 52.00s", f"{LABN} passed in 52.00s")
assert f"{LABN} passed in 52.00s" in text
lab.write_text(text, encoding="utf-8", newline="")
print(f"lab placeholder rewritten: {LABN} passed (SQLite {SQLPASSED})")
PYEOF
echo "lab placeholder rewritten: $LABN passed (SQLite $SQLPASSED); sheet $(cat "$WS/tmp/r120-sheet-commit.txt"), item $CODE7"
head -1 "$WS/logs/AD-59f-journey-1.log" | cut -c1-160; head -1 "$WS/logs/AD-59f-lab-1.log" | cut -c1-160; head -1 "$WS/logs/AD-59f-default-1.log" | cut -c1-160
echo "=== dry run of r120.py ($MODE) — part C without WRITE=1 stops here for the preview reading ==="
MODEARG=""; [ "$MODE" = "running" ] && MODEARG="MODE=running"
env $MODEARG R="$C" WS="$WS" PLACEHOLDER="$PLACEHOLDER" REHEARSAL=1 bash "$T/r120_c.sh" 2>&1 | tail -6 | cut -c1-240 || { echo "PART C (DRY) FAILED"; exit 1; }
grep -c "^" "$WS/tmp/r120_preview.txt" | sed 's/^/preview lines: /'
echo "=== part C (WRITE=1: real write on the clone, dupecheck, shape check, guard, messages, records commit) ==="
env $MODEARG R="$C" WS="$WS" PLACEHOLDER="$PLACEHOLDER" REHEARSAL=1 WRITE=1 bash "$T/r120_c.sh" 2>&1 | tail -14 | cut -c1-240 || { echo "PART C (WRITE) FAILED"; exit 1; }
echo "=== release simulated (backup/HEAD updated, fictitious lock removed, fictitious release log) ==="
git -C "$C" rev-parse HEAD > "$WS/backup/HEAD.txt"
rm -f "$WS/lab/RUN.lock"
REL_AT="$(date '+%H:%M:%S')"
printf 'run lock released at %s on %s\nnhả khóa lúc %s\nrun lock released\n(rehearsal placeholder release log)\n' "$REL_AT" "$(date '+%Y-%m-%d')" "$REL_AT" > "$WS/logs/AD-59f-release.log"
echo "=== spot check ($MODE) ==="
"$PY" -X utf8 "$WS/tmp/r120_spotcheck.py" "$CM" "$SM" 2>&1 | tail -32 | cut -c1-240 || { echo "SPOTCHECK RED"; exit 1; }
echo "=== spot check with the seeds (each must go red; plantability asserted by the tool) ==="
for s in 1 2 3 4 5 6 7 8 9; do
  "$PY" -X utf8 "$WS/tmp/r120_spotcheck.py" "$CM" "$SM" --seed=$s > "$WS/logs/AD-59f-spotcheck-seed-$s.out" 2>&1; SE=$?
  tail -1 "$WS/logs/AD-59f-spotcheck-seed-$s.out" | cut -c1-200
  [ "$SE" -eq 0 ] || { echo "SEED $s DID NOT GO RED"; exit 1; }
done
echo "=== labels and evidence (post-release tools on the simulated release) ==="
"$PY" -X utf8 "$WS/tmp/r120_labels.py" "$C/docs/AMC-AUTO-DEV-LEDGER.md" "$WS/logs/AD-59f-release.log" "$WS/logs/AD-59f-lock.txt" || { echo "LABELS FAILED"; exit 1; }
"$PY" -X utf8 "$WS/tmp/r120_evidence.py" "$CM" "$SM" 2>&1 | tail -4 | cut -c1-400 || { echo "EVIDENCE FAILED"; exit 1; }
date "+rehearsal ($MODE) end %H:%M:%S"

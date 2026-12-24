#!/usr/bin/env bash
# Run 121: the records agent's rehearsal of the whole lock phase on the scratch clone ($W/tmp/r121-records-clone, built with
# `git clone --shared` of the real repo at e10d011), with a chosen ITEM SHAPE: `commit` (the item list holds
# tests/test_billing_balance.py; the source folder holds that file as the committed one plus a clearly marked block of FOUR
# lab-only placeholder functions; the item commit, ruff and the fingerprint checks run REAL on the clone and the floor
# placeholder GROWS to 1274/776/498/43) or `nocommit` (an EMPTY item list: no item commit, the records go straight onto
# e10d011, the floor placeholder KEEPS 1270/776/494/43). Default shape: `commit` when the tests clone's file differs from the
# committed one, else `nocommit`. Placeholder logs in the exact shapes the lock-phase scripts write (the mutation logs of the
# driver, the lab arm and the default suite are placeholders; the fingerprint check, the targeted tests on SQLite, ruff, the
# item commit, the dry run, the write, the guard, the messages and the records commit run REAL on the clone), and the agent
# usage files (byte copies of the real ones when they exist, else the synthetic ones — the records agent's file absent on
# purpose). Runs part A (rehearsal: the REAL fingerprint check at the head + the copy + the real targeted tests on SQLite),
# COMMIT (real ruff + real fingerprint check + real item commit, or the «none» path), re-stamps the real logs in lock-phase
# order, rewrites the placeholder tree lines with the real hashes and the lab numbers from the real SQLite run, the dry run of
# r121.py (part C without WRITE=1, which stops for the preview reading), then part C with WRITE=1 (real write, dupecheck, shape
# check, guard, messages, records commit) — then, with the release SIMULATED (backup/HEAD.txt updated, the fictitious lock
# removed, a fictitious release log), the spot check with its eight seeds, the labels tool and the evidence tool.
# No lock on the real lab, no lab environment, no Docker, no real release. Usage: r121_rehearse.sh <finished|running> [commit|nocommit]
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; MODE="${1:-finished}"; C="$T/r121-records-clone"; WS="$T/r121-w"
WM="$(cygpath -m "$W")"; CM="$(cygpath -m "$C")"; SM="$(cygpath -m "$WS")"
case "$C" in *"/tmp/r121-records-clone") ;; *) echo "REFUSED: not under tmp"; exit 1;; esac
if [ ! -e "$C/.git" ]; then
  git clone -q --shared "$W/main" "$C" || { echo "CLONE FAILED"; exit 1; }
fi
cd "$C" || exit 1
git reset -q --hard e10d011 && git clean -fdq && [ -z "$(git status --porcelain)" ] || { echo "CLONE NOT CLEAN"; exit 1; }
# the default shape: commit when the tests clone carries a DIFFERENT tests/test_billing_balance.py, else nocommit
SHAPE="${2:-}"
if [ -z "$SHAPE" ]; then
  if git show e10d011:tests/test_billing_balance.py | cmp -s - "$T/r121-clone/tests/test_billing_balance.py" 2>/dev/null; then SHAPE="nocommit"; else SHAPE="commit"; fi
fi
case "$SHAPE" in commit|nocommit) ;; *) echo "SHAPE WRONG: $SHAPE"; exit 1;; esac
ARGS=()
[ "$MODE" = "running" ] && ARGS+=(--suite-running)
echo "=== setup ($MODE, $SHAPE) ==="
"$PY" -X utf8 "$T/r121_rehearse_setup.py" "$WM" "$CM" "$SHAPE" "${ARGS[@]}" > "$WS-setup.log" 2>&1; SETUPEXIT=$?
tail -8 "$WS-setup.log" | cut -c1-220
[ "$SETUPEXIT" -eq 0 ] || { echo "SETUP FAILED"; tail -12 "$WS-setup.log" | cut -c1-220; exit 1; }
rm -f "$WS-setup.log"
echo "=== part A (rehearsal: the REAL fingerprint check at the head + the copy + the real targeted tests on SQLite) ==="
R="$C" WS="$WS" SRC="$WS/tmp/r121-src" IL="$WS/tmp/r121-item-files.txt" TL="$WS/tmp/r121-item-tests.txt" REHEARSAL=1 bash "$T/r121_a.sh" 2>&1 | tail -8 | cut -c1-220 || { echo "PART A FAILED"; exit 1; }
echo "=== COMMIT (commit shape: real ruff + real fingerprint check + real item commit; nocommit shape: the «none» path) ==="
PLACEHOLDER="$([ "$SHAPE" = "commit" ] && echo 1 || echo 0)" R="$C" WS="$WS" IL="$WS/tmp/r121-item-files.txt" REHEARSAL=1 bash "$T/r121_commit.sh" 2>&1 | tail -8 | cut -c1-220 || { echo "PART COMMIT FAILED"; exit 1; }
# the real logs of this rehearsal are re-stamped in the order of the lock phase (the fictitious lock of the setup starts
# earlier than the real steps run; the times the closing reads must keep the phase order)
"$PY" -X utf8 "$T/r121_restamp.py" "$SM" || { echo "RE-STAMP FAILED"; exit 1; }
for n in run_close.py run_docs_lib.py r121.py r121_messages.py r121_spotcheck.py; do cmp -s "$T/$n" "$WS/tmp/$n" && echo "tool in workspace identical: $n" || echo "TOOL DIFFERS: $n"; done
ITEM7="$(tr -d '[:space:]' < "$WS/tmp/r121-item-commit-rehearsal.txt")"
if [ "$ITEM7" = "none" ]; then TREE7="$(git rev-parse --short e10d011)"; SHAPE_NOTE="no item commit"; else TREE7="$ITEM7"; SHAPE_NOTE="item commit $ITEM7"; fi
SQLPASSED="$(sed -n 's/^\([0-9]*\) passed, \([0-9]*\) skipped.*/\1 \2/p' "$WS/logs/AD-59g-sqlite-1.log" | tail -1)"
LABN=$(( $(echo "$SQLPASSED" | cut -d' ' -f1) + $(echo "$SQLPASSED" | cut -d' ' -f2) ))
"$PY" -X utf8 - "$WS" "$TREE7" "$LABN" "$SQLPASSED" "$SHAPE" "$CM" "$MODE" <<'PYEOF' || { echo "PLACEHOLDER REWRITE FAILED"; exit 1; }
import re, subprocess, sys
from pathlib import Path
WS, TREE7, LABN, SQLPASSED, SHAPE, CM, MODE = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5], sys.argv[6], sys.argv[7]
def first_line(path, want, new):
    lines = path.read_text(encoding="utf-8").split("\n")
    assert lines[0].startswith(want), (path.name, lines[0][:120])
    lines[0] = new + lines[0].split("started ", 1)[1]
    path.write_text("\n".join(lines), encoding="utf-8", newline="")
    print(f"{path.name}: tree {TREE7} uncommitted=0")
first_line(WS / "logs" / "AD-59g-mut-lab-1.log", "tree 000000000000 uncommitted=0 |", f"tree {TREE7} uncommitted=0 | mutations of part two on the lab (probe_mutate.py, in memory), started ")
first_line(WS / "logs" / "AD-59g-lab-1.log", "tree 000000000000 uncommitted=0 |", f"tree {TREE7} uncommitted=0 | AD-59 part two tests, targeted tests on the lab branch (env sourced, AMC_TEST_PG=1), started ")
first_line(WS / "logs" / "AD-59g-default-1.log", "tree 000000000000 uncommitted=0 |", f"tree {TREE7} uncommitted=0 | default suite (SQLite), AMC_TEST_PG unset, started ")
lab = WS / "logs" / "AD-59g-lab-1.log"
text = lab.read_text(encoding="utf-8").replace("41 passed in 52.00s", f"{LABN} passed in 52.00s")
assert f"{LABN} passed in 52.00s" in text
lab.write_text(text, encoding="utf-8", newline="")
print(f"lab placeholder rewritten: {LABN} passed (SQLite {SQLPASSED})")
if SHAPE == "commit" and MODE == "finished":  # the running placeholder has no summary line to rewrite
    # the default-suite placeholder carries the OLD floor marked FLOOR-REWRITE-PENDING: measure the item file's NEW test
    # functions on SQLite (the same ids the default suite collects) and rewrite the floor with the measured deltas
    diff = subprocess.run(["git", "-C", CM, "diff", "-U0", "e10d011", "--", "tests/test_billing_balance.py"], capture_output=True, encoding="utf-8", check=True).stdout
    names = [m.group(1) for m in (re.match(r"\+def (test_\w+)", l) for l in diff.split("\n")) if m]
    assert names, "no new test functions found in the tests clone diff"
    ids = [f"tests/test_billing_balance.py::{n}" for n in names]
    run = subprocess.run([sys.executable, "-X", "utf8", "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=line", "-rs"] + ids,
                         cwd=CM, capture_output=True, encoding="utf-8")
    P = int(re.search(r"(\d+) passed", run.stdout).group(1))
    S = int(re.search(r"(\d+) skipped", run.stdout).group(1))
    assert run.returncode == 0 and P + S >= len(ids), (P, S, len(ids), run.stdout[-300:])  # parametrization (the api fixture) may collect more ids than functions
    DEF = WS / "logs" / "AD-59g-default-1.log"
    dtxt = DEF.read_text(encoding="utf-8")
    COLL, PASS, SKIP, SUB = 1270 + P + S, 776 + P, 494 + S, 43
    newtxt = dtxt.replace("collecting ... collected 1270 items", f"collecting ... collected {COLL} items")
    newtxt = newtxt.replace(f"FLOOR-REWRITE-PENDING 776 passed, 494 skipped, {SUB} subtests passed in 452.10s (0:07:32)",
                            f"{PASS} passed, {SKIP} skipped, {SUB} subtests passed in 452.10s (0:07:32)")
    assert f"{PASS} passed, {SKIP} skipped, {SUB} subtests passed" in newtxt and "FLOOR-REWRITE-PENDING" not in newtxt, newtxt[-400:]
    DEF.write_text(newtxt, encoding="utf-8", newline="")
    print(f"default placeholder rewritten with the MEASURED deltas: {COLL} collected ({PASS} passed, {SKIP} skipped, {SUB} subtests) — new functions {P} passed, {S} skipped on SQLite")
PYEOF
echo "lab placeholder rewritten: $LABN passed (SQLite $SQLPASSED); shape: $SHAPE_NOTE"
head -1 "$WS/logs/AD-59g-mut-lab-1.log" | cut -c1-160; head -1 "$WS/logs/AD-59g-lab-1.log" | cut -c1-160; head -1 "$WS/logs/AD-59g-default-1.log" | cut -c1-160
echo "=== dry run of r121.py ($MODE, $SHAPE) — part C without WRITE=1 stops here for the preview reading ==="
MODEARG=""; [ "$MODE" = "running" ] && MODEARG="MODE=running"
env $MODEARG R="$C" WS="$WS" REHEARSAL=1 bash "$T/r121_c.sh" 2>&1 | tail -6 | cut -c1-240 || { echo "PART C (DRY) FAILED"; exit 1; }
grep -c "^" "$WS/tmp/r121_preview.txt" | sed 's/^/preview lines: /'
echo "=== part C (WRITE=1: real write on the clone, dupecheck, shape check, guard, messages, records commit) ==="
env $MODEARG R="$C" WS="$WS" REHEARSAL=1 WRITE=1 bash "$T/r121_c.sh" 2>&1 | tail -14 | cut -c1-240 || { echo "PART C (WRITE) FAILED"; exit 1; }
echo "=== release simulated (backup/HEAD updated, fictitious lock removed, fictitious release log) ==="
git -C "$C" rev-parse HEAD > "$WS/backup/HEAD.txt"
rm -f "$WS/lab/RUN.lock"
REL_AT="$(date '+%H:%M:%S')"
printf 'run lock released at %s on %s\nnhả khóa lúc %s\nrun lock released\n(rehearsal placeholder release log)\n' "$REL_AT" "$(date '+%Y-%m-%d')" "$REL_AT" > "$WS/logs/AD-59g-release.log"
echo "=== spot check ($MODE, $SHAPE) ==="
"$PY" -X utf8 "$WS/tmp/r121_spotcheck.py" "$CM" "$SM" 2>&1 | tail -34 | cut -c1-240 || { echo "SPOTCHECK RED"; exit 1; }
echo "=== spot check with the seeds (each must go red; plantability asserted by the tool) ==="
for s in 1 2 3 4 5 6 7 8 9; do
  "$PY" -X utf8 "$WS/tmp/r121_spotcheck.py" "$CM" "$SM" --seed=$s > "$WS/logs/AD-59g-spotcheck-seed-$s.out" 2>&1; SE=$?
  tail -1 "$WS/logs/AD-59g-spotcheck-seed-$s.out" | cut -c1-200
  [ "$SE" -eq 0 ] || { echo "SEED $s DID NOT GO RED"; exit 1; }
done
echo "=== labels and evidence (post-release tools on the simulated release) ==="
"$PY" -X utf8 "$WS/tmp/r121_labels.py" "$C/docs/AMC-AUTO-DEV-LEDGER.md" "$WS/logs/AD-59g-release.log" "$WS/logs/AD-59g-lock.txt" || { echo "LABELS FAILED"; exit 1; }
"$PY" -X utf8 "$WS/tmp/r121_evidence.py" "$CM" "$SM" 2>&1 | tail -4 | cut -c1-400 || { echo "EVIDENCE FAILED"; exit 1; }
date "+rehearsal ($MODE, $SHAPE) end %H:%M:%S"

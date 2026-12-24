#!/usr/bin/env bash
# Run 116: the reviewer's rehearsal of the whole records chain on the scratch clone of the records agent, with the REAL item files of
# the code agent, the three agent usage files, the fixes module and a lab read-back log (fictitious content in the real tool's
# shape). Builds the temporary workspace, commits the sheet amendment and the item files on the clone, runs one dry run.
# The real write on the clone then goes through r116_c.sh (REHEARSAL=1), which also proves that script.
# Usage: r116_rehearse.sh <finished|running>
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; MODE="${1:-finished}"
C="$T/r116-records-clone"; WS="$T/r116-w"
WM="$(cygpath -m "$W")"; CM="$(cygpath -m "$C")"; SM="$(cygpath -m "$WS")"
[ -e "$C/.git" ] && [ "$(git -C "$C" rev-parse --show-toplevel)" = "$(cygpath -m "$C")" ] || { echo "NOT THE SCRATCH CLONE"; exit 1; }
case "$C" in *"/tmp/r116-records-clone") ;; *) echo "REFUSED: not under tmp"; exit 1;; esac
cd "$C" || exit 1
git reset -q --hard 462654e && git clean -fdq && [ -z "$(git status --porcelain)" ] || { echo "CLONE NOT CLEAN"; exit 1; }
ARGS=(--funcs-from "$T/r116-clone/tests/test_billing_invoicing.py" --new-passed 8 --new-skipped 7 --targeted-passed 13 --targeted-skipped 11)
[ "$MODE" = "running" ] && ARGS+=(--suite-running)
"$PY" -X utf8 "$T/r116_rehearse_setup.py" "$WM" "$CM" "${ARGS[@]}" | tail -2 | cut -c1-200
cp "$T/r116_fixes.py" "$WS/tmp/r116_fixes.py"
# the fictitious lock is dated the day of the previous release (run 115 released at 23:15:55 on 15/12/2026), whatever the clock is now
printf 'item=AD-59\nstarted=2026-12-15T23:41:07\ntoken=<masked 16 chars>\n' > "$WS/logs/AD-59b-lock.txt"
printf 'run lock: item=AD-59 started=2026-12-15T23:41:07 age=0 minutes\ntoken=%s\n' "$(grep -o 'token=.*' "$WS/lab/RUN.lock" | cut -c7-)" > "$WS/lab/RUN.lock.tmp" && mv "$WS/lab/RUN.lock.tmp" "$WS/lab/RUN.lock"
# DRAFT=1: the shape of the real run, where the lab refused the first record of the migration
if [ "${DRAFT:-0}" = "1" ]; then "$PY" -X utf8 "$T/r116_rehearse_draft.py" "$WM" | cut -c1-160; touch -d "2026-12-15 23:45:00" "$WS/logs/AD-59b-fp-append-1.out"; fi
cp "$T/r116-agent-meta.json" "$T/r116-code-agent-meta.json" "$T/r116-records-agent-meta.json" "$T/r116-ledger-w.txt" "$WS/tmp/"
mkdir -p "$WS/evidence/AD-60" && cp "$W/evidence/AD-60/review14-facts.json" "$WS/evidence/AD-60/"
{
  echo "billing versions: [(1,), (2,)]"
  for table in billing_tax_rates billing_invoices billing_invoice_lines; do echo "$table: row security enabled True, forced True | policies 3 ['a', 'b', 'c'] | triggers 1 ['t'] | table privileges of amc_runtime ['SELECT']"; done
  echo "billing_plans: row security enabled True, forced False | policies 1 ['billing_plan_read'] | triggers 0 [] | table privileges of amc_runtime ['SELECT']"
  for name in billing_tax_rate_add invoice_open_draft invoice_issue invoice_void; do echo "amc_acl.$name: security definer True | config ['search_path=pg_catalog']"; done
} > "$WS/logs/AD-59b-lab-versions.log"
"$PY" -X utf8 "$WS/tmp/r116_sheet.py" "$CM" "$SM" | tail -1 | cut -c1-200
[ "$(git status --short | tr -d ' ')" = "Mdocs/AMC-AUTO-DEV-LEDGER.md" ] || { git status --short; echo "SHEET CHANGE SET UNEXPECTED"; exit 1; }
git add docs/AMC-AUTO-DEV-LEDGER.md && git commit -q -m "AD-59 run 116 sheet: the two tax-rate routes of part one added to field 8 before the code" || exit 1
while read -r f; do mkdir -p "$(dirname "$C/$f")"; cp "$T/r116-clone/$f" "$C/$f"; done < "$T/r116-item-files.txt"
cp "$WS/stubs/registry-runtime.lock.json" "$C/migrations/registry-runtime.lock.json"
git add -A app migrations tests && git commit -q -m "AD-59 part one: rehearsal on the scratch clone with the real files of the code agent" || exit 1
git log -3 --format='%h %s' | cut -c1-100
"$PY" -X utf8 "$T/r116_rec_patchlog.py" "$WM" "$CM" | cut -c1-160
for n in run_close.py r116.py r116_messages.py r116_fixes.py; do cmp -s "$T/$n" "$WS/tmp/$n" && echo "tool in workspace identical: $n" || echo "TOOL DIFFERS: $n"; done
RUNARG=""; [ "$MODE" = "running" ] && RUNARG="--suite-running"
"$PY" -X utf8 "$T/r116.py" "$CM" "$SM" --dry $RUNARG > "$WS/logs/AD-59b-dry-1.out" 2> "$WS/tmp/dry-err.txt"; D=$?
echo "dry run exit $D"; tail -2 "$WS/logs/AD-59b-dry-1.out" | cut -c1-300; tail -4 "$WS/tmp/dry-err.txt" | cut -c1-400
date '+rehearsal setup + dry end %H:%M:%S'
exit $D

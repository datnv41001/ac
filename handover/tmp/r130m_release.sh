#!/usr/bin/env bash
# Run 130 (main session): the EMERGENCY release, by hand only, for the case that a step of the lock phase stopped BEFORE the
# records were written. It refuses a dirty tree (the run's own uncommitted files must be restored first), writes a two-line
# release text, and runs the shared release tool with the token of this run (read from the run-begin log by the tool; never
# printed). The release tool requires backup/HEAD.txt == HEAD: when the records commit was already made (part C stopped
# after its commit), run with AFTER_ITEM_COMMIT=1 so that the backup is taken first (the backup step part C runs before
# its release). Run 130 makes no item commit.
# Without a lock it only says so and exits 1 (safe to run as a syntax check).
# Usage: bash tmp/r130m_release.sh "<what stopped, one line>"      (AFTER_ITEM_COMMIT=1 after the records commit)
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
T="$W/tmp"; WM="$(cygpath -m "$W")"; RM="$(cygpath -m "$W/main")"
cd "$W/main" || exit 1
[ -e "$W/lab/RUN.lock" ] || { echo "NO LOCK — nothing to release"; exit 1; }
H="$(git rev-parse --short HEAD)"; B="$(tr -d '[:space:]' < "$W/backup/HEAD.txt" | cut -c1-7)"
S="$(git status --porcelain | cut -c1-60 | tr '\n' ';')"
echo "HEAD $H | backup $B | changes: ${S:-none} | lock started: $(sed -n 's/^started=//p' "$W/logs/AD-61a-lock.txt" 2>/dev/null)"
[ -z "$S" ] || { echo "TREE DIRTY: restore the run's own uncommitted files first, then run this again"; exit 1; }
[ -s "$W/logs/AD-61a-lock.txt" ] || { echo "THE MASKED LOCK COPY IS MISSING: the lock may not be this run's — read it with run-status only"; exit 1; }
if [ "${AFTER_ITEM_COMMIT:-0}" = "1" ]; then
  "$PY" scripts/auto_backup.py --folder "$W/backup" > "$W/logs/AD-61a-backup.log" 2>&1 || { echo "BACKUP FAILED"; tail -n 3 "$W/logs/AD-61a-backup.log" | cut -c1-200; exit 1; }
  echo "backup taken: backup/HEAD.txt $(tr -d '[:space:]' < "$W/backup/HEAD.txt" | cut -c1-7) (HEAD $H)"
fi
printf '%s\n%s\n' "Run 130 (AD-61a): nhả khóa sớm — một bước của pha khóa dừng trước khi sổ được ghi; xem logs/AD-61a-*" "HEAD $H; backup $B; cây sạch. $1" > "$T/r130m-release-emergency.txt"
"$PY" -X utf8 "$T/run_release.py" "$RM" "$WM" AD-61 AD-61 "$T/r130m-release-emergency.txt" AD-61a-run-begin.out > "$W/logs/AD-61a-release.log" 2>&1; RC=$?
grep -v "token=" "$W/logs/AD-61a-release.log" | tail -n 5 | cut -c1-200
echo "release exit $RC | lock: $([ -e "$W/lab/RUN.lock" ] && echo 'STILL PRESENT' || echo none)"
exit "$RC"

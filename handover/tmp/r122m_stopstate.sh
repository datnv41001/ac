#!/usr/bin/env bash
# Run 122 (main session): an arrival of the AMC loop while the STOP STATE of 2026-12-16 14:27 stands (three consecutive
# arrivals ended with the same environment error; CronPauseSelf answered «already paused, nothing changed»). Read-only
# checks only. When no lock is held, the real repo is clean at 52416d8 on main, the Docker engine does not answer and the
# tally log and the notes agree: ONE tally line «BLOCKED AD-59» and ONE note with the short cause of the stop state, then
# the facts for the report. Never takes the lock, never touches the lab, never calls CronPauseSelf, never prints the env file.
# When the engine answers it writes nothing and says so (the owner may have fixed Docker: read the state file).
# Usage: r122m_stopstate.sh
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
R="$W/main"; T="$W/tmp"; L="$W/logs"
echo "now $(date '+%Y-%m-%d %H:%M:%S')"
echo "repo: $(git -C "$R" rev-parse --abbrev-ref HEAD) $(git -C "$R" rev-parse --short HEAD) porcelain=$(git -C "$R" status --porcelain | wc -l | tr -d ' ')"
LOCK="$(cd "$R" && "$PY" -X utf8 scripts/auto_lab.py run-status --env-file "$W/lab/auto.env" 2>&1 | head -n 1 | cut -c1-40)"; echo "lock: $LOCK"
if timeout 8 docker ps >/dev/null 2>&1; then echo "ENGINE UP: nothing written; the owner may have resumed (read tmp/r122m-state.txt)"; exit 0; fi
echo "docker engine: down | $(( $(grep -c . "$L/run-tally.log") - $(tr -d '[:space:]' < "$L/run-tally.folded") )) unfolded tally lines before this arrival"
[ "$LOCK" = "run lock: none" ] || { echo "A LOCK EXISTS: nothing written"; exit 1; }
[ "$(git -C "$R" rev-parse --abbrev-ref HEAD)" = "main" ] && [ "$(git -C "$R" rev-parse --short HEAD)" = "52416d8" ] && [ "$(git -C "$R" status --porcelain | wc -l)" = "0" ] || { echo "REPO CHANGED: nothing written"; exit 1; }
[ -f "$T/r122-lockless-cause-stop.txt" ] || { echo "CAUSE FILE MISSING: nothing written"; exit 1; }
LINE="$(date '+%Y-%m-%dT%H:%M:%S') BLOCKED AD-59"
printf '%s\n' "$LINE" >> "$L/run-tally.log"
"$PY" -X utf8 "$T/r122m_locknote.py" "$(cygpath -m "$W")" --real "$LINE" - BLOCKED "$(cat "$T/r122-lockless-cause-stop.txt")" > "$T/r122-stopstate-last.out" 2>&1 || { echo "NOTE FAILED (tally line written, note missing): see tmp/r122-stopstate-last.out"; exit 1; }
cut -c1-160 "$T/r122-stopstate-last.out"
echo "tally lines: $(grep -c . "$L/run-tally.log") | folded: $(cat "$L/run-tally.folded") | notes: $("$PY" -X utf8 -c "import json; print(len(json.load(open(r'$(cygpath -m "$T")/r122-lockless.json', encoding='utf-8'))))")"
echo "CẦN CHỦ DỰ ÁN TẠM DỪNG LỊCH (stop state since 14:27 on 2026-12-16; no development until the owner says to continue)"

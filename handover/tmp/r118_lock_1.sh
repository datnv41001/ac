#!/usr/bin/env bash
# Run 118, lock phase 1 (one foreground call, about three minutes): part A of the agent (lock, fingerprint check, copy of the one
# test file, targeted tests on SQLite) -> part LAB (fingerprint check again, lab arm, ten mutations and three controls) -> part
# COMMIT (ruff, the item commit) -> the default suite started in the background on the clean tree.
# Nothing that holds the token is printed. Stops at the first failing part.
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
T="$W/tmp"
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
date '+lock phase 1 start %H:%M:%S'
[ -e "$W/lab/RUN.lock" ] && { echo "LOCK PRESENT BEFORE PHASE A"; exit 1; }
[ "$(git -C "$W/main" status --porcelain | wc -l | tr -d ' ')" = "0" ] || { echo "TREE NOT CLEAN BEFORE PHASE A"; exit 1; }
bash "$T/r118_a.sh" > "$T/r118-phase-a.out" 2>&1; X=$?
grep -v "^SKIPPED\|^s\|^\.\|^tree" "$T/r118-phase-a.out" | tail -9 | cut -c1-220
[ "$X" -eq 0 ] || { echo "PHASE A FAILED ($X)"; exit 1; }
date '+phase A done %H:%M:%S'
bash "$T/r118_lab.sh" > "$T/r118-phase-lab.out" 2>&1; X=$?
grep -E "^RESULT|^lab targeted|^mutate exit|^LAB|APPROVED|^mutation |^control " "$T/r118-phase-lab.out" | cut -c1-230
[ "$X" -eq 0 ] || { echo "PHASE LAB FAILED ($X)"; grep -v "^SKIPPED" "$T/r118-phase-lab.out" | tail -12 | cut -c1-230; exit 1; }
date '+phase LAB done %H:%M:%S'
"$PY" -X utf8 "$T/r118_item_message.py" "$(cygpath -m "$W/main")" "$(cygpath -m "$W")" || { echo "ITEM MESSAGE FAILED"; exit 1; }  # every number of the message read from the logs
bash "$T/r118_commit.sh" > "$T/r118-phase-commit.out" 2>&1; X=$?
tail -5 "$T/r118-phase-commit.out" | cut -c1-160
[ "$X" -eq 0 ] || { echo "PHASE COMMIT FAILED ($X)"; exit 1; }
nohup bash "$T/r118_default.sh" > "$T/r118-phase-default.out" 2>&1 &
sleep 3
head -1 "$W/logs/AD-59d-default-1.log" | cut -c1-130
date '+lock phase 1 end %H:%M:%S (the default suite runs in the background)'

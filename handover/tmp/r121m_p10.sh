#!/usr/bin/env bash
# r121m_p10.sh — run 121: print the checkpoint's sentence about the schedule and the «Lịch» row of the committed ledger
# into a UTF-8 file (reading aid for patch 10).
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
T="$W/tmp"
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
"$PY" -X utf8 "$T/r121m_show.py" "$(cygpath -m "$T/r121-ledger.md")" "$(cygpath -m "$T/r121m-p10-out.txt")" 200 420 'sau chuỗi' '| Lịch |'
date '+%H:%M:%S'

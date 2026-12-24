#!/usr/bin/env bash
# r121m_p11.sh — run 121: print the two sentences about the schedule state from the REAL preview (reading aid).
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
T="$W/tmp"
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
"$PY" -X utf8 "$T/r121m_show.py" "$(cygpath -m "$W/tmp/r121_preview.txt")" "$(cygpath -m "$T/r121m-p11-out.txt")" 0 700 '| Lịch |' 'Lịch: ứng dụng báo'
date '+%H:%M:%S'

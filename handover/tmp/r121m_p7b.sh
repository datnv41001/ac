#!/usr/bin/env bash
# r121m_p7b.sh — run 121: extract three patched passages of the finished-7 preview into a UTF-8 file (reading aid).
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
T="$W/tmp"
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
"$PY" -X utf8 "$T/r121m_show.py" "$(cygpath -m "$T/r121m-preview-finished-7.txt")" "$(cygpath -m "$T/r121m-p7-passages2.txt")" 0 1250 \
  'và mở phần ba theo phiếu: bổ sung' 'ba hành trình Chromium đạt;' 'phép thử đột biến (`'
date '+%H:%M:%S'
tail -3 "$T/r121m-rehearse-running-3.log" | cut -c1-200

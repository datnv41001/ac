#!/usr/bin/env bash
# r121m_p8.sh — run 121: extract the passages of the running-mode preview (attempt given) that differ from the finished mode
# into a UTF-8 file (reading aid). Usage: r121m_p8.sh <attempt>
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
T="$W/tmp"
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
N="${1:-3}"
"$PY" -X utf8 "$T/r121m_show.py" "$(cygpath -m "$T/r121m-preview-running-$N.txt")" "$(cygpath -m "$T/r121m-p-running-$N.txt")" 120 1500 \
  'Lượt trước | Lượt định kỳ' 'và mở phần ba theo phiếu: bổ sung' '10. Acceptance criteria |' '11. Test requirements |' 'Bắt đầu bằng:' 'Mục tiêu AD-59 phần hai' 'Sàn test |'
date '+%H:%M:%S'

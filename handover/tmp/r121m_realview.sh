#!/usr/bin/env bash
# r121m_realview.sh — run 121: build the changed-passages views of the REAL preview and of the preview of rehearsal 10, then
# the normalized comparison (values that change with every run — hashes, times, seconds — are masked). Reading aid only.
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
T="$W/tmp"
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
c() { cygpath -m "$1"; }
"$PY" -X utf8 "$T/r121m_previewdiff.py" "$(c "$W/main")" e10d011 "$(c "$W/tmp/r121_preview.txt")" "$(c "$T/r121-real-diff.txt")" | tail -1
"$PY" -X utf8 "$T/r42_wrap_generic.py" "$(c "$T/r121-real-diff.txt")" "$(c "$T/r121-real-diff-w.txt")" 1500 >/dev/null
"$PY" -X utf8 "$T/r121m_previewdiff.py" "$(c "$T/r121-records-clone")" e10d011 "$(c "$T/r121m-preview-finished-10.txt")" "$(c "$T/r121m-preview10-diff.txt")" | tail -1
"$PY" -X utf8 "$T/r42_wrap_generic.py" "$(c "$T/r121m-preview10-diff.txt")" "$(c "$T/r121m-preview10-diff-w.txt")" 1500 >/dev/null
"$PY" -X utf8 "$T/r121m_viewdiff.py" "$(c "$T/r121m-preview10-diff-w.txt")" "$(c "$T/r121-real-diff-w.txt")" "$(c "$T/r121m-view-real-out.txt")"
date '+%H:%M:%S'

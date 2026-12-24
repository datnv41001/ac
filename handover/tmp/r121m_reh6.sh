#!/usr/bin/env bash
# r121m_reh6.sh — run 121, main session: two rehearsals of the records tools on the patched files, one after the other
# (finished mode, then running mode); the preview and the evidence summary of each are copied out under their own names
# before the next rehearsal rebuilds the workspace. Log of each rehearsal: its own file. No lock, no lab, clone only.
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
T="$W/tmp"
cd "$T" || exit 1
bash "$T/r121_rehearse.sh" finished > "$T/r121m-rehearse-finished-6.log" 2>&1; echo "rehearsal exit $?" >> "$T/r121m-rehearse-finished-6.log"
cp "$T/r121-w/tmp/r121_preview.txt" "$T/r121m-preview-finished-6.txt" 2>/dev/null || echo "NO PREVIEW (finished)"
cp "$T/r121-w/evidence/AD-59/summary-lines-121.txt" "$T/r121m-summary-finished-6.txt" 2>/dev/null || echo "NO SUMMARY (finished)"
bash "$T/r121_rehearse.sh" running > "$T/r121m-rehearse-running-1.log" 2>&1; echo "rehearsal exit $?" >> "$T/r121m-rehearse-running-1.log"
cp "$T/r121-w/tmp/r121_preview.txt" "$T/r121m-preview-running-1.txt" 2>/dev/null || echo "NO PREVIEW (running)"
cp "$T/r121-w/evidence/AD-59/summary-lines-121.txt" "$T/r121m-summary-running-1.txt" 2>/dev/null || echo "NO SUMMARY (running)"
date '+both rehearsals ended %H:%M:%S'

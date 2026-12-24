#!/usr/bin/env bash
# r121m_reh7.sh — run 121, main session: two rehearsals of the records tools after patch 6, one after the other (finished
# mode, then running mode); the preview and the evidence summary of each are copied out under their own names before the
# next rehearsal rebuilds the workspace. No lock, no lab, clone only.
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
T="$W/tmp"
cd "$T" || exit 1
bash "$T/r121_rehearse.sh" finished > "$T/r121m-rehearse-finished-7.log" 2>&1; echo "rehearsal exit $?" >> "$T/r121m-rehearse-finished-7.log"
cp "$T/r121-w/tmp/r121_preview.txt" "$T/r121m-preview-finished-7.txt" 2>/dev/null || echo "NO PREVIEW (finished)"
cp "$T/r121-w/evidence/AD-59/summary-lines-121.txt" "$T/r121m-summary-finished-7.txt" 2>/dev/null || echo "NO SUMMARY (finished)"
cp "$T/r121-w/evidence/AD-59/closing-facts-121.json" "$T/r121m-facts-finished-7.json" 2>/dev/null || echo "NO FACTS (finished)"
bash "$T/r121_rehearse.sh" running > "$T/r121m-rehearse-running-2.log" 2>&1; echo "rehearsal exit $?" >> "$T/r121m-rehearse-running-2.log"
cp "$T/r121-w/tmp/r121_preview.txt" "$T/r121m-preview-running-2.txt" 2>/dev/null || echo "NO PREVIEW (running)"
cp "$T/r121-w/evidence/AD-59/summary-lines-121.txt" "$T/r121m-summary-running-2.txt" 2>/dev/null || echo "NO SUMMARY (running)"
date '+both rehearsals ended %H:%M:%S'

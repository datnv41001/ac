#!/usr/bin/env bash
# r121m_reh9.sh — run 121, main session: the FINAL two rehearsals of the records tools after patch 8, one after the other
# (running mode, then finished mode); each with its own log; the preview, the evidence summary and the facts file of each are
# copied out under names carrying the mode and the attempt. No lock, no lab, clone only.
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
T="$W/tmp"
cd "$T" || exit 1
for pair in "running 4" "finished 8"; do
  set -- $pair
  MODE="$1"; N="$2"
  bash "$T/r121_rehearse.sh" "$MODE" > "$T/r121m-rehearse-$MODE-$N.log" 2>&1; echo "rehearsal exit $?" >> "$T/r121m-rehearse-$MODE-$N.log"
  cp "$T/r121-w/tmp/r121_preview.txt" "$T/r121m-preview-$MODE-$N.txt" 2>/dev/null || echo "NO PREVIEW ($MODE $N)"
  cp "$T/r121-w/evidence/AD-59/summary-lines-121.txt" "$T/r121m-summary-$MODE-$N.txt" 2>/dev/null || echo "NO SUMMARY ($MODE $N)"
  cp "$T/r121-w/evidence/AD-59/closing-facts-121.json" "$T/r121m-facts-$MODE-$N.json" 2>/dev/null || echo "NO FACTS ($MODE $N)"
done
date '+both rehearsals ended %H:%M:%S'

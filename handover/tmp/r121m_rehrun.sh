#!/usr/bin/env bash
# r121m_rehrun.sh <mode> <attempt> — run 121, main session: ONE rehearsal of the records tools in the given mode with its own
# log name; the preview, the evidence summary and the facts file are copied out under names carrying the mode and the attempt.
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
T="$W/tmp"; MODE="$1"; N="$2"
cd "$T" || exit 1
bash "$T/r121_rehearse.sh" "$MODE" > "$T/r121m-rehearse-$MODE-$N.log" 2>&1; echo "rehearsal exit $?" >> "$T/r121m-rehearse-$MODE-$N.log"
cp "$T/r121-w/tmp/r121_preview.txt" "$T/r121m-preview-$MODE-$N.txt" 2>/dev/null || echo "NO PREVIEW ($MODE $N)"
cp "$T/r121-w/evidence/AD-59/summary-lines-121.txt" "$T/r121m-summary-$MODE-$N.txt" 2>/dev/null || echo "NO SUMMARY ($MODE $N)"
cp "$T/r121-w/evidence/AD-59/closing-facts-121.json" "$T/r121m-facts-$MODE-$N.json" 2>/dev/null || echo "NO FACTS ($MODE $N)"
date "+$MODE $N ended %H:%M:%S"

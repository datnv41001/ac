#!/usr/bin/env bash
# Run 130 (main session): writes the marker tmp/r130m-tools-read.txt AFTER the main session read every tool of the lock phase IN
# FULL: one sha256 line per tool or input, «<64 hex>  <name>» (the hash is the first field of `sha256sum`; Git Bash prints a star
# before the path, which is dropped by taking the first field). Run 130 writes no document clone (a records-only run), so the
# marker names tools and inputs only. The lock script tmp/r130m_lock.sh refuses to take the lock when a tool differs from this
# marker. Refuses to overwrite an existing marker.
# Model: the marker of run 129 (tmp/r129m_marker.sh) without its three document lines.
# Usage: R130_TOOLS="<tool names under tmp, space separated>" bash r130m_marker.sh
set -uo pipefail
W="${R130_W:-/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01}"
T="$W/tmp"; MARK="$T/r130m-tools-read.txt"
[ -z "${R130_TOOLS:-}" ] && { echo "R130_TOOLS is not set"; exit 1; }
[ -e "$MARK" ] && { echo "MARKER EXISTS: $MARK (remove it by hand only after re-reading what changed)"; exit 1; }
: > "$MARK.new"
for f in $R130_TOOLS; do
  [ -s "$T/$f" ] || { echo "TOOL OR INPUT MISSING: tmp/$f"; rm -f "$MARK.new"; exit 1; }
  echo "$(sha256sum "$T/$f" | cut -d' ' -f1)  $f" >> "$MARK.new"
done
BAD="$(grep -v -E '^[0-9a-f]{64}  [^ ]+$' "$MARK.new" | wc -l | tr -d ' ')"  # a name never holds a space
[ "$BAD" = "0" ] || { echo "MALFORMED MARKER LINES: $BAD"; cut -c1-120 "$MARK.new"; rm -f "$MARK.new"; exit 1; }
N="$(wc -l < "$MARK.new" | tr -d ' ')"; NT="$(echo $R130_TOOLS | wc -w | tr -d ' ')"
[ "$N" = "$NT" ] || { echo "MARKER LINE COUNT $N IS NOT TOOLS ($NT)"; rm -f "$MARK.new"; exit 1; }
mv "$MARK.new" "$MARK"
echo "marker written: $MARK ($N lines: $NT tools and inputs) at $(date '+%H:%M:%S')"
cut -c1-100 "$MARK" | sed 's/^\(.\{12\}\).*  /\1…  /'

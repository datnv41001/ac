#!/usr/bin/env bash
# Run 129 (main session): writes the marker tmp/r129m-tools-read.txt AFTER the main session read every tool of the lock phase IN
# FULL: one sha256 line per tool and one line per document of the document clone tmp/r129-clone (path relative to the clone:
# docs/...), each «<64 hex>  <name>» (the hash is the first field of `sha256sum`; Git Bash prints a star before the path, which is
# dropped by taking the first field). The lock script tmp/r129m_lock.sh refuses to take the lock when a tool or a document
# differs from this marker. Refuses to overwrite an existing marker.
# Usage: R129_TOOLS="<tool names under tmp, space separated>" bash r129m_marker.sh
set -uo pipefail
W="${R129_W:-/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01}"
T="$W/tmp"; MARK="$T/r129m-tools-read.txt"; C="${R129_CLONE:-$T/r129-clone}"
[ -z "${R129_TOOLS:-}" ] && { echo "R129_TOOLS is not set"; exit 1; }
[ -e "$MARK" ] && { echo "MARKER EXISTS: $MARK (remove it by hand only after re-reading what changed)"; exit 1; }
: > "$MARK.new"
for f in $R129_TOOLS; do
  [ -s "$T/$f" ] || { echo "TOOL OR INPUT MISSING: tmp/$f"; rm -f "$MARK.new"; exit 1; }
  echo "$(sha256sum "$T/$f" | cut -d' ' -f1)  $f" >> "$MARK.new"
done
for d in docs/BILLING-OPERATIONS.md docs/IMPLEMENTATION_STATUS.md docs/PR9-TRACEABILITY.md; do
  [ -f "$C/$d" ] || { echo "DOCUMENT MISSING IN THE CLONE: $d"; rm -f "$MARK.new"; exit 1; }
  echo "$(sha256sum "$C/$d" | cut -d' ' -f1)  $d" >> "$MARK.new"
done
BAD="$(grep -v -E '^[0-9a-f]{64}  [^ ]+$' "$MARK.new" | wc -l | tr -d ' ')"  # a name may hold a slash (docs/...), never a space
[ "$BAD" = "0" ] || { echo "MALFORMED MARKER LINES: $BAD"; cut -c1-120 "$MARK.new"; rm -f "$MARK.new"; exit 1; }
N="$(wc -l < "$MARK.new" | tr -d ' ')"; NT="$(echo $R129_TOOLS | wc -w | tr -d ' ')"
[ "$N" = "$((NT + 3))" ] || { echo "MARKER LINE COUNT $N IS NOT TOOLS ($NT) + 3"; rm -f "$MARK.new"; exit 1; }
mv "$MARK.new" "$MARK"
echo "marker written: $MARK ($N lines: $NT tools and inputs + 3 documents) at $(date '+%H:%M:%S')"
cut -c1-100 "$MARK" | sed 's/^\(.\{12\}\).*  /\1…  /'

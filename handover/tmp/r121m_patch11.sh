#!/usr/bin/env bash
# r121m_patch11.sh — run 121, UNDER THE LOCK: part C's gate looked at the FIRST dry-run log only (dry-1 stopped at the schedule
# assertion before patch 10; dry-2 ran through). The gate now reads the LATEST dry-run log; dry-1 stays as evidence.
set -uo pipefail
T="$1"; MARK="$T/r121m-patch11.done"
[ -e "$MARK" ] && { echo "marker present: nothing done"; exit 0; }
n=$(grep -c -- '-dry-\*\.out | head -1)' "$T/r121_c.sh"); [ "$n" = "1" ] || { echo "anchor count $n"; exit 1; }
sed -i 's/-dry-\*\.out | head -1)/-dry-*.out | tail -1)/; s/THE FIRST DRY RUN DID NOT COMPLETE/THE LATEST DRY RUN DID NOT COMPLETE/' "$T/r121_c.sh"
bash -n "$T/r121_c.sh" || exit 1
grep -n 'dry-\*\.out\|DRY RUN DID NOT' "$T/r121_c.sh" | cut -c1-200
echo "patch 11 applied: the gate of part C reads the latest dry-run log" > "$MARK"
echo "patch 11 applied"

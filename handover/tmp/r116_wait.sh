#!/usr/bin/env bash
# Wait in the foreground until a file exists and has not changed for 20 seconds, or until the limit (seconds) is over.
# Prints WAITED when the file settled, TIMEOUT otherwise. Never used while the lock is held for more than a few minutes.
# Usage: r116_wait.sh <file> <limit seconds>
F="$1"; LIMIT="${2:-300}"; START=$(date +%s); STABLE=0; LAST=""
while [ $(( $(date +%s) - START )) -lt "$LIMIT" ]; do
  if [ -f "$F" ]; then
    M="$(stat -c %Y "$F" 2>/dev/null)"
    if [ "$M" = "$LAST" ]; then STABLE=$((STABLE + 1)); else STABLE=0; fi
    LAST="$M"
    [ "$STABLE" -ge 2 ] && { echo "WAITED $(date '+%H:%M:%S') $(basename "$F")"; exit 0; }
  fi
  sleep 10
done
echo "TIMEOUT $(date '+%H:%M:%S') $(basename "$F")"
exit 1

#!/usr/bin/env bash
# Run 129 (main session): a FUNCTIONAL test of the pre-lock checks of tmp/r129m_lock.sh (R129_CHECK_ONLY=1: it stops before
# run-begin) and of tmp/r129m_marker.sh in a SANDBOX under tmp — a fake W (main = a shared clone at 253e07b, a fake lab/auto.env,
# empty logs/, fake tools, a fake document clone). Nothing of the real repository, the real lab or the real lock is touched.
# The real tools replace the fakes in a second run of this test (R129_REAL=1 copies the real tool files and the real documents).
set -uo pipefail
REAL=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
N="${1:-1}"; S="$REAL/tmp/r129m-locktest-$N"; SB="$(cygpath -m "$S")"
[ -e "$S" ] && { echo "SANDBOX EXISTS: $S"; exit 1; }
mkdir -p "$S/lab" "$S/logs"
: > "$S/lab/auto.env"
git clone -q --shared "$REAL/main" "$S/main" && git -C "$S/main" reset -q --hard 253e07b
git clone -q --shared "$REAL/main" "$S/tmp/r129-clone" && git -C "$S/tmp/r129-clone" reset -q --hard 253e07b   # the document clone is a real clone: its three documents are what the marker hashes
TOOLS="r129_a.sh r129-item-files.txt"
for f in $TOOLS; do cp "$REAL/tmp/$f" "$S/tmp/$f" 2> /dev/null || echo "# fake $f" > "$S/tmp/$f"; done
if [ "${R129_REAL:-0}" = "1" ]; then
  for f in $TOOLS; do [ -s "$REAL/tmp/$f" ] && cp "$REAL/tmp/$f" "$S/tmp/$f" || { echo "REAL TOOL MISSING: $f"; exit 1; }; done
  for d in BILLING-OPERATIONS IMPLEMENTATION_STATUS PR9-TRACEABILITY; do cp "$REAL/tmp/r129-clone/docs/$d.md" "$S/tmp/r129-clone/docs/$d.md"; done
  echo "REAL tools and documents copied into the sandbox"
else
  for d in BILLING-OPERATIONS IMPLEMENTATION_STATUS PR9-TRACEABILITY; do echo "patched $d" >> "$S/tmp/r129-clone/docs/$d.md"; done  # the three documents modified, as the real document clone holds them
fi
echo "=== 0. the document clone of the sandbox: $(git -C "$S/tmp/r129-clone" status --porcelain | tr '\n' ';')"
echo "=== 1. marker"; R129_W="$SB" R129_TOOLS="$TOOLS" bash "$REAL/tmp/r129m_marker.sh" | head -n 3
echo "=== 2. marker again (must refuse)"; R129_W="$SB" R129_TOOLS="$TOOLS" bash "$REAL/tmp/r129m_marker.sh"; echo "exit $?"
echo "=== 3. check-only lock path (must pass and stop before run-begin)"
R129_W="$SB" R129_CHECK_ONLY=1 R129_TOOLS="$TOOLS" bash "$REAL/tmp/r129m_lock.sh" > "$S/step3.out" 2>&1; echo "exit $?"; cut -c1-230 "$S/step3.out"
mkdir -p "$S/keep" && cp "$S/tmp/r129_a.sh" "$S/keep/" && cp "$S/tmp/r129-clone/docs/PR9-TRACEABILITY.md" "$S/keep/"
echo "=== 4. a tool changed after the marker (must refuse)"; echo "# changed" >> "$S/tmp/r129_a.sh"
R129_W="$SB" R129_CHECK_ONLY=1 R129_TOOLS="$TOOLS" bash "$REAL/tmp/r129m_lock.sh" 2>&1 | cut -c1-200; echo "exit ${PIPESTATUS[0]}"
cp "$S/keep/r129_a.sh" "$S/tmp/r129_a.sh"
echo "=== 5. a document of the clone changed (must refuse)"; echo "changed" >> "$S/tmp/r129-clone/docs/PR9-TRACEABILITY.md"
R129_W="$SB" R129_CHECK_ONLY=1 R129_TOOLS="$TOOLS" bash "$REAL/tmp/r129m_lock.sh" 2>&1 | cut -c1-200; echo "exit ${PIPESTATUS[0]}"
echo "fake document PR9-TRACEABILITY" > "$S/tmp/r129-clone/docs/PR9-TRACEABILITY.md"; cp "$S/keep/PR9-TRACEABILITY.md" "$S/tmp/r129-clone/docs/PR9-TRACEABILITY.md"
echo "=== 6. a tool not in the marker (must refuse)"
R129_W="$SB" R129_CHECK_ONLY=1 R129_TOOLS="$TOOLS r129_c.sh" bash "$REAL/tmp/r129m_lock.sh" 2>&1 | cut -c1-200; echo "exit ${PIPESTATUS[0]}"
echo "=== 7. a lock present (must refuse)"; echo "fake lock" > "$S/lab/RUN.lock"
R129_W="$SB" R129_CHECK_ONLY=1 R129_TOOLS="$TOOLS" bash "$REAL/tmp/r129m_lock.sh" 2>&1 | cut -c1-200; echo "exit ${PIPESTATUS[0]}"; rm -f "$S/lab/RUN.lock"
echo "=== 8. logs of the label already there (must refuse)"; : > "$S/logs/AD-59o-x.out"
R129_W="$SB" R129_CHECK_ONLY=1 R129_TOOLS="$TOOLS" bash "$REAL/tmp/r129m_lock.sh" 2>&1 | cut -c1-200; echo "exit ${PIPESTATUS[0]}"; rm -f "$S/logs/AD-59o-x.out"
echo "=== 9. an untracked file in the document clone (must refuse)"; echo "stray" > "$S/tmp/r129-clone/docs/stray.md"
R129_W="$SB" R129_CHECK_ONLY=1 R129_TOOLS="$TOOLS" bash "$REAL/tmp/r129m_lock.sh" 2>&1 | cut -c1-200; echo "exit ${PIPESTATUS[0]}"; rm -f "$S/tmp/r129-clone/docs/stray.md"
echo "=== 10. another file modified in the document clone (must refuse)"; echo "x" >> "$S/tmp/r129-clone/README.md"
R129_W="$SB" R129_CHECK_ONLY=1 R129_TOOLS="$TOOLS" bash "$REAL/tmp/r129m_lock.sh" 2>&1 | cut -c1-200; echo "exit ${PIPESTATUS[0]}"; git -C "$S/tmp/r129-clone" checkout -q -- README.md
echo "=== 11. the document clone at another commit (must refuse)"; git -C "$S/tmp/r129-clone" reset -q --hard 253e07b~1
R129_W="$SB" R129_CHECK_ONLY=1 R129_TOOLS="$TOOLS" bash "$REAL/tmp/r129m_lock.sh" 2>&1 | cut -c1-200; echo "exit ${PIPESTATUS[0]}"
echo "=== 12. check-only again after restoring everything (must pass)"
if [ "${R129_REAL:-0}" = "1" ]; then git -C "$S/tmp/r129-clone" reset -q --hard 253e07b; for d in BILLING-OPERATIONS IMPLEMENTATION_STATUS PR9-TRACEABILITY; do cp "$REAL/tmp/r129-clone/docs/$d.md" "$S/tmp/r129-clone/docs/$d.md"; done
else git -C "$S/tmp/r129-clone" reset -q --hard 253e07b; for d in BILLING-OPERATIONS IMPLEMENTATION_STATUS PR9-TRACEABILITY; do echo "patched $d" >> "$S/tmp/r129-clone/docs/$d.md"; done; fi
R129_W="$SB" R129_CHECK_ONLY=1 R129_TOOLS="$TOOLS" bash "$REAL/tmp/r129m_lock.sh" 2>&1 | cut -c1-120 | tail -n 3; echo "exit ${PIPESTATUS[0]}"
[ -e "$REAL/lab/RUN.lock" ] && echo "!!! A REAL LOCK EXISTS" || echo "the real lab has no lock (untouched)"
date '+lock-check test end %H:%M:%S'

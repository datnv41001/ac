#!/usr/bin/env bash
# Run 132 (main session): rehearsal of the POST-RELEASE tools before their only real run, on a workspace that is NOT the real W
# (its posix path must contain /tmp/): the spot check without a seed, then every seed of the spot check (each must end with a RED
# line at column 0 and exit 0; a seed bound to the other shape must be refused as «not plantable»), then the evidence tool — with a
# PLACEHOLDER usage file when the workspace holds no agents-usage-132.txt (a rehearsal workspace only). The repo is read through Git
# only (the rehearsal clone of the lock phase, or the real repo for a temp W that holds copies of the real logs).
# Usage: r132m_spot_rehearse.sh <repo> <W> <tag>
set -uo pipefail
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
R="$(cygpath -m "$1")"; X="$(cygpath -m "$2")"; TAG="${3:?tag of the attempt}"
case "$X" in */tmp/*) ;; *) echo "REFUSED: the workspace is not under tmp ($X)"; exit 1 ;; esac
cd "$W/tmp"
echo "=== spot check ($TAG, repo $R, workspace $X)"
"$PY" -X utf8 r132_spotcheck.py "$R" "$X" > "r132m-spot-reh-$TAG.out" 2>&1; SC=$?
grep -c "^ok  " "r132m-spot-reh-$TAG.out" | sed 's/^/ok lines: /'; grep "^RED\|^RESULT\|Traceback\|Error" "r132m-spot-reh-$TAG.out" | cut -c1-260
[ "$SC" -eq 0 ] || { echo "SPOT CHECK NOT GREEN (exit $SC)"; tail -12 "r132m-spot-reh-$TAG.out" | cut -c1-260; exit 1; }
echo "=== seeds"
HI="$("$PY" -X utf8 -c "import json,sys; print(json.load(open(sys.argv[1], encoding='utf-8'))['has_item'])" "$X/evidence/AD-61/closing-facts-132.json")"
: > "r132m-seeds-reh-$TAG.out"
for s in 1 2 3 4 5 6 7 8 9 10 11 12 13; do
  "$PY" -X utf8 r132_spotcheck.py "$R" "$X" "--seed=$s" > "$X/logs/AD-61c-spotcheck-seed-$s.out" 2>&1; SE=$?
  LAST="$(tail -1 "$X/logs/AD-61c-spotcheck-seed-$s.out" | cut -c1-200)"
  echo "seed $s: exit $SE | $LAST" >> "r132m-seeds-reh-$TAG.out"
  case "$s-$HI" in 5-False|6-False|7-False|12-False|9-True)
    [ "$SE" -ne 0 ] && grep -q "not plantable" "$X/logs/AD-61c-spotcheck-seed-$s.out" || { echo "SEED $s IS BOUND TO THE OTHER SHAPE BUT WAS NOT REFUSED (exit $SE)"; exit 1; } ;;
  *) [ "$SE" -eq 0 ] && grep -q "^RED seed $s" "$X/logs/AD-61c-spotcheck-seed-$s.out" || { echo "SEED $s DID NOT GO RED (exit $SE)"; tail -3 "$X/logs/AD-61c-spotcheck-seed-$s.out" | cut -c1-240; exit 1; } ;;
  esac
done
cat "r132m-seeds-reh-$TAG.out" | cut -c1-200
# the evidence folder as it is BEFORE the evidence tool (the closing's facts file, the guard log, the labels of the run before): the rehearsal of the post driver starts from it
rm -rf "$X/evidence-pre"; mkdir -p "$X/evidence-pre" && cp -r "$X/evidence/AD-61" "$X/evidence-pre/"
echo "=== evidence snapshot before the evidence tool: $(ls "$X/evidence-pre/AD-61" | wc -l) files"
echo "=== evidence tool ($TAG)"
[ -e "$X/evidence/AD-61/agents-usage-132.txt" ] || printf 'READER_TOKENS=0\nREADER_TOOL_USES=0\nREADER_STATUS=completed\nMAIN_TOKENS=0\nMAIN_TURNS=0\nMAIN_AS_OF_UTC=none (rehearsal placeholder)\n\nRehearsal placeholder of the usage file.\n' > "$X/evidence/AD-61/agents-usage-132.txt"
[ -e "$X/evidence/AD-61/token-scan-132.txt" ] || printf 'REHEARSAL: synthetic stand-in for the token scan\n0 files scanned\nSCAN clean\n' > "$X/evidence/AD-61/token-scan-132.txt"
"$PY" -X utf8 r132_evidence.py "$R" "$X" > "r132m-evidence-reh-$TAG.out" 2>&1; EV=$?
cut -c1-400 "r132m-evidence-reh-$TAG.out" | tail -4
[ "$EV" -eq 0 ] || { echo "EVIDENCE TOOL NOT GREEN (exit $EV)"; tail -12 "r132m-evidence-reh-$TAG.out" | cut -c1-300; exit 1; }
"$PY" -X utf8 r132_evidence.py "$R" "$X" > /dev/null 2>&1; EV2=$?
[ "$EV2" -ne 0 ] && echo "second evidence run refused as designed (exit $EV2)" || { echo "THE SECOND EVIDENCE RUN WAS NOT REFUSED"; exit 1; }
echo "SPOT REHEARSAL $TAG DONE"

#!/usr/bin/env bash
# Run 133 (main session): rehearsal of the remaining post-release drivers BEFORE their only real run — the usage tool
# (tmp/r133m_usage.sh: evidence/AD-61/agents-usage-133.txt from the application's records), the post driver (tmp/r133m_post.py
# «after-scan»: spot check, every seed, the seeded evidence file, then the evidence tool) and the agent-evidence tool
# (tmp/r133m_evidence_agents.py: the reader's verbatim report + the sha256 list). Run 133 has ONE agent role (reader).
# On a FRESH temporary W under tmp that holds copies of the logs and inputs of the SOURCE workspace (never a run-begin file);
# a SYNTHETIC clean scan file stands in for the token scan — in the temporary W only. The repo is read through Git and two
# read-only file reads. Nothing is written to the source W; the stdout files of the rehearsal go to the real W's tmp.
# Sources: the real W after the release (evidence/AD-61 holds no labels-133.txt yet), or a rehearsal workspace of the lock
# phase (tmp/r133-rec-w: its evidence-pre/AD-61 snapshot taken before the evidence tool ran; the usage file is measured there).
# Usage: r133m_post_rehearse.sh <n> <source W (posix)> <repo (posix)> [old|new]
#   old = a SYNTHETIC secret-like line in a log with an OLD modification time (the evidence tool must list it and go on);
#   new = the same line in a log of NOW (the evidence tool must stop BEFORE its copies; only the seeded file may appear);
#   nothing = no plant
set -u
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
N="${1:?rehearsal number}"; S="$(cygpath -u "$2")"; R="$3"; PLANT="${4:-none}"
X="$W/tmp/r133m-post-w-$N"; XM="$(cygpath -m "$X")"
[ -e "$X" ] && { echo "REHEARSAL FOLDER EXISTS: $X"; exit 1; }
EV="$S/evidence-pre/AD-61"; [ -d "$EV" ] || EV="$S/evidence/AD-61"  # the snapshot before the evidence tool when the source is a rehearsal workspace
[ -d "$EV" ] && [ -d "$S/logs" ] && [ -d "$S/tmp" ] && [ -f "$S/backup/HEAD.txt" ] || { echo "SOURCE W INCOMPLETE: $S"; exit 1; }
[ -e "$EV/labels-133.txt" ] && { echo "THE SOURCE ALREADY HOLDS THE EVIDENCE OF RUN 133 ($EV/labels-133.txt): the evidence tool would refuse"; exit 1; }
[ -e "$S/lab/RUN.lock" ] && { echo "THE SOURCE W HOLDS A LOCK: no rehearsal now"; exit 1; }
[ -e "$S/logs/AD-61d-run-begin.out" ] && echo "NOTE: the source holds a run-begin file; it is NOT copied"
# every input is checked BEFORE the temporary W is created (all missing names are reported at once); the two JSON inputs of the
# agent tools fall back to the real W's tmp when the source is a rehearsal workspace (its setup copies tools and texts only)
REQ="r133_preview.txt r133-commit-msg-item.txt r133-commit-msg-records.txt r133-texts.json r133-texts-filled.json r133-doc-ready.txt r133-item-tests.txt r133-matrix-row.txt r133_spotcheck.py r133_evidence.py r133m_evidence_agents.py r133m_usage_evidence.py agent-133-read.txt"
MISSING=""
for n in $REQ r133m-roles.json r133m-usage-agents.json; do
  [ -s "$S/tmp/$n" ] || case "$n" in r133m-roles.json|r133m-usage-agents.json) [ -s "$W/tmp/$n" ] || MISSING="$MISSING $n" ;; *) MISSING="$MISSING $n" ;; esac
done
[ -z "$MISSING" ] || { echo "INPUTS MISSING IN THE SOURCE W (and in the real W's tmp):$MISSING"; exit 1; }
if [ ! -s "$S/tmp/r133-item-commit.txt" ] && [ ! -s "$S/tmp/r133-item-commit-rehearsal.txt" ]; then echo "INPUT MISSING IN THE SOURCE W: tmp/r133-item-commit.txt"; exit 1; fi
mkdir -p "$X/evidence/AD-61" "$X/logs" "$X/tmp" "$X/backup"
cp "$S/backup/HEAD.txt" "$X/backup/"  # the spot check compares the backup's head with Git
cp -p "$EV"/* "$X/evidence/AD-61/"  # -p: the modification times decide «of this run» or «older» in the evidence tool's scan, as in the real W
NLOG=0
for f in "$S"/logs/AD-61d-*; do
  [ -e "$f" ] || { echo "NO LOG OF THE LABEL IN THE SOURCE W"; exit 1; }
  case "$(basename "$f")" in *run-begin*) ;; *) cp -p "$f" "$X/logs/"; NLOG=$((NLOG + 1)) ;; esac
done
cp -p "$S/logs/AD-61c-release.log" "$X/logs/" || { echo "THE RELEASE LOG OF RUN 132 IS MISSING IN THE SOURCE W"; exit 1; }  # the spot check reads it too
for n in $REQ; do cp "$S/tmp/$n" "$X/tmp/"; done
for n in r133m-roles.json r133m-usage-agents.json; do
  if [ -s "$S/tmp/$n" ]; then cp "$S/tmp/$n" "$X/tmp/"; else cp "$W/tmp/$n" "$X/tmp/"; echo "input taken from the real W's tmp (not in the rehearsal workspace): $n"; fi
done
# the item commit hash: tmp/r133-item-commit.txt in the real W; a rehearsal workspace writes the same content under the rehearsal name
if [ -s "$S/tmp/r133-item-commit.txt" ]; then cp "$S/tmp/r133-item-commit.txt" "$X/tmp/"
else cp "$S/tmp/r133-item-commit-rehearsal.txt" "$X/tmp/r133-item-commit.txt"; echo "item commit file taken from the rehearsal name (r133-item-commit-rehearsal.txt)"; fi
for n in r133-release-title.txt r133-release-text.txt; do  # written by the real release step; a rehearsal workspace simulates the release without them
  [ -s "$S/tmp/$n" ] && cp "$S/tmp/$n" "$X/tmp/" && echo "optional input copied: $n"
done
if [ ! -e "$X/evidence/AD-61/agents-usage-133.txt" ]; then
  echo "===== usage tool (the application's records, measured now; written to the temporary W only)"
  bash "$W/tmp/r133m_usage.sh" "$XM" > "$W/tmp/r133m-usage-postreh-$N.out" 2>&1; UR=$?
  echo "usage tool exit $UR | $(head -n 1 "$W/tmp/r133m-usage-postreh-$N.out" | cut -c1-120)"
  [ "$UR" -eq 0 ] || { echo "USAGE TOOL NOT GREEN"; cut -c1-240 "$W/tmp/r133m-usage-postreh-$N.out" | tail -n 12; exit 1; }
fi
printf 'REHEARSAL: synthetic stand-in for the token scan (the real one runs separately)\n0 files scanned\nSCAN clean\n' > "$X/evidence/AD-61/token-scan-133.txt"
SYNTH='OperationalError: could not connect to postgresql://synth_user:synthpassword1234@127.0.0.1:5433/synth (REHEARSAL synthetic text)'
case "$PLANT" in
  old) echo "$SYNTH" > "$X/logs/AD-99-synth-old.log"; touch -d '2026-12-12 00:00:00' "$X/logs/AD-99-synth-old.log"; echo "planted: OLD synthetic hit" ;;
  new) echo "$SYNTH" > "$X/logs/AD-99-synth-new.log"; echo "planted: NEW synthetic hit (the evidence tool must stop before its copies)" ;;
  none) ;;
  *) echo "unknown fourth argument: $PLANT"; exit 1 ;;
esac
N0=$(ls "$X/evidence/AD-61" | wc -l)
echo "temp W: $(basename "$X") | source: $S | evidence from: ${EV#$S/} | repo: $R | logs copied: $NLOG | run-begin files copied: $(ls "$X/logs" | grep -c run-begin) | evidence files at the start: $N0"
echo "===== post driver (after-scan)"
"$PY" -X utf8 "$W/tmp/r133m_post.py" "$R" "$XM" after-scan > "$W/tmp/r133m-post-reh-$N.out" 2>&1; RC=$?
echo "post driver exit $RC"; cut -c1-260 "$W/tmp/r133m-post-reh-$N.out" | head -n 46
N1=$(ls "$X/evidence/AD-61" | grep -v '^spotcheck-133-seeded.txt$' | wc -l)
case "$PLANT-$RC" in
  new-0) echo "THE EVIDENCE TOOL COPIED DESPITE A SECRET-LIKE TEXT IN A LOG OF THIS RUN (driver exit 0)"; exit 1 ;;
  new-*) [ "$N1" -eq "$N0" ] || { echo "FILES WERE ADDED TO THE EVIDENCE BEFORE THE TOOL STOPPED ($N0 -> $N1)"; ls "$X/evidence/AD-61" | tail -n 8; exit 1; }
         grep -q "secret-like text in a file OF THIS RUN under logs" "$W/tmp/r133m-post-reh-$N.out" || { echo "THE TOOL DID NOT STOP ON THE PLANTED NEW HIT"; tail -n 5 "$W/tmp/r133m-post-reh-$N.out" | cut -c1-240; exit 1; }
         echo "the evidence tool stopped on the NEW hit before any copy (as designed); evidence files unchanged: $N1"; exit 0 ;;
esac
[ "$RC" -eq 0 ] || exit "$RC"
NANN="$(grep -o "evidence of run 133: [0-9]* files" "$W/tmp/r133m-post-reh-$N.out" | head -n 1 | grep -o "[0-9]*")"  # the count the evidence tool announces
[ -n "$NANN" ] || { echo "THE EVIDENCE TOOL'S SUMMARY LINE WAS NOT FOUND"; exit 1; }
NTOT=$(ls "$X/evidence/AD-61" | wc -l)
[ "$NTOT" -eq "$((N0 + 1 + NANN))" ] || { echo "UNEXPECTED NUMBER OF EVIDENCE FILES: $N0 at the start + 1 seeded file + $NANN announced = $((N0 + 1 + NANN)), the folder holds $NTOT"; ls "$X/evidence/AD-61"; exit 1; }
echo "evidence files: $N0 at the start + the seeded file + $NANN written by the evidence tool = $NTOT in the folder"
if [ "$PLANT" = "old" ]; then
  [ -s "$X/evidence/AD-61/secret-scan-old-findings-133.txt" ] && grep -q "AD-99-synth-old.log" "$X/evidence/AD-61/secret-scan-old-findings-133.txt" || { echo "THE OLD FINDING WAS NOT LISTED"; exit 1; }
  grep -q "1 old finding(s) listed for the owner" "$W/tmp/r133m-post-reh-$N.out" || { echo "THE SUMMARY LINE DOES NOT NAME ONE OLD FINDING"; exit 1; }
  echo "the OLD hit is listed for the owner and the tool went on (as designed)"
else
  [ ! -e "$X/evidence/AD-61/secret-scan-old-findings-133.txt" ] || { echo "AN OLD-FINDINGS FILE APPEARED WITHOUT A PLANT"; exit 1; }
fi
echo "===== spotcheck-133-seeded.txt"; cut -c1-200 "$X/evidence/AD-61/spotcheck-133-seeded.txt"
echo "===== agent evidence tool"
"$PY" -X utf8 "$W/tmp/r133m_evidence_agents.py" "$XM" > "$W/tmp/r133m-eagents-reh-$N.out" 2>&1; RC=$?
echo "agent evidence exit $RC"; cut -c1-330 "$W/tmp/r133m-eagents-reh-$N.out"
[ "$RC" -eq 0 ] || exit "$RC"
echo "===== evidence folder of the temp W: $(ls "$X/evidence/AD-61" | wc -l) files | agent-133-*: $(ls "$X/evidence/AD-61" | grep -c '^agent-133')"
echo "REHEARSAL $N DONE"

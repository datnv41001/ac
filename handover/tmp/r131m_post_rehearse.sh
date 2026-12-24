#!/usr/bin/env bash
# Run 131 (main session), post-release: rehearsal of the two remaining drivers BEFORE their only real run — the post driver
# (tmp/r131m_post.py «after-scan»: spot check, every seed, seeded evidence, then the records agent's evidence tool) and the
# agent-evidence tool (tmp/r131m_evidence_agents.py: verbatim reports + the NOTE about the stopped records agent + the sha list).
# On a FRESH temporary W that holds copies of the real logs (no run-begin file), evidence, sources and reports; a SYNTHETIC clean
# scan file stands in for the real token scan (which is still running) — in the temporary W only. The repo argument is the real
# repo (read-only Git). Nothing is written to the real W except the stdout files of the rehearsal under its tmp.
# Usage: r131m_post_rehearse.sh <n>
set -u
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
N="${1:?rehearsal number}"
X="$W/tmp/r131m-post-w-$N"
[ -e "$X" ] && { echo "REHEARSAL FOLDER EXISTS: $X"; exit 1; }
mkdir -p "$X/evidence/AD-61" "$X/logs" "$X/tmp" "$X/backup"
cp "$W/backup/HEAD.txt" "$X/backup/"  # the spot check compares the backup's head with Git
cp "$W"/evidence/AD-61/* "$X/evidence/AD-61/"
for f in "$W"/logs/AD-61b-*; do
  case "$(basename "$f")" in *run-begin*) ;; *) cp "$f" "$X/logs/" ;; esac
done
cp "$W/logs/AD-61a-release.log" "$X/logs/"  # the spot check reads the release log of the run before too
for n in r131_preview.txt r131-commit-msg-item.txt r131-commit-msg-records.txt r131-release-title.txt r131-release-text.txt \
         r131-review-facts.json r131-ra32-facts.json r131-review-filled.json r131-texts.json r131-item-commit.txt \
         r131_spotcheck.py r131_evidence.py r131m_usage_evidence.py r131m-roles.json r131m-usage-agents.json \
         agent-131-read.txt agent-131-tests.txt agent-131-review.txt agent-131-review-final.txt agent-131-tests-final.txt \
         agent-131-records-STOPPED.txt; do cp "$W/tmp/$n" "$X/tmp/"; done
printf 'REHEARSAL: synthetic stand-in for the token scan of the real W (still running)\n0 files scanned\nSCAN clean\n' > "$X/evidence/AD-61/token-scan-131.txt"
# second argument (optional): «old» plants a SYNTHETIC secret-like line in a log with an OLD modification time (the evidence tool must
# list it and go on); «new» plants it in a log of NOW (the evidence tool must stop before any copy); nothing = no plant
SYNTH='OperationalError: could not connect to postgresql://synth_user:synthpassword1234@127.0.0.1:5433/synth (REHEARSAL synthetic text)'
case "${2:-none}" in
  old) echo "$SYNTH" > "$X/logs/AD-99-synth-old.log"; touch -d '2026-12-12 00:00:00' "$X/logs/AD-99-synth-old.log"; echo "planted: OLD synthetic hit" ;;
  new) echo "$SYNTH" > "$X/logs/AD-99-synth-new.log"; echo "planted: NEW synthetic hit (the evidence tool must stop)" ;;
  none) ;;
  *) echo "unknown second argument: $2"; exit 1 ;;
esac
echo "temp W: $(basename "$X") | logs copied: $(ls "$X/logs" | wc -l) | run-begin files copied: $(ls "$X/logs" | grep -c run-begin)"
echo "===== post driver (after-scan)"
"$PY" -X utf8 "$W/tmp/r131m_post.py" "$(cygpath -m "$W/main")" "$(cygpath -m "$X")" after-scan > "$W/tmp/r131m-post-reh-$N.out" 2>&1; RC=$?
echo "post driver exit $RC"; cut -c1-260 "$W/tmp/r131m-post-reh-$N.out" | head -40
[ $RC -eq 0 ] || exit $RC
echo "===== spotcheck-131-seeded.txt"; cat "$X/evidence/AD-61/spotcheck-131-seeded.txt" | cut -c1-200
echo "===== agent evidence tool"
"$PY" -X utf8 "$W/tmp/r131m_evidence_agents.py" "$(cygpath -m "$X")" > "$W/tmp/r131m-eagents-reh-$N.out" 2>&1; RC=$?
echo "agent evidence exit $RC"; cut -c1-330 "$W/tmp/r131m-eagents-reh-$N.out"
[ $RC -eq 0 ] || exit $RC
echo "===== evidence folder of the temp W: $(ls "$X/evidence/AD-61" | wc -l) files | agent-131-*: $(ls "$X/evidence/AD-61" | grep -c '^agent-131')"
echo "REHEARSAL $N DONE"

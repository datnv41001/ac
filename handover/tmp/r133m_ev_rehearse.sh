#!/usr/bin/env bash
# Run 133 (main session), post-release: rehearsal of the two post-release tools that write into evidence/AD-61 — the usage tool
# (tmp/r133m_usage_evidence.py) and the records agent's evidence tool (tmp/r133_evidence.py) — on a FRESH temporary W that holds
# copies of the REAL facts, evidence, logs (no run-begin file) and tmp sources. The repo argument is the real repo (read-only Git).
# Nothing is written to the real W except the stdout files of the rehearsal under its tmp.
# Usage: r133m_ev_rehearse.sh <n>
set -u
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
N="${1:?rehearsal number}"
X="$W/tmp/r133m-ev-w-$N"
[ -e "$X" ] && { echo "REHEARSAL FOLDER EXISTS: $X (the evidence tool refuses a second run in it)"; exit 1; }
mkdir -p "$X/evidence/AD-61" "$X/logs" "$X/tmp"
cp "$W"/evidence/AD-61/* "$X/evidence/AD-61/"
for f in "$W"/logs/AD-61d-*; do
  case "$(basename "$f")" in *run-begin*) ;; *) cp "$f" "$X/logs/" ;; esac
done
for n in r133_preview.txt r133-commit-msg-item.txt r133-commit-msg-records.txt r133-release-title.txt r133-release-text.txt \
         r133-review-facts.json r133-ra32-facts.json r133-review-filled.json r133-texts.json r133-item-commit.txt; do cp "$W/tmp/$n" "$X/tmp/"; done
echo "temp W: $(basename "$X") | logs copied: $(ls "$X/logs" | wc -l) | run-begin files copied: $(ls "$X/logs" | grep -c run-begin)"
echo "===== usage tool"
bash "$W/tmp/r133m_usage.sh" "$X" > "$W/tmp/r133m-ev-reh-$N-usage.out" 2>&1; RC=$?
echo "usage exit $RC"; head -c 2600 "$W/tmp/r133m-ev-reh-$N-usage.out"
[ $RC -eq 0 ] || exit $RC
echo "===== evidence tool"
"$PY" -X utf8 "$W/tmp/r133_evidence.py" "$(cygpath -m "$W/main")" "$(cygpath -m "$X")" > "$W/tmp/r133m-ev-reh-$N-evidence.out" 2>&1; RC=$?
echo "evidence exit $RC"; cut -c1-900 "$W/tmp/r133m-ev-reh-$N-evidence.out" | head -30
[ $RC -eq 0 ] || exit $RC
echo "===== labels-133.txt"; cat "$X/evidence/AD-61/labels-133.txt"
echo "===== summary-lines-133.txt"; cat "$X/evidence/AD-61/summary-lines-133.txt"
echo "===== hashes: $(wc -l < "$X/evidence/AD-61/hashes-133.txt") lines | tools hashed: $(wc -l < "$X/evidence/AD-61/tools-133-sha256.txt")"
echo "REHEARSAL $N DONE"

"""Run 131 (main session): second exact-match correction of the texts drafts — the names of four keys as the review-facts agent
wrote them (three renames; the fourth, a flat token-scan count, is still requested).
Usage: r131m_texts_fix2.py <tmp dir>"""
import json
import sys
from pathlib import Path

T = Path(sys.argv[1])
RENAMES = {"{r.runs_of_ad59}": "{r.runs_of_item.AD-59}", "{r.scan_patterns_130}": "{r.scan_patterns_130.count}", "{a.completed_runs}": "{a.ra32_counter_value_at_head}"}
for name in ("r131m-texts-draft.json", "r131m-texts-draft-2.json", "r131m-texts-draft-3.json"):
    path = T / name
    text = path.read_text(encoding="utf-8")
    done = []
    for old, new in RENAMES.items():
        n = text.count(old)
        if n:
            assert new not in text, (name, new)
            text = text.replace(old, new)
            done.append(f"{old} x{n}")
    json.loads(text)
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"{name}: {', '.join(done) if done else 'nothing to rename'}")

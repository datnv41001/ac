"""Run 131 (main session): fourth exact-match correction of the texts drafts — two closing keys replaced by keys the review-facts
agent measured (r.this_run = 131; r.clone_dirs_now = directories under W\\tmp whose name contains «clone», measured by the facts
script, re-measured under the lock).
Usage: r131m_texts_fix4.py <tmp dir>"""
import json
import sys
from pathlib import Path

T = Path(sys.argv[1])
RENAMES = {"{c.this_run}": "{r.this_run}", "{c.clone_dirs_tmp}": "{r.clone_dirs_now}"}
for name in ("r131m-texts-draft.json", "r131m-texts-draft-2.json", "r131m-texts-draft-3.json"):
    path = T / name
    text = path.read_text(encoding="utf-8")
    done = []
    for old, new in RENAMES.items():
        n = text.count(old)
        if n:
            text = text.replace(old, new)
            done.append(f"{old} x{n}")
    json.loads(text)
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"{name}: {', '.join(done) if done else 'nothing to rename'}")

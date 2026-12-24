"""Run 131 (main session): a PROOFREADING copy of the texts with real numbers — fills {r.PATH} and {a.PATH} from the two facts
files (the filler's path rule), the bare {AT} {DAY} {START} from the clock, and shows every {c.name} as «⟨name⟩» (a number only
the closing knows). No lint, no claim: only for reading the Vietnamese with its numbers before the lock. The real fill under
the lock is the records agent's r131_review_text.py.
Usage: r131m_texts_proof.py <tmp dir> <review facts json> <ra32 facts json> <out txt>"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

T = Path(sys.argv[1])
FR = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
FA = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
PLACE = re.compile(r"\{([ra])\.([A-Za-z_][A-Za-z0-9_-]*(?:\[(-?\d+)\])?(?:\.[A-Za-z_][A-Za-z0-9_-]*(?:\[(-?\d+)\])?)*)\}|\{(AT|DAY|START)\}|\{c\.([A-Za-z_][A-Za-z0-9_]*)\}")
BARE = {"AT": datetime.now().strftime("%H:%M"), "DAY": datetime.now().strftime("%d/%m/%Y"), "START": "⟨START⟩"}


def resolve(facts, path):
    cur, parts = facts, path.split(".")
    for part in parts:
        m = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_-]*)(?:\[(-?\d+)\])?", part)
        if not m or not isinstance(cur, dict) or m.group(1) not in cur:
            return "«UNRESOLVED " + path + "»"
        cur = cur[m.group(1)]
        if m.group(2) is not None:
            if not isinstance(cur, list):
                return "«NOT A LIST " + path + "»"
            i = int(m.group(2))
            i += len(cur) if i < 0 else 0
            if not 0 <= i < len(cur):
                return "«OUT OF RANGE " + path + "»"
            cur = cur[i]
    return "«NESTED " + path + "»" if isinstance(cur, (dict, list)) or cur is None else str(cur)


def fill(text):
    def sub(m):
        if m.group(5):
            return BARE[m.group(5)]
        if m.group(6):
            return "⟨" + m.group(6) + "⟩"
        return resolve(FR if m.group(1) == "r" else FA, m.group(2))
    return PLACE.sub(sub, text)


d1 = json.loads((T / "r131m-texts-draft.json").read_text(encoding="utf-8"))
d2 = json.loads((T / "r131m-texts-draft-2.json").read_text(encoding="utf-8"))
d3 = json.loads((T / "r131m-texts-draft-3.json").read_text(encoding="utf-8"))
r = d1["review16"]
out = [fill(r["heading"]), "", fill(r["scope"]), ""] + [fill(p) + "" for p in r["points"]] + ["", "=== ra32_4", fill(d1["ra32_4"]), "", "=== journal (item shape)", fill(d2["journal"]), "",
        "=== checkpoint_notes (item shape)", fill(d2["checkpoint_notes"]), "", "=== journal_noitem", fill(d3["journal_noitem"]), ""]
Path(sys.argv[4]).write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
bad = [w for w in ("UNRESOLVED", "NOT A LIST", "OUT OF RANGE", "NESTED") if any(w in line for line in out)]
print(f"proofreading copy written ({sum(len(x) for x in out)} chars); unresolved placeholders: {len(bad)} {bad}")

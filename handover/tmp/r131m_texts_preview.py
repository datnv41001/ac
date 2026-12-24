"""Run 131 (main session): a PREVIEW copy of the texts for proofreading with real numbers — merges the three drafts, replaces
every {c.name} (a number only the closing knows) by «⟨name⟩» so that the filler of the records agent can fill everything
else from the two facts files. Writes tmp/r131m-texts-preview.json (overwritten on every call; never read by the closing).
Usage: r131m_texts_preview.py <tmp dir>"""
import json
import re
import sys
from pathlib import Path

T = Path(sys.argv[1])
d1 = json.loads((T / "r131m-texts-draft.json").read_text(encoding="utf-8"))
d2 = json.loads((T / "r131m-texts-draft-2.json").read_text(encoding="utf-8"))
d3 = json.loads((T / "r131m-texts-draft-3.json").read_text(encoding="utf-8"))
out = {"review16": d1["review16"], "ra32_4": d1["ra32_4"], "journal": d2["journal"], "checkpoint_notes": d2["checkpoint_notes"],
       "journal_noitem": d3["journal_noitem"], "checkpoint_notes_noitem": d3["checkpoint_notes_noitem"]}
C = re.compile(r"\{c\.([A-Za-z_][A-Za-z0-9_]*)\}")
text = C.sub(lambda m: "⟨" + m.group(1) + "⟩", json.dumps(out, ensure_ascii=False, indent=1))
(T / "r131m-texts-preview.json").write_text(text + "\n", encoding="utf-8", newline="\n")
print(f"preview written: {len(C.findall(json.dumps(out, ensure_ascii=False)))} closing placeholders shown as ⟨name⟩")

"""Run 127 (main session, read-only): prints the sheet texts of the page run (the two amendments of fields 8 and 11 and the subject of the
sheet commit) for a last reading before the lock — by script, never cut -c.
Usage: r127m_printtexts.py <W>"""
import json
import re
import sys
from pathlib import Path

W = Path(sys.argv[1])
page = json.loads((W / "tmp" / "r127-page" / "texts.json").read_text(encoding="utf-8"))
for key in ("field8", "field11"):
    print(f"=== {key} ({len(page[key])} chars)")
    print(page[key])
    print("   placeholders:", sorted(set(re.findall(r"\{([A-Z_]+)\}", page[key]))))
print("=== subjects.sheet:", page["subjects"]["sheet"])
texts = json.loads((W / "tmp" / "r127-texts.json").read_text(encoding="utf-8"))
for key in ("field5", "field10", "field11_note", "field13", "field14", "field15", "row7_old", "row7_new", "hd_insert", "hd_plan_old", "hd_plan_new",
            "vk_plan_old_head", "vk_plan_new_head", "ketiep_tail", "cp_auto_old", "cp_auto_new", "cp_beg1_old", "cp_beg1_new", "cp_beg2_old",
            "cp_beg2_new", "san_head_new", "luottruoc_repairs_intro", "luottruoc_limits"):
    print(f"=== {key} ({len(texts[key])} chars)")
    print(texts[key])

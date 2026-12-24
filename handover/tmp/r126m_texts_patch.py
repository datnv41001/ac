"""Run 126 (main session): small wording patch of the texts file (the document check counts DISTINCT names: «tên khác nhau»).
Idempotent. Usage: r126m_texts_patch.py <texts.json>"""
import json
import sys
from pathlib import Path

path = Path(sys.argv[1])
raw = path.read_text(encoding="utf-8")
NEW = raw.replace("{NAMES} tên trong dấu nháy đơn", "{NAMES} tên khác nhau trong dấu nháy đơn").replace("{NAMES} tên đối chiếu", "{NAMES} tên khác nhau đối chiếu")
data = json.loads(NEW)
assert set(data) == {"_note", "journal", "field5", "field10", "field13", "field14", "field15", "row7_old", "row7_new", "hd_insert_after", "hd_insert", "hd_plan_old",
                     "hd_plan_new", "vk_plan_old_head", "vk_plan_new_head", "ketiep_tail", "cp_prio_new", "cp_run126", "cp_lich_old_head", "cp_lich_new_head",
                     "cp_auto_old", "cp_auto_new", "cp_beg1_old", "cp_beg1_new", "cp_beg2_old", "cp_beg2_new", "luottruoc_head", "luottruoc_repairs_intro",
                     "luottruoc_history", "luottruoc_limits"}, sorted(data)
for key, value in data.items():
    if key != "_note":
        assert "|" not in value or key in ("journal", "row7_old", "row7_new"), key  # no table pipe inside a text
if NEW != raw:
    path.write_text(NEW, encoding="utf-8", newline="\n")
    print("texts patched:", NEW.count("tên khác nhau"), "spans say «tên khác nhau»")
else:
    print("texts already patched")

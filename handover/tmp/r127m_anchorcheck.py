"""Run 127 (main session): checks the anchors of tmp/r127-texts.json and tmp/r127-page/texts.json against the real ledger at 38ab5ce (read-only):
the JSON parses; every «*_old», «*_after» span occurs exactly once in the ledger (in the row it names); the amendment is not there yet;
every placeholder of the records texts is a known one. Prints what it measured.
Usage: r127m_anchorcheck.py <repo> <W>"""
import json
import re
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
led = (repo / "docs" / "AMC-AUTO-DEV-LEDGER.md").read_bytes().decode("utf-8").replace("\r\n", "\n")
rows = led.split("\n")
T = json.loads((W / "tmp" / "r127-texts.json").read_text(encoding="utf-8"))
S = json.loads((W / "tmp" / "r127-page" / "texts.json").read_text(encoding="utf-8"))
KNOWN = {"LOCKDAY", "LOCK", "AT", "WDAY", "RUN", "NEXT", "CODE", "CODEFULL", "SHEET", "PREV", "NAMES", "STATEMENTS", "FLOORTXT", "FLOOR0", "FLOOR1",
         "FLOOR2", "FLOOR3", "FPCOUNT", "READ", "NEXT_R32", "EN", "STATUS", "PREVRUN", "ORDW", "JRED", "JGREEN", "SCREENS", "SUITEAT", "NOTESEG"}
WHERE = {"row7_old": "| AD-59 | ", "hd_insert_after": "| Hạng mục đang làm |", "hd_plan_old": "| Hạng mục đang làm |", "vk_plan_old_head": "| Việc kế |",
         "cp_prio_new": None, "cp_lich_old_head": "**Checkpoint cho lượt kế", "cp_auto_old": "**Checkpoint cho lượt kế", "cp_beg1_old": "**Checkpoint cho lượt kế",
         "cp_beg2_old": "**Checkpoint cho lượt kế"}


def row(prefix):
    hits = [r for r in rows if r.startswith(prefix)]
    assert len(hits) == 1, (prefix, len(hits))
    return hits[0]


sheet = led[led.index("### AD-59 · "):]
sheet = sheet[:sheet.index("\n### ") if "\n### " in sheet else len(sheet)]
FIELDS = {re.match(r"^\| (\d+)\. ", r).group(1): r for r in sheet.split("\n") if re.match(r"^\| \d+\. ", r)}
WHERE.update({"field5": "5", "field10": "10", "field11_note": "11", "field13": "13", "field14": "14", "field15": "15"})
bad = 0
for key, text in T.items():
    if key == "_note":
        continue
    used = set(re.findall(r"\{([A-Z0-9]+)\}", text))
    unknown = used - KNOWN
    if unknown:
        print("UNKNOWN PLACEHOLDER", key, sorted(unknown))
        bad += 1
    if key.endswith("_old") or key.endswith("_after"):
        where = WHERE[key]
        line = FIELDS[where] if where in FIELDS else (row(where) if where else led)
        n = line.count(text)
        print(f"{'ok  ' if n == 1 else 'BAD '} | {key} | {n} occurrence(s) | {text[:70]}…")
        bad += n != 1
    if key.endswith("_new") or key in ("hd_insert", "cp_run127", "san_head_new", "luottruoc_head", "luottruoc_repairs_intro", "luottruoc_history", "luottruoc_limits"):
        probe = text[:40]
        n = led.count(probe)
        if n and key not in ("luottruoc_history",):
            print(f"BAD  | {key} | its head stands {n} time(s) in the ledger already: {probe}")
            bad += 1
for key in ("field8", "field11"):
    assert "Bổ sung ở lượt 127" not in FIELDS["8"] + FIELDS["11"], "the amendment of run 127 is already in the sheet"
print("field 8 ends with:", FIELDS["8"].rstrip()[-75:])
print("field 11 ends with:", FIELDS["11"].rstrip()[-95:])
print("field 10 ends with:", FIELDS["10"].rstrip()[-105:])
print("Sàn test head:", row("| Sàn test |")[:150])
print("ANALOGUE of the sheet texts ok; subjects:", sorted(S["subjects"]))
print("anchor check:", "ok" if not bad else f"{bad} problem(s)")
sys.exit(1 if bad else 0)

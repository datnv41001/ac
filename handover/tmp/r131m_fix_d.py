"""Run 131 (main session): fourth repair after the own rehearsal (green-item attempt 4, 16:04:37): the guard had passed
(GUARD 131 129 2 45 0 0 62 26) and r131_messages.py then stopped on the facts key «item» — r131.py wrote that key twice (the
item code, then the measurements of the item), and the three readers of the file (messages, spot check, evidence) had been
written against three different imagined shapes.
  r131.py      the item code moves to «item_code»; «item» becomes ONE superset: the nested shapes (sqlite, lab, mutations with
               controls_total, floor) AND the flat keys the messages tool reads (kills, total_mut, controls_green, floor_*,
               sqlite_passed/skipped, lab_passed, lab_seconds, default_seconds); the «lesson» string no longer claims the run
               teaches nothing.
  r131_messages.py  reads item_code; its body says plainly that the records agent stopped in its rehearsal (usage limit) and the
               main session read, repaired and rehearsed the tools; the records agent's usage line says the same.
Usage: r131m_fix_d.py <tmp dir>"""
import ast
import sys
from pathlib import Path

T = Path(sys.argv[1])
p = T / "r131.py"
text = p.read_text(encoding="utf-8")
EDITS = [
    ('FACTS = {"run": RUN, "label": LABEL, "item": ITEM, "at": AT,', 'FACTS = {"run": RUN, "label": LABEL, "item_code": ITEM, "at": AT,'),
    ('         "item": ({"sqlite": [SV_P, SV_S], "sqlite_seconds": SVSEC, "lab": [LV_P], "mutations": {"killed": KILLED, "total": TOTALM, "controls_green": GREEN,\n',
     '         "item": ({"sqlite": [SV_P, SV_S], "sqlite_passed": SV_P, "sqlite_skipped": SV_S, "sqlite_seconds": SVSEC, "lab": [LV_P], "lab_passed": LV_P, "lab_seconds": LVSEC.replace(".", ","),\n'
     '                   "kills": KILLED, "total_mut": TOTALM, "controls_green": GREEN, "floor_collected": FLOOR[0], "floor_passed": FLOOR[1], "floor_skipped": FLOOR[2], "floor_failed": 0,\n'
     '                   "floor_subtests": FLOOR[3], "floor_delta": DELTA, "default_seconds": A["seconds"].replace(".", ","),\n'
     '                   "mutations": {"killed": KILLED, "total": TOTALM, "controls_green": GREEN, "controls_total": TOTALC,\n'),
    ('"lesson": "không bài học (lượt này không dạy điều nào mà các lượt 99, 121, 123 và 125 chưa ghi)"', '"lesson": "không có dòng bài học mới ở lượt này"'),
]
for n, (old, new) in enumerate(EDITS, 1):
    assert text.count(old) == 1, (n, text.count(old), old[:70])
    text = text.replace(old, new)
ast.parse(text)
p.write_text(text, encoding="utf-8", newline="\n")

p = T / "r131_messages.py"
text = p.read_text(encoding="utf-8")
EDITS = [
    ('assert F["run"] == 131 and F["item"] == "AD-61", (F["run"], F["item"])', 'assert F["run"] == 131 and F["item_code"] == "AD-61", (F["run"], F["item_code"])'),
    ('The closing script and the lock-phase scripts were written by a records agent on scratch clones and rehearsed there (both shapes, dry runs, guard, seeded spot checks); ',
     'The closing script and the lock-phase scripts were started by a records agent on scratch clones; it stopped in its rehearsal on 18/12/2026 at 13:37 (usage limit of the model). '),
    ('the main session read every tool line by line before the real repository was touched. "',
     'The main session then read every tool in full, repaired what its own rehearsal on a scratch clone showed (anchors against the real ledger, the mutation-log lines, the order of the matrix write, the facts keys, wording), '
     'and rehearsed both shapes, the red paths, the guard and the seeded spot checks before the real repository was touched. "'),
    ("{F['agents']['records']['requests']} lần gọi. \"",
     "{F['agents']['records']['requests']} lần gọi (tác tử này dừng giữa tập dượt vì hết hạn mức dùng của mô hình; phiên chính hoàn tất việc đọc, vá và tập dượt lại). \""),
    ("(no lesson: the run teaches nothing the runs 99, 121, 123 and 125 have not recorded)", "(no lesson line in this run)"),
]
for n, (old, new) in enumerate(EDITS, 1):
    assert text.count(old) == 1, (n, text.count(old), old[:70])
    text = text.replace(old, new)
ast.parse(text)
p.write_text(text, encoding="utf-8", newline="\n")
print("r131.py (facts superset, item_code, lesson) and r131_messages.py (5 repairs) written")

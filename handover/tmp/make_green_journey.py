"""Build the committed journey test from the RED copy: three viewports, per-viewport reads, updated docstring.

Usage: make_green_journey.py <RED copy> <destination>
Every replacement must match exactly once; the script refuses to write otherwise.
"""

import sys
from pathlib import Path

source, target = Path(sys.argv[1]), Path(sys.argv[2])
with open(source, encoding="utf-8", newline="") as handle:
    text = handle.read().replace("\r\n", "\n")

REPLACEMENTS = [
    (
        "the approved one. The recipient's page after a reload is the remaining step of AD-02.\n\"\"\"",
        "the approved one. The record also names the approved plan revision the document was produced from, so the\n"
        "customer reads its objective and horizon. The recipient opens it in the browser by keyboard at three viewports,\n"
        "before and after a reload.\n\"\"\"",
    ),
    (
        "    reads, errors = {}, []\n",
        "    stages = (\"opened\", \"reloaded\")\n    reads, errors = {}, []\n",
    ),
    (
        "        for width in (1440, 390):\n            touch = width == 390\n"
        "            page = browser.new_page(viewport={\"width\": width, \"height\": 844 if touch else 900}, is_mobile=touch, has_touch=touch,\n",
        "        for width in (1440, 820, 390):\n            touch = width != 1440\n"
        "            page = browser.new_page(viewport={\"width\": width, \"height\": {1440: 900, 820: 1180, 390: 844}[width]}, is_mobile=width == 390, has_touch=touch,\n",
    ),
    (
        "                reads[stage] = \" \".join(pane.inner_text().split())\n",
        "                reads[(width, stage)] = \" \".join(pane.inner_text().split())\n",
    ),
    (
        "    assert set(reads) == {\"opened\", \"reloaded\"} and all(text not in reads[\"reloaded\"] for text in staff_text)\n"
        "    # After the reload the customer still reads which approved plan this document belongs to.\n"
        "    assert active[\"objective\"] in reads[\"reloaded\"] and f\"{active['duration_days']} ngày\" in reads[\"reloaded\"] and pending[\"duration_days\"] != active[\"duration_days\"]\n",
        "    assert set(reads) == {(width, stage) for width in (1440, 820, 390) for stage in stages}\n"
        "    assert all(text not in read for read in reads.values() for text in staff_text)\n"
        "    # At every viewport the customer reads which approved plan revision this document belongs to: its objective,\n"
        "    # the horizon of revision 1 and its digest, never the pending 21-day revision's horizon.\n"
        "    for read in reads.values():\n"
        "        assert active[\"objective\"] in read and \"Bản gốc 1 · 14 ngày\" in read and \"21 ngày\" not in read, read[-400:]\n"
        "        assert active[\"digest\"] in read and active[\"target_outcome\"] in read\n",
    ),
]
for old, new in REPLACEMENTS:
    assert text.count(old) == 1, old[:70]
    text = text.replace(old, new)
assert "reads[\"reloaded\"]" not in text and "reads[stage]" not in text
with open(target, "w", encoding="utf-8", newline="\n") as handle:
    handle.write(text)
print("written", target, "lines:", text.count("\n"))

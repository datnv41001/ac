"""Run 131 (main session, post-release): third repair of tmp/r131_spotcheck.py — its seeded controls must bite. On the real
workspace 4 of 11 seeds turned NO check red (tmp/r131m-spotcheck-seed-{2,5,11,12}.out):
  - seeds 2 and 11 changed the LEDGER although the review heading and the «Phạm vi» line stand in the ARCHIVE (no fault planted);
  - seeds 5 and 12 (and the like) change rows that the checks read from the constants computed BEFORE the seed (the original
    document), so the seeded text was never read.
Now the seeded texts replace the sources (led, arc, LED_LINES, ARC_LINES) and every row constant is read again from the seeded
lines (an empty string when the seed removed the row), so each check reads the seeded document. The «plantable» judgement
still runs on the originals, and seed 7 still puts the original mutation log back at exit.
Usage: r131m_fix_spotcheck3.py <tmp dir>"""
import ast
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "r131_spotcheck.py"
t = path.read_text(encoding="utf-8")
EDITS = [
    (r'''    2: lambda l, a: ("\n".join(r for r in l.split("\n") if not r.startswith(REVIEW_ANCHOR)), a),''',
     r'''    2: lambda l, a: (l, "\n".join(r for r in a.split("\n") if not r.startswith(REVIEW_ANCHOR))),  # the review heading stands in the ARCHIVE'''),
    (r'''    11: lambda l, a: ("\n".join(r.replace(SCOPE_ANCHOR + " ", "", 1) if r.startswith("Phạm vi:") and SCOPE_ANCHOR in r else r for r in l.split("\n")), a),''',
     r'''    11: lambda l, a: (l, "\n".join(r.replace(SCOPE_ANCHOR + " ", "", 1) if r.startswith("Phạm vi:") and SCOPE_ANCHOR in r else r for r in a.split("\n"))),  # the «Phạm vi» line stands in the ARCHIVE'''),
    ('''        led, arc = MUTATIONS[SEED](led, arc)  # once
    led_lines, arc_lines = led.split("\\n"), arc.split("\\n")
else:
''',
     '''        led, arc = MUTATIONS[SEED](led, arc)  # once
    led_lines, arc_lines = led.split("\\n"), arc.split("\\n")
    # the seeded texts replace the SOURCES: every check below reads the seeded document, and the row constants are read again
    # from the seeded lines (an empty string when the seed removed the row), never from the original text
    led, arc = "\\n".join(led_lines), "\\n".join(arc_lines)
    LED_LINES, ARC_LINES = led_lines, arc_lines
    _first = lambda lines, prefix: next((r for r in lines if r.startswith(prefix)), "")  # noqa: E731
    COUNTER_LINE, RA32_NOTE_LINE, FLOOR_LINE, MS_LINE, CP_LINE, KE_LINE, VK_LINE = (
        _first(led_lines, p) for p in ("| Lượt đã lấy khóa, tính dồn |", "| Lượt có tiến triển từ lần rà 32 gần nhất |", "| Sàn test |", "| Milestone |",
                                       "**Checkpoint cho lượt kế", "| Kế tiếp |", "| Việc kế |"))
else:
'''),
]
for n, (old, new) in enumerate(EDITS, 1):
    assert t.count(old) == 1, (n, t.count(old), old[:90])
    t = t.replace(old, new)
ast.parse(t)
path.write_text(t, encoding="utf-8", newline="\n")
print(f"spot check: seeds 2 and 11 plant in the archive; the seeded texts replace the sources; {len(t.splitlines())} lines")

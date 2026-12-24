"""Run 118: two seeds of the spot check did not work in the rehearsal of the main session.
- seed 4 planted its fault with the time of the NEW floor head, but the «Trước đó» link names the OLD head (the head of the ledger
  of the previous commit); the time is now read from that ledger.
- seed 5 doubles the skip clause of field 11 and no check counted it; a check now requires the clause to stand once.
Usage: r118_patch11.py <path of tmp/r118_spotcheck.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
PAIRS = [
    ("MUTATIONS = {\n",
     'OLDHEAD = re.search(r"Mặc định \\(SQLite\\): chạy lại ở lượt (\\d\\d:\\d\\d) ngày (\\d\\d/\\d\\d/\\d{4}) trên cây sạch `[0-9a-f]{7}`", git("show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md"))  # the head the «Trước đó» link must name\n'
     'assert OLDHEAD, "the ledger of the previous commit has no floor head"\n'
     "MUTATIONS = {\n"),
    ("""    4: lambda led, arc: (led.replace(f". Trước đó, lượt {facts['default']['suite_at']} ngày {facts['default']['suite_day']} trên cây sạch `802bb3b`", f". Lượt {facts['default']['suite_at']} ngày {facts['default']['suite_day']} trên cây sạch `802bb3b`", 1), arc),""",
     """    4: lambda led, arc: (led.replace(f". Trước đó, lượt {OLDHEAD.group(1)} ngày {OLDHEAD.group(2)} trên cây sạch `802bb3b`", f". Lượt {OLDHEAD.group(1)} ngày {OLDHEAD.group(2)} trên cây sạch `802bb3b`", 1), arc),"""),
    ("""        assert f". Trước đó, lượt {facts['default']['suite_at']} ngày {facts['default']['suite_day']} trên cây sạch `802bb3b`" in led, "the seed-4 fault is not plantable on this ledger\"""",
     """        assert f". Trước đó, lượt {OLDHEAD.group(1)} ngày {OLDHEAD.group(2)} trên cây sạch `802bb3b`" in led, "the seed-4 fault is not plantable on this ledger\""""),
    ('''check(f"repairs of the read of run 118:''',
     '''check("the skip clause of field 11 stands once in the ledger (seed 5 doubles it)", led.count("số bỏ qua tăng bốn vì bốn phép thử mới chỉ chạy trên lab") == 1)
check(f"repairs of the read of run 118:'''),
]
for old, new in PAIRS:
    assert text.count(old) == 1, (text.count(old), old[:70])
    text = text.replace(old, new)
compile(text, str(path), "exec")
path.write_bytes(text.encode("utf-8"))
print(f"spot check patched: {len(PAIRS)} replacements (seed 4 plantable, seed 5 caught)")

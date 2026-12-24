"""Run 120 (main session): the RED log that part A copies into logs/ gets a first line in the shape of the other run logs:
which tree it ran on (the code clone at its HEAD with ONLY the final journey file; the page and the server are the committed
ones, i.e. the OLD page), what was run, and when (the log's own modification time minus the seconds pytest measured: an
approximation, said so in the line). The pytest body stays byte-identical to the log of the red run.
Usage: r120m_redheader.py <red log of the run on the code clone> <code clone> <out>"""
import re
import subprocess
import sys
import time
from pathlib import Path

src, clone, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
raw = src.read_bytes()
assert not out.exists(), out
text = raw.decode("utf-8")
assert not text.startswith("tree "), "the log already has a first line"
SECONDS = re.search(r"1 failed, 2 deselected in ([\d.]+)s", text)
assert SECONDS, "the red verdict line is missing"
EOL = b"\r\n" if b"\r\n" in raw else b"\n"  # pytest's stdout on Windows carries CRLF: the first line takes the same ending
assert raw.count(b"\n") == raw.count(b"\r\n") or b"\r\n" not in raw, "mixed line endings"
head = subprocess.run(["git", "-C", str(clone), "rev-parse", "--short", "HEAD"], capture_output=True, encoding="utf-8", check=True).stdout.strip()
assert head == "24b7299", head  # the base of the red run (the clone holds the new page files again since then: they were put back after the red run)
start = src.stat().st_mtime - float(SECONDS.group(1))
first = (f"tree {head}+tests/browser_billing.py (the FINAL journey file only, uncommitted on the code clone; the page and the server are the committed ones, "
         f"i.e. the OLD page) | browser journey tests/browser_billing.py, the third journey alone (the two existing journeys deselected), on the OLD page, "
         f"AMC_TEST_PG unset, started about {time.strftime('%H:%M:%S', time.localtime(start))} on {time.strftime('%Y-%m-%d', time.localtime(start))} "
         f"(the log's modification time minus the {SECONDS.group(1)} s pytest measured)")
out.write_bytes(first.encode("utf-8") + EOL + raw)
check = out.read_bytes()
assert check[len(first.encode("utf-8")) + len(EOL):] == raw, "the body must stay byte-identical"
print(first.strip()[:260])
print(f"written {out.name}: {len(raw)} body bytes kept, {check.count(bytes([10]))} lines")

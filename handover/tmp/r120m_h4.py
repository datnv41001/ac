"""Run 120 (main session): the page gets the heading «Ghi một dòng tín dụng» above the credit form on the code clone — the
sheet (field 8, amended by this run) names the form so, and three closing tools look for the words in the page. A byte edit
that keeps the CRLF line endings of the working copy (no lone LF may appear). Refuses to run twice.
Usage: r120m_h4.py <code clone>"""
import sys
from pathlib import Path

clone = Path(sys.argv[1])
path = clone / "app" / "static" / "billing-desk.js"
raw = path.read_bytes()
OLD = b"    const local=node(parent,'form',null,'billing-credit');"
HEAD = "    node(parent,'h4','Ghi một dòng tín dụng');".encode("utf-8")
assert raw.count(OLD) == 1, raw.count(OLD)
assert HEAD not in raw, "the heading is already there"
assert raw.count(b"\n") == raw.count(b"\r\n"), "the file is CRLF only before the edit"
new = raw.replace(OLD, HEAD + b"\r\n" + OLD)
assert new.count(b"\n") == new.count(b"\r\n") == raw.count(b"\r\n") + 1, (new.count(b"\r\n"), raw.count(b"\r\n"))
assert new.replace(HEAD + b"\r\n", b"") == raw
path.write_bytes(new)
print(f"heading added above the credit form: {len(new) - len(raw)} bytes, lines {raw.count(b'\r\n')} -> {new.count(b'\r\n')}, CRLF only")

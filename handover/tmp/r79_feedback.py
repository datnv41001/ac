"""Run 79: the index line of the new feedback memory goes right after the last AMC feedback entry of the index. The needles live in
this file because they hold Vietnamese letters.
Usage: r79_feedback.py <index file> <feedback file> [--write]"""
import sys
from pathlib import Path

index_path, feedback_path = Path(sys.argv[1]), Path(sys.argv[2])
WRITE = "--write" in sys.argv
raw = index_path.read_bytes()
assert b"\r" not in raw
feedback = feedback_path.read_bytes()
assert b"\r" not in feedback and feedback.startswith(b"---\nname: amc-ordering-clock-and-rollback-expiry\n") and feedback.rstrip(b"\n").endswith(b"]].")
lines = raw.decode("utf-8").split("\n")
AFTER = "- [AMC new tables: SQLite vs PostgreSQL]("
at = [n for n, line in enumerate(lines) if line.startswith(AFTER)]
assert len(at) == 1 and not any("amc-ordering-clock-and-rollback-expiry" in line for line in lines), at
NEW = ("- [AMC ordering under a coarse clock; expired objects after rollback](feedback/amc-ordering-clock-and-rollback-expiry.md) — run 79 (closing AD-56): "
       "`order_by(stamp, random id)` swaps neighbours when `utcnow()` moves in steps of milliseconds — stamp each row after the newest of its scope and pin clock and ids in the test; "
       "after `rollback()` ORM objects are expired and the new transaction lost its proof (500 on PostgreSQL) — keep values in locals, read the answer before commit, inject the rival through a patched clock; "
       "constant pinned ids meet rows left in the lab; re-run the item's own journey before closing; lessons only through `c.lesson` before the release; keep the «Trước đó» chain of «Sàn test»")
lines = lines[:at[0] + 1] + [NEW] + lines[at[0] + 1:]
text = "\n".join(lines)
assert text.count("amc-ordering-clock-and-rollback-expiry") == 1 and text.count("«state»") == 1 and not any(line.endswith("  ") for line in lines)
if WRITE:
    index_path.write_bytes(text.encode("utf-8"))
print(f"{'written' if WRITE else 'dry'} | index {len(raw)} -> {len(text.encode('utf-8'))} bytes, {len(raw.split(b'\n'))} -> {len(lines)} lines | new line after line {at[0] + 1}, {len(NEW)} chars")
print(NEW)

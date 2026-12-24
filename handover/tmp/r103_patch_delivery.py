"""Run 103 (AD-54): the root fix. An entry of a review gets a stamp later than every entry the review already has, so two
events written inside one step of a coarse clock no longer depend on their random ids for their order. On PostgreSQL two writers
of one review take its advisory lock (seed 54054, key «review_entries:<id>») before they read the newest entry.
The file keeps its CRLF line endings. Every substitution is counted.
Usage: r103_patch_delivery.py <app/delivery.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
raw = path.read_bytes().decode("utf-8")
assert raw.count("\r\n") == raw.count("\n") and "advisory_xact_lock(hashtextextended(:review" not in raw
text = raw.replace("\r\n", "\n")


def sub(old, new):
    global text
    assert text.count(old) == 1, (text.count(old), old[:70])
    text = text.replace(old, new)


sub("from datetime import timezone\n", "from datetime import timedelta, timezone\n")
sub("def append(db, review, actor, kind, note, key):\n"
    "    db.add(ReviewEntry(tenant_id=review.tenant_id, review_id=review.id, digest=review.digest, actor_id=actor, kind=kind, note=note, request_key=key))\n"
    "    db.flush()\n",
    "def next_entry_stamp(db, review):\n"
    '    """Later than every entry the review already has. A clock that moves in steps of about 15 ms gives two events of one\n'
    "    review the same stamp, and their random ids then put them in any order. On PostgreSQL two writers of one review take its\n"
    '    advisory lock first, so the second reads the entry the first wrote."""\n'
    '    if db.get_bind().dialect.name == "postgresql":\n'
    '        db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:review,54054))"), {"review": "review_entries:" + review.id})\n'
    "    newest = db.scalar(select(ReviewEntry.created_at).where(ReviewEntry.review_id == review.id).order_by(ReviewEntry.created_at.desc(), ReviewEntry.id).limit(1))\n"
    "    now = utcnow()\n"
    "    return max(now, as_utc(newest) + timedelta(microseconds=1)) if newest is not None else now\n"
    "\n"
    "\n"
    "def append(db, review, actor, kind, note, key):\n"
    "    db.add(ReviewEntry(tenant_id=review.tenant_id, review_id=review.id, digest=review.digest, actor_id=actor, kind=kind, note=note, request_key=key,\n"
    "                       created_at=next_entry_stamp(db, review)))\n"
    "    db.flush()\n")
compile(text, str(path), "exec")
path.write_bytes(text.replace("\n", "\r\n").encode("utf-8"))
print("delivery patched; CRLF kept;", text.count("\n"), "lines")

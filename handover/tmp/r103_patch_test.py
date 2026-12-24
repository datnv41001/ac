"""Run 103 (AD-54): a deterministic regression test for the order of review events that share one clock tick.
The clock is frozen and the ids of the entries descend, so the old code (stamp = clock, tie broken by the random id) puts the
events in the wrong order every time; the fixed code stamps each entry after the newest one of its review.
The file keeps its CRLF line endings. Every substitution is counted.
Usage: r103_patch_test.py <tests/test_review_lifecycle.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
raw = path.read_bytes().decode("utf-8")
assert "\r\n" in raw and raw.count("\r\n") == raw.count("\n"), (raw.count("\r\n"), raw.count("\n"))
text = raw.replace("\r\n", "\n")


def sub(old, new):
    global text
    assert text.count(old) == 1, (text.count(old), old[:70])
    text = text.replace(old, new)


sub("from hashlib import sha256\n", "from hashlib import sha256\nfrom itertools import count\n")
text = text.rstrip("\n") + "\n" + '''

def test_history_keeps_the_order_of_events_that_share_one_clock_tick(api, delivery, monkeypatch):
    # A clock that moves in steps (15,6 ms on Windows) gives two events of one review the same stamp, and the random id
    # then puts them in any order. The clock is frozen and the ids descend, so the old order is wrong every time.
    owner, base, ((alice, _), (bob, _)), editor, reviewer, viewer, path, share, grant = delivery
    v1 = share()
    assert grant(viewer, can_decide=False).status_code == 200
    from app import delivery as module
    from app.delivery_models import ReviewEntry

    frozen = utcnow()
    monkeypatch.setattr(module, "utcnow", lambda: frozen)
    monkeypatch.setattr(ReviewEntry.__table__.c.created_at.default, "arg", lambda: frozen)
    ids = ("00000000-0000-0000-0000-%012d" % n for n in count(10**6, -1))
    monkeypatch.setattr(ReviewEntry.__table__.c.id.default, "arg", lambda: next(ids))
    assert event(api, base, viewer, v1, "comment", note="first").status_code == 200
    assert event(api, base, viewer, v1, "comment", note="second").status_code == 200
    result = event(api, base, alice, v1, "approved", request_key=uuid4().hex)
    assert result.status_code == 200
    history = result.json()["history"]
    assert [(e["kind"], e["note"]) for e in history] == [("comment", "first"), ("comment", "second"), ("approved", "")], history
    stamps = [e["at"] for e in history]
    assert stamps == sorted(stamps) and len(set(stamps)) == len(stamps), stamps
'''
compile(text, str(path), "exec")
path.write_bytes(text.replace("\n", "\r\n").encode("utf-8"))
print("test file patched; CRLF kept;", text.count("\n"), "lines")

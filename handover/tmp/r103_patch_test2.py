"""Run 103 (AD-54): the first red run stopped on the test itself: SQLAlchemy hands the execution context to a column default,
so the two lambdas of the regression test take one argument. Evidence about the test, not about the code.
Usage: r103_patch_test2.py <tests/test_review_lifecycle.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
raw = path.read_bytes().decode("utf-8")
assert raw.count("\r\n") == raw.count("\n")


def sub(old, new):
    global raw
    assert raw.count(old) == 1, (raw.count(old), old[:70])
    raw = raw.replace(old, new)


sub('monkeypatch.setattr(ReviewEntry.__table__.c.created_at.default, "arg", lambda: frozen)',
    'monkeypatch.setattr(ReviewEntry.__table__.c.created_at.default, "arg", lambda context: frozen)')
sub('monkeypatch.setattr(ReviewEntry.__table__.c.id.default, "arg", lambda: next(ids))',
    'monkeypatch.setattr(ReviewEntry.__table__.c.id.default, "arg", lambda context: next(ids))')
compile(raw.replace("\r\n", "\n"), str(path), "exec")
path.write_bytes(raw.encode("utf-8"))
print("test file patched: the two default lambdas take the context")

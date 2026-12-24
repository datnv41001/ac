"""Track live pool checkouts in the debug record (r64)."""
import sys
from pathlib import Path
path = Path(sys.argv[1]); text = path.read_text(encoding="utf-8")
def swap(old, new):
    global text
    assert text.count(old) == 1, old
    text = text.replace(old, new)
swap("import pytest  # noqa: E402\nfrom sqlalchemy import text  # noqa: E402\n",
     "import pytest  # noqa: E402\nfrom sqlalchemy import event, text  # noqa: E402\n")
swap("original_now, original_active = state.now, state.active\nCHECKOUTS = {}\n",
     """original_now, original_active = state.now, state.active
LIVE, SEEN, OVERLAP = {}, set(), []


def watch(engine):
    if id(engine) in SEEN:
        return
    SEEN.add(id(engine))

    @event.listens_for(engine, "checkout")
    def out(dbapi, record, proxy):
        if LIVE:
            OVERLAP.append(len(LIVE) + 1)
        LIVE[id(dbapi)] = threading.get_ident()

    @event.listens_for(engine, "checkin")
    def back(dbapi, record):
        LIVE.pop(id(dbapi), None)
""")
swap('"pool_checked_out": getattr(db.get_bind().pool, "checkedout", lambda: None)(),',
     '"pool": type(db.get_bind().pool).__name__, "live": sorted((key, value) for key, value in LIVE.items()), "max_overlap": max(OVERLAP, default=1),')
swap('    connection = db.connection()\n', '    watch(db.get_bind())\n    connection = db.connection()\n')
path.write_text(text, encoding="utf-8", newline="\n"); print("patched")

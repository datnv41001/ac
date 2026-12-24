# r121m_patch4.py — run 121, main session, patch 4 of the records tools (applied once, marker file), after rehearsal 5.
#   r121_spotcheck.py — seed 6 glued a newline to a PREFIX of the journey row (a string that never occurs), so the fault was
#                       never applied while «plantable» said yes: 0 of 44 checks red. The seed now removes the whole line and
#                       the plantability test counts lines. The docstring names nine seeds.
#   r121_evidence.py   — the fingerprint check of the committed tree (patch 1 added it after the item commit) becomes an
#                       evidence copy too.
# Every anchor must occur the stated number of times; nothing else changes.
import pathlib, sys

T = pathlib.Path(__file__).resolve().parent
MARK = T / "r121m-patch4.done"
if MARK.exists():
    print("marker present: nothing done")
    sys.exit(0)


def patch(name, pairs):
    path = T / name
    text = path.read_bytes().decode("utf-8")
    for old, new, n in pairs:
        got = text.count(old)
        assert got == n, (name, got, n, old[:70])
        text = text.replace(old, new)
    path.write_bytes(text.encode("utf-8"))
    print("patched", name, len(pairs))


patch("r121_spotcheck.py", [
    ('    6: lambda led, arc: (led, arc.replace(JOURNEY_ROW + "\\n", "", 1)),  # the journey row removed from part B\n',
     '    6: lambda led, arc: (led, "\\n".join([line for line in arc.split("\\n") if not line.startswith(JOURNEY_ROW)])),  # the journey row (the whole line) removed from part B\n', 1),
    ('               "6": lambda: arc.count(JOURNEY_ROW) == 1,\n',
     '               "6": lambda: sum(1 for line in arc.split("\\n") if line.startswith(JOURNEY_ROW)) == 1,\n', 1),
    ("--seed=1 … 8:", "--seed=1 … 9:", 1),
])
patch("r121_evidence.py", [
    ('    "fingerprint-check-committed-121.txt": "AD-59g-fp-check-committed.out",\n',
     '    "fingerprint-check-committed-121.txt": "AD-59g-fp-check-committed.out", "fingerprint-check-committed-tree-121.txt": "AD-59g-fp-check-committed-tree.out",\n', 1),
])
MARK.write_text("patch 4 applied: seed 6 removes the whole line, nine seeds in the docstring, committed-tree fingerprint check as evidence\n", encoding="utf-8")
print("patch 4 applied")

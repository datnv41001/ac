"""Run 103: the small post-release tools of run 102 copied with counted substitutions (labels, receipt, hash flow).
The hash flow of a new evidence folder starts without a listing: every file is a new name.
Usage: r103_make_tools.py <tmp dir>"""
import sys
from pathlib import Path

T = Path(sys.argv[1])


def make(source, target, pairs):
    text = (T / source).read_bytes().decode("utf-8")
    assert chr(13) not in text
    for old, new in pairs:
        assert text.count(old) == 1, (source, old, text.count(old))
        text = text.replace(old, new)
    compile(text, target, "exec")
    (T / target).write_bytes(text.encode("utf-8"))
    print("written", target)


make("r102_labels.py", "r103_labels.py", [
    ('"""Run 102: extract', '"""Run 103: extract'),
    ("Usage: r102_labels.py", "Usage: r103_labels.py"),
    ("  # the day of the write in dd/mm/yyyy; the run crossed midnight", "  # the day of the write in dd/mm/yyyy"),
])
make("r102_receipt.py", "r103_receipt.py", [
    ('"""Run 102: slice the part of the close receipt that belongs to run 101 (the release text heading of this run), compare\n'
     'with the release log, and write close-receipt-102.txt.',
     '"""Run 103: the evidence folder of AD-54 is new, so the close receipt holds this run alone: compare it with the release log\n'
     '(its first `=== ` heading is this run) and write close-receipt-103.txt.'),
    ("Usage: r102_receipt.py <W>", "Usage: r103_receipt.py <W>"),
    ('E = W / "evidence" / "AD-60"', 'E = W / "evidence" / "AD-54"'),
    ('rel = (W / "logs" / "AD-60k-release.log")', 'rel = (W / "logs" / "AD-54a-release.log")'),
    ('(E / "close-receipt-102.txt")', '(E / "close-receipt-103.txt")'),
    ('print(f"run 102 receipt sliced', 'print(f"run 103 receipt: whole receipt'),
])
make("r102_hash_flow.py", "r103_hash_flow.py", [
    ('"""Run 102: add', '"""Run 103: add'),
    ("Usage: r102_hash_flow.py", "Usage: r103_hash_flow.py"),
    ('VERIFY = "hashes-verify-102.txt"', 'VERIFY = "hashes-verify-103.txt"'),
    ('listed = {line.partition(" *")[2] for line in (E / "tools-sha256.txt").read_text(encoding="utf-8").split("\\n") if line}',
     '# the folder of AD-54 is new: without a listing every file is a new name\n'
     'listing = E / "tools-sha256.txt"\n'
     'listed = {line.partition(" *")[2] for line in listing.read_text(encoding="utf-8").split("\\n") if line} if listing.exists() else set()'),
    ('(T / "r102-hash-names.txt")', '(T / "r103-hash-names.txt")'),
])

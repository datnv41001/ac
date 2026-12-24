"""Run 104: the small post-release tools copied from the run-103 copies with counted substitutions (labels, hash flow) and the
receipt tool written for a receipt file that may hold this run alone or several runs.
Usage: r104_make_tools.py <tmp dir>"""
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


make("r103_labels.py", "r104_labels.py", [
    ('"""Run 103: extract', '"""Run 104: extract'),
    ("Usage: r103_labels.py", "Usage: r104_labels.py"),
])
make("r103_hash_flow.py", "r104_hash_flow.py", [
    ('"""Run 103: add', '"""Run 104: add'),
    ("Usage: r103_hash_flow.py", "Usage: r104_hash_flow.py"),
    ('VERIFY = "hashes-verify-103.txt"', 'VERIFY = "hashes-verify-104.txt"'),
    ('(T / "r103-hash-names.txt")', '(T / "r104-hash-names.txt")'),
])
RECEIPT = '''"""Run 104: slice the part of the close receipt that belongs to this run (its release text heading), compare it with the release
log, and write close-receipt-104.txt. Usage: r104_receipt.py <W>"""
import sys
from pathlib import Path

W = Path(sys.argv[1])
E = W / "evidence" / "AD-54"
rec = (E / "close-receipt.txt").read_text(encoding="utf-8")
rel = (W / "logs" / "AD-54b-release.log").read_text(encoding="utf-8")
heading = next(line for line in rel.split("\\n") if line.startswith("=== "))  # the first heading of the log is this run
heads = [line for line in rec.split("\\n") if line.startswith("=== ")]
assert heads.count(heading) == 1, heads
i = rec.index(heading)
out = rec[i:].rstrip() + "\\n"
assert out.strip() == rel.strip(), (len(out), len(rel))
(E / "close-receipt-104.txt").write_text(out, encoding="utf-8")
print(f"run 104 receipt sliced at char {i} of {len(rec)}; {len(heads)} heading(s) in the receipt file; equals release log; {out.count(chr(10))} lines")
'''
compile(RECEIPT, "r104_receipt.py", "exec")
(T / "r104_receipt.py").write_bytes(RECEIPT.encode("utf-8"))
print("written r104_receipt.py")

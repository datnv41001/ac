"""Run 105: the receipt tool and the hash flow copied from the run-104 copies with counted substitutions.
Usage: r105_make_tools.py <tmp dir>"""
import sys
from pathlib import Path

T = Path(sys.argv[1])
text = (T / "r104_receipt.py").read_text(encoding="utf-8")
for old, new in (("Run 104: slice", "Run 105: slice"), ('E = W / "evidence" / "AD-54"', 'E = W / "evidence" / "AD-60"'), ("AD-54b-release.log", "AD-60l-release.log"),
                 ("close-receipt-104.txt", "close-receipt-105.txt"), ("run 104 receipt sliced", "run 105 receipt sliced"), ("Usage: r104_receipt.py", "Usage: r105_receipt.py")):
    assert text.count(old) >= 1, old
    print("receipt:", old[:40], "x", text.count(old))
    text = text.replace(old, new)
assert "AD-54" not in text and "104" not in text, "a name of run 104 is left"
assert not (T / "r105_receipt.py").exists()
(T / "r105_receipt.py").write_text(text, encoding="utf-8", newline="")
compile(text, "r105_receipt.py", "exec")

text = (T / "r104_hash_flow.py").read_text(encoding="utf-8")
for old, new, count in (("Run 104: add the evidence", "Run 105: add the evidence", 1), ("hashes-verify-102.txt", "hashes-verify-105.txt", 1),
                        ('VERIFY = "hashes-verify-104.txt"', 'VERIFY = "hashes-verify-105.txt"', 1), ("r104-hash-names.txt", "r105-hash-names.txt", 1),
                        ("Usage: r104_hash_flow.py", "Usage: r105_hash_flow.py", 1),
                        ("# the folder of AD-54 is new: without a listing every file is a new name",
                         "# the folder of AD-60 is shared by the runs of the item (its listing exists); a folder without a listing takes every file as a new name", 1)):
    assert text.count(old) == count, (old, text.count(old), count)
    text = text.replace(old, new)
assert "AD-54" not in text and "104" not in text, "a name of run 104 is left"
assert not (T / "r105_hash_flow.py").exists()
(T / "r105_hash_flow.py").write_text(text, encoding="utf-8", newline="")
compile(text, "r105_hash_flow.py", "exec")
print("made r105_receipt.py and r105_hash_flow.py")

"""Run 103: the hash flow of a new evidence folder creates the empty listing the hash tool reads before it writes one.
Every substitution is counted. Usage: r103_patch_tools.py <tmp dir>"""
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "r103_hash_flow.py"
text = path.read_bytes().decode("utf-8")
old = 'verify_listed = VERIFY in listed\n'
assert text.count(old) == 1, text.count(old)
text = text.replace(old, 'if not listing.exists():\n    listing.write_bytes(b"")  # the hash tool reads the listing before it writes one\nverify_listed = VERIFY in listed\n')
compile(text, str(path), "exec")
path.write_bytes(text.encode("utf-8"))
print("hash flow of run 103 patched")

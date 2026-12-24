"""The six shared closing tools are listed in the hash list but live only in tmp: compare each listing line with the file in tmp."""
import hashlib, sys
from pathlib import Path
evidence, tmp = Path(sys.argv[1]), Path(sys.argv[2])
bad = 0
for line in (evidence / "tools-sha256.txt").read_text(encoding="utf-8").splitlines():
    digest, name = line.split(" *")
    if not (evidence / name).exists():
        same = (tmp / name).exists() and hashlib.sha256((tmp / name).read_bytes()).hexdigest() == digest
        print(("same in tmp  " if same else "DIFFERENT    ") + name)
        bad += not same
print("shared tools differing:", bad)

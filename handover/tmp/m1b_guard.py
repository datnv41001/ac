"""Guards before committing the eighth run's documents.

Usage: m1b_guard.py <repo> <lock file> <tally log> <folded file>

Checks, without printing the token: protected ledger sections are byte-identical to HEAD; the archive only
gained lines; the token of the run lock appears in none of the changed files; counters agree with the tally.
"""

import re
import subprocess
import sys
from pathlib import Path

repo, lock, tally, folded = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=True, encoding="utf-8").stdout


LEDGER = "docs/AMC-AUTO-DEV-LEDGER.md"
ARCHIVE = "docs/AMC-AUTO-DEV-ARCHIVE.md"
changed = [line[3:].strip() for line in git("status", "--short").splitlines()]
assert sorted(changed) == sorted(["HANDOFF.md", "docs/AMC-ROADMAP.md", LEDGER, ARCHIVE]), changed


def sections(text):
    parts, name = {}, "preamble"
    for line in text.split("\n"):
        if line.startswith("## "):
            name = line
        parts.setdefault(name, []).append(line.rstrip("\r"))
    return parts


before = sections(git("show", f"HEAD:{LEDGER}"))
after = sections((repo / LEDGER).read_text(encoding="utf-8"))
assert list(before) == list(after), "section headings changed"
protected = [name for name in before if re.match(r"## (1|3|4|5|6|10)\. ", name)]
assert len(protected) == 6, protected
for name in protected:
    assert before[name] == after[name], f"protected section changed: {name}"
print("protected ledger sections identical to HEAD:", len(protected))
touched = [name for name in before if before[name] != after[name]]
print("sections changed:", [name[:40] for name in touched])

numstat = {parts[2]: parts[1] + "\t" + parts[0] for parts in (line.split("\t") for line in git("diff", "--numstat").splitlines())}  # removed, added
assert numstat[ARCHIVE].startswith("0\t"), numstat[ARCHIVE]  # the archive only gains lines
print("archive numstat (removed, added):", numstat[ARCHIVE].replace("\t", ", "))

found = re.search(r"token[=:\s\"']+([0-9a-f]{16,})", lock.read_text(encoding="utf-8", errors="replace"))
assert found, "no token in the lock file"
secret = found.group(1)
diff = git("diff")
for name in changed:
    assert secret not in (repo / name).read_text(encoding="utf-8"), f"token in {name}"
assert secret not in diff
assert not re.search(r"postgres(ql)?://[^\s:`]+:[^\s@`]+@|password\s*=\s*\S|amc_[a-z_]*:\S+@|HF_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,}", diff), "secret-like text in the diff"
print("token and secret scan of the diff: clean")

lines = [line for line in tally.read_text().split("\n") if line.strip()]
assert int(folded.read_text().strip()) == len(lines) == 5, (folded.read_text(), len(lines))
assert sum(" BLOCKED " in line for line in lines) == 1 and sum(" BUSY " in line for line in lines) == 4
zero = "\n".join(after[[name for name in after if name.startswith("## 0.")][0]])
for label, value in (("Lượt đã lấy khóa, tính dồn", 8), ("Trong đó có tiến triển", 8), ("Trong đó thất bại", 0),
                     ("Lượt BUSY hoặc BLOCKED: không có khóa", 5), ("Lượt có tiến triển từ review 8 gần nhất", 8),
                     ("Lượt có tiến triển từ lần rà 32 gần nhất", 8)):
    assert re.search(rf"\| {re.escape(label)}[^|]*\| (\d+) \|", zero).group(1) == str(value), label
print("ledger counters agree with the tally: 8 lock, 8 progressed, 0 failed, 5 without lock; folded", len(lines))

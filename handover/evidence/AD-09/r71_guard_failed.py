"""Guards before committing the documents of a run that HAD the lock but produced no verified result. `run_guard.py` accepts only
runs with progress (its counter check is `[productive, productive, 0, …]`), so it refuses a failed run by design; this file repeats
its checks one for one and takes the progressed and the failed counts as arguments instead of assuming progress. Nothing is
relaxed: the same files may change, the protected sections must be identical, the archive only gains lines, the token of the lock
and secret-like text must be absent from the diff, and the counters must equal the values given.

Usage: r71_guard_failed.py <repo> <lock file> <productive> <progressed> <failed> <without lock> <since review 8> <since review 32> <items> <done>
"""
import re
import subprocess
import sys
from pathlib import Path

repo, lock = Path(sys.argv[1]), Path(sys.argv[2])
productive, progressed, failed, no_lock, since_8, since_32, items, done = [int(value) for value in sys.argv[3:11]]
assert failed >= 1 and progressed + failed == productive, (productive, progressed, failed)
LEDGER, ARCHIVE, LESSONS = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LESSONS.md"
PACKAGES, MATRIX, ROADMAP = "docs/AMC-DECISION-PACKAGES.md", "docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md", "docs/AMC-ROADMAP.md"


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=True, encoding="utf-8").stdout


def sections(text):
    parts, name = {}, "preamble"
    for line in text.splitlines():
        if line.startswith("## "):
            name = line
        parts.setdefault(name, []).append(line)
    return parts


changed = [line[3:].strip() for line in git("status", "--short").splitlines()]
assert LEDGER in changed and ARCHIVE in changed and set(changed) <= {LEDGER, ARCHIVE, LESSONS, PACKAGES, MATRIX, ROADMAP}, changed
before, after = sections(git("show", f"HEAD:{LEDGER}")), sections((repo / LEDGER).read_text(encoding="utf-8"))
assert list(before) == list(after), "section headings changed"
protected = [name for name in before if re.match(r"## (1|3|4|5|6|10)\. ", name)]
assert len(protected) == 6, protected
for name in protected:
    assert before[name] == after[name], f"protected section changed: {name}"
print("protected ledger sections identical to HEAD:", len(protected))
print("sections changed:", [name[:34] for name in before if before[name] != after[name]])
numstat = {parts[2]: parts[1] + " removed, " + parts[0] + " added" for parts in (line.split("\t") for line in git("diff", "--numstat").splitlines())}
assert numstat[ARCHIVE].startswith("0 removed"), numstat[ARCHIVE]
print("archive numstat:", numstat[ARCHIVE])
found = re.search(r"token[=:\s\"']+([0-9a-f]{16,})", lock.read_text(encoding="utf-8", errors="replace"))
assert found, "no token in the lock file"
secret, diff = found.group(1), git("diff")
for name in changed:
    assert secret not in (repo / name).read_text(encoding="utf-8"), f"token in {name}"
assert secret not in diff
assert not re.search(r"postgres(ql)?://[^\s:`]+:[^\s@`]+@|password\s*=\s*\S|amc_[a-z_]*:\S+@|HF_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,}", diff), "secret-like text in the diff"
print("token and secret scan of the diff: clean")


def section(prefix):
    return "\n".join(after[[name for name in after if name.startswith(prefix)][0]])


labels = ("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại", "Lượt BUSY hoặc BLOCKED: không có khóa",
          "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")
values = [int(re.search(rf"\| {re.escape(label)}[^|]*\| (\d+) \|", section("## 0.")).group(1)) for label in labels]
assert values == [productive, progressed, failed, no_lock, since_8, since_32], (values, [productive, progressed, failed, no_lock, since_8, since_32])
rows = re.findall(r"^\| (AD-[0-9A-Z]+) \|.*\| (DONE|OPEN|IN_PROGRESS|BLOCKED-\w+|DROPPED) \|$", section("## 7."), flags=re.M)
assert len(rows) == len({code for code, _ in rows}) == items and sum(1 for _, state in rows if state == "DONE") == done, (len(rows), items, done)
summary = re.search(r"\| Hạng mục của vòng tự động \| (\d+) hạng mục[^|]*DONE (\d+), OPEN (\d+)", section("## 12."))
assert summary and (int(summary.group(1)), int(summary.group(2))) == (items, done), summary.group(0) if summary else None
print("counters", values, "| items", len(rows), "| DONE", done, "| a run with the lock and no verified result")

"""Guards before committing one run's documents — the copy of run_guard.py that knows the third counter.

Usage: r72_guard.py <repo> <lock file> <lock runs> <progressed> <failed> <without lock> <since review 8> <since review 32> <items> <done>
Checks, without printing the token: only the ledger and the archive changed; protected ledger sections are
identical to HEAD; the archive only gained lines; the token of the run lock appears in none of the changed files;
the counters and the item summary equal the given values.

run_guard.py was written when a run that had the lock always had a result, so it asserts that the third counter is zero. Run 71
was the first run that had the lock without a verified result, so that counter can be non-zero from then on. run_guard.py itself is
not edited in a run it would judge (rule of run 71); this copy takes the failed counter as an argument.
"""

import re
import subprocess
import sys
from pathlib import Path

repo, lock = Path(sys.argv[1]), Path(sys.argv[2])
lock_runs, progressed, failed, no_lock, since_8, since_32, items, done = [int(value) for value in sys.argv[3:11]]
LEDGER, ARCHIVE = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md"
LESSONS = "docs/AMC-AUTO-DEV-LESSONS.md"  # the lessons file may be new or changed since run 17
PACKAGES = "docs/AMC-DECISION-PACKAGES.md"  # owner decision packages get their numbers since run 18 (AD-36)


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
MATRIX = "docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"  # the negative test matrix changes with AD-05
ROADMAP = "docs/AMC-ROADMAP.md"  # a milestone closing adds its line to the roadmap (M3, run 61)
assert LEDGER in changed and ARCHIVE in changed and set(changed) <= {LEDGER, ARCHIVE, LESSONS, PACKAGES, MATRIX, ROADMAP}, changed
before = sections(git("show", f"HEAD:{LEDGER}"))
after = sections((repo / LEDGER).read_text(encoding="utf-8"))
assert list(before) == list(after), "section headings changed"
protected = [name for name in before if re.match(r"## (1|3|4|5|6|10)\. ", name)]
assert len(protected) == 6, protected
for name in protected:
    assert before[name] == after[name], f"protected section changed: {name}"
print("protected ledger sections identical to HEAD:", len(protected))
print("sections changed:", [name[:34] for name in before if before[name] != after[name]])

numstat = {parts[2]: parts[1] + " removed, " + parts[0] + " added" for parts in (line.split("\t") for line in git("diff", "--numstat").splitlines())}
assert numstat[ARCHIVE].startswith("0 removed"), numstat[ARCHIVE]  # the archive only gains lines
print("archive numstat:", numstat[ARCHIVE])

found = re.search(r"token[=:\s\"']+([0-9a-f]{16,})", lock.read_text(encoding="utf-8", errors="replace"))
assert found, "no token in the lock file"
secret = found.group(1)
diff = git("diff")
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
assert values == [lock_runs, progressed, failed, no_lock, since_8, since_32], (values, [lock_runs, progressed, failed, no_lock, since_8, since_32])
assert lock_runs == progressed + failed, (lock_runs, progressed, failed)
rows = re.findall(r"^\| (AD-[0-9A-Z]+) \|.*\| (DONE|OPEN|IN_PROGRESS|BLOCKED-\w+|DROPPED) \|$", section("## 7."), flags=re.M)
assert len(rows) == len({code for code, _ in rows}) == items and sum(1 for _, state in rows if state == "DONE") == done, (len(rows), items, done)
summary = re.search(r"\| Hạng mục của vòng tự động \| (\d+) hạng mục[^|]*DONE (\d+), OPEN (\d+)", section("## 12."))
assert summary and (int(summary.group(1)), int(summary.group(2))) == (items, done), summary.group(0) if summary else None
print("counters", values, "| items", len(rows), "| DONE", done)

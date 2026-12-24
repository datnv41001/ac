"""The checks of run_guard.py that apply to a correction commit (no archive change): the working tree against the records commit of the run.
Usage: r43_guard_correction.py <repo> <records commit of the run> <since 8> <since 32> <items> <done>"""
import re, subprocess, sys
repo, base = sys.argv[1], sys.argv[2]
since8, since32, items, done = (int(value) for value in sys.argv[3:7])
LEDGER, ARCHIVE, LESSONS, MATRIX = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LESSONS.md", "docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md"
git = lambda *args: subprocess.run(["git", "-C", repo, *args], capture_output=True).stdout.decode("utf-8")
def sections(text):
    out, name = {}, "preamble"
    for row in text.replace("\r\n", "\n").split("\n"):
        if row.startswith("## "):
            name = row
        out.setdefault(name, []).append(row)
    return out
changed = sorted(git("-c", "core.quotepath=false", "diff", "--name-only", base).splitlines())
assert set(changed) <= {LEDGER, ARCHIVE, LESSONS, MATRIX}, changed
before, now = sections(git("show", base + ":" + LEDGER)), sections((open(repo + "/" + LEDGER, encoding="utf-8", newline="").read()))
protected = [name for name in now if re.match(r"## [1-6]\. ", name)]
assert all(now[name] == before[name] for name in protected) and len(protected) == 6, protected
print("protected ledger sections identical to the records commit:", len(protected))
changed_sections = sorted(name for name in now if now[name] != before.get(name))
print("sections changed since the records commit:", changed_sections)
assert set(changed_sections) <= {"## 0. Trạng thái hiện tại"}, changed_sections
def counter(prefix):
    rows = [row for row in now["## 0. Trạng thái hiện tại"] if row.startswith(prefix)]
    assert len(rows) == 1, (prefix, rows)
    return int(rows[0].split("|")[2].strip())
values = [counter("| Lượt đã lấy khóa, tính dồn | "), counter("| Trong đó có tiến triển | "), counter("| Lượt có tiến triển từ review 8 gần nhất | "), counter("| Lượt có tiến triển từ lần rà 32 gần nhất | ")]
print("counters of section 0 (locked, productive, since review 8, since review 32):", values)
assert values == [43, 43, since8, since32], values
diff = git("diff", base)
assert not re.search(r"token=[0-9a-f]{8,}|postgres(ql)?://[^\s`|]+:[^\s`|]+@", diff), "a token or a DSN with a password in the diff"
print("token and secret scan of the diff since the records commit: clean")
print("archive and matrix unchanged since the records commit:", ARCHIVE not in changed and MATRIX not in changed)

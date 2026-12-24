"""Run 131: the message of the item commit of part one of AD-61. Every number is read from the logs of this run (the
targeted tests on SQLite), from the freeze marker (the clone commit and the sha256 of each file) and from Git (the staged
diff that is about to be committed); nothing is typed by hand. The commit carries exactly the three item files of
tmp/r131-item-files.txt — nothing under app/, migrations/ or catalog/ changes, so there is NO fingerprint append and NO
migrate in this run (the runtime fingerprint stays 8102935b98cf no. 223, checked before and after the commit).
Usage: r131_item_message.py <repo> <W>   (after the copy and the sha256 check, before the item commit)"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
LB = "AD-61b"


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout


FILES = [line.strip() for line in (W / "tmp" / "r131-item-files.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
assert len(FILES) == 3, FILES
CHANGED = sorted(line[3:].strip().replace("\\", "/") for line in git("status", "--porcelain").splitlines() if line.strip())
assert CHANGED == sorted(FILES), CHANGED  # the tree holds exactly the three item files (no lock record: no append in this run)
MARKER = (W / "tmp" / "r131-doc-ready.txt").read_text(encoding="utf-8")
CLONEFULL = re.search(r"^clone commit: ([0-9a-f]{40})", MARKER, re.M).group(1)
for f in FILES:
    H = hashlib.sha256((repo / f).read_bytes()).hexdigest()
    M = re.search(rf"^([0-9a-f]{{64}})  {re.escape(f)}$", MARKER, re.M).group(1)
    assert H == M, (f, H, M)  # the copied bytes are the frozen bytes
LOCKREC = list(json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"])
FP, NO = LOCKREC[-1], len(LOCKREC)
assert FP.startswith("8102935b98cf") and NO == 223, (FP[:12], NO)
sql = (W / "logs" / f"{LB}-sqlite-1.log").read_text(encoding="utf-8", errors="replace")
S = re.search(r"^(\d+) passed, (\d+) skipped.*?in ([\d.]+)s", sql, re.M)
assert S and "pytest exit=0" in sql, sql[-200:]
NUM = {line.split("\t")[2]: (int(line.split("\t")[0]), int(line.split("\t")[1]))
       for line in git("diff", "--numstat", "HEAD", "--", *FILES).strip().split("\n")}
assert set(NUM) == set(FILES), NUM
FUNCS = {f: len(re.findall(r"^def (test_\w+)", (repo / f).read_text(encoding="utf-8"), re.M)) for f in FILES}
NEWFN = {}
for f in FILES:
    diff = git("diff", "HEAD", "--", f)
    NEWFN[f] = sorted(set(re.findall(r"^\+def (test_\w+)", diff, re.M)))
assert any(NEWFN.values()), NEWFN
ruff = (W / "logs" / f"{LB}-ruff.log").read_text(encoding="utf-8")
assert "All checks passed!" in ruff
names = ", ".join(f"{f} (+{NUM[f][0]}/-{NUM[f][1]}, {FUNCS[f]} hàm, {len(NEWFN[f])} hàm mới)" for f in FILES)
subject = (f"AD-61 part one tests: the author clause of the two pointer triggers and the clock overwrite of the incident "
           f"trigger have tests")
text = f"""{subject}

Phần một của AD-61 (T-03): một commit gồm đúng {len(FILES)} tệp phép thử của phần một, không tệp nào dưới
`app/`, `migrations/` hay `catalog/` đổi, nên fingerprint runtime giữ `{FP[:12]}` số {NO} (kiểm APPROVED trước ở đầu lượt
và sau commit), KHÔNG append, KHÔNG migrate. Các tệp được chép byte cho byte từ bản sao mã ở commit `{CLONEFULL[:12]}` và
đối chiếu sha256 với tệp đóng băng `r131-doc-ready.txt`.

- {names}.

Các phép thử cháy trước đỏ trên các bản sao nháp của lab bỏ mệnh đề tác giả hoặc bỏ lần ghi đè giờ
(`q131_mutate.py`, bản sao `amc_test_r131_*`, cơ sở dữ liệu lab không bị đột biến); phép đo đột biến và nhánh lab
chạy trên cây sạch của commit này, theo sau trong lượt. Mục tiêu SQLite: {S.group(1)} đạt, {S.group(2)} bỏ qua
({S.group(3).replace('.', ',')} s), ruff đạt. Sàn mới sẽ được ghi bởi phần chốt của lượt vì các phép thử mới làm đổi số
của bộ mặc định.
"""
out = W / "tmp" / "r131-commit-msg-item.txt"
out.write_text(text, encoding="utf-8", newline="\n")
print(f"item message written: {len(FILES)} item files, staged numstat {NUM}, new test functions {sum(len(v) for v in NEWFN.values())}, "
      f"SQLite {S.group(1)}/{S.group(2)} ({S.group(3)} s), fingerprint {FP[:12]} no. {NO} kept (no append, no migrate)")

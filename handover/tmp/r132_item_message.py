"""Run 132: the message of the item commit of part two of AD-61. Every number is read from the logs of this run (the two
targeted tests on SQLite), from the freeze marker (the clone commit and the sha256 of the file) and from Git (the staged
diff that is about to be committed); nothing is typed by hand. The commit carries exactly the one item file of
tmp/r132-item-files.txt — a test file that already exists (part two adds two test functions to it) — nothing under app/,
migrations/ or catalog/ changes, so there is NO fingerprint append and NO migrate in this run (the runtime fingerprint
stays 8102935b98cf no. 223, checked before and after the commit).
Usage: r132_item_message.py <repo> <W>   (after the copy and the sha256 check, before the item commit)"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
LB = "AD-61c"


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8", check=True).stdout


FILES = [line.strip() for line in (W / "tmp" / "r132-item-files.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
TESTS = [line.strip() for line in (W / "tmp" / "r132-item-tests.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
assert len(FILES) == 1 and len(TESTS) == 2 and all(t.startswith(FILES[0] + "::test_") for t in TESTS), (FILES, TESTS)
CHANGED = sorted(line[3:].strip().replace("\\", "/") for line in git("status", "--porcelain").splitlines() if line.strip())
assert CHANGED == sorted(FILES), CHANGED  # the tree holds exactly the one item file (no lock record: no append in this run)
MARKER = (W / "tmp" / "r132-doc-ready.txt").read_text(encoding="utf-8")
CLONEFULL = re.search(r"^clone commit: ([0-9a-f]{40})", MARKER, re.M).group(1)
for f in FILES:
    H = hashlib.sha256((repo / f).read_bytes()).hexdigest()
    M = re.search(rf"^([0-9a-f]{{64}})  {re.escape(f)}$", MARKER, re.M).group(1)
    assert H == M, (f, H, M)  # the copied bytes are the frozen bytes
git("cat-file", "-e", f"HEAD:{FILES[0]}")  # raises when the file does not exist in HEAD: part two adds to an existing file
LOCKREC = list(json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"])
FP, NO = LOCKREC[-1], len(LOCKREC)
assert FP.startswith("8102935b98cf") and NO == 223, (FP[:12], NO)
sql = (W / "logs" / f"{LB}-sqlite-1.log").read_text(encoding="utf-8", errors="replace")
S = re.search(r"^(\d+) passed, (\d+) skipped.*?in ([\d.]+)s", sql, re.M)
assert S and "pytest exit=0" in sql, sql[-200:]
assert int(S.group(1)) == int(S.group(2)) == len(TESTS), S.groups()  # one SQLite item and one skipped lab item per new test function
NUM = {line.split("\t")[2]: (int(line.split("\t")[0]), int(line.split("\t")[1]))
       for line in git("diff", "--numstat", "HEAD", "--", *FILES).strip().split("\n")}
assert set(NUM) == set(FILES) and all(NUM[f][1] == 0 for f in FILES), NUM  # the file only gains lines
FUNCS = len(re.findall(r"^def test_", (repo / FILES[0]).read_text(encoding="utf-8"), re.M))
NEWFN = sorted(set(re.findall(r"^\+def (test_\w+)", git("diff", "HEAD", "--", FILES[0]), re.M)))
assert len(NEWFN) == len(TESTS) and sorted(FILES[0] + "::" + name for name in NEWFN) == sorted(TESTS), (NEWFN, TESTS)
ruff = (W / "logs" / f"{LB}-ruff.log").read_text(encoding="utf-8")
assert "All checks passed!" in ruff
subject = "AD-61 part two tests: the audit events of one tenant stay out of the listing and out of the database read of another tenant's owner"
text = f"""{subject}

Phần hai của AD-61 (T-06): một commit chỉ đổi tệp phép thử `{FILES[0]}` (thêm {len(NEWFN)} hàm phép thử vào tệp có sẵn
của module hỗ trợ sự cố, +{NUM[FILES[0]][0]}/-{NUM[FILES[0]][1]} dòng; tệp hiện có {FUNCS} hàm phép thử), không tệp nào dưới
`app/`, `migrations/` hay `catalog/` đổi, nên fingerprint runtime giữ `{FP[:12]}` số {NO} (kiểm APPROVED trước ở đầu lượt
và sau commit), KHÔNG append, KHÔNG migrate. Tệp được chép byte cho byte từ bản sao mã ở commit `{CLONEFULL[:12]}` và
đối chiếu sha256 với tệp đóng băng `r132-doc-ready.txt`.

Hai phép thử đứng trong tệp của module đầu, không mở tệp riêng, vì phép thử đọc ma trận âm
(`tests/test_threat_model_stage3.py`) chỉ nhận phép thử trong bốn tệp module.

Các phép thử cháy trước đỏ trên các bản sao nháp của lab (`q132_mutate.py`: chính sách dòng `audit_read` nhận mọi dòng,
chính sách dòng bị bỏ) và với route bỏ bộ lọc theo tenant đổi trong bộ nhớ (`r132mut.py`); phép đo đột biến và nhánh lab
chạy trên cây sạch của commit này, theo sau trong lượt. Mục tiêu SQLite: {S.group(1)} đạt, {S.group(2)} bỏ qua
({S.group(3).replace('.', ',')} s), ruff đạt. Sàn mới được ghi bởi phần chốt của lượt vì các phép thử mới làm đổi số
của bộ mặc định.
"""
out = W / "tmp" / "r132-commit-msg-item.txt"
out.write_text(text, encoding="utf-8", newline="\n")
print(f"item message written: {len(FILES)} item file, staged numstat {NUM}, new test functions {len(NEWFN)}, "
      f"SQLite {S.group(1)}/{S.group(2)} ({S.group(3)} s), fingerprint {FP[:12]} no. {NO} kept (no append, no migrate)")

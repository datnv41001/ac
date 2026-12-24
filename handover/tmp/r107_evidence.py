"""Run 107: copy evidence into $W/evidence/AD-60/ (the folder is shared by the runs of the item; every copy carries the run label and no
copy overwrites a file that is already there), write summary-lines-107.txt and the hashes of the tools of this run.
Never prints the run token: the token is read from the run-begin record only to assert that no copied text holds it.
Usage: r107_evidence.py <repo> <W> <agent folder>"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W, agent = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
E = W / "evidence" / "AD-60"
PREFIX, RUN = "AD-60n", 107
found = re.search(r"token[=:\s\"']+([0-9a-f]{16,})", (W / "logs" / f"{PREFIX}-run-begin.out").read_text(encoding="utf-8", errors="replace"))
assert found, "no token in the run-begin record"
secret = found.group(1)


def text(path):
    return path.read_bytes().decode("utf-8", errors="replace")


def put(name, source):
    data = text(source)
    assert secret not in data, f"token in {source.name}"
    assert not re.search(r"(?i)password|bearer |authorization", data), f"secret-like text in {source.name}"
    if (E / name).exists():  # a second pass after a stop may meet its own byte-identical copy, never a file of another run
        assert (E / name).read_bytes() == source.read_bytes(), f"{name} is already in the shared folder with other content"
    else:
        (E / name).write_bytes(source.read_bytes())
    return name


def fresh(name, content):
    """Write a composed file once; a second pass may only meet the same text."""
    assert secret not in content
    if (E / name).exists():
        assert text(E / name) == content, f"{name} is already in the shared folder with other content"
    else:
        (E / name).write_text(content, encoding="utf-8", newline="\n")


COPIES = {
    f"lock-{RUN}.txt": f"{PREFIX}-lock.txt", f"model-before-{RUN}.txt": f"{PREFIX}-model-before.txt", f"model-after-{RUN}.txt": f"{PREFIX}-model-after.txt",
    f"automation-{RUN}.log": f"{PREFIX}-automation.log", f"release-{RUN}.log": f"{PREFIX}-release.log", f"backup-{RUN}.log": f"{PREFIX}-backup.out",
    f"prewrite-{RUN}.txt": f"{PREFIX}-prewrite.out", f"doc-shape-{RUN}.txt": f"{PREFIX}-docshape.out", f"write-{RUN}.log": f"{PREFIX}-write.out",
}
copied = [put(name, W / "logs" / source) for name, source in COPIES.items()]
assert not re.search(r"token[=:\s\"']+([0-9a-f]{16,})", text(E / f"lock-{RUN}.txt")), "token-like text in the lock copy"
DRIES = sorted((p.name for p in (W / "logs").glob(f"{PREFIX}-dry-*.out")), key=lambda name: int(re.search(r"dry-(\d+)\.out", name).group(1)))
assert len(DRIES) == 13, DRIES  # every attempt of the dry run keeps its own log (ten stopped on a check of the script, three ran through)
dries = "".join(f"===== {name} =====\n{text(W / 'logs' / name)}\n" for name in DRIES)
fresh(f"dry-runs-{RUN}.log", dries)
copied.append(f"dry-runs-{RUN}.log")
for name, source in ((f"preview-{RUN}.txt", W / "tmp" / "r107_preview.txt"), (f"read-{RUN}.txt", W / "tmp" / "r107-readdelta.out"),
                     (f"compare-{RUN}.txt", W / "tmp" / "r107-rewritten.out"), (f"anchors-{RUN}.txt", W / "tmp" / "r107-anchors.out"),
                     (f"review-facts-{RUN}.txt", W / "tmp" / "r107-review-facts.out"), (f"commit-message-{RUN}.txt", W / "tmp" / "r107-commit-msg.txt"),
                     (f"release-title-{RUN}.txt", W / "tmp" / "r107-release-title.txt"), (f"agent-{RUN}-read.txt", W / "tmp" / "r107-ledger-read.txt")):
    copied.append(put(name, source))
# The metadata of the reader holds its whole prompt; the evidence keeps the usage keys only.
meta = json.loads((agent / "metadata.json").read_text(encoding="utf-8"))
fresh(f"agent-{RUN}-metadata.json", json.dumps({k: meta[k] for k in ("agentId", "status", "createdAt", "completedAt", "totalDurationMs", "totalTokens", "totalToolUseCount")}, indent=1) + "\n")
copied.append(f"agent-{RUN}-metadata.json")
tools = sorted(p.name for p in (W / "tmp").glob("r107*.py"))
assert {"r107.py", "r107_review_facts.py", "r107_anchors.py", "r107_prewrite.py", "r107_evidence.py", "r107_hash_flow.py", "r107_receipt.py"} <= set(tools), tools
fresh(f"tools-{RUN}-sha256.txt", "".join(f"{hashlib.sha256((W / 'tmp' / name).read_bytes()).hexdigest()} *tool-{RUN}-{name}\n" for name in tools))
copied.append(f"tools-{RUN}-sha256.txt")


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


facts = json.loads((E / f"closing-facts-{RUN}.json").read_text(encoding="utf-8"))
assert facts["counters_after"] == [107, 105, 2, 27, 0, 8] and facts["head"]["head"] == "df777db" and facts["calls"]["calls"]["used"] == 0, facts["counters_after"]
labels = text(E / f"labels-{RUN}.txt").strip().split("\n")
release = [line for line in text(W / "logs" / f"{PREFIX}-release.log").split("\n") if "nhả khóa lúc" in line]
assert len(release) == 1, release
numstat = git("show", "--numstat", "--format=", "HEAD").strip().split("\n")
lines = [
    "Lượt 107 (AD-60n), hạng mục AD-60: review quản trị lần thứ 13 viết ở đầu lượt, sau tám lượt có khóa (lượt 99 đến 106); bộ đếm «từ review 8» đặt lại. "
    "Mọi số lấy bằng script trong chính lượt (r107_review_facts.py, review13-facts.json); không gõ số tay.",
    f"Commit ghi sổ: {git('log', '-1', '--format=%h %ci', 'HEAD').strip()} (ba tệp: sổ, lưu trữ, bài học; {len(numstat)} dòng tệp trong numstat). Không có commit mã: cây mã đúng bằng cây của sàn 0a26104.",
    f"Số của cửa sổ (review13-facts.json): {facts['facts']['total']} phút giữ khóa trong tám lượt, dài nhất {facts['facts']['longest']} (lượt {facts['facts']['longest_run']}), "
    f"{facts['facts']['commits']} commit ({facts['facts']['kinds']['code']} mã, {facts['facts']['kinds']['docs']} ghi sổ), {facts['facts']['journeys']} lần chạy hành trình, "
    f"{facts['facts']['scripts']} script trợ giúp mới; cửa sổ trước tính lại: {facts['facts']['previous']} phút.",
    "Test: không chạy trong lượt này (không đổi mã, không đổi tài liệu sản phẩm); sàn giữ số của lượt 106 (1234 thu thập, 759 đạt, 475 bỏ qua, 43 subtest trên cây 0a26104).",
    f"Nhả khóa: {release[0]}",
    "Nhãn: " + " | ".join(labels),
    f"Tác tử đọc sổ (Explore, chỉ đọc): {meta['totalTokens']} token, {meta['totalToolUseCount']} lần dùng công cụ, {meta['totalDurationMs'] // 1000} s; báo cáo lưu nguyên văn ở agent-{RUN}-read.txt.",
    "Giới hạn: review do chính phiên làm việc tự viết, chưa có người phản biện độc lập; tài liệu module chưa viết (sang lượt 108); AD-60 còn IN_PROGRESS (tài liệu module, mã lối rút lại, đóng L3); "
    "cục bộ trên main, chưa đẩy lên GitHub; sổ đọc trọn bởi một tác tử chỉ đọc, phiên chính không đọc trọn sổ (đối chiếu bằng delta, đọc từng dòng cần sửa).",
    "Quan sát giữ nguyên từ lượt 103: CronList của phiên cho thấy cronExpr */30 trong khi lời gọi ghi 15 phút; không đổi, chỉ báo chủ dự án.",
    f"Bằng chứng chép vào evidence/AD-60 với nhãn lượt {RUN}: {len(copied)} tệp (tệp chứa token không chép; quét token trước mỗi lần chép).",
]
summary = "\n".join(lines) + "\n"
assert secret not in summary
fresh(f"summary-lines-{RUN}.txt", summary)
print(f"evidence of run {RUN}: {len(copied)} copies + summary-lines-{RUN}.txt; tools hashed: {len(tools)}; dry logs: {len(DRIES)}")

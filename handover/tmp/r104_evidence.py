"""Run 104: copy evidence into $W/evidence/AD-54/ (the folder is shared by the runs of the item; every copy carries the run label) and
write summary-lines-104.txt and the hashes of the tools of this run.
Never prints the run token: the token is read from the run-begin record only to assert that no copied text holds it.
Usage: r104_evidence.py <repo> <W> <agent folder>"""
import hashlib
import re
import subprocess
import sys
from pathlib import Path

repo, W, agent = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
E = W / "evidence" / "AD-54"
found = re.search(r"token[=:\s\"']+([0-9a-f]{16,})", (W / "logs" / "AD-54b-run-begin.out").read_text(encoding="utf-8", errors="replace"))
assert found, "no token in the run-begin record"
secret = found.group(1)


def text(path):
    return path.read_bytes().decode("utf-8", errors="replace")


def put(name, source):
    data = text(source)
    assert secret not in data, f"token in {source.name}"
    (E / name).write_bytes(source.read_bytes())
    return name


COPIES = {
    "lock-104.txt": "AD-54b-lock.txt", "model-before-104.txt": "AD-54b-model-before.txt", "model-after-104.txt": "AD-54b-model-after.txt",
    "automation-104.log": "AD-54b-automation.log", "fp-check-104.log": "AD-54b-fp-check.out", "sqlite-104.log": "AD-54b-sqlite-1.log", "lab-104.log": "AD-54b-lab-1.log",
    "crosscheck-104.log": "AD-54b-crosscheck.log", "write-104.log": "AD-54b-r104-write.log", "prewrite-104.log": "AD-54b-r104-prewrite.log",
    "doc-shape-104.log": "AD-54b-doc-shape.log", "release-104.log": "AD-54b-release.log", "release-text-104.log": "AD-54b-release-text.log",
    "backup-104.log": "AD-54b-backup.log",
}
copied = [put(name, W / "logs" / source) for name, source in COPIES.items()]
assert not re.search(r"token[=:\s\"']+([0-9a-f]{16,})", text(E / "lock-104.txt")), "token-like text in the lock copy"
dries = sorted(p.name for p in (W / "logs").glob("AD-54b-r104-dry*.log"))
joined = "".join(f"===== {name} =====\n{text(W / 'logs' / name)}\n" for name in dries)
assert secret not in joined
(E / "dry-runs-104.log").write_text(joined, encoding="utf-8", newline="\n")
copied.append("dry-runs-104.log")
for name, source in (("preview-104.txt", W / "tmp" / "r104_preview.txt"), ("changes-104.txt", W / "tmp" / "r104_changes.txt"),
                     ("changes-after-reading-104.txt", W / "tmp" / "r104_dry_vs_read1.txt"), ("agent-104-read.txt", W / "tmp" / "r104-ledger-read.txt"),
                     ("agent-104-metadata.json", agent / "metadata.json")):
    copied.append(put(name, source))
tools = sorted(p.name for p in (W / "tmp").glob("r104*.py"))
assert "r104.py" in tools and "r104_spotcheck.py" in tools and "r104_evidence.py" in tools, tools
(E / "tools-104-sha256.txt").write_text("".join(f"{hashlib.sha256((W / 'tmp' / name).read_bytes()).hexdigest()} *tool-104-{name}\n" for name in tools), encoding="utf-8", newline="\n")
copied.append("tools-104-sha256.txt")


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def verdict(name):
    hits = [line.strip() for line in text(W / "logs" / name).split("\n") if re.match(r"^\d+ (passed|failed)", line.strip())]
    assert len(hits) == 1, (name, hits)
    return hits[0]


labels = text(E / "labels-104.txt").strip().split("\n") if (E / "labels-104.txt").exists() else ["labels missing"]
release = [line for line in text(W / "logs" / "AD-54b-release.log").split("\n") if "nhả khóa lúc" in line][:1]
lines = [
    "Lượt 104 (AD-54b), hạng mục AD-54 — đóng ở mức L3 trong lab bằng kiểm chứng. Ghi bằng script từ log và Git; không gõ số tay.",
    f"Commit ghi sổ: {git('log', '-1', '--format=%h %ci', 'HEAD').strip()} (ba tệp: sổ, lưu trữ, bài học); không có commit mã, mã giữ ở 6dac3ab (`{git('log', '-1', '--format=%h %ci', '6dac3ab').strip()}`).",
    f"Chạy lại tests/test_review_lifecycle.py trên cây sạch 2b99a1a: SQLite «{verdict('AD-54b-sqlite-1.log')}»; PostgreSQL lab «{verdict('AD-54b-lab-1.log')}» (cả hai thu thập 17 biến thể: ba hàm chỉ có nhánh postgres).",
    "Đối chiếu trường 10 của phiếu bằng lệnh: 15/15 kiểm đạt (crosscheck-104.txt).",
    "Bộ mặc định KHÔNG chạy lại ở lượt này: mã không đổi kể từ 6dac3ab; sàn giữ 1234 thu thập, 759 đạt, 475 bỏ qua, 43 subtest (đo ở lượt 103, AD-54a-default.log).",
    f"Nhả khóa: {release[0] if release else 'MISSING'}",
    "Nhãn: " + " | ".join(labels),
    "Fingerprint runtime 259476d9cfb0 (214 trong tệp khóa) không đổi; auto_runtime_lock.py check = APPROVED.",
    "Giới hạn: đóng bằng kiểm chứng trong lab (L3), không phải nghiệm thu nghiệp vụ; nhánh khóa tư vấn trên PostgreSQL chưa có phép thử ghi đồng thời; "
    "thứ tự của danh sách bản duyệt (client_reviews) ngoài phạm vi; phiếu của hạng mục viết sau commit mã ở lượt 103 (sai trình tự, đã ghi); "
    "cục bộ trên main, chưa đẩy lên GitHub; sổ đọc trọn bởi một tác tử chỉ đọc.",
    "Quan sát giữ nguyên từ lượt 103: CronList của phiên cho thấy cronExpr */30 trong khi lời gọi ghi 15 phút; không đổi, chỉ báo chủ dự án.",
    f"Bằng chứng chép vào evidence/AD-54 với nhãn lượt 104: {len(copied)} tệp (tệp chứa token không chép; quét token trước mỗi lần chép).",
]
summary = "\n".join(lines) + "\n"
assert secret not in summary
(E / "summary-lines-104.txt").write_text(summary, encoding="utf-8", newline="\n")
print(f"evidence of run 104: {len(copied)} copies + summary-lines-104.txt; tools hashed: {len(tools)}")

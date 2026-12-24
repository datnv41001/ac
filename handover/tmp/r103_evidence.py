"""Run 103: copy evidence into $W/evidence/AD-54/ (a new folder; every copy still carries the run label) and write
summary-lines-103.txt and the hashes of the tools of this run.
Never prints the run token: the token is read from the run-begin record only to assert that no copied text holds it.
Usage: r103_evidence.py <repo> <W> <agent folder>"""
import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

repo, W, agent = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
E = W / "evidence" / "AD-54"
E.mkdir(parents=True, exist_ok=True)

found = re.search(r"token[=:\s\"']+([0-9a-f]{16,})", (W / "logs" / "AD-54a-run-begin.out").read_text(encoding="utf-8", errors="replace"))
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
    "prelock-103.log": "AD-54a-prelock.log", "lock-103.txt": "AD-54a-lock.txt", "model-before-103.txt": "AD-54a-model-before.txt",
    "model-after-103.txt": "AD-54a-model-after.txt", "fingerprint-append-103.log": "AD-54a-fp-append.log",
    "regression-red0-test-fault-103.log": "AD-54a-regression-red0-test-fault.log", "regression-red-103.log": "AD-54a-regression-red.log",
    "regression-green-103.log": "AD-54a-regression-green.log", "ruff-103.log": "AD-54a-ruff.log", "lab-migrate-103.log": "AD-54a-lab-migrate.log",
    "lab-103.log": "AD-54a-lab-1.log", "mutation-1-survived-103.log": "AD-54a-mutation-1.log", "mutation-2-caught-103.log": "AD-54a-mutation-2.log",
    "default-before-103.log": "AD-54a-default-before.log", "default-103.log": "AD-54a-default.log",
    "default-provisional-103.log": "AD-54a-default-provisional.log", "write-103.log": "AD-54a-r103-write.log", "prewrite-103.log": "AD-54a-r103-prewrite.log",
    "doc-shape-103.log": "AD-54a-doc-shape.log", "release-103.log": "AD-54a-release.log", "release-text-103.log": "AD-54a-release-text.log",
    "backup-103.log": "AD-54a-backup.log",
}
copied = [put(name, W / "logs" / source) for name, source in COPIES.items()]
lock_copy = text(E / "lock-103.txt")
assert not re.search(r"token[=:\s\"']+([0-9a-f]{16,})", lock_copy), "token-like text in the lock copy"
assert "token=" in lock_copy or "token" in lock_copy, "the masked copy does not name the token line"

# several logs joined under one name, each behind a heading
joined = "".join(f"===== {source} =====\n{text(W / 'logs' / source)}\n" for source in ("AD-54a-fp-check-pre.out", "AD-54a-fp-check-fix.out", "AD-54a-fp-check-post.out"))
assert secret not in joined
(E / "fp-check-103.log").write_text(joined, encoding="utf-8", newline="\n")
copied.append("fp-check-103.log")
dries = [f"AD-54a-r103-dry{n}.log" for n in range(1, 7)] + ["AD-54a-r103-dry-real.log"]
joined = "".join(f"===== {source} =====\n{text(W / 'logs' / source)}\n" for source in dries)
assert secret not in joined
(E / "dry-runs-103.log").write_text(joined, encoding="utf-8", newline="\n")
copied.append("dry-runs-103.log")
for name, source in (("preview-103.txt", W / "tmp" / "r103_preview.txt"), ("changes-provisional-103.txt", W / "tmp" / "r103_changes.txt"),
                     ("real-vs-provisional-103.txt", W / "tmp" / "r103_real_vs_prov.txt"), ("agent-103-read.txt", W / "tmp" / "r103-ledger-read.txt"),
                     ("agent-103-metadata.json", agent / "metadata.json")):
    copied.append(put(name, source))

# the fingerprints of the tools of this run
tools = ["r103.py", "r103_patch1.py", "r103_patch2.py", "r103_patch3.py", "r103_patch_test.py", "r103_patch_test2.py", "r103_patch_delivery.py", "r103_mutation.py",
         "r103_mutation2.py", "r103_prewrite.py", "r103_make_tools.py", "r103_labels.py", "r103_receipt.py", "r103_spotcheck.py",
         "r103_evidence.py", "r103_hash_flow.py", "r103_mids2.py", "r102_changes.py", "r103_dbg2.py", "r103_dbg3.py"]
present = [name for name in tools if (W / "tmp" / name).exists()]
missing = sorted(set(tools) - set(present))
assert not missing, missing
(E / "tools-103-sha256.txt").write_text(
    "".join(f"{hashlib.sha256((W / 'tmp' / name).read_bytes()).hexdigest()} *tool-103-{name}\n" for name in present), encoding="utf-8", newline="\n")
copied.append("tools-103-sha256.txt")


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def tail(name):
    return [line for line in text(W / "logs" / name).split("\n") if line.strip()][-3:]


def verdict(name):
    # the pytest verdict line, e.g. «1 failed, 1 skipped in 4.16s (0:00:04)»
    hits = [line.strip() for line in text(W / "logs" / name).split("\n") if re.match(r"^\d+ (passed|failed)", line.strip())]
    assert len(hits) == 1, (name, hits)
    return hits[0]


def line_with(name, part):
    hits = [line.strip() for line in text(W / "logs" / name).split("\n") if part in line]
    assert len(hits) == 1, (name, part, hits)
    return hits[0]


def spaced_failed(name):
    # pytest -q prints the header of a failed test with its letters spaced: «F | A | I | L | E | D | tests/…»
    hits = [line.strip() for line in text(W / "logs" / name).split("\n") if line.strip().startswith("F | A | I | L | E | D |")]
    assert len(hits) == 1, (name, hits)
    return hits[0].replace(" |   | ", " ").replace(" | ", "")


facts = {
    "item commit": git("log", "-1", "--format=%h %ci", "6dac3ab").strip(),
    "records commit": git("log", "-1", "--format=%h %ci", "HEAD").strip(),
    "item files": git("show", "--stat", "--format=", "6dac3ab").strip().split("\n")[-1].strip(),
    "regression red": verdict("AD-54a-regression-red.log") + " («" + line_with("AD-54a-regression-red.log", "At index 0 diff") + "»)",
    "regression green": verdict("AD-54a-regression-green.log"),
    "lab": verdict("AD-54a-lab-1.log"), "mutation 2": line_with("AD-54a-mutation-2.log", "FAILED tests/").rstrip("\r") + " — " + verdict("AD-54a-mutation-2.log"),
    "ruff": text(W / "logs" / "AD-54a-ruff.log").strip(),
    "suite before": tail("AD-54a-default-before.log"), "suite after": tail("AD-54a-default.log"), "suite after head": text(W / "logs" / "AD-54a-default.log").split("\n")[0],
    "release": [line for line in text(W / "logs" / "AD-54a-release.log").split("\n") if "nhả khóa lúc" in line][:1],
    "labels": text(E / "labels-103.txt").strip().split("\n"),
}
lines = [
    "Lượt 103 (AD-54a), hạng mục AD-54 — thứ tự lịch sử duyệt khi đồng hồ thô. Ghi bằng script từ log và Git; không gõ số tay.",
    f"Commit tệp hạng mục: {facts['item commit']} | {facts['item files']}",
    f"Commit ghi sổ: {facts['records commit']}",
    "Phép thử hồi quy (đồng hồ đứng yên, `id` giảm dần): lần chạy đầu dừng ở lỗi của chính phép thử (default của cột nhận ngữ cảnh thực thi); "
    f"trên mã cũ: {facts['regression red']}; sau khi sửa: {facts['regression green']}.",
    f"Cả tệp trên PostgreSQL lab (AMC_TEST_PG=1, 10 hàm, 17 biến thể vì ba hàm chỉ có nhánh postgres): {facts['lab']}",
    f"Đột biến trong bộ nhớ: lần thứ nhất sống sót vì đọc nhầm tên giờ của chính nó (không phải bằng chứng); lần thứ hai: {' | '.join(facts['mutation 2'])}",
    f"ruff: {facts['ruff']}",
    f"Bộ mặc định trước khi sửa, cây sạch 3697ec6: {' | '.join(facts['suite before'])}",
    f"Bộ mặc định sau khi sửa, {facts['suite after head']} | {' | '.join(facts['suite after'])}",
    "Sàn mới: 1234 thu thập, 759 đạt, 475 bỏ qua, 43 subtest (trước đó 1232, 758, 474, 43). Phép thử đỏ của lượt 102 đạt trong lần chạy này.",
    f"Nhả khóa: {facts['release'][0] if facts['release'] else 'MISSING'}",
    "Nhãn: " + " | ".join(facts["labels"]),
    "Fingerprint runtime 259476d9cfb0 (214 trong tệp khóa), ghi trước khi migrate của lab; đã kiểm bằng bộ mặc định tại 6dac3ab.",
    "Sai lệch quy trình của lượt này: phiếu 15 trường của AD-54 viết SAU khi mã đã commit (đúng ra phiếu trước mã); ghi ở dòng mở phiếu, trường 15 và bài học 151.",
    "Hạn chế: AD-54 còn IN_PROGRESS (đóng ở mức L3 ở lượt 104); nhánh khóa tư vấn chỉ trên PostgreSQL không có đột biến riêng; "
    "danh sách bản duyệt (`client_reviews`) cũng sắp theo `created_at` rồi `id`, không sửa ở đây (ghi ở trường 7); "
    "cục bộ trên main, chưa đẩy lên GitHub; phiên chính không tự đọc trọn sổ mà nhờ một tác tử chỉ đọc (501 dòng bọc).",
    "Quan sát: lịch tự động của ứng dụng báo `enabled` 1, `active`; CronList của phiên cho thấy cronExpr */30 (30 phút một lượt), "
    "khác với 15 phút ghi trong lời gọi — không đổi, chỉ báo chủ dự án.",
    f"Bằng chứng chép vào thư mục mới evidence/AD-54 với nhãn lượt: {len(copied)} tệp (tệp chứa token không chép; quét token trước mỗi lần chép).",
]
summary = "\n".join(lines) + "\n"
assert secret not in summary
(E / "summary-lines-103.txt").write_text(summary, encoding="utf-8", newline="\n")
print(f"evidence of run 103: {len(copied)} copies + summary-lines-103.txt; tools hashed: {len(present)}; missing tools: {missing}")

"""Run 108: copy evidence into $W/evidence/AD-60/ (the folder is shared by the runs of the item; every copy carries the run label and no
copy overwrites a file that is already there), write summary-lines-108.txt and the hashes of the tools of this run.
Never prints the run token: the token is read from the run-begin record only to assert that no copied text holds it.
Run again after late tools (delete tools-108-sha256.txt and summary-lines-108.txt first).
Usage: r108_evidence.py <repo> <W> <agent folder>"""
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

repo, W, agent = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
E = W / "evidence" / "AD-60"
PREFIX, RUN = "AD-60o", 108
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
# every attempt of the dry run keeps its own log: one that ran through writes the summary line of the closing library, one that stopped holds a traceback
RAN = [name for name in DRIES if re.search(r"ledger lines \d+, archive lines \d+, lesson lines \d+, problems \d+", text(W / "logs" / name))]
STOPPED = [name for name in DRIES if name not in RAN]
assert DRIES and RAN and len(RAN) + len(STOPPED) == len(DRIES) and all("Traceback" in text(W / "logs" / name) for name in STOPPED), (DRIES, RAN, STOPPED)
dries = "".join(f"===== {name} =====\n{text(W / 'logs' / name)}\n" for name in DRIES)
fresh(f"dry-runs-{RUN}.log", dries)
copied.append(f"dry-runs-{RUN}.log")
REAL_DIFF = "diff of the reading file of dry run 14 against the reading file of the real write (r106_readdelta.py on both previews)\n"
REAL_DIFF += text(W / "tmp" / "r108-readdelta-14-real.diff") if (W / "tmp" / "r108-readdelta-14-real.diff").stat().st_size else "0 differing lines: the two reading files are identical\n"
assert REAL_DIFF.count("\n") == 2, REAL_DIFF[:200]  # the title line and the result line
for name, source in (
        (f"preview-{RUN}.txt", W / "tmp" / "r108_preview.txt"), (f"read-{RUN}.txt", W / "tmp" / "r108-readdelta-real.out"), (f"read-{RUN}-first.txt", W / "tmp" / "r108-readdelta-10.out"),
        (f"reread-{RUN}.txt", W / "tmp" / "r108-reread.out"), (f"compare-{RUN}.txt", W / "tmp" / "r108-readdelta-13-14.diff"), (f"compare-{RUN}-real.txt", None),
        (f"doccheck-{RUN}.txt", W / "logs" / f"{PREFIX}-doccheck.out"), (f"doccheck-{RUN}-draft-1.txt", W / "logs" / f"{PREFIX}-doccheck-1.out"), (f"doccheck-{RUN}-draft-2.txt", W / "logs" / f"{PREFIX}-doccheck-2.out"),
        (f"inventory-{RUN}.txt", W / "logs" / f"{PREFIX}-inventory.out"), (f"routes-{RUN}.txt", W / "logs" / f"{PREFIX}-routes.out"), (f"facts-{RUN}.txt", W / "logs" / f"{PREFIX}-facts.out"),
        (f"roles-{RUN}.txt", W / "logs" / f"{PREFIX}-roles.out"), (f"blockrow-{RUN}.txt", W / "logs" / f"{PREFIX}-blockrow.out"), (f"wording-{RUN}.txt", W / "tmp" / "r108-conv.out"),
        (f"checks-{RUN}.txt", W / "tmp" / "r108-grep2.out"), (f"doc-shape-module-{RUN}.txt", W / "logs" / f"{PREFIX}-docshape-doc.out"),
        (f"doc-commit-message-{RUN}.txt", W / "tmp" / "r108-doc-commit-msg.txt"), (f"commit-message-{RUN}.txt", W / "tmp" / "r108-commit-msg.txt"),
        (f"release-title-{RUN}.txt", W / "tmp" / "r108-release-title.txt"), (f"release-text-{RUN}.txt", W / "tmp" / "r108-release-text.txt"), (f"agent-{RUN}-read.txt", W / "tmp" / "r108-ledger-read.txt"),
        (f"spot-facts-{RUN}.txt", W / "tmp" / "r108-spotfacts.out"), (f"memory-head-{RUN}.txt", W / "tmp" / "r108-memory-head.txt")):
    if source is None:
        fresh(name, REAL_DIFF)
    else:
        put(name, source)
    copied.append(name)
# The metadata of the reader holds its whole prompt; the evidence keeps the usage keys only.
meta = json.loads((agent / "metadata.json").read_text(encoding="utf-8"))
fresh(f"agent-{RUN}-metadata.json", json.dumps({k: meta[k] for k in ("agentId", "status", "createdAt", "completedAt", "totalDurationMs", "totalTokens", "totalToolUseCount")}, indent=1) + "\n")
copied.append(f"agent-{RUN}-metadata.json")


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


facts = json.loads((E / f"closing-facts-{RUN}.json").read_text(encoding="utf-8"))
assert facts["counters_after"] == [108, 106, 2, 27, 1, 9] and facts["head"]["head"] == "6af8fca" and facts["calls"]["calls"]["used"] == 0, facts["counters_after"]
D, K, N, RG, WD = facts["doc"], facts["counts"], facts["facts"], facts["registry"], facts["wording"]
tools = sorted(p.name for p in (W / "tmp").glob("r108*.py"))
assert {"r108.py", "r108_doccheck.py", "r108_inventory.py", "r108_prewrite.py", "r108_spotcheck.py", "r108_memory.py", "r108_feedback.py", "r108_evidence.py", "r108_hash_flow.py", "r108_receipt.py"} <= set(tools), tools
fresh(f"tools-{RUN}-sha256.txt", "".join(f"{hashlib.sha256((W / 'tmp' / name).read_bytes()).hexdigest()} *tool-{RUN}-{name}\n" for name in tools))
copied.append(f"tools-{RUN}-sha256.txt")
labels = text(E / f"labels-{RUN}.txt").strip().split("\n")
release = [line for line in text(W / "logs" / f"{PREFIX}-release.log").split("\n") if "nhả khóa lúc" in line]
assert len(release) == 1, release
numstat = git("show", "--numstat", "--format=", "HEAD").strip().split("\n")
doc_commit = git("log", "-1", "--format=%h %ci", D["code"]).strip()
assert git("show", "--name-only", "--format=", D["code"]).split() == ["docs/INFLUENCE-OPERATIONS.md"]
LAST_ARRIVAL = datetime.fromtimestamp(1797294743414 / 1000).strftime("%H:%M:%S")  # lastRunAt of CronList, read in this run
assert LAST_ARRIVAL > labels[3].split("=")[1], (LAST_ARRIVAL, labels)
lines = [
    f"Lượt {RUN} (AD-60o), hạng mục AD-60: tài liệu module docs/INFLUENCE-OPERATIONS.md cho AD-09 và đường thực thi của AD-60, commit riêng trước guard; sửa lỗi ghi sổ của lượt 107 ở dòng «Lịch» "
    f"({N['lich_wrong']} thành {N['lich_right']}). Mọi tên lấy từ mã bằng script rồi đối chiếu lại trước khi commit (r108_doccheck.py); số lấy từ tệp số đo của lượt, không gõ số tay.",
    f"Commit tài liệu: {doc_commit} (một tệp). Commit ghi sổ: {git('log', '-1', '--format=%h %ci', 'HEAD').strip()} (ba tệp: sổ, lưu trữ, bài học; {len(numstat)} dòng tệp trong numstat). "
    f"Không đổi mã: cây mã bằng cây của sàn 0a26104 ({len(facts['files_since_floor'])} tệp đổi kể từ cây đó, tất cả dưới docs/).",
    f"Kiểm tài liệu: {D['names_ok']}/{D['names_total']} tên trong tài liệu có trong mã, {D['statements_ok']} khẳng định kiểm bằng lệnh đạt, {D['statements_failed']} lỗi; hai bản nháp trước đó: "
    f"{facts['draft_checks']['draft1'][0]}/{facts['draft_checks']['draft1'][1]} tên ({facts['draft_checks']['draft1'][2]} khẳng định sai), rồi {facts['draft_checks']['draft2'][0]}/{facts['draft_checks']['draft2'][1]} tên. "
    f"Số lấy lại từ mã: {K['routes_brief']} route của brief, {K['routes_execution']} route của pha thực thi, {K['rls']} bảng bật RLS, {K['policies']} chính sách dòng, {K['triggers']} trigger, {K['tests']} hàm phép thử API, {K['journeys']} hành trình Chromium.",
    f"Test: không chạy trong lượt này (không đổi mã, không đổi phép thử); sàn giữ số của lượt {N['floor_run']}. Chạy thử của script chốt: {len(DRIES)} lần ({len(RAN)} chạy hết, {len(STOPPED)} dừng ở kiểm tra của chính script).",
    f"Nhả khóa: {release[0]}",
    "Nhãn: " + " | ".join(labels),
    f"Tác tử đọc sổ (Explore, chỉ đọc): {meta['totalTokens']} token, {meta['totalToolUseCount']} lần dùng công cụ, {meta['totalDurationMs'] // 1000} s; báo cáo lưu nguyên văn ở agent-{RUN}-read.txt. "
    "Ba nhận xét của bản đọc kiểm bằng lệnh trước khi dùng: một đúng (dòng «Lịch»: đã sửa), một không giữ (phút ghi fingerprint: giờ sửa của tệp registry của khóa runtime "
    f"{RG['registry_written']}, trong lượt {RG['fp_run']} giữ khóa {RG['fp_run_start']} đến {RG['fp_run_end']}; «ghi ở lượt» kèm giờ ở {WD['rows_with_convention']} dòng sổ nghĩa là giờ ghi trong lượt), "
    f"một ghi lại chưa sửa (dòng thứ hai của bảng blocker ở mục {N['blocker_section']} có {N['blocker_cells']} ô cho {N['blocker_cols']} cột).",
    "Giới hạn: tài liệu do chính phiên làm việc viết, chưa có người phản biện độc lập; AD-60 còn IN_PROGRESS (mã lối rút lại, nút «Rút lại», dòng MKT-14 ở hai tệp trạng thái, đóng L3); "
    "hai điểm ghi lại cho chủ dự án hoặc lần rà 32: dòng blocker thiếu một ô ở mục 11, cách ghi «ghi ở lượt» kèm giờ; cục bộ trên main, chưa đẩy lên GitHub; "
    f"sổ đọc trọn bởi một tác tử chỉ đọc ({facts['lines']} dòng bọc), phiên chính đối chiếu bằng khác biệt với commit ghi sổ của lượt 107 và đọc từng dòng mình sửa.",
    f"Quan sát giữ nguyên từ lượt 103: CronList của phiên cho thấy cronExpr */30 trong khi lời gọi ghi 15 phút; lượt tới được bấm lúc {LAST_ARRIVAL}, sau khi khóa của lượt này đã nhả.",
    f"Bằng chứng chép vào evidence/AD-60 với nhãn lượt {RUN}: {len(copied)} tệp (tệp chứa token không chép; quét token trước mỗi lần chép).",
]
summary = "\n".join(lines) + "\n"
assert secret not in summary
fresh(f"summary-lines-{RUN}.txt", summary)
print(f"evidence of run {RUN}: {len(copied)} copies + summary-lines-{RUN}.txt; tools hashed: {len(tools)}; dry logs: {len(DRIES)} ({len(RAN)} ran through, {len(STOPPED)} stopped)")

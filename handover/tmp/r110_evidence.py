"""Run 110: copy evidence into $W/evidence/AD-60/ (the folder is shared by the runs of the item; every copy carries the run label and no
copy overwrites a file that is already there with other content), write summary-lines-110.txt and the hashes of the tools of this run.
Never prints the run token: the token is read from the run-begin record only to assert that no copied text holds it.
Usage: r110_evidence.py <repo> <W> <agent folder>"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W, agent = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
E = W / "evidence" / "AD-60"
PREFIX, RUN, CODE = "AD-60q", 110, "4161326"
found = re.search(r"token[=:\s\"']+([0-9a-f]{16,})", (W / "logs" / f"{PREFIX}-run-begin.out").read_text(encoding="utf-8", errors="replace"))
assert found, "no token in the run-begin record"
secret = found.group(1)


def text(path):
    return path.read_bytes().decode("utf-8", errors="replace")


def put(name, source):
    data = text(source)
    assert secret not in data, f"token in {source.name}"
    assert not re.search(r"(?i)password|bearer |authorization", data), f"secret-like text in {source.name}"
    if (E / name).exists():  # a second pass may meet its own byte-identical copy, never a file of another run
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
    f"lock-{RUN}.txt": W / "logs" / f"{PREFIX}-lock.txt", f"model-before-{RUN}.txt": W / "logs" / f"{PREFIX}-model-before.txt",
    f"model-after-{RUN}.txt": W / "logs" / f"{PREFIX}-model-after.txt", f"automation-{RUN}.log": W / "logs" / f"{PREFIX}-automation.log",
    f"release-{RUN}.log": W / "logs" / f"{PREFIX}-release.log", f"backup-{RUN}.log": W / "logs" / f"{PREFIX}-backup.log",
    f"prewrite-{RUN}.txt": W / "tmp" / "r110-prewrite.out", f"doc-shape-{RUN}.txt": W / "logs" / f"{PREFIX}-docshape.out",
    f"write-{RUN}.log": W / "logs" / f"{PREFIX}-write.out", f"journey-red-{RUN}.log": W / "logs" / f"{PREFIX}-journey-red.log",
    f"journey-{RUN}.log": W / "logs" / f"{PREFIX}-journey-1.log", f"journeys-all-{RUN}.log": W / "logs" / f"{PREFIX}-journeys-all-1.log",
    f"journey-brief-{RUN}.log": W / "logs" / f"{PREFIX}-journey-brief.log", f"ruff-{RUN}.log": W / "logs" / f"{PREFIX}-ruff.log",
    f"default-{RUN}.log": W / "logs" / f"{PREFIX}-default.log",
}
copied = [put(name, source) for name, source in COPIES.items()]
assert not re.search(r"token[=:\s\"']+([0-9a-f]{16,})", text(E / f"lock-{RUN}.txt")), "token-like text in the lock copy"
# every attempt of the dry run keeps its own pair of files: the standard output under logs, the traceback (if any) under tmp
DRIES = sorted((p.name for p in (W / "logs").glob(f"{PREFIX}-dry-*.out")), key=lambda name: int(re.search(r"dry-(\d+)\.out", name).group(1)))
RAN = [name for name in DRIES if re.search(r"ledger lines \d+, archive lines \d+, lesson lines \d+, problems \d+", text(W / "logs" / name)) and "dry run complete" in text(W / "logs" / name)]
STOPPED = [name for name in DRIES if name not in RAN]
assert len(DRIES) == 8 and [int(re.search(r"dry-(\d+)\.out", n).group(1)) for n in RAN] == [4, 6, 7, 8] and len(STOPPED) == 4, (DRIES, RAN, STOPPED)
parts = []
for name in DRIES:
    n = re.search(r"dry-(\d+)\.out", name).group(1)
    err = W / "tmp" / f"r110-dry{n}-err.txt"
    tail = "".join(text(W / "tmp" / f"r110-dry{n}-tail.txt")) if (W / "tmp" / f"r110-dry{n}-tail.txt").exists() else ""
    trace = (text(err) if err.exists() else "") + tail
    assert (name in RAN) == ("Traceback" not in trace), (name, err.exists())  # a run that stopped holds its traceback, a run that went through holds none
    parts.append(f"===== {name} ({'ran through' if name in RAN else 'stopped on a check of the script'}) =====\n{text(W / 'logs' / name)}{tail}{text(err) if err.exists() else ''}")
dry = "".join(part if part.endswith("\n") else part + "\n" for part in parts)
fresh(f"dry-runs-{RUN}.log", dry)
copied.append(f"dry-runs-{RUN}.log")
# what changed between the provisional reading (dry 4, read in full) and the real write: the word-level differences of the reading files
COMPARE = ("differences between the reading file of the provisional dry run 4 (read in full) and the reading file of the real write, in three steps.\n"
           "dry 4 -> dry 6: run numbers named by an offset typed in the script (107) replaced by the run found by lookup (109) in five rows; seconds written with a comma.\n"
           "dry 6 -> dry 7: the sentence on the position of review 14 rewritten from the counters read from Git (the review run has no progress).\n"
           "dry 7 -> dry 8: the picture clause of field 10 and of the journal row.\n"
           "dry 8 -> real: the write time only.\n\n")
for a, b in (("4", "6"), ("6", "7"), ("7", "8"), ("8", "9-real")):
    name = f"r110-diff-{a}-{b}-spans.txt" if b != "9-real" else "r110-diff-8-9-spans.txt"
    COMPARE += f"===== {name} =====\n{text(W / 'tmp' / name)}\n"
fresh(f"compare-{RUN}.txt", COMPARE)
copied.append(f"compare-{RUN}.txt")
for name, source in (
        (f"preview-{RUN}.txt", W / "tmp" / "r110_preview_real.txt"), (f"read-{RUN}.txt", W / "tmp" / "r110-readdelta-9-real.out"),
        (f"preview-provisional-{RUN}.txt", W / "tmp" / "r110_preview_dry4.txt"), (f"read-provisional-{RUN}.txt", W / "tmp" / "r110-readdelta-4.out"),
        (f"ledger-wrapped-{RUN}.txt", W / "tmp" / "r110-ledger-w.txt"), (f"commit-message-{RUN}.txt", W / "tmp" / "r110-commit-msg-records.txt"),
        (f"release-title-{RUN}.txt", W / "tmp" / "r110-release-title.txt"), (f"release-text-{RUN}.txt", W / "tmp" / "r110-release-text.txt"),
        (f"agent-{RUN}-read.txt", W / "tmp" / "r110-ledger-read.txt"), (f"memory-head-{RUN}.txt", W / "tmp" / "r110-memory-head.txt")):
    put(name, source)
    copied.append(name)
if (W / "tmp" / "r110-checkpoint.out").exists():  # the commands that checked the remarks of the reader
    put(f"checks-{RUN}.txt", W / "tmp" / "r110-checkpoint.out")
    copied.append(f"checks-{RUN}.txt")
# The metadata of the reader holds its whole prompt; the evidence keeps the usage keys only.
meta = json.loads((agent / "metadata.json").read_text(encoding="utf-8"))
fresh(f"agent-{RUN}-metadata.json", json.dumps({k: meta[k] for k in ("agentId", "status", "createdAt", "completedAt", "totalDurationMs", "totalTokens", "totalToolUseCount")}, indent=1) + "\n")
copied.append(f"agent-{RUN}-metadata.json")


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


facts = json.loads((E / f"closing-facts-{RUN}.json").read_text(encoding="utf-8"))
assert facts["counters_after"] == [110, 108, 2, 27, 3, 11] and facts["code"] == CODE and facts["calls"]["calls"]["used"] == 0, (facts["counters_after"], facts["code"])
assert git("rev-parse", "--short", "HEAD~1").strip() == CODE and git("show", "--name-only", "--format=", CODE).split() == sorted(facts["files"])
assert git("rev-parse", "--short", "HEAD~2").strip() == facts["sheet"] and git("log", "-1", "--format=%s", "HEAD").startswith("AD-60 run 110 records:")
numstat = git("show", "--numstat", "--format=", "HEAD").strip().split("\n")
tools = sorted(p.name for p in (W / "tmp").glob("r110*.py"))
assert {"r110.py", "r110_prewrite.py", "r110_spotcheck.py", "r110_seed.py", "r110_seeded.py", "r110_memory.py", "r110_evidence.py", "r110_hash_flow.py", "r110_receipt.py", "r110_labels.py"} <= set(tools), tools
fresh(f"tools-{RUN}-sha256.txt", "".join(f"{hashlib.sha256((W / 'tmp' / name).read_bytes()).hexdigest()} *tool-{RUN}-{name}\n" for name in tools))
copied.append(f"tools-{RUN}-sha256.txt")
labels = text(E / f"labels-{RUN}.txt").strip().split("\n")
release = [line for line in text(W / "logs" / f"{PREFIX}-release.log").split("\n") if "nhả khóa lúc" in line]
assert len(release) == 1, release
T, D, N, AG, OBS = facts["tests"], facts["default"], facts["facts"], facts["agent"], facts["tests"]["timing"]
spot = re.search(r"RESULT: spotcheck-110: (\d+) ok, (\d+) failed", text(E / "spotcheck-110.txt"))
seeded = re.search(r"RESULT: seeded clone: (\d+) failed = (\d+) caused by the four seeds \+ (\d+) commit identity; True", text(E / "spotcheck-110-seeded.txt"))
scan = re.search(r"files scanned (\d+) \| files holding the token 1 \['logs/AD-60q-run-begin.out'\]\r?\nSCAN clean", text(E / "token-scan-110.txt"))
assert spot and seeded and scan, (spot, seeded, scan)
final = re.search(r"files scanned (\d+) \| files holding the token 1 \['logs/AD-60q-run-begin.out'\]\r?\nSCAN clean", text(E / "token-scan-110-final.txt"))  # the scan made after the memory and feedback writes
assert final, "no clean final token scan"
lines = [
    f"Lượt {RUN} (AD-60q), hạng mục AD-60: nút «Rút lại» của trang `#/influence` trên thẻ kết quả đang `declared` (phần `details.influence-outcome-withdraw` với ô lý do, gửi kèm phiên bản đang thấy tới route `PUT …/outcomes/<id>/withdraw`; "
    f"thẻ hiện «Đã rút lại» kèm lý do, giờ và người rút); commit riêng trước guard; không migration, không fingerprint mới (tệp dưới `app/static`). Số lấy từ tệp số đo của lượt (closing-facts-{RUN}.json) do script đọc từ log, không gõ tay.",
    f"Phiếu trước mã: {git('log', '-1', '--format=%h %ci', facts['sheet']).strip()} (chỉ sổ: trường 8 và 11). Commit hạng mục: {git('log', '-1', '--format=%h %ci', CODE).strip()} (hai tệp). Commit ghi sổ: {git('log', '-1', '--format=%h %ci', 'HEAD').strip()} (ba tệp: sổ, lưu trữ, bài học; {len(numstat)} dòng tệp trong numstat).",
    f"Test: hành trình đo lường đỏ trên trang cũ ở phần rút ({T['red'][0]} lỗi, {T['red'][4]} s), đạt với nút ({T['journey'][1]} đạt, {T['journey'][4]} s); cả năm hành trình của tệp {T['all'][1]} đạt ({T['all'][4]} s); hành trình brief {T['brief'][1]} đạt ({T['brief'][4]} s); ruff đạt. "
    f"{T['pictures']} ảnh và 5 tệp số đo ở `$W/evidence/AD-60/screens-110/`; số đo nhận-đến-thẻ: ghi kết quả {OBS['add_outcome_to_card_ms']} ms, đối soát {OBS['reconcile_to_card_ms']} ms, trang cũ bị từ chối {OBS['stale_reconcile_to_card_ms']} ms, rút lại {OBS['withdraw_to_card_ms']} ms, trang cũ rút bị từ chối {OBS['stale_withdraw_to_card_ms']} ms. Ảnh thẻ khai, thẻ đối soát, thẻ đã rút ở ba bề rộng, sáng và tối (18 ảnh); bốn ảnh đã mở xem.",
    f"Bộ mặc định trên cây sạch `{CODE}`: {facts['floor'][0]} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, {D['subtests']} subtest đạt ({D['seconds']} s); sàn không đổi số (lượt trang). Chạy chung với một phiên khác đang dựng video trên cùng máy nên chậm (5% lúc 10:07, hết lúc 10:22).",
    "Gọi mô hình: 0 lần (đo trước và sau lượt bằng lệnh docker; container mô hình không chạy).",
    f"Chạy thử của script chốt: {len(DRIES)} lần ({len(RAN)} chạy hết: lần 4 tạm với số dự kiến của bộ mặc định, các lần 6, 7, 8 với số đo thật; {len(STOPPED)} dừng bởi assert của chính script: hai lỗi của chính script chốt được bắt (mã lượt ghi bằng phép trừ gõ tay, số giây có dấu chấm), xem dry-runs-{RUN}.log). "
    f"Bản tạm (lần 4) đọc trọn; các khác biệt từ bản đó tới bản thật đọc theo từng từ (compare-{RUN}.txt). Kiểm trước khi ghi đạt: PRE-WRITE OK: True.",
    f"Nhả khóa: {release[0]}",
    "Nhãn: " + " | ".join(labels),
    f"Tác tử đọc sổ (Explore, chỉ đọc): {N['lines']} dòng bọc, {AG['agent_tokens']} token, {AG['agent_tool_uses']} lần dùng công cụ, {AG['agent_seconds']} s; báo cáo lưu nguyên văn ở agent-{RUN}-read.txt. "
    "Sáu nhận xét của bản đọc kiểm bằng lệnh trước khi dùng: một đúng và đã sửa ở hai chỗ (checkpoint ghi mức 6 của dòng PR & Influence trong khi lab ở mức 7; dòng «Lab» thiếu phép đo migrate của lượt 109); "
    "hai không phải lỗi (vị trí review 8 lần thứ 14: bộ đếm đọc 0 sau lượt review 107 nên lần thứ 14 mở ở đầu lượt 115; hai câu «Chưa có người chấm.» là hai phép đo); ba đã biết và để nguyên (AD-52 ghi `OPEN`; quy tắc sáu mươi phút và mẫu `r90.py` đứng hai lần; số trung bình của bản rà 32).",
    f"Spot check sổ đã commit: {spot.group(1)} đạt, {spot.group(2)} lỗi (spotcheck-{RUN}.txt); bản sao tạm có bốn lỗi cấy: {seeded.group(1)} phép đỏ = {seeded.group(2)} do bốn lỗi cấy + {seeded.group(3)} do nhận diện commit (spotcheck-{RUN}-seeded.txt). "
    "Năm kỳ vọng sai của chính phép kiểm được sửa trước khi ghi nhận kết quả (đếm một khóa số đo trùng chuỗi con; tệp số đo giữ số dưới `steps`; hàng trường mới = hàng cũ bỏ `|` cuối cộng phần mới; đầu mới của dòng «Sàn test» thay ba chữ «chạy lại ở»; dòng phép đo chèn lên trên dòng cũ).",
    f"Quét token sau khi nhả khóa: {scan.group(1)} tệp; quét lại sau khi ghi bộ nhớ và ghi chú phản hồi: {final.group(1)} tệp; token chỉ ở tệp run-begin.",
    "Giới hạn: mã do chính phiên làm việc viết, chưa có người phản biện độc lập; AD-60 còn IN_PROGRESS (tài liệu module chưa nói lối rút lại, dòng MKT-14 ở hai tệp trạng thái, đóng L3); "
    "bộ PostgreSQL đầy đủ chưa chạy lại cho dòng influence ở phiên bản 7 (chỉ hai tệp phép thử của dòng ở lượt 109); ảnh: bốn trong 18 ảnh thẻ đã mở xem, các ảnh chỉ được chụp; "
    "cục bộ trên main, chưa đẩy lên GitHub; "
    f"sổ đọc trọn bởi một tác tử chỉ đọc ({N['lines']} dòng bọc), phiên chính đối chiếu bằng khác biệt với commit ghi sổ của lượt 109 và đọc từng dòng mình sửa.",
    f"Bằng chứng chép vào evidence/AD-60 với nhãn lượt {RUN}: {len(copied)} tệp (tệp chứa token không chép; quét token trước mỗi lần chép).",
]
summary = "\n".join(lines) + "\n"
assert secret not in summary
fresh(f"summary-lines-{RUN}.txt", summary)
print(f"evidence of run {RUN}: {len(copied)} files incl. summary-lines-{RUN}.txt; tools hashed: {len(tools)}; dry logs: {len(DRIES)} ({len(RAN)} ran through, {len(STOPPED)} stopped)")

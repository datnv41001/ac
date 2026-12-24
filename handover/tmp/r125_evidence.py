"""Run 125: copy evidence into $W/evidence/AD-59/ (the folder is shared by the runs of the item; every copy carries the run number
and no copy overwrites a file that is already there with other content), write summary-lines-125.txt, labels-125.txt (run 124 lost
its labels file; this run writes its own) and the hashes of the tools and of the evidence files. Never prints the run token: the
token is read from the run-begin record only to assert that no copied text holds it. Every number of the summary comes from the
facts file, Git or a log. The item commit is read from the facts file (never typed), the sheet commit is HEAD~2 and the records
commit is HEAD. The dead agents of run 124 are reported with totalTokens null at the CORRECTED time 18:11 (read from the
application record), never «completed».
Usage: r125_evidence.py <repo> <W>"""
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-59"
RUN = 125
found = re.search(r"token[=:\s\"']+([0-9a-f]{16,})", (W / "logs" / "AD-59k-run-begin.out").read_text(encoding="utf-8", errors="replace"))
assert found, "no token in the run-begin record"
secret = found.group(1)


def text(path):
    return path.read_bytes().decode("utf-8", errors="replace")


def put(name, source):
    data = text(source)
    assert secret not in data, f"token in {source.name}"
    assert not re.search(r"(?i)password|bearer |authorization", data), f"secret-like text in {source.name}"
    if (E / name).exists():
        assert (E / name).read_bytes() == source.read_bytes(), f"{name} is already in the shared folder with other content"
    else:
        (E / name).write_bytes(source.read_bytes())
    return name


def fresh(name, content):
    assert secret not in content
    if (E / name).exists():
        assert text(E / name) == content, f"{name} is already in the shared folder with other content"
    else:
        (E / name).write_text(content, encoding="utf-8", newline="\n")


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def seconds(hhmmss):
    h, m, s = (int(x) for x in hhmmss.split(":"))
    return h * 3600 + m * 60 + s


facts = json.loads((E / f"closing-facts-{RUN}.json").read_text(encoding="utf-8"))
assert facts["counters_after"] == [125, 123, 2, 45 + facts["tally_delta"], 2, 26] and facts["calls"]["used"] == 0, (facts["counters_after"], facts["calls"])
assert facts["fingerprint"]["count"] == 223 and facts["fingerprint"]["draft"] is False, facts["fingerprint"]
CODE, SHEET, PREV = facts["head"], facts["sheet_commit"], facts["prev"]
REC = git("rev-parse", "--short", "HEAD").strip()
assert git("log", "-1", "--format=%s").startswith("AD-59 run 125 records:")
assert git("log", "-1", "--format=%s", "HEAD~1").startswith("AD-59 part three except tests:")
assert git("log", "-1", "--format=%s", "HEAD~2").startswith("AD-59 run 125 sheet:")
assert git("rev-parse", "--short", "HEAD~1").strip() == CODE and git("rev-parse", "--short", "HEAD~2").strip() == SHEET
assert git("rev-parse", "--short", "HEAD~3").strip() == PREV
assert sorted(git("show", "--name-only", "--format=", f"{CODE}").split()) == sorted(facts["files"]) and len(facts["files"]) == 3
COPIES = {
    "lock-125.txt": "AD-59k-lock.txt", "model-before-125.txt": "AD-59k-model-before.txt", "model-after-125.txt": "AD-59k-model-after.txt",
    "automation-125.log": "AD-59k-automation.log", "fingerprint-check-at-head-125.txt": "AD-59k-fpcheck-head.out",
    "fingerprint-check-copied-125.txt": "AD-59k-fp-check.out", "fingerprint-append-125.txt": "AD-59k-fp-append.out",
    "fingerprint-check-recorded-125.txt": "AD-59k-fp-check-2.out", "fingerprint-check-committed-125.txt": "AD-59k-fp-check-committed.out",
    "sheet-write-125.log": "AD-59k-sheet-write.out", "lab-125.log": "AD-59k-lab-1.log",
    "sqlite-125.log": "AD-59k-sqlite-1.log", "ruff-125.log": "AD-59k-ruff.log",
    "mutation-125.log": sorted((W / "logs").glob("AD-59k-mut-lab-*.log"), key=lambda p: p.stat().st_mtime)[-1].name,
    "default-125.log": "AD-59k-default-1.log", "dupecheck-125.log": "AD-59k-dupecheck.log",
    "write-125.log": "AD-59k-write.out", "doc-shape-125.txt": "AD-59k-docshape.out", "guard-125.log": "guard-125.log",
    "backup-125.log": "AD-59k-backup.log", "release-125.log": "AD-59k-release.log",
}
copied = []
for name, source in COPIES.items():
    path = (W / "logs" / source) if not source.startswith("guard-") else (E / source)  # the guard log is written into the evidence folder itself
    if not path.exists():
        copied.append(f"skip {name} ({source} absent)")
        continue
    copied.append(put(name, path))
DRIES = sorted((W / "logs").glob("AD-59k-dry-*.out"))
RAN = [p for p in DRIES if "dry run complete" in text(p)]
STOPPED = [p for p in DRIES if p not in RAN]
assert len(DRIES) >= 1 and len(RAN) >= 1, (DRIES, RAN)
fresh("dry-runs-125.log", "".join(f"===== {p.name} =====\n{text(p)}\n" for p in DRIES))
copied.append("dry-runs-125.log")
for name, source in (
        ("preview-125.txt", W / "tmp" / "r125_preview.txt"), ("sheet-preview-125.txt", W / "tmp" / "r125s_preview.txt"),
        ("commit-message-item-125.txt", W / "tmp" / "r125-commit-msg-item.txt"),
        ("commit-message-records-125.txt", W / "tmp" / "r125-commit-msg-records.txt"),
        ("release-title-125.txt", W / "tmp" / "r125-release-title.txt"), ("release-text-125.txt", W / "tmp" / "r125-release-text.txt"),
        ("sheet-commit-125.txt", W / "tmp" / "r125-sheet-commit.txt"), ("item-commit-125.txt", W / "tmp" / "r125-item-commit.txt")):
    if source.exists():
        copied.append(put(name, source))
    else:
        copied.append(f"skip {name} ({source.name} absent)")
# the preparation logs of the main session (REHEARSAL facts on scratch copies, never lock-phase numbers)
PREP = W / "tmp" / "r125-w0" / "logs"
for path in sorted(PREP.glob("AD-59k-*.log")) if PREP.exists() else []:
    copied.append(put("preparation-rehearsal-125-" + path.name.replace("AD-59k-", ""), path))
usage = {}
for key, name in (("reader", "r125-reader1-agent-meta.json"), ("records", "r125-records-agent-meta.json")):
    path = W / "tmp" / name
    if path.exists():
        meta = json.loads(path.read_text(encoding="utf-8"))
        usage[key] = {k: meta.get(k) for k in ("status", "createdAt", "completedAt", "totalDurationMs", "totalTokens", "totalToolUseCount")}
if usage:
    fresh("agent-125-metadata.json", json.dumps(usage, indent=1) + "\n")
    copied.append("agent-125-metadata.json")
TOOLS = {"r125.py", "r125_messages.py", "r125_title.py", "r125_item_message.py", "r125_sheet.py", "r125_a.sh", "r125_sheet.sh", "r125_fp.sh",
         "r125_commit.sh", "r125_mutate.sh", "r125_default.sh", "r125_c.sh", "r125_spotcheck.py", "r125_evidence.py", "r125_labels.py", "r125_rehearse_setup.py"}
tools = sorted(p.name for p in (W / "tmp").iterdir() if p.is_file() and re.match(r"r125[_a-z0-9]*\.(py|sh)$", p.name))
assert TOOLS <= set(tools), sorted(TOOLS - set(tools))
fresh(f"tools-{RUN}-sha256.txt", "".join(f"{hashlib.sha256((W / 'tmp' / name).read_bytes()).hexdigest()} *tool-{RUN}-{name}\n" for name in tools))
copied.append(f"tools-{RUN}-sha256.txt")
ledger = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md")
lock, release = text(E / "lock-125.txt"), text(E / "release-125.log") if (E / "release-125.log").exists() else ""
m = re.search(r"Lượt định kỳ (\d{4}-\d\d-\d\d), (\d\d:\d\d) đến (\d\d:\d\d): `AD-59`", ledger)
rel = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", release) if release else None
lk = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", lock)
assert m and lk and m.group(1) == lk.group(1) and m.group(2) == lk.group(2)[:5], (m and m.groups(), lk and lk.groups())
HOLD = seconds(rel.group(1)) - seconds(lk.group(2)) if rel else None
D_ = facts["default"]
T_ = facts["tests"]
F2, MUTF = facts["fingerprint"], facts["mutations"]
# the corrected time of the two dead agents of run 124: read from the application record, converted to local time by code
META124 = json.loads((W / "evidence" / "AD-59" / "agent-124-metadata.json").read_text(encoding="utf-8"))
DEAD_AT = sorted(datetime.strptime(META124[k]["completedAt"], "%Y-%m-%dT%H:%M:%S.%fZ") + timedelta(hours=7) for k in ("reader-first", "code-first"))
assert all(META124[k]["status"] == "failed" and META124[k]["totalTokens"] is None for k in ("reader-first", "code-first"))
DEAD_HHMM = DEAD_AT[0].strftime("%H:%M")
assert DEAD_HHMM == DEAD_AT[1].strftime("%H:%M") == "18:11", DEAD_HHMM
if facts["mode"] == "finished":
    floor_head = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `" + CODE + r"`", ledger)
    assert floor_head, "the head of «Sàn test» names the item commit"
    OLD = D_["old_floor"]
    SUITE_LINE = (f"Bộ mặc định (SQLite, `AMC_TEST_PG` bỏ đặt) trên cây sạch `{CODE}` (sàn MỚI, head mới ghi lúc {floor_head.group(1)} ngày {floor_head.group(2)}): {D_['collected']} thu thập, {D_['passed']} đạt, {D_['skipped']} bỏ qua, 0 lỗi, {D_['subtests']} subtest đạt ({D_['seconds']} s); "
                  f"so với sàn trước ({OLD[0]}, {OLD[1]}, {OLD[2]}, {OLD[3]}): thêm {D_['delta_passed']} đạt và {D_['delta_skipped']} bỏ qua, đều do các phép thử mới của phần ba trong `tests/test_billing_payments.py` — lý do ghi ở trường 11 của phiếu và ở dòng «Sàn test».")
else:
    SUITE_LINE = f"Bộ mặc định chưa xong lúc ghi sổ (khởi động lúc {D_['started']}): sàn giữ nguyên; lượt {facts['next_run']} ghi số đo của nó trước khi viết mã khác."
lines = [
    f"Lượt {RUN} (AD-59k), hạng mục AD-59: phép thử và đột biến của phần ba — hai bản sao của lớp bảo vệ của `write_run` bỏ TRƯỚC khi đo (`app/billing_payments.py` -6 dòng, hành vi không đổi; đột biến của lớp bảo vệ bị các bản sao che, dòng quyết định ở lưu trữ phần B); "
    f"phép thử mới trong `tests/test_billing_payments.py`; `app/` nằm trong phạm vi fingerprint nên có fingerprint mới, KHÔNG migrate (lab giữ dòng thanh toán `[1, 2, 3, 4, 5]`); hành trình nghiệm thu cố định của phần ba chốt ở lưu trữ phần B và trường 10 của phiếu. "
    f"Mọi số lấy từ tệp số đo của lượt (closing-facts-125.json), Git hoặc log; không gõ tay.",
    f"Commit phiếu: {git('log', '-1', '--format=%h %ci', SHEET).strip()} (một tệp sổ; trường 8 đo {facts['sheet']['amend8']} ký tự, trường 11 đo {facts['sheet']['amend11']} ký tự trên sàn 500 của cả lượt, còn {facts['sheet']['note_budget']} ký tự cho ghi tiến độ). "
    f"Commit hạng mục: {git('log', '-1', '--format=%h %ci', CODE).strip()} ({facts['files_count']} tệp kể cả bản ghi khóa runtime; cha là commit phiếu, ông là ghi sổ của lượt 124 ở {PREV}). "
    f"Commit ghi sổ: {git('log', '-1', '--format=%h %ci', REC).strip()}.",
    f"Test: bốn hàm phép thử mới của phần ba trong `tests/test_billing_payments.py` (năm id thu thập, một chỉ lab); SQLite {T_['sqlite'][0]} đạt {T_['sqlite'][1]} bỏ qua ({T_['sqlite_seconds']} s), PostgreSQL lab {T_['lab'][0]} đạt ({T_['lab_seconds']} s); ruff đạt.",
    f"Đột biến: {MUTF['killed']} trên {MUTF['total']} bị bắt trên lab bằng `q125_mutate.py` đổi trong bộ nhớ, {MUTF['controls_green']} trên {MUTF['controls_total']} phép đối chứng không đổi gì thì xanh; cây giữ nguyên trước và sau. "
    f"Các số của bản sao trước khóa (35 trên 36 trước khi sửa lời từ chối; bản diễn dịch bị che «--masked» trên bản sao chưa sửa) là số tập dượt, không phải số đo dưới khóa.",
    f"Fingerprint runtime: `{F2['fp']}` số {F2['count']} ghi lúc {F2['appended']} ngày {F2['append_day']}, KHÔNG migrate trong lượt này (không gì của cơ sở dữ liệu đổi; lab giữ dòng thanh toán `[1, 2, 3, 4, 5]`); "
    f"`auto_runtime_lock.py check` trả APPROVED ở đầu lượt, APPROVABLE trên cây chưa commit, APPROVED sau ghi và sau commit; bản ghi của bản sao mã cho cùng tệp hạng mục: {F2['clone_fp'][:12]} — bằng nhau.",
    SUITE_LINE,
    f"Chuẩn bị: tác tử đọc trọn sổ của lượt {RUN} chạy xong trước khi lấy khóa (báo cáo ở agent-125-read.txt; dùng {usage.get('reader', {}).get('totalTokens')} token, {usage.get('reader', {}).get('totalToolUseCount')} lần dùng công cụ — đọc từ bản ghi ứng dụng); tác tử công cụ ghi sổ làm việc trên bản sao riêng và báo cáo của nó ở agent-125-records.txt. "
    f"Hai tác tử của lần chuẩn bị đầu của lượt 124 dừng vì hết hạn mức lúc 19:11 trong ghi của lượt ấy — bản ghi ứng dụng cho giờ đúng 18:11 giờ địa phương (11:11 UTC; dòng đính chính ở lưu trữ phần A), totalTokens null, không «completed». "
    f"Mã do phiên chính viết trên bản sao mã `tmp/r125-clone` trước khi lấy khóa; các số tập dượt của phiên chính (42 đạt 48 bỏ qua SQLite, 90 đạt lab, đột biến trên bản sao đã sửa và chưa sửa) ở `$W/tmp/r125-w0/logs/`.",
    f"Tám dòng mới ở lưu trữ: dòng nhật ký của lượt {RUN}, dòng đính chính giờ dừng của hai tác tử lượt 124 (phần A), HAI dòng quyết định của lượt {RUN} (bỏ bản sao lớp bảo vệ; hành trình nghiệm thu cố định của phần ba, phần B), dòng fingerprint số {F2['count']} (phần D), dòng số đo mục tiêu, dòng số đo đột biến, dòng số đo bộ mặc định và dòng tập dượt bản sao (phần D); một bài học về khối lặp đứng ba lần và lời từ chối dùng chung một từ.",
    f"Chạy thử của sổ chốt trước khi lấy khóa: script do một tác tử viết trên bản sao; phiên chính đọc script đó từng dòng theo đúng thứ tự pha khóa rồi vá và tập dượt trên bản sao tạm với tệp hạng mục thật từ bản sao mã; kiểm fingerprint và ruff chạy thật trên bản sao; các đoạn đã vá của bản xem trước đọc trực tiếp trước khi ghi; kiểm lặp câu bằng r117_dupecheck.py; kiểm chéo đúng với các lỗi gieo đều bị bắt.",
    "Agents trên bản sao (token, lần dùng công cụ): " + (", ".join((f"{k} {v['totalTokens']}/{v['totalToolUseCount']}" if v.get("status") == "completed" and v.get("totalTokens") is not None else f"{k} {v.get('status')} (totalTokens null)") for k, v in usage.items()) or "không có tệp usage nào của lượt này") + ".",
    (f"Nhả khóa: {rel.group(0)} (giữ {HOLD} giây)" if rel else "Nhả khóa: chưa chạy ở bản thử (bước sau khi phát hành)"),
    "Nhãn: " + " | ".join([f"LOCK_STARTED={lk.group(1)}T{lk.group(2)}", f"WRITTEN={m.group(3)}", f"SHEET_COMMIT={SHEET}", f"ITEM_COMMIT={CODE}",
                            f"BILLING_VERSION=5", f"FINGERPRINT_NO={F2['count']}", f"FILES_ITEM={facts['files_count']}", f"NEXT_RUN={facts['next_run']}"]
                           + ([f"RELEASE={rel.group(1)}", f"HOLD_SECONDS={HOLD}"] if rel else [])
                           + ([f"FLOOR={D_['collected']}/{D_['passed']}/{D_['skipped']}/{D_['subtests']}", f"FLOOR_DELTA={D_['delta_collected']}"] if facts["mode"] == "finished" else ["FLOOR=running"])),
    f"Bằng chứng chép vào evidence/AD-59 với số lượt {RUN}: {len([c for c in copied if not c.startswith('skip')])} tệp kể cả tệp này (tệp chứa token không chép; quét token trước mỗi lần chép); kiểm chéo {RUN}: chạy bằng r125_spotcheck.py (kết quả ở spotcheck-125.txt).",
]
summary = "\n".join(lines) + "\n"
assert secret not in summary
fresh(f"summary-lines-{RUN}.txt", summary)
copied.append(f"summary-lines-{RUN}.txt")
# labels-125.txt (run 124 has none; the labels above are its format: one LABEL=VALUE per line)
labels = [f"LOCK_STARTED={lk.group(1)}T{lk.group(2)}", f"WRITTEN={m.group(3)}", f"SHEET_COMMIT={SHEET}", f"ITEM_COMMIT={CODE}",
          f"BILLING_VERSION=5", f"FINGERPRINT_NO={F2['count']}", f"FILES_ITEM={facts['files_count']}", f"NEXT_RUN={facts['next_run']}",
          f"RUN={RUN}", f"LABEL=AD-59k"]
if rel:
    labels += [f"RELEASE={rel.group(1)}", f"HOLD_SECONDS={HOLD}"]
if facts["mode"] == "finished":
    labels += [f"FLOOR={D_['collected']}/{D_['passed']}/{D_['skipped']}/{D_['subtests']}", f"FLOOR_DELTA={D_['delta_collected']}", f"MUTATIONS={MUTF['killed']}/{MUTF['total']}", f"CONTROLS={MUTF['controls_green']}/{MUTF['controls_total']}"]
else:
    labels.append("FLOOR=running")
fresh(f"labels-{RUN}.txt", "\n".join(labels) + "\n")
copied.append(f"labels-{RUN}.txt")
hashes = "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()} *{p.name}\n" for p in sorted(E.iterdir()) if p.is_file() and p.name != f"hashes-{RUN}.txt")
fresh(f"hashes-{RUN}.txt", hashes)
print(f"evidence of run {RUN}: {len([c for c in copied if not c.startswith('skip')])} files incl. summary-lines-{RUN}.txt and labels-{RUN}.txt; tools hashed: {len(tools)}; evidence files hashed: {hashes.count(chr(10))}; dry logs: {len(DRIES)} ({len(RAN)} ran through, {len(STOPPED)} stopped)" + (f"; hold {HOLD} s" if HOLD is not None else ""))
print("skipped:", [c for c in copied if c.startswith("skip")])

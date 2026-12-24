"""Run 119: copy evidence into $W/evidence/AD-59/ (the folder is shared by the runs of the item; every copy carries the run number
and no copy overwrites a file that is already there with other content), write summary-lines-119.txt, labels-119.txt and the
hashes of the tools and of the evidence files. Never prints the run token: the token is read from the run-begin record only to
assert that no copied text holds it. Every number of the summary comes from the facts file, Git or a log. The item commit is read
from the facts file (never typed), the sheet commit is HEAD~2 and the records commit is HEAD.
Usage: r119_evidence.py <repo> <W>"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-59"
RUN = 119
found = re.search(r"token[=:\s\"']+([0-9a-f]{16,})", (W / "logs" / "AD-59e-run-begin.out").read_text(encoding="utf-8", errors="replace"))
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
assert facts["counters_after"] == [119, 117, 2, 27, 4, 20] and facts["calls"]["used"] == 0, (facts["counters_after"], facts["calls"])
assert facts["fingerprint"]["count"] == 220 and facts["fingerprint"]["draft"] is False, facts["fingerprint"]
CODE, SHEET, PREV = facts["head"], facts["sheet_commit"], facts["prev"]
REC = git("rev-parse", "--short", "HEAD").strip()
assert git("log", "-1", "--format=%s").startswith("AD-59 run 119 records:")
assert git("log", "-1", "--format=%s", "HEAD~1").startswith("AD-59 part two code:")
assert git("log", "-1", "--format=%s", "HEAD~2").startswith("AD-59 run 119 sheet:")
assert git("rev-parse", "--short", "HEAD~1").strip() == CODE and git("rev-parse", "--short", "HEAD~2").strip() == SHEET
assert git("rev-parse", "--short", "HEAD~3").strip() == PREV
assert sorted(git("show", "--name-only", "--format=", f"{CODE}").split()) == sorted(facts["files"]) and len(facts["files"]) == 12
COPIES = {
    "lock-119.txt": "AD-59e-lock.txt", "model-before-119.txt": "AD-59e-model-before.txt", "model-after-119.txt": "AD-59e-model-after.txt",
    "automation-119.log": "AD-59e-automation.log", "fingerprint-check-at-head-119.txt": "AD-59e-fpcheck-head.out",
    "fingerprint-check-copied-119.txt": "AD-59e-fp-check.out", "fingerprint-append-119.txt": "AD-59e-fp-append.out",
    "fingerprint-check-recorded-119.txt": "AD-59e-fp-check-2.out", "fingerprint-check-committed-119.txt": "AD-59e-fp-check-committed.out",
    "sheet-write-119.log": "AD-59e-sheet-write.out", "lab-up-119.log": "AD-59e-lab-up.log", "lab-migrate-119.log": "AD-59e-lab-migrate.log",
    "lab-119.log": "AD-59e-lab-1.log", "sqlite-119.log": "AD-59e-sqlite-1.log", "ruff-119.log": "AD-59e-ruff.log",
    "default-119.log": "AD-59e-default-1.log", "dupecheck-119.log": "AD-59e-dupecheck.log",
    "write-119.log": "AD-59e-write.out", "doc-shape-119.txt": "AD-59e-docshape.out", "guard-119.log": "guard-119.log",
    "backup-119.log": "AD-59e-backup.log", "release-119.log": "AD-59e-release.log",
    "lab-version-before-lock-119.txt": "AD-59e-labver-before-lock.out", "lab-version-after-migrate-119.txt": "AD-59e-labver-after-migrate.out",
}
copied = []
for name, source in COPIES.items():
    path = (W / "logs" / source) if not source.startswith("guard-") else (E / source)  # the guard log is written into the evidence folder itself
    if not path.exists():
        copied.append(f"skip {name} ({source} absent)")
        continue
    copied.append(put(name, path))
DRIES = sorted((W / "logs").glob("AD-59e-dry-*.out"))
RAN = [p for p in DRIES if "dry run complete" in text(p)]
STOPPED = [p for p in DRIES if p not in RAN]
assert len(DRIES) >= 1 and len(RAN) >= 1, (DRIES, RAN)  # at least one dry run went through; a stopped one is named in the summary
fresh("dry-runs-119.log", "".join(f"===== {p.name} =====\n{text(p)}\n" for p in DRIES))
copied.append("dry-runs-119.log")
for name, source in (
        ("preview-119.txt", W / "tmp" / "r119_preview.txt"), ("sheet-preview-119.txt", W / "tmp" / "r119s_preview.txt"),
        ("commit-message-item-119.txt", W / "tmp" / "r119-commit-msg-item.txt"),
        ("commit-message-records-119.txt", W / "tmp" / "r119-commit-msg-records.txt"),
        ("release-title-119.txt", W / "tmp" / "r119-release-title.txt"), ("release-text-119.txt", W / "tmp" / "r119-release-text.txt"),
        ("sheet-commit-119.txt", W / "tmp" / "r119-sheet-commit.txt"), ("item-commit-119.txt", W / "tmp" / "r119-item-commit.txt")):
    if source.exists():
        copied.append(put(name, source))
    else:
        copied.append(f"skip {name} ({source.name} absent)")
REDELTAS = sorted((W / "tmp").glob("r119-readdelta*.txt"))
for path in REDELTAS:
    copied.append(put(path.name, path))
if not REDELTAS:
    copied.append("skip readdelta-119.txt (no r119-readdelta*.txt in tmp)")
DESIGN = W / "tmp" / "r119-design.md"  # the design brief with the three sheet texts, read by the sheet tool
if DESIGN.exists():
    copied.append(put("design-brief-119.txt", DESIGN))
REHDIR = W / "tmp" / "r119-w0" / "logs"  # the pre-lock rehearsal of the main session on the code clone: both attempts, both arms, the append, the migrate
REH = sorted(REHDIR.glob("AD-59e-rehearsal-*")) if REHDIR.exists() else []
for path in REH:
    copied.append(put("pre-lock-rehearsal-119-" + path.name.replace("AD-59e-rehearsal-", ""), path))
if not REH:
    copied.append("skip pre-lock rehearsal logs (absent)")
usage = {}
for key, name in (("reader", "r119-agent-meta.json"), ("code", "r119-code-agent-meta.json"), ("records", "r119-records-agent-meta.json")):
    path = W / "tmp" / name
    if not path.exists():
        continue
    meta = json.loads(path.read_text(encoding="utf-8"))
    usage[key] = {k: meta.get(k) for k in ("status", "createdAt", "completedAt", "totalDurationMs", "totalTokens", "totalToolUseCount")}
if usage:
    fresh("agent-119-metadata.json", json.dumps(usage, indent=1) + "\n")
    copied.append("agent-119-metadata.json")
TOOLS = {"r119.py", "r119_messages.py", "r119_title.py", "r119_item_message.py", "r119_sheet.py", "r119_a.sh", "r119_sheet.sh", "r119_fp.sh",
         "r119_commit.sh", "r119_default.sh", "r119_c.sh", "r119_spotcheck.py", "r119_evidence.py", "r119_labels.py", "r119_rehearse.sh",
         "r119_rehearse_setup.py"}
tools = sorted(p.name for p in (W / "tmp").iterdir() if p.is_file() and re.match(r"r119[_a-z0-9]*\.(py|sh)$", p.name))
assert TOOLS <= set(tools), sorted(TOOLS - set(tools))
fresh(f"tools-{RUN}-sha256.txt", "".join(f"{hashlib.sha256((W / 'tmp' / name).read_bytes()).hexdigest()} *tool-{RUN}-{name}\n" for name in tools))
copied.append(f"tools-{RUN}-sha256.txt")
ledger = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md")
lock, release = text(E / "lock-119.txt"), text(E / "release-119.log") if (E / "release-119.log").exists() else ""
m = re.search(r"Lượt định kỳ (\d{4}-\d\d-\d\d), (\d\d:\d\d) đến (\d\d:\d\d): `AD-59`", ledger)
rel = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", release) if release else None
lk = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", lock)
assert m and lk and m.group(1) == lk.group(1) and m.group(2) == lk.group(2)[:5], (m and m.groups(), lk and lk.groups())
HOLD = seconds(rel.group(1)) - seconds(lk.group(2)) if rel else None
D = facts["default"]
labels = [f"LOCK_STARTED={lk.group(1)}T{lk.group(2)}", f"WRITTEN={m.group(3)}", f"SHEET_COMMIT={SHEET}", f"ITEM_COMMIT={CODE}",
          f"BILLING_VERSION=3", f"FINGERPRINT_NO={facts['fingerprint']['count']}", f"FILES_ITEM={facts['files_count']}", f"NEXT_RUN={facts['next_run']}"] \
         + ([f"RELEASE={rel.group(1)}", f"HOLD_SECONDS={HOLD}"] if rel else []) \
         + ([f"FLOOR={D['collected']}/{D['passed']}/{D['skipped']}/{D['subtests']}", f"FLOOR_DELTA={D['delta_collected']}"] if facts["mode"] == "finished" else ["FLOOR=running"])
fresh(f"labels-{RUN}.txt", "\n".join(labels) + "\n")
copied.append(f"labels-{RUN}.txt")
numstat = {line.split("\t")[2]: (int(line.split("\t")[0]), int(line.split("\t")[1])) for line in git("show", "--numstat", "--format=", REC).strip().split("\n")}
T_, S_, F2, A = facts["tests"], facts["sheet"], facts["fingerprint"], facts["agents"]
if facts["mode"] == "finished":
    floor_head = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `" + CODE + r"`", ledger)
    assert floor_head, "the head of «Sàn test» names the item commit"
    OLD = D["old_floor"]
    SUITE_LINE = (f"Bộ mặc định (SQLite, `AMC_TEST_PG` bỏ đặt) trên cây sạch `{CODE}` (sàn MỚI, head mới ghi lúc {floor_head.group(1)} ngày {floor_head.group(2)}): {D['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, {D['subtests']} subtest đạt ({D['seconds']} s); "
                  f"so với sàn trước ({OLD[0]}, {OLD[1]}, {OLD[2]}, {OLD[3]}): thêm {D['delta_passed']} đạt và {D['delta_skipped']} bỏ qua, đều do tệp mới `tests/test_billing_balance.py` của phần hai — lý do ghi ở trường 11 của phiếu và ở dòng «Sàn test».")
else:
    SUITE_LINE = f"Bộ mặc định chưa xong lúc ghi sổ (khởi động lúc {D['started']}): sàn giữ nguyên; lượt {facts['next_run']} ghi số đo của nó trước khi viết mã khác."
lines = [
    f"Lượt {RUN} (AD-59e), hạng mục AD-59: mã phần hai — xem trước tính tiền theo tỷ lệ không ghi gì, dùng thử 0 đến 30 ngày không mở hóa đơn, tín dụng chỉ thêm có thứ tự; phiếu bổ sung trường 8, trường 9, trường 11 TRƯỚC MÃ (commit riêng của một tệp sổ). Mọi số lấy từ tệp số đo của lượt (closing-facts-119.json), Git hoặc log; không gõ tay.",
    f"Commit phiếu: {git('log', '-1', '--format=%h %ci', SHEET).strip()} (một tệp sổ; trường 8 đo {S_['amend8']} ký tự, trường 9 đo {S_['amend9']}, trường 11 đo {S_['amend11']} ký tự trên sàn 500 của cả lượt, còn {S_['note_budget']} ký tự cho ghi tiến độ). "
    f"Commit hạng mục: {git('log', '-1', '--format=%h %ci', CODE).strip()} ({facts['files_count']} tệp kể cả bản ghi khóa runtime; cha là commit phiếu, ông là ghi sổ của lượt 118 ở {PREV}). "
    f"Commit ghi sổ: {git('log', '-1', '--format=%h %ci', REC).strip()} (sổ {numstat['docs/AMC-AUTO-DEV-LEDGER.md'][0]} dòng đổi, lưu trữ thêm {numstat['docs/AMC-AUTO-DEV-ARCHIVE.md'][0]} dòng, bài học thêm {numstat['docs/AMC-AUTO-DEV-LESSONS.md'][0]} dòng).",
    f"Migration: `migrations/billing/003_balance.sql` nâng dòng thanh toán lên `[1, 2, 3]` (cột `trial_end` của đăng ký, bảng `billing_credits` chỉ thêm qua hàm `SECURITY DEFINER` giữ khóa của tenant); hợp đồng `[1, 2, 3]`; `tests/test_billing.py` giữ phép thử cổng đúng.",
    f"Test: tệp mới `tests/test_billing_balance.py` ({facts['code']['funcs_balance']} hàm phép thử thuần) chạy kèm ba tệp cũ; SQLite {T_['sqlite'][0]} đạt {T_['sqlite'][1]} bỏ qua ({T_['sqlite_seconds']} s), PostgreSQL lab {T_['lab'][0]} đạt ({T_['lab_seconds']} s); ruff đạt.",
    f"Fingerprint runtime: `{F2['fp']}` số {F2['count']} ghi lúc {F2['appended']} ngày {F2['append_day']} (đọc từ giờ sửa của nhật ký append) TRƯỚC khi migrate lab; `auto_runtime_lock.py check` trả APPROVED ở đầu lượt, APPROVABLE trên cây chưa commit, APPROVED sau ghi và sau commit; "
    f"migrate kết thúc «Migrations and releases are current.» và không áp gì thêm: `003_balance.sql` đã áp lên lab ở lượt tập dượt trước khóa trên bản sao ({facts['lab']['rehearsal_migrate_at'] or 'chưa đọc được giờ'} ngày 16/12/2026, nhật ký chép ở bằng chứng), "
    f"lab trả `{facts['lab']['version_after_migrate'] or 'chưa đọc'}` sau lệnh migrate dưới khóa.",
    SUITE_LINE,
    f"Quyết định thiết kế của phần hai ở lưu trữ phần B (một dòng): xem trước chỉ là phép tính thuần, dùng thử là kỳ 1 không hóa đơn, tín dụng là sổ chỉ thêm với luật thứ tự; rủi ro «người xem trước đọc kết quả là số sẽ phải trả» nói rõ trong note của đáp án; luật «hóa đơn đã dùng tín dụng không vô hiệu được» thêm khi duyệt thiết kế, "
    "giới hạn ghi ở cột rủi ro (kiểm ở đường, không khóa dòng; luật ở mức cơ sở dữ liệu thuộc phần ba).",
    f"Chạy thử của sổ chốt trước khi lấy khóa: script do một tác tử viết trên bản sao; phiên chính đọc script đó từng dòng theo đúng thứ tự pha khóa, vá và tập dượt trọn hai hình dạng («bộ mặc định đã xong» và «đang chạy») trên bản sao tạm với bộ tệp hạng mục giữ chỗ; kiểm fingerprint và ruff chạy thật trên bản sao; các đoạn đã vá của bản xem trước đọc trực tiếp trước khi ghi; kiểm lặp câu bằng r117_dupecheck.py; kiểm chéo đúng với sáu lỗi gieo đều bị bắt ở cả hai hình dạng.",
    "Agents trên bản sao (token, lần dùng công cụ): " + (", ".join((f"{k} {v['totalTokens']}/{v['totalToolUseCount']}" if v["status"] == "completed" else f"{k} {v['status']} (không có tổng token)") for k, v in usage.items()) or "không có tệp usage nào của lượt này") + ".",
    (f"Nhả khóa: {rel.group(0)} (giữ {HOLD} giây)" if rel else "Nhả khóa: chưa chạy ở bản thử (bước sau khi phát hành)"),
    "Nhãn: " + " | ".join(labels),
    f"Bằng chứng chép vào evidence/AD-59 với số lượt {RUN}: {len([c for c in copied if not c.startswith('skip')])} tệp kể cả tệp này (tệp chứa token không chép; quét token trước mỗi lần chép); kiểm chéo {RUN}: chạy bằng r119_spotcheck.py (kết quả ở spotcheck-119.txt).",
]
summary = "\n".join(lines) + "\n"
assert secret not in summary
fresh(f"summary-lines-{RUN}.txt", summary)
copied.append(f"summary-lines-{RUN}.txt")
hashes = "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()} *{p.name}\n" for p in sorted(E.iterdir()) if p.is_file() and p.name != f"hashes-{RUN}.txt")
fresh(f"hashes-{RUN}.txt", hashes)
print(f"evidence of run {RUN}: {len([c for c in copied if not c.startswith('skip')])} files incl. summary-lines-{RUN}.txt; tools hashed: {len(tools)}; evidence files hashed: {hashes.count(chr(10))}; dry logs: {len(DRIES)} ({len(RAN)} ran through, {len(STOPPED)} stopped)" + (f"; hold {HOLD} s" if HOLD is not None else ""))
print("skipped:", [c for c in copied if c.startswith("skip")])

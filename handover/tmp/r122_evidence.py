"""Run 122: copy evidence into $W/evidence/AD-59/ (the folder is shared by the runs of the item; every copy carries the run number
and no copy overwrites a file that is already there with other content), write summary-lines-122.txt, labels-122.txt and the
hashes of the tools and of the evidence files. Never prints the run token: the token is read from the run-begin record only to
assert that no copied text holds it. Every number of the summary comes from the facts file, Git or a log. The item commit is read
from the facts file (never typed), the sheet commit is HEAD~2 and the records commit is HEAD.
Usage: r122_evidence.py <repo> <W>"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-59"
RUN = 122
found = re.search(r"token[=:\s\"']+([0-9a-f]{16,})", (W / "logs" / "AD-59h-run-begin.out").read_text(encoding="utf-8", errors="replace"))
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
assert facts["counters_after"] == [122, 120, 2, 27 + facts["tally_delta"], 7, 23] and facts["calls"]["used"] == 0, (facts["counters_after"], facts["calls"])
assert facts["fingerprint"]["count"] == 221 and facts["fingerprint"]["draft"] is False, facts["fingerprint"]
CODE, SHEET, PREV = facts["head"], facts["sheet_commit"], facts["prev"]
REC = git("rev-parse", "--short", "HEAD").strip()
assert git("log", "-1", "--format=%s").startswith("AD-59 run 122 records:")
assert git("log", "-1", "--format=%s", "HEAD~1").startswith("AD-59 part three code:")
assert git("log", "-1", "--format=%s", "HEAD~2").startswith("AD-59 run 122 sheet:")
assert git("rev-parse", "--short", "HEAD~1").strip() == CODE and git("rev-parse", "--short", "HEAD~2").strip() == SHEET
assert git("rev-parse", "--short", "HEAD~3").strip() == PREV
assert sorted(git("show", "--name-only", "--format=", f"{CODE}").split()) == sorted(facts["files"]) and len(facts["files"]) == 12
COPIES = {
    "lock-122.txt": "AD-59h-lock.txt", "model-before-122.txt": "AD-59h-model-before.txt", "model-after-122.txt": "AD-59h-model-after.txt",
    "automation-122.log": "AD-59h-automation.log", "fingerprint-check-at-head-122.txt": "AD-59h-fpcheck-head.out",
    "fingerprint-check-copied-122.txt": "AD-59h-fp-check.out", "fingerprint-append-122.txt": "AD-59h-fp-append.out",
    "fingerprint-check-recorded-122.txt": "AD-59h-fp-check-2.out", "fingerprint-check-committed-122.txt": "AD-59h-fp-check-committed.out",
    "sheet-write-122.log": "AD-59h-sheet-write.out", "lab-up-122.log": "AD-59h-lab-up.log", "lab-migrate-122.log": "AD-59h-lab-migrate.log",
    "lab-122.log": "AD-59h-lab-1.log", "sqlite-122.log": "AD-59h-sqlite-1.log", "ruff-122.log": "AD-59h-ruff.log",
    "default-122.log": "AD-59h-default-1.log", "dupecheck-122.log": "AD-59h-dupecheck.log",
    "write-122.log": "AD-59h-write.out", "doc-shape-122.txt": "AD-59h-docshape.out", "guard-122.log": "guard-122.log",
    "backup-122.log": "AD-59h-backup.log", "release-122.log": "AD-59h-release.log",
    "lab-version-before-lock-122.txt": "AD-59h-labver-before-lock.out", "lab-version-after-migrate-122.txt": "AD-59h-labver-after-migrate.out",
    # patch 5: the rebuild of the lab from empty (logs without a run label) and the scratch copy
    "lab-rebuild-122-head.log": "labrebuild-1-head.out", "lab-rebuild-122-up.log": "labrebuild-1-up.out", "lab-rebuild-122-fingerprint-check.log": "labrebuild-1-fp-check.out",
    "lab-rebuild-122-migrate.log": "labrebuild-1-migrate.out", "lab-rebuild-122-versions.log": "labrebuild-1-versions.out", "lab-rebuild-122-status.log": "labrebuild-1-status2.out",
    "lab-rebuild-122-scratch-create.log": "labrebuild-1-scratch-create.out", "lab-rebuild-122-scratch-apply.log": "labrebuild-1-scratch-apply.out",
}
copied = []
for name, source in COPIES.items():
    path = (W / "logs" / source) if not source.startswith("guard-") else (E / source)  # the guard log is written into the evidence folder itself
    if not path.exists():
        copied.append(f"skip {name} ({source} absent)")
        continue
    copied.append(put(name, path))
DRIES = sorted((W / "logs").glob("AD-59h-dry-*.out"))
RAN = [p for p in DRIES if "dry run complete" in text(p)]
STOPPED = [p for p in DRIES if p not in RAN]
assert len(DRIES) >= 1 and len(RAN) >= 1, (DRIES, RAN)  # at least one dry run went through; a stopped one is named in the summary
fresh("dry-runs-122.log", "".join(f"===== {p.name} =====\n{text(p)}\n" for p in DRIES))
copied.append("dry-runs-122.log")
for name, source in (
        ("preview-122.txt", W / "tmp" / "r122_preview.txt"), ("sheet-preview-122.txt", W / "tmp" / "r122s_preview.txt"),
        ("commit-message-item-122.txt", W / "tmp" / "r122-commit-msg-item.txt"),
        ("commit-message-records-122.txt", W / "tmp" / "r122-commit-msg-records.txt"),
        ("release-title-122.txt", W / "tmp" / "r122-release-title.txt"), ("release-text-122.txt", W / "tmp" / "r122-release-text.txt"),
        ("sheet-commit-122.txt", W / "tmp" / "r122-sheet-commit.txt"), ("item-commit-122.txt", W / "tmp" / "r122-item-commit.txt")):
    if source.exists():
        copied.append(put(name, source))
    else:
        copied.append(f"skip {name} ({source.name} absent)")
REDELTAS = sorted((W / "tmp").glob("r122-readdelta*.txt"))
for path in REDELTAS:
    copied.append(put(path.name, path))
if not REDELTAS:
    copied.append("skip readdelta-122.txt (no r122-readdelta*.txt in tmp)")
DESIGN = W / "tmp" / "r122-design.md"  # the design brief with the three sheet texts and the two archive rows, read by the tools
if DESIGN.exists():
    copied.append(put("design-brief-122.txt", DESIGN))
REHDIR = W / "tmp" / "r122-w0" / "logs"  # the pre-lock rehearsal of the main session on the code clone: both attempts, both arms, the append, the migrate
REH = sorted(REHDIR.glob("AD-59h-rehearsal-*")) if REHDIR.exists() else []
for path in REH:
    copied.append(put("pre-lock-rehearsal-122-" + path.name.replace("AD-59h-rehearsal-", ""), path))
if not REH:
    copied.append("skip pre-lock rehearsal logs (absent)")
SCR = sorted(REHDIR.glob("AD-59h-scratch-*")) if REHDIR.exists() else []  # patch 5: the arms on the scratch copy (red twice, then green)
for path in SCR:
    if re.search(r"\d+ failed", text(path)):  # a red arm prints its traceback with the account dicts of the fixtures: that log stays under $W/tmp
        copied.append(f"skip scratch-arm-122-{path.name.replace('AD-59h-scratch-', '')} (a red arm; its log stays in $W/tmp)")
    else:
        copied.append(put("scratch-arm-122-" + path.name.replace("AD-59h-scratch-", ""), path))
if not SCR:
    copied.append("skip scratch-arm logs (absent)")
usage = {}
for key, name in (("reader", "r122-agent-meta.json"), ("codefacts", "r122-codefacts-agent-meta.json"), ("code", "r122-code-agent-meta.json"), ("records", "r122-records-agent-meta.json")):
    path = W / "tmp" / name
    if not path.exists():
        continue
    meta = json.loads(path.read_text(encoding="utf-8"))
    usage[key] = {k: meta.get(k) for k in ("status", "createdAt", "completedAt", "totalDurationMs", "totalTokens", "totalToolUseCount")}
if usage:
    fresh("agent-122-metadata.json", json.dumps(usage, indent=1) + "\n")
    copied.append("agent-122-metadata.json")
TOOLS = {"r122.py", "r122_messages.py", "r122_title.py", "r122_item_message.py", "r122_sheet.py", "r122_a.sh", "r122_sheet.sh", "r122_fp.sh",
         "r122_commit.sh", "r122_default.sh", "r122_c.sh", "r122_spotcheck.py", "r122_evidence.py", "r122_labels.py", "r122_rehearse.sh",
         "r122_rehearse_setup.py"}
tools = sorted(p.name for p in (W / "tmp").iterdir() if p.is_file() and re.match(r"r122[_a-z0-9]*\.(py|sh)$", p.name))
assert TOOLS <= set(tools), sorted(TOOLS - set(tools))
fresh(f"tools-{RUN}-sha256.txt", "".join(f"{hashlib.sha256((W / 'tmp' / name).read_bytes()).hexdigest()} *tool-{RUN}-{name}\n" for name in tools))
copied.append(f"tools-{RUN}-sha256.txt")
ledger = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md")
lock, release = text(E / "lock-122.txt"), text(E / "release-122.log") if (E / "release-122.log").exists() else ""
m = re.search(r"Lượt định kỳ (\d{4}-\d\d-\d\d), (\d\d:\d\d) đến (\d\d:\d\d): `AD-59`", ledger)
rel = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", release) if release else None
lk = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", lock)
assert m and lk and m.group(1) == lk.group(1) and m.group(2) == lk.group(2)[:5], (m and m.groups(), lk and lk.groups())
HOLD = seconds(rel.group(1)) - seconds(lk.group(2)) if rel else None
D = facts["default"]
labels = [f"LOCK_STARTED={lk.group(1)}T{lk.group(2)}", f"WRITTEN={m.group(3)}", f"SHEET_COMMIT={SHEET}", f"ITEM_COMMIT={CODE}",
          f"BILLING_VERSION=4", f"FINGERPRINT_NO={facts['fingerprint']['count']}", f"FILES_ITEM={facts['files_count']}", f"NEXT_RUN={facts['next_run']}"] \
         + ([f"RELEASE={rel.group(1)}", f"HOLD_SECONDS={HOLD}"] if rel else []) \
         + ([f"FLOOR={D['collected']}/{D['passed']}/{D['skipped']}/{D['subtests']}", f"FLOOR_DELTA={D['delta_collected']}"] if facts["mode"] == "finished" else ["FLOOR=running"])
fresh(f"labels-{RUN}.txt", "\n".join(labels) + "\n")
copied.append(f"labels-{RUN}.txt")
numstat = {line.split("\t")[2]: (int(line.split("\t")[0]), int(line.split("\t")[1])) for line in git("show", "--numstat", "--format=", REC).strip().split("\n")}
T_, S_, F2, A = facts["tests"], facts["sheet"], facts["fingerprint"], facts["agents"]
ST, LB_, ARMS = facts["stop"], facts["lab"], facts["lab"]["scratch_arms"]
if facts["mode"] == "finished":
    floor_head = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `" + CODE + r"`", ledger)
    assert floor_head, "the head of «Sàn test» names the item commit"
    OLD = D["old_floor"]
    SUITE_LINE = (f"Bộ mặc định (SQLite, `AMC_TEST_PG` bỏ đặt) trên cây sạch `{CODE}` (sàn MỚI, head mới ghi lúc {floor_head.group(1)} ngày {floor_head.group(2)}): {D['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, {D['subtests']} subtest đạt ({D['seconds']} s); "
                  f"so với sàn trước ({OLD[0]}, {OLD[1]}, {OLD[2]}, {OLD[3]}): thêm {D['delta_passed']} đạt và {D['delta_skipped']} bỏ qua, đều do tệp mới `tests/test_billing_payments.py` của phần ba — lý do ghi ở trường 11 của phiếu và ở dòng «Sàn test».")
else:
    SUITE_LINE = f"Bộ mặc định chưa xong lúc ghi sổ (khởi động lúc {D['started']}): sàn giữ nguyên; lượt {facts['next_run']} ghi số đo của nó trước khi viết mã khác."
lines = [
    f"Lượt {RUN} (AD-59h), hạng mục AD-59: mã phần ba — cổng giả định `AssumedGateway` trong tiến trình trả lời tất định theo `simulated_outcome`, thanh toán ghi `pending` rồi quyết trong cùng một giao dịch với khóa yêu cầu, hóa đơn `open` thành `paid` khi đủ số và mở lại khi hoàn tiền ghi làm thiếu, nhắc nợ `past_due` rồi `unpaid`; phiếu bổ sung trường 8, trường 9, trường 11 TRƯỚC MÃ (commit riêng của một tệp sổ). Mọi số lấy từ tệp số đo của lượt (closing-facts-122.json), Git hoặc log; không gõ tay.",
    f"Commit phiếu: {git('log', '-1', '--format=%h %ci', SHEET).strip()} (một tệp sổ; trường 8 đo {S_['amend8']} ký tự, trường 9 đo {S_['amend9']}, trường 11 đo {S_['amend11']} ký tự trên sàn 500 của cả lượt, còn {S_['note_budget']} ký tự cho ghi tiến độ). "
    f"Commit hạng mục: {git('log', '-1', '--format=%h %ci', CODE).strip()} ({facts['files_count']} tệp kể cả bản ghi khóa runtime; cha là commit phiếu, ông là ghi sổ của lượt 121 ở {PREV}). "
    f"Commit ghi sổ: {git('log', '-1', '--format=%h %ci', REC).strip()} (sổ {numstat['docs/AMC-AUTO-DEV-LEDGER.md'][0]} dòng đổi, lưu trữ thêm {numstat['docs/AMC-AUTO-DEV-ARCHIVE.md'][0]} dòng, bài học thêm {numstat['docs/AMC-AUTO-DEV-LESSONS.md'][0]} dòng).",
    f"Migration: `migrations/billing/004_payments.sql` nâng dòng thanh toán lên `[1, 2, 3, 4]` (bốn bảng `billing_payments`, `billing_refunds`, `billing_dunning_attempts`, `billing_dunning_policies` không bao giờ xóa dòng, RLS ENABLE và FORCE, mọi lần ghi qua hàm `SECURITY DEFINER` giữ khóa tư vấn của tenant, `amc_runtime` không có quyền ghi nào; `past_due` và `unpaid` của thuê bao, `paid` của hóa đơn; luật vô hiệu chuyển xuống cơ sở dữ liệu); hợp đồng `[1, 2, 3, 4]`; `tests/test_billing.py` giữ phép thử cổng đúng.",
    f"Test: tệp mới `tests/test_billing_payments.py` ({facts['code']['funcs_payments']} hàm phép thử) chạy kèm bốn tệp đã có; SQLite {T_['sqlite'][0]} đạt {T_['sqlite'][1]} bỏ qua ({T_['sqlite_seconds']} s), PostgreSQL lab {T_['lab'][0]} đạt ({T_['lab_seconds']} s); ruff đạt.",
    f"Fingerprint runtime: `{F2['fp']}` số {F2['count']} ghi lúc {F2['appended']} ngày {F2['append_day']} (đọc từ giờ sửa của nhật ký append) TRƯỚC khi migrate lab; `auto_runtime_lock.py check` trả APPROVED ở đầu lượt, APPROVABLE trên cây chưa commit, APPROVED sau ghi và sau commit; "
    f"migrate kết thúc «Migrations and releases are current.» và không áp gì thêm: `004_payments.sql` chạy lần đầu lúc {LB_['scratch_at']} ngày {LB_['scratch_day']} trên bản sao nháp của lab (`amc_test_r122_scratch`), rồi áp lên lab ở lượt tập dượt trước khóa trên bản sao ({LB_['rehearsal_migrate_at'] or 'chưa đọc được giờ'} ngày {LB_['rehearsal_migrate_day'] or 'chưa đọc được ngày'}, nhật ký chép ở bằng chứng), "
    f"lab trả `{facts['lab']['version_after_migrate'] or 'chưa đọc'}` sau lệnh migrate dưới khóa.",
    SUITE_LINE,
    f"Lab và vòng lặp giữa hai lượt có khóa: Docker Desktop bị «Reset to factory defaults» lúc {ST['reset_at']} ngày {ST['day']} (không do vòng lặp) xóa mọi image, container và volume của Docker trên máy, lab AMC kể cả; "
    f"{ST['error_arrivals']} lượt làm việc liên tiếp kết thúc không có khóa vì cùng lỗi môi trường, `CronPauseSelf` trả `paused:false`, vòng lặp dừng từ {ST['at']} ngày {ST['day']} đến {ST['resume_at']} ngày {ST['resume_day']} với {ST['stop_arrivals']} lượt không có khóa trong trạng thái dừng (ghi chú của từng lượt ở `$W/tmp/r122-lockless.json`, gộp ở lượt này); "
    f"lịch được bật lại và Docker chạy lại (engine {ST['docker']}) — vòng lặp đọc đó là lời tiếp tục của chủ dự án, ghi là giả định ở «Lượt trước»; "
    f"lab dựng lại từ rỗng lúc {LB_['rebuild_at']} ngày {LB_['rebuild_day']} (`up`, fingerprint `{LB_['rebuild_fingerprint']}` APPROVED trước khi migrate, `migrate` cả chuỗi lên cơ sở dữ liệu trống: lõi 2 đến 27, thanh toán [1, 2, 3] trước `004`, {LB_['rebuild_tables']} bảng; đọc bằng lệnh ở `labrebuild-1-versions.out`); "
    f"nhánh lab trên bản sao nháp: {ARMS[0][0]} đạt {ARMS[0][1]} lỗi lúc {ARMS[0][2]}, {ARMS[1][0]} đạt {ARMS[1][1]} lỗi lúc {ARMS[1][2]}, {ARMS[2][0]} đạt lúc {ARMS[2][2]} ngày {ARMS[2][3]} — hai lỗi của phép thử (số chính sách ghim 10 thành 12 kèm danh sách; phép ghi `active` sang `unpaid` đọc sau khi lần thanh toán thất bại của chính phép thử đã đưa thuê bao sang `past_due`), sửa ở hai tệp phép thử, mã và migration không đổi; bộ PostgreSQL đầy đủ chưa chạy lại trên lab dựng lại.",
    f"Hai dòng mới ở lưu trữ phần B: dòng quyết định thiết kế của phần ba (một dòng) và dòng đính chính ngày của dòng hành trình nghiệm thu của phần một (15/12/2026 → chốt ở lượt 118 ngày 16/12/2026, ba commit nó dẫn đều của ngày 16/12/2026, đọc từ Git; dòng cũ không sửa — lưu trữ chỉ thêm dòng).",
    f"Chạy thử của sổ chốt trước khi lấy khóa: script do một tác tử viết trên bản sao; phiên chính đọc script đó từng dòng theo đúng thứ tự pha khóa rồi vá và tập dượt trọn hai hình dạng («bộ mặc định đã xong» và «đang chạy») trên bản sao tạm với bộ tệp hạng mục giữ chỗ, rồi một lần nữa với tệp hạng mục thật từ bản sao mã; kiểm fingerprint và ruff chạy thật trên bản sao; các đoạn đã vá của bản xem trước đọc trực tiếp trước khi ghi; kiểm lặp câu bằng r117_dupecheck.py; kiểm chéo đúng với các lỗi gieo đều bị bắt ở cả hai hình dạng.",
    "Agents trên bản sao (token, lần dùng công cụ): " + (", ".join((f"{k} {v['totalTokens']}/{v['totalToolUseCount']}" if v["status"] == "completed" else f"{k} {v['status']} (không có tổng token)") for k, v in usage.items()) or "không có tệp usage nào của lượt này") + ".",
    (f"Nhả khóa: {rel.group(0)} (giữ {HOLD} giây)" if rel else "Nhả khóa: chưa chạy ở bản thử (bước sau khi phát hành)"),
    "Nhãn: " + " | ".join(labels),
    f"Bằng chứng chép vào evidence/AD-59 với số lượt {RUN}: {len([c for c in copied if not c.startswith('skip')])} tệp kể cả tệp này (tệp chứa token không chép; quét token trước mỗi lần chép); kiểm chéo {RUN}: chạy bằng r122_spotcheck.py (kết quả ở spotcheck-122.txt).",
]
summary = "\n".join(lines) + "\n"
assert secret not in summary
fresh(f"summary-lines-{RUN}.txt", summary)
copied.append(f"summary-lines-{RUN}.txt")
hashes = "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()} *{p.name}\n" for p in sorted(E.iterdir()) if p.is_file() and p.name != f"hashes-{RUN}.txt")
fresh(f"hashes-{RUN}.txt", hashes)
print(f"evidence of run {RUN}: {len([c for c in copied if not c.startswith('skip')])} files incl. summary-lines-{RUN}.txt; tools hashed: {len(tools)}; evidence files hashed: {hashes.count(chr(10))}; dry logs: {len(DRIES)} ({len(RAN)} ran through, {len(STOPPED)} stopped)" + (f"; hold {HOLD} s" if HOLD is not None else ""))
print("skipped:", [c for c in copied if c.startswith("skip")])

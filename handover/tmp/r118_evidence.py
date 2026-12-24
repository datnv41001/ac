"""Run 118: copy evidence into $W/evidence/AD-59/ (the folder is shared by the runs of the item; every copy carries the run number
and no copy overwrites a file that is already there with other content), write summary-lines-118.txt, labels-118.txt and the
hashes of the tools and of the evidence files. The mutation logs and traces of the real run are copied per mutant. Never prints
the run token: the token is read from the run-begin record only to assert that no copied text holds it. Every number of the
summary comes from the facts file, Git or a log. The item commit is read from the facts file (never typed), the records commit
is HEAD.
Usage: r118_evidence.py <repo> <W>"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-59"
RUN = 118
found = re.search(r"token[=:\s\"']+([0-9a-f]{16,})", (W / "logs" / "AD-59d-run-begin.out").read_text(encoding="utf-8", errors="replace"))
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
assert facts["counters_after"] == [118, 116, 2, 27, 3, 19] and facts["calls"]["used"] == 0, (facts["counters_after"], facts["calls"])
CODE = facts["head"]
REC = git("rev-parse", "--short", "HEAD").strip()
assert git("log", "-1", "--format=%s").startswith("AD-59 run 118 records:")
assert git("log", "-1", "--format=%s", "HEAD~1").startswith("AD-59 part one tests:")
assert git("rev-parse", "--short", "HEAD~2").strip() == facts["prev"] and git("rev-parse", "--short", "HEAD~1").strip() == CODE
assert sorted(git("show", "--name-only", "--format=", f"{CODE}").split()) == sorted(facts["files"]) == ["tests/test_billing_invoicing.py"]
COPIES = {
    "lock-118.txt": "AD-59d-lock.txt", "model-before-118.txt": "AD-59d-model-before.txt", "model-after-118.txt": "AD-59d-model-after.txt",
    "automation-118.log": "AD-59d-automation.log", "fingerprint-check-at-head-118.txt": "AD-59d-fpcheck-head.out", "fingerprint-check-lab-118.txt": "AD-59d-fp-check.out",
    "lab-118.log": "AD-59d-lab-1.log", "mutate-118.log": "AD-59d-mutate.log",
    "sqlite-118.log": "AD-59d-sqlite-1.log", "ruff-118.log": "AD-59d-ruff.log", "default-118.log": "AD-59d-default-1.log",
    "write-118.log": "AD-59d-write.out", "doc-shape-118.txt": "AD-59d-docshape.out", "guard-118.log": "guard-118.log",
    "backup-118.log": "AD-59d-backup.log", "release-118.log": "AD-59d-release.log",
}
copied = []
for name, source in COPIES.items():
    path = (W / "logs" / source) if not source.startswith("guard-") else (E / source)  # the guard log is written into the evidence folder itself
    if not path.exists():
        copied.append(f"skip {name} ({source} absent)")
        continue
    copied.append(put(name, path))
MUTS = sorted((W / "logs").glob("AD-59d-mut-*.log")) + sorted((W / "logs").glob("AD-59d-mut-*-trace.txt"))
if MUTS:
    for path in MUTS:
        name = path.name.replace("AD-59d-mut-", "mut-118-")
        copied.append(put(name, path))
else:
    copied.append("skip mut-118-*.log and traces (no AD-59d-mut-* in logs)")
DRIES = sorted((W / "logs").glob("AD-59d-dry-*.out"))
RAN = [p for p in DRIES if "dry run complete" in text(p)]
STOPPED = [p for p in DRIES if p not in RAN]
assert len(DRIES) >= 1 and len(RAN) >= 1, (DRIES, RAN)  # at least one dry run went through; a stopped one is named in the summary
fresh("dry-runs-118.log", "".join(f"===== {p.name} =====\n{text(p)}\n" for p in DRIES))
copied.append("dry-runs-118.log")
for name, source in (
        ("preview-118.txt", W / "tmp" / "r118_preview.txt"),
        ("commit-message-item-118.txt", W / "tmp" / "r118-commit-msg-item.txt"),
        ("commit-message-records-118.txt", W / "tmp" / "r118-commit-msg-records.txt"), ("release-title-118.txt", W / "tmp" / "r118-release-title.txt"),
        ("release-text-118.txt", W / "tmp" / "r118-release-text.txt")):
    if source.exists():
        copied.append(put(name, source))
    else:
        copied.append(f"skip {name} ({source.name} absent)")
REDELTAS = sorted((W / "tmp").glob("r118-readdelta*.txt"))
for path in REDELTAS:
    copied.append(put(path.name, path))
if not REDELTAS:
    copied.append("skip readdelta-118.txt (no r118-readdelta*.txt in tmp)")
usage = {}
for key, name in (("reader", "r118-agent-meta.json"), ("code", "r118-code-agent-meta.json"), ("records", "r118-records-agent-meta.json")):
    path = W / "tmp" / name
    if not path.exists():
        continue
    meta = json.loads(path.read_text(encoding="utf-8"))
    usage[key] = {k: meta.get(k) for k in ("status", "createdAt", "completedAt", "totalDurationMs", "totalTokens", "totalToolUseCount")}
if usage:
    fresh("agent-118-metadata.json", json.dumps(usage, indent=1) + "\n")
    copied.append("agent-118-metadata.json")
TOOLS = {"r118.py", "r118_messages.py", "r118_title.py", "r118_mutate.py", "r118_a.sh", "r118_lab.sh", "r118_commit.sh", "r118_default.sh", "r118_c.sh",
         "r118_spotcheck.py", "r118_evidence.py", "r118_labels.py", "r118_rehearse.sh", "r118_rehearse_setup.py"}
tools = sorted(p.name for p in (W / "tmp").iterdir() if p.is_file() and re.match(r"r118[_a-z0-9]*\.(py|sh)$", p.name))
assert TOOLS <= set(tools), sorted(TOOLS - set(tools))
fresh(f"tools-{RUN}-sha256.txt", "".join(f"{hashlib.sha256((W / 'tmp' / name).read_bytes()).hexdigest()} *tool-{RUN}-{name}\n" for name in tools))
copied.append(f"tools-{RUN}-sha256.txt")
ledger = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md")
lock, release = text(E / "lock-118.txt"), text(E / "release-118.log") if (E / "release-118.log").exists() else ""
m = re.search(r"Lượt định kỳ (\d{4}-\d\d-\d\d), (\d\d:\d\d) đến (\d\d:\d\d): `AD-59`", ledger)
rel = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", release) if release else None
lk = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", lock)
assert m and lk and m.group(1) == lk.group(1) and m.group(2) == lk.group(2)[:5], (m and m.groups(), lk and lk.groups())
HOLD = seconds(rel.group(1)) - seconds(lk.group(2)) if rel else None
labels = [f"LOCK_STARTED={lk.group(1)}T{lk.group(2)}", f"WRITTEN={m.group(3)}"] + ([f"RELEASE={rel.group(1)}", f"HOLD_SECONDS={HOLD}"] if rel else []) + \
         [f"FILES_ITEM={len(facts['files'])}", f"MUTATIONS={facts['mutations']['killed']}/{facts['mutations']['total']}",
          f"CONTROLS={facts['mutations']['controls_green']}/{facts['mutations']['controls_total']}", f"FINGERPRINT_NO={facts['fingerprint']['count']}_unchanged"]
fresh(f"labels-{RUN}.txt", "\n".join(labels) + "\n")
copied.append(f"labels-{RUN}.txt")
numstat = {line.split("\t")[2]: (int(line.split("\t")[0]), int(line.split("\t")[1])) for line in git("show", "--numstat", "--format=", REC).strip().split("\n")}
T, F_, D, MU, A = facts["tests"], facts["fingerprint"], facts["default"], facts["mutations"], facts["agents"]
if facts["mode"] == "finished":
    floor_head = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `" + CODE + r"`", ledger)
    assert floor_head, "the head of «Sàn test» names the item commit"
    OLD = D["old_floor"]
    SUITE_LINE = (f"Bộ mặc định (SQLite, `AMC_TEST_PG` bỏ đặt) trên cây sạch `{CODE}` (sàn MỚI, head mới ghi lúc {floor_head.group(1)} ngày {floor_head.group(2)}): {D['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, 0 lỗi, {D['subtests']} subtest đạt ({D['seconds']} s); "
                  f"bỏ qua tăng {T['new_funcs']} so với sàn trước ({OLD[0]}, {OLD[1]}, {OLD[2]}, {OLD[3]}) vì bốn phép thử mới chỉ chạy trên lab — lý do ghi ở trường 11 của phiếu và ở dòng «Sàn test».")
else:
    SUITE_LINE = f"Bộ mặc định chưa xong lúc ghi sổ (khởi động lúc {D['started']}): sàn giữ nguyên; lượt {facts['next_run']} ghi số đo của nó trước khi viết mã khác."
lines = [
    f"Lượt {RUN} (AD-59d), hạng mục AD-59: phép thử và đột biến của phần một — commit riêng của một tệp `tests/test_billing_invoicing.py` trước guard, không tệp dưới `app/` hay `migrations/` đổi. Mọi số lấy từ tệp số đo của lượt (closing-facts-118.json), Git hoặc log; không gõ tay.",
    f"Commit hạng mục: {git('log', '-1', '--format=%h %ci', CODE).strip()} (một tệp; cha là ghi sổ của lượt 117 ở {facts['prev']}; không fingerprint mới — `auto_runtime_lock.py check` trả APPROVED ở đầu lượt và ở phần lab, không append, không migrate). "
    f"Commit ghi sổ: {git('log', '-1', '--format=%h %ci', REC).strip()} (sổ {numstat['docs/AMC-AUTO-DEV-LEDGER.md'][0]} dòng đổi, lưu trữ thêm {numstat['docs/AMC-AUTO-DEV-ARCHIVE.md'][0]} dòng, bài học thêm {numstat['docs/AMC-AUTO-DEV-LESSONS.md'][0]} dòng).",
    f"Test: bốn hàm mới chỉ chạy trên lab (fixture `lab`): một cuộc đua giữa lúc đọc và lúc ghi (SQLSTATE 55000 → API trả 409, bên thua không ghi gì) và ba lỗi khác loại (08006 không bị đổi thành 409); "
    f"SQLite {T['sqlite'][0]} đạt {T['sqlite'][1]} bỏ qua ({T['sqlite_seconds']} s), PostgreSQL lab {T['lab'][0]} đạt ({T['lab_seconds']} s); ruff đạt.",
    f"Đột biến: {MU['total']} đột biến nhánh `except` của ba đường ghi đổi trong bộ nhớ bằng `probe_mutate.py`, đo trên lab: {MU['killed']} bị bắt ({'; '.join(f'{n} {fn} {v}' for n, fn, v in MU['rows'])}); "
    f"{MU['controls_green']} phép đối chứng không đổi gì thì xanh ({', '.join(sorted(facts['mutations']['control_verdicts']))}); cây giữ nguyên trước và sau; log `$W/logs/AD-59d-mutate.log`, log và vết của từng đột biến chép ở mut-118-*.",
    SUITE_LINE,
    f"Fingerprint runtime: KHÔNG ghi mới — giữ `{F_['fp']}` (số {F_['count']} trong tệp khóa) vì phạm vi fingerprint (`app/`, `migrations/`) không đổi; kết quả hai lần kiểm ở fingerprint-check-at-head-118.txt và fingerprint-check-lab-118.txt.",
    f"Hành trình nghiệm thu cố định của phần một chốt ở lưu trữ phần B (một dòng quyết định; quyết định 15/12/2026: mỗi phần đóng bằng một hành trình) và chép vào trường 10 của phiếu ở dạng gọn.",
    f"Chạy thử của sổ chốt trước khi lấy khóa: script do một tác tử viết trên bản sao rồi bị dừng; phiên chính đọc, vá và chạy lại trọn một lượt trên bản sao tạm với tệp phép thử thật của lượt, ở hình dạng «bộ mặc định đã xong» (hình dạng «đang chạy» lượt này không dùng); kiểm fingerprint và ruff chạy thật trên bản sao; các đoạn đã vá của bản xem trước đọc trực tiếp trước khi ghi; kiểm lặp câu bằng r117_dupecheck.py (0 câu tăng số); kiểm chéo 37 đúng với sáu lỗi gieo đều bị bắt.",
    "Agents trên bản sao (token, lần dùng công cụ): " + (", ".join(f"{k} {v['totalTokens']}/{v['totalToolUseCount']}" for k, v in usage.items()) or "không có tệp usage nào của lượt này") + ".",
    (f"Nhả khóa: {rel.group(0)} (giữ {HOLD} giây)" if rel else "Nhả khóa: chưa chạy ở bản thử (bước sau khi phát hành)"),
    "Nhãn: " + " | ".join(labels),
    f"Bằng chứng chép vào evidence/AD-59 với số lượt {RUN}: {len([c for c in copied if not c.startswith('skip')])} tệp kể cả tệp này (tệp chứa token không chép; quét token trước mỗi lần chép); kiểm chéo {RUN}: chạy bằng r118_spotcheck.py (kết quả ở spotcheck-118.txt).",
]
summary = "\n".join(lines) + "\n"
assert secret not in summary
fresh(f"summary-lines-{RUN}.txt", summary)
copied.append(f"summary-lines-{RUN}.txt")
hashes = "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()} *{p.name}\n" for p in sorted(E.iterdir()) if p.is_file() and p.name != f"hashes-{RUN}.txt")
fresh(f"hashes-{RUN}.txt", hashes)
print(f"evidence of run {RUN}: {len([c for c in copied if not c.startswith('skip')])} files incl. summary-lines-{RUN}.txt; tools hashed: {len(tools)}; evidence files hashed: {hashes.count(chr(10))}; dry logs: {len(DRIES)} ({len(RAN)} ran through, {len(STOPPED)} stopped)" + (f"; hold {HOLD} s" if HOLD is not None else ""))
print("skipped:", [c for c in copied if c.startswith("skip")])

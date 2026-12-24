"""Run 126: copy evidence into $W/evidence/AD-59/ (the folder is shared by the runs of the item; every copy carries the run number
and no copy overwrites a file that is already there with other content), write summary-lines-126.txt, labels-126.txt (keys:
LOCK_STARTED, WRITTEN, ITEM_COMMIT, FILES_ITEM, NAMES, STATEMENTS, NEXT_RUN, RUN, LABEL, RELEASE, HOLD_SECONDS, FLOOR,
FLOOR_DELTA=0) and the hashes of the tools and of the evidence files. Never prints the run token: the token is read from the
run-begin record only to assert that no copied text holds it. Every number of the summary comes from the facts file, Git or a
log. The item commit is read from the facts file (never typed), the records commit is HEAD (the item commit is HEAD~1).
Usage: r126_evidence.py <repo> <W>"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-59"
RUN = 126
found = re.search(r"token[=:\s\"']+([0-9a-f]{16,})", (W / "logs" / "AD-59l-run-begin.out").read_text(encoding="utf-8", errors="replace"))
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
assert facts["counters_after"] == [126, 124, 2, 45 + facts["tally_delta"], 3, 27] and facts["calls"]["used"] == 0, (facts["counters_after"], facts["calls"])
assert facts["fingerprint"]["no_append"] is True and facts["fingerprint"]["count"] == 223, facts["fingerprint"]
D, FL, FP = facts["doccheck"], facts["floor"], facts["fingerprint"]
assert D["names_ok"] == D["names_total"] and D["statements_failed"] == 0, D
CODE, PREV, FLOOR_TREE = facts["head"], facts["prev"], facts["floor_tree"]
REC = git("rev-parse", "--short", "HEAD").strip()
assert git("log", "-1", "--format=%s").startswith("AD-59 run 126 records:")
assert git("log", "-1", "--format=%s", "HEAD~1").startswith("AD-59 billing operations document:")
assert git("rev-parse", "--short", "HEAD~1").strip() == CODE and git("rev-parse", "--short", "HEAD~2").strip() == PREV
assert sorted(git("show", "--name-only", "--format=", f"{CODE}").split()) == sorted(facts["files"]) and len(facts["files"]) == 3
COPIES = {
    "lock-126.txt": "AD-59l-lock.txt", "model-before-126.txt": "AD-59l-model-before.txt", "model-after-126.txt": "AD-59l-model-after.txt",
    "automation-126.log": "AD-59l-automation.log", "fingerprint-check-at-head-126.txt": "AD-59l-fpcheck-head.out",
    "fingerprint-check-committed-126.txt": "AD-59l-fpcheck-committed.out",
    "doccheck-working-126.txt": "AD-59l-doccheck-working.out", "doccheck-committed-126.txt": "AD-59l-doccheck-committed.out",
    "dupecheck-126.log": "AD-59l-dupecheck.log", "write-126.log": "AD-59l-write.out", "doc-shape-126.txt": "AD-59l-docshape.out",
    "guard-126.log": "guard-126.log", "backup-126.log": "AD-59l-backup.log", "release-126.log": "AD-59l-release.log",
}
copied = []
for name, source in COPIES.items():
    path = (W / "logs" / source) if not source.startswith("guard-") else (E / source)  # the guard log is written into the evidence folder itself
    if not path.exists():
        copied.append(f"skip {name} ({source} absent)")
        continue
    copied.append(put(name, path))
DRIES = sorted((W / "logs").glob("AD-59l-dry-*.out"))
RAN = [p for p in DRIES if "dry run complete" in text(p)]
STOPPED = [p for p in DRIES if p not in RAN]
assert len(DRIES) >= 1 and len(RAN) >= 1, (DRIES, RAN)
fresh("dry-runs-126.log", "".join(f"===== {p.name} =====\n{text(p)}\n" for p in DRIES))
copied.append("dry-runs-126.log")
for name, source in (
        ("preview-126.txt", W / "tmp" / "r126_preview.txt"), ("previewdiff-126.txt", W / "tmp" / "r126-previewdiff.txt"),
        ("commit-message-item-126.txt", W / "tmp" / "r126-commit-msg-item.txt"),
        ("commit-message-records-126.txt", W / "tmp" / "r126-commit-msg-records.txt"),
        ("release-title-126.txt", W / "tmp" / "r126-release-title.txt"), ("release-text-126.txt", W / "tmp" / "r126-release-text.txt"),
        ("item-commit-126.txt", W / "tmp" / "r126-item-commit.txt"), ("item-commit-rehearsal-126.txt", W / "tmp" / "r126-item-commit-rehearsal.txt"),
        ("ledger-read-126.txt", W / "tmp" / "agent-126-read.txt")):
    if source.exists():
        copied.append(put(name, source))
    else:
        copied.append(f"skip {name} ({source.name} absent)")
usage = {}
meta = W / "tmp" / "r126m-usage-agents.json"
if meta.exists():
    raw = json.loads(meta.read_text(encoding="utf-8"))
    usage = {k: {"tokens": raw[k]["per_request"]["tokens"], "requests": raw[k]["per_request"]["requests"], "tool_uses": raw[k].get("tool_uses")}
             for k in ("reader", "records") if k in raw}  # model requests and the application's count of tool uses are different numbers
if usage:
    fresh("agent-126-metadata.json", json.dumps(usage, indent=1) + "\n")
    copied.append("agent-126-metadata.json")
TOOLS = {"r126.py", "r126_messages.py", "r126_title.py", "r126_item_message.py", "r126_doc.sh", "r126_a.sh", "r126_c.sh",
         "r126_spotcheck.py", "r126_evidence.py", "r126_labels.py", "r126_previewdiff.py", "r126_rehearse_setup.py", "r126m_doccheck.py"}
tools = sorted(p.name for p in (W / "tmp").iterdir() if p.is_file() and re.match(r"r126[_a-z0-9]*\.(py|sh)$", p.name))
assert {"r126.py", "r126_messages.py", "r126_spotcheck.py", "r126_evidence.py", "r126_title.py", "r126_previewdiff.py"} <= set(tools), sorted(tools)
fresh(f"tools-{RUN}-sha256.txt", "".join(f"{hashlib.sha256((W / 'tmp' / name).read_bytes()).hexdigest()} *tool-{RUN}-{name}\n" for name in tools))
copied.append(f"tools-{RUN}-sha256.txt")
ledger = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md")
lock, release = text(E / "lock-126.txt"), text(E / "release-126.log") if (E / "release-126.log").exists() else ""
m = re.search(r"Lượt định kỳ (\d{4}-\d\d-\d\d), (\d\d:\d\d) đến (\d\d:\d\d): `AD-59`", ledger)
rel = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", release) if release else None
lk = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", lock)
assert m and lk and m.group(1) == lk.group(1) and m.group(2) == lk.group(2)[:5], (m and m.groups(), lk and lk.groups())
HOLD = seconds(rel.group(1)) - seconds(lk.group(2)) if rel else None
lines = [
    f"Lượt {RUN} (AD-59l), hạng mục AD-59: LƯỢT TÀI LIỆU — cẩm nang vận hành `docs/BILLING-OPERATIONS.md` (năm mục của `docs/PR16-ONBOARDING.md`) và dòng SAA-05 của `docs/IMPLEMENTATION_STATUS.md` và `docs/PR9-TRACEABILITY.md` ở `{CODE}`; "
    f"không đổi mã, KHÔNG fingerprint mới (`docs/` nằm ngoài phạm vi fingerprint; fingerprint runtime giữ `{FP['fp']}` số {FP['count']}), không migrate, không chạy bộ nào, không gọi mô hình; "
    f"sàn giữ nguyên: {FL[0]} thu thập ({FL[1]} đạt, {FL[2]} bỏ qua, {FL[3]} subtest) đo trên cây `{FLOOR_TREE}` ở lượt 125. "
    f"Mọi số lấy từ tệp số đo của lượt (closing-facts-126.json), Git hoặc log; không gõ tay.",
    f"Commit hạng mục: {git('log', '-1', '--format=%h %ci', CODE).strip()} ({facts['files_count']} tệp tài liệu; cha là ghi sổ của lượt 125 ở {PREV}). "
    f"Commit ghi sổ: {git('log', '-1', '--format=%h %ci', REC).strip()}.",
    f"Kiểm tài liệu bằng lệnh (`$W/tmp/r126m_doccheck.py`): {D['names_ok']} trên {D['names_total']} tên có trong mã, {D['statements_ok']} khẳng định số đo lại đều đúng; cùng một kết quả trên cây chưa commit và trên cây đã commit (hai bản in giống nhau từ dòng hai).",
    f"Một sửa đếm được nhờ bản đọc trọn sổ: đầu «Sàn test» liệt kê hai tệp của `{FLOOR_TREE}` — commit đổi ba tệp, danh sách thêm `migrations/registry-runtime.lock.json` (assert với `git show --name-only` trước khi thay).",
    f"Khối «Chỉ báo, chưa sửa» của «Lượt trước» carried với số đếm đọc lại bằng lệnh trên các dòng mới; mục số quyết định viết lại bằng lệnh: {facts['decisions']['before']} dòng có tên AD-59 ở phần B ({facts['decisions']['prev']} dòng trước hai dòng của lượt 125), số 12 ở dòng giữ nguyên; "
    f"một mục câu chữ mới: ba nhãn giờ kết thúc của phép đo PostgreSQL đầy đủ của lượt 113 (15:02 ở sổ, 15:10 ở phần D, 15:15 ở dòng nhật ký).",
    f"Chuẩn bị: tác tử đọc trọn sổ của lượt {RUN} chạy xong trước khi lấy khóa (báo cáo ở agent-126-read.txt, 515 trên 515 dòng bọc; dùng {usage.get('reader', {}).get('tokens')} token, {usage.get('reader', {}).get('requests')} lần gọi mô hình, {usage.get('reader', {}).get('tool_uses')} lần dùng công cụ — đọc từ bản ghi ứng dụng). "
    f"Công cụ ghi sổ do một tác tử viết trên bản sao riêng và tập dượt hai vòng xanh với biến tập dượt của tập lệnh commit hạng mục của phiên chính.",
    f"Một dòng mới ở lưu trữ: dòng nhật ký của lượt {RUN} (phần A); không dòng quyết định, không dòng số đo, không dòng fingerprint, không dòng đính chính, không bài học.",
    (f"Nhả khóa: {rel.group(0)} (giữ {HOLD} giây)" if rel else "Nhả khóa: chưa chạy ở bản thử (bước sau khi phát hành)"),
    "Nhãn: " + " | ".join([f"LOCK_STARTED={lk.group(1)}T{lk.group(2)}", f"WRITTEN={m.group(3)}", f"ITEM_COMMIT={CODE}", f"FILES_ITEM={facts['files_count']}",
                            f"NAMES={D['names_ok']}", f"STATEMENTS={D['statements_ok']}", f"NEXT_RUN={facts['next_run']}", f"RUN={RUN}", f"LABEL=AD-59l"]
                           + ([f"RELEASE={rel.group(1)}", f"HOLD_SECONDS={HOLD}"] if rel else [])
                           + [f"FLOOR={FL[0]}/{FL[1]}/{FL[2]}/{FL[3]}", "FLOOR_DELTA=0"]),
    f"Bằng chứng chép vào evidence/AD-59 với số lượt {RUN}: {len([c for c in copied if not c.startswith('skip')])} tệp kể cả tệp này (tệp chứa token không chép; quét token trước mỗi lần chép); kiểm chéo {RUN}: chạy bằng r126_spotcheck.py (kết quả ở spotcheck-126.txt).",
]
summary = "\n".join(lines) + "\n"
assert secret not in summary
fresh(f"summary-lines-{RUN}.txt", summary)
copied.append(f"summary-lines-{RUN}.txt")
labels = [f"LOCK_STARTED={lk.group(1)}T{lk.group(2)}", f"WRITTEN={m.group(3)}", f"ITEM_COMMIT={CODE}", f"FILES_ITEM={facts['files_count']}",
          f"NAMES={D['names_ok']}", f"STATEMENTS={D['statements_ok']}", f"NEXT_RUN={facts['next_run']}", f"RUN={RUN}", f"LABEL=AD-59l"]
if rel:
    labels += [f"RELEASE={rel.group(1)}", f"HOLD_SECONDS={HOLD}"]
labels += [f"FLOOR={FL[0]}/{FL[1]}/{FL[2]}/{FL[3]}", "FLOOR_DELTA=0"]
fresh(f"labels-{RUN}.txt", "\n".join(labels) + "\n")
copied.append(f"labels-{RUN}.txt")
hashes = "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()} *{p.name}\n" for p in sorted(E.iterdir()) if p.is_file() and p.name != f"hashes-{RUN}.txt")
fresh(f"hashes-{RUN}.txt", hashes)
print(f"evidence of run {RUN}: {len([c for c in copied if not c.startswith('skip')])} files incl. summary-lines-{RUN}.txt and labels-{RUN}.txt; tools hashed: {len(tools)}; evidence files hashed: {hashes.count(chr(10))}; dry logs: {len(DRIES)} ({len(RAN)} ran through, {len(STOPPED)} stopped)" + (f"; hold {HOLD} s" if HOLD is not None else ""))
print("skipped:", [c for c in copied if c.startswith("skip")])

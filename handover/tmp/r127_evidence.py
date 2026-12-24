"""Run 127: copy evidence into $W/evidence/AD-59/ (the folder is shared by the runs of the item; every copy carries the run number
and no copy overwrites a file that is already there with other content), write summary-lines-127.txt, labels-127.txt (keys:
LOCK_STARTED, WRITTEN, SHEET_COMMIT, ITEM_COMMIT, FILES_ITEM, NAMES, STATEMENTS, JOURNEYS, NEXT_RUN, RUN, LABEL, RELEASE,
HOLD_SECONDS, FLOOR, FLOOR_DELTA=0) and the hashes of the tools and of the evidence files. Never prints the run token: the
token is read from the run-begin record only to assert that no copied text holds it. Every number of the summary comes from
the facts file, Git or a log. The sheet commit is read from the facts file, the item commit is HEAD~1, the records commit is HEAD.
Usage: r127_evidence.py <repo> <W>"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-59"
RUN = 127
found = re.search(r"token[=:\s\"']+([0-9a-f]{16,})", (W / "logs" / "AD-59m-run-begin.out").read_text(encoding="utf-8", errors="replace"))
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
assert facts["counters_after"] == [127, 125, 2, 45 + facts["tally_delta"], 4, 28] and facts["calls"]["used"] == 0, (facts["counters_after"], facts["calls"])
assert facts["fingerprint"]["no_append"] is True and facts["fingerprint"]["count"] == 223, facts["fingerprint"]
D, FL, FP, J, SU, SH = facts["doccheck"], facts["default"], facts["fingerprint"], facts["journeys"], facts["default"], facts["sheet_commit"]
assert D["names_ok"] == D["names_total"] and D["statements_failed"] == 0, D
CODE, PREV = facts["head"], facts["prev"]
REC = git("rev-parse", "--short", "HEAD").strip()
assert git("log", "-1", "--format=%s").startswith("AD-59 run 127 records:")
assert git("log", "-1", "--format=%s", "HEAD~1").startswith("AD-59 page of the decision note:")
assert git("log", "-1", "--format=%s", "HEAD~2").startswith("AD-59 run 127 sheet:")
assert git("rev-parse", "--short", "HEAD~1").strip() == CODE and git("rev-parse", "--short", "HEAD~2").strip() == SH and git("rev-parse", "--short", "HEAD~3").strip() == PREV
assert sorted(git("show", "--name-only", "--format=", f"{CODE}").split()) == sorted(facts["files"]) and len(facts["files"]) == 5
COPIES = {
    "lock-127.txt": "AD-59m-lock.txt", "model-before-127.txt": "AD-59m-model-before.txt", "model-after-127.txt": "AD-59m-model-after.txt",
    "automation-127.log": "AD-59m-automation.log", "fingerprint-check-at-head-127.txt": "AD-59m-fpcheck-head.out",
    "fingerprint-check-copied-127.txt": "AD-59m-fp-check.out", "fingerprint-check-committed-127.txt": "AD-59m-fp-check-committed.out",
    "doccheck-working-127.txt": "AD-59m-doccheck-working.out", "doccheck-committed-127.txt": "AD-59m-doccheck-committed.out",
    "sheet-write-127.out": "AD-59m-sheet-write.out", "dupecheck-127.log": "AD-59m-dupecheck.log", "write-127.log": "AD-59m-write.out",
    "doc-shape-127.txt": "AD-59m-docshape.out", "guard-127.log": "guard-127.log", "backup-127.log": "AD-59m-backup.log", "release-127.log": "AD-59m-release.log",
}
copied = []
for name, source in COPIES.items():
    path = (W / "logs" / source) if not source.startswith("guard-") else (E / source)  # the guard log is written into the evidence folder itself
    if not path.exists():
        copied.append(f"skip {name} ({source} absent)")
        continue
    copied.append(put(name, path))
JLOGS = sorted((W / "logs").glob("AD-59m-journey-*.log"))
for p in JLOGS:
    copied.append(put(p.name.replace("AD-59m-", "journey-127-").replace(".log", "-127.log"), p))
DRIES = sorted((W / "logs").glob("AD-59m-dry-*.out"))
RAN = [p for p in DRIES if "dry run complete" in text(p)]
STOPPED = [p for p in DRIES if p not in RAN]
assert len(DRIES) >= 1 and len(RAN) >= 1, (DRIES, RAN)
fresh("dry-runs-127.log", "".join(f"===== {p.name} =====\n{text(p)}\n" for p in DRIES))
copied.append("dry-runs-127.log")
for name, source in (
        ("preview-127.txt", W / "tmp" / "r127_preview.txt"), ("previewdiff-127.txt", W / "tmp" / "r127-previewdiff.txt"),
        ("commit-message-item-127.txt", W / "tmp" / "r127-commit-msg-item.txt"),
        ("commit-message-records-127.txt", W / "tmp" / "r127-commit-msg-records.txt"),
        ("release-title-127.txt", W / "tmp" / "r127-release-title.txt"), ("release-text-127.txt", W / "tmp" / "r127-release-text.txt"),
        ("item-commit-127.txt", W / "tmp" / "r127-item-commit.txt"), ("item-commit-rehearsal-127.txt", W / "tmp" / "r127-item-commit.txt"),
        ("sheet-commit-127.txt", W / "tmp" / "r127-sheet-commit.txt"), ("ledger-read-127.txt", W / "tmp" / "agent-127-read.txt")):
    if source.exists():
        copied.append(put(name, source))
    else:
        copied.append(f"skip {name} ({source.name} absent)")
usage = {}
meta = W / "tmp" / "r127m-usage-agents.json"
if meta.exists():
    raw = json.loads(meta.read_text(encoding="utf-8"))
    usage = {k: {"tokens": raw[k]["per_request"]["tokens"], "requests": raw[k]["per_request"]["requests"], "tool_uses": raw[k].get("tool_uses")}
             for k in ("reader", "records") if k in raw}  # model requests and the application's count of tool uses are different numbers
if usage:
    fresh("agent-127-metadata.json", json.dumps(usage, indent=1) + "\n")
    copied.append("agent-127-metadata.json")
TOOLS = {"r127.py", "r127_messages.py", "r127_title.py", "r127_sheet.py", "r127_a.sh", "r127_c.sh", "r127_sheet.sh",
         "r127_spotcheck.py", "r127_evidence.py", "r127_previewdiff.py", "r127_rehearse_setup.py", "r127m_doccheck.py"}
tools = sorted(p.name for p in (W / "tmp").iterdir() if p.is_file() and re.match(r"r127[_a-z0-9]*\.(py|sh)$", p.name))
assert {"r127.py", "r127_messages.py", "r127_spotcheck.py", "r127_evidence.py", "r127_title.py", "r127_previewdiff.py"} <= set(tools), sorted(tools)
fresh(f"tools-{RUN}-sha256.txt", "".join(f"{hashlib.sha256((W / 'tmp' / name).read_bytes()).hexdigest()} *tool-{RUN}-{name}\n" for name in tools))
copied.append(f"tools-{RUN}-sha256.txt")
ledger = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md")
lock, release = text(E / "lock-127.txt"), text(E / "release-127.log") if (E / "release-127.log").exists() else ""
m = re.search(r"Lượt định kỳ (\d{4}-\d\d-\d\d), (\d\d:\d\d) đến (\d\d:\d\d): `AD-59`", ledger)
rel = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", release) if release else None
lk = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", lock)
assert m and lk and m.group(1) == lk.group(1) and m.group(2) == lk.group(2)[:5], (m and m.groups(), lk and lk.groups())
HOLD = seconds(rel.group(1)) - seconds(lk.group(2)) if rel else None
WORDS = {1: "một", 2: "hai", 10: "mười"}  # the carried counts written in words too: a KeyError (not a wrong word) when a count changes
RP, BK = facts["carried_reports"], facts["blocker"]
assert RP["dup_ad070809"] == RP["dup_ad575860"], RP  # «hai lần» claims the two triples are equal
READTXT = text(W / "tmp" / "agent-127-read.txt")
WRAPPED = re.search(r"LINES READ: (\d+) of (\d+) \(wrapped copy", READTXT)
assert WRAPPED and WRAPPED.group(1) == WRAPPED.group(2), "the reader report of this run does not state its wrapped coverage"
CHARS = f"{facts['reader']['chars']:,}".replace(",", " ")  # content characters of the ledger read, from the facts file (reconciled by r127.py)
lines = [
    f"Lượt {RUN} (AD-59m), hạng mục AD-59: LƯỢT TRANG — trang `app/static/billing-desk.js` hiện ghi chú của quyết định hoàn tiền (một hàm `decisionNote`, hai chỗ dùng, viết bằng `textContent`; dòng yêu cầu ở «Các yêu cầu hoàn tiền» và dòng dưới lần thanh toán ở «Các lần thanh toán»; không có ghi chú thì không thêm chữ) ở `{CODE}`; ",
    f"hành trình Chromium thứ năm ở `tests/browser_billing.py` đỏ trên trang cũ ({J['red'][0]} lỗi) rồi {J['green'][0]} hành trình đạt dưới khóa ({str(J['green'][1]).replace('.', ',')} s); ba tài liệu sửa trong cùng lượt; ",
    f"KHÔNG fingerprint mới (`app/static` và `tests/` nằm ngoài phạm vi fingerprint; fingerprint runtime giữ `{FP['fp']}` số {FP['count']}), không migrate, không gọi mô hình; ",
    f"sàn giữ số: {FL['collected']} thu thập ({FL['passed']} đạt, {FL['skipped']} bỏ qua, {FL['subtests']} subtest) đo trên cây `{CODE}`. ",
    f"Mọi số lấy từ tệp số đo của lượt (closing-facts-127.json), Git hoặc log; không gõ tay.",
    f"Phiếu bổ sung trường 8 và trường 11 trước khi vẽ: commit {SH} (một tệp sổ). Commit hạng mục: {git('log', '-1', '--format=%h %ci', CODE).strip()} ({facts['files_count']} tệp: trang, hành trình, ba tài liệu; cha là commit phiếu). "
    f"Commit ghi sổ: {git('log', '-1', '--format=%h %ci', REC).strip()}.",
    f"Kiểm tài liệu bằng lệnh (`$W/tmp/r127m_doccheck.py`): {D['names_ok']} trên {D['names_total']} tên có trong mã, {D['statements_ok']} khẳng định số đo lại đều đúng; cùng một kết quả trên cây chưa commit và trên cây đã commit (hai bản in giống nhau từ dòng hai).",
    f"Hành trình: đỏ trên trang cũ (bản chép của tác tử trang, trước khi lấy khóa), rồi năm hành trình đạt dưới khóa, {J['screens']} ảnh note ở `$W/evidence/AD-59/screens-127/`; ruff đạt cùng commit hạng mục; bộ mặc định không thu thập `browser_*.py` nên sàn giữ số, đầu «Sàn test» mang số đo mới và đầu của lượt 125 xếp sau («Trước đó, lượt …»).",
    f"Khối «Chỉ báo, chưa sửa» của «Lượt trước» carried nguyên văn với số đếm đọc lại bằng lệnh trên các dòng mới ({'/'.join(map(str, RP['dup_ad070809']))} {WORDS[RP['dup_stage']]} lần, {RP['dup_stage']}, {RP['dup_sqlite']}, {RP['pg_sentence']}, {RP['f6_pages']}, {WORDS[BK['blocker_bad']]} dòng blocker {BK['blocker_cells']} ô cho {BK['blocker_cols']} cột, {facts['decisions']['before']} dòng có tên AD-59 ở phần B = {facts['decisions']['prev']} + hai dòng của lượt 125, số {facts['decisions']['row_carried']} ở dòng giữ nguyên); bản đọc của lượt này không tìm ra chỗ đếm sai mới.",
    f"Chuẩn bị: tác tử đọc trọn sổ của lượt {RUN} chạy xong trước khi lấy khóa (báo cáo ở agent-127-read.txt, {WRAPPED.group(1)} trên {WRAPPED.group(2)} dòng bọc, {CHARS} ký tự đối chiếu bằng wc/grep; dùng {usage.get('reader', {}).get('tokens')} token, {usage.get('reader', {}).get('requests')} lần gọi mô hình, {usage.get('reader', {}).get('tool_uses')} lần dùng công cụ — đọc từ bản ghi ứng dụng). "
    f"Công cụ ghi sổ do một tác tử viết trên bản sao riêng và tập dượt với biến tập dượt của tập lệnh commit hạng mục của phiên chính.",
    f"Một dòng mới ở lưu trữ: dòng nhật ký của lượt {RUN} (phần A); không dòng quyết định, không dòng số đo, không dòng fingerprint, không dòng đính chính, không bài học.",
    (f"Nhả khóa: {rel.group(0)} (giữ {HOLD} giây)" if rel else "Nhả khóa: chưa chạy ở bản thử (bước sau khi phát hành)"),
    "Nhãn: " + " | ".join([f"LOCK_STARTED={lk.group(1)}T{lk.group(2)}", f"WRITTEN={m.group(3)}", f"SHEET_COMMIT={SH}", f"ITEM_COMMIT={CODE}", f"FILES_ITEM={facts['files_count']}",
                            f"NAMES={D['names_ok']}", f"STATEMENTS={D['statements_ok']}", f"JOURNEYS={J['green'][0]}", f"NEXT_RUN={facts['next_run']}", f"RUN={RUN}", f"LABEL=AD-59m"]
                           + ([f"RELEASE={rel.group(1)}", f"HOLD_SECONDS={HOLD}"] if rel else [])
                           + [f"FLOOR={FL['collected']}/{FL['passed']}/{FL['skipped']}/{FL['subtests']}", "FLOOR_DELTA=0"]),
    f"Bằng chứng chép vào evidence/AD-59 với số lượt {RUN}: {len([c for c in copied if not c.startswith('skip')])} tệp kể cả tệp này (tệp chứa token không chép; quét token trước mỗi lần chép); kiểm chéo {RUN}: chạy bằng r127_spotcheck.py (kết quả ở spotcheck-127.txt).",
]
summary = "\n".join(lines) + "\n"
assert secret not in summary
fresh(f"summary-lines-{RUN}.txt", summary)
copied.append(f"summary-lines-{RUN}.txt")
labels = [f"LOCK_STARTED={lk.group(1)}T{lk.group(2)}", f"WRITTEN={m.group(3)}", f"SHEET_COMMIT={SH}", f"ITEM_COMMIT={CODE}", f"FILES_ITEM={facts['files_count']}",
          f"NAMES={D['names_ok']}", f"STATEMENTS={D['statements_ok']}", f"JOURNEYS={J['green'][0]}", f"NEXT_RUN={facts['next_run']}", f"RUN={RUN}", f"LABEL=AD-59m"]
if rel:
    labels += [f"RELEASE={rel.group(1)}", f"HOLD_SECONDS={HOLD}"]
labels += [f"FLOOR={FL['collected']}/{FL['passed']}/{FL['skipped']}/{FL['subtests']}", "FLOOR_DELTA=0"]
fresh(f"labels-{RUN}.txt", "\n".join(labels) + "\n")
copied.append(f"labels-{RUN}.txt")
hashes = "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()} *{p.name}\n" for p in sorted(E.iterdir()) if p.is_file() and p.name != f"hashes-{RUN}.txt")
fresh(f"hashes-{RUN}.txt", hashes)
print(f"evidence of run {RUN}: {len([c for c in copied if not c.startswith('skip')])} files incl. summary-lines-{RUN}.txt and labels-{RUN}.txt; tools hashed: {len(tools)}; evidence files hashed: {hashes.count(chr(10))}; dry logs: {len(DRIES)} ({len(RAN)} ran through, {len(STOPPED)} stopped)" + (f"; hold {HOLD} s" if HOLD is not None else ""))
print("skipped:", [c for c in copied if c.startswith("skip")])

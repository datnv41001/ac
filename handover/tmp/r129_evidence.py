"""Run 129: copy evidence into $W/evidence/AD-59/ (every copy carries the run number and no copy overwrites a file that is
already there with other content), write summary-lines-129.txt and labels-129.txt and the hashes of the tools and of the
evidence files. The token-bearing run-begin file is NEVER read: every copied text is scanned for secret-like shapes
(password, bearer, authorization, DSN, token=hex16+) instead. Of the two red probe logs and the two red run-128 arm logs
it writes REDACTED summaries only (verdict/summary lines and the FAILED/SKIPPED lines; the model of the redaction is
tmp/r128_redacted.py); the three instrumented probe JSON files and the summary are copied as they are (green audit
numbers). Usage: r129_evidence.py <repo> <W>"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
E = W / "evidence" / "AD-59"
RUN = 129
LB = "AD-59o"
SECRET_RX = re.compile(r"(?i)password|bearer |authorization|postgres(ql)?://\S+:\S+@|amc_[a-z_]*:\S+@|HF_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,}|token[=:\s\"']+[0-9a-f]{16,}")


def text(path):
    return Path(path).read_bytes().decode("utf-8", errors="replace")


def put(name, source):
    data = text(source)
    assert not SECRET_RX.search(data), f"secret-like text in {source}"
    if (E / name).exists():
        assert (E / name).read_bytes() == Path(source).read_bytes(), f"{name} is already in the shared folder with other content"
    else:
        (E / name).write_bytes(Path(source).read_bytes())
    return name


def fresh(name, content):
    assert not SECRET_RX.search(content)
    if (E / name).exists():
        assert text(E / name) == content, f"{name} is already in the shared folder with other content"
    else:
        (E / name).write_text(content, encoding="utf-8", newline="\n")


def redacted(name, source):
    """The redacted summary of one red log: verdict/summary lines and FAILED/SKIPPED lines only (model r128_redacted.py)."""
    out = [f"redacted summary of {Path(source).name} (the red log itself is not copied into evidence)"]
    for line in text(source).split("\n"):
        if re.search(r"\d+ (failed|passed|skipped|error)", line) and " in " in line and re.search(r"in [\d.]+s", line) \
                or re.match(r"^(pytest exit=|journeys end |files:|IMMEDIATE|probe runs|width \d+)", line):
            out.append(line.rstrip())
            continue
        m = re.match(r"^(FAILED|SKIPPED|ERROR) (\S+)(?: - (.*))?$", line.strip())
        if m:
            kept = f"{m.group(1)} {m.group(2)}"
            msg = (m.group(3) or "")[:160]
            cand = kept + (f" - {msg}" if msg else "")
            if SECRET_RX.search(cand):
                cand = kept
            out.append(cand)
    body = "\n".join(out) + "\n"
    assert not SECRET_RX.search(body), f"secret-like text in the redacted summary of {source}"
    fresh(name, body)


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


facts = json.loads((E / f"closing-facts-{RUN}.json").read_text(encoding="utf-8"))
C = facts["counters_after"]
assert C[:3] == [129, 127, 2] and C[4:] == [6, 30] and facts["items"]["total"] == 62 and facts["items"]["done"] == 26, (C, facts["items"])
assert facts["calls"]["used"] == 0 and facts["fingerprint"]["no_append"] is True and facts["fingerprint"]["count"] == 223, (facts["calls"], facts["fingerprint"])
assert facts["field10"]["met"] == 14 and facts["docs"]["statements_failed"] == 0 and facts["lesson"] == "không bài học", (facts["field10"], facts["docs"])
CODE, PREV = facts["head"], facts["prev"]
REC = git("rev-parse", "--short", "HEAD").strip()
assert git("log", "-1", "--format=%s").startswith("AD-59 run 129 records:")
assert git("log", "-1", "--format=%s", "HEAD~1").startswith("AD-59 closed at L3 in lab:")
assert git("log", "-1", "--format=%s", "HEAD~2").startswith("AD-59 run 128 records:") or git("rev-parse", "--short", "HEAD~2").strip() == PREV
COPIES = {
    "lock-129.txt": f"{LB}-lock.txt", "model-before-129.txt": f"{LB}-model-before.txt", "model-after-129.txt": f"{LB}-model-after.txt",
    "automation-129.log": f"{LB}-automation.log", "fingerprint-check-at-head-129.txt": f"{LB}-fpcheck-head.out",
    "fingerprint-check-committed-129.txt": f"{LB}-fpcheck-committed.out",
    "doccheck-working-129.txt": f"{LB}-doccheck-working.out", "doccheck-committed-129.txt": f"{LB}-doccheck-committed.out",
    "field10-129.txt": f"{LB}-field10.txt", "dupecheck-129.log": f"{LB}-dupecheck.log", "write-129.log": f"{LB}-write.out",
    "doc-shape-129.txt": f"{LB}-docshape.out", "backup-129.log": f"{LB}-backup.log", "release-129.log": f"{LB}-release.log",
}
copied = []
for name, source in COPIES.items():
    path = (W / "logs" / source)
    if not path.exists():
        copied.append(f"skip {name} ({source} absent)")
        continue
    copied.append(put(name, path))
DRIES = sorted((W / "logs").glob(f"{LB}-dry-*.out"))
if DRIES:
    fresh(f"dry-runs-{RUN}.log", "".join(f"===== {p.name} =====\n{text(p)}\n" for p in DRIES))
    copied.append(f"dry-runs-{RUN}.log")
for name, source in (
        ("preview-129.txt", W / "tmp" / "r129_preview.txt"), ("previewdiff-129.txt", W / "tmp" / "r129-previewdiff.txt"),
        ("commit-message-item-129.txt", W / "tmp" / "r129-commit-msg-item.txt"),
        ("commit-message-records-129.txt", W / "tmp" / "r129-commit-msg-records.txt"),
        ("release-title-129.txt", W / "tmp" / "r129-release-title.txt"), ("release-text-129.txt", W / "tmp" / "r129-release-text.txt"),
        ("item-commit-129.txt", W / "tmp" / "r129-item-commit.txt"), ("item-commit-rehearsal-129.txt", W / "tmp" / "r129-item-commit-rehearsal.txt"),
        ("ledger-read-129.txt", W / "tmp" / "agent-129-read.txt")):
    if Path(source).exists():
        copied.append(put(name, source))
    else:
        copied.append(f"skip {name} ({Path(source).name} absent)")
usage = {}
meta = W / "tmp" / "r129m-usage-agents.json"
if meta.exists():
    raw = json.loads(meta.read_text(encoding="utf-8"))
    usage = {k: {"tokens": raw[k]["per_request"]["tokens"], "requests": raw[k]["per_request"]["requests"], "tool_uses": raw[k].get("tool_uses"), "meta_total_tokens": raw[k].get("meta_total_tokens")}
             for k in ("reader", "facts", "docs", "records") if k in raw}
if usage:
    fresh("agent-129-metadata.json", json.dumps(usage, indent=1) + "\n")
    copied.append("agent-129-metadata.json")
# the redacted summaries of the four red logs (never copied whole) and the green probe JSONs
redacted("AD-59n-redacted-pg-full-1.log-129.txt", W / "logs" / "AD-59n-pg-full-1.log")
redacted("AD-59n-redacted-journeys-lab-1.log-129.txt", W / "logs" / "AD-59n-journeys-lab-1.log")
copied += ["AD-59n-redacted-pg-full-1.log-129.txt", "AD-59n-redacted-journeys-lab-1.log-129.txt"]
for name in ("r129m-probe-A.log", "r129m-probe-B.log"):
    src = W / "tmp" / name
    if src.exists():
        redacted(f"{name}-129.txt", src)
        copied.append(f"{name}-129.txt (redacted)")
    else:
        copied.append(f"skip {name} (absent)")
for name in ("r129m-probe-seq-1.json", "r129m-probe-seq-2.json", "r129m-probe-seq-3.json", "r129m-probe-summary.txt"):
    src = W / "tmp" / name
    if src.exists():
        copied.append(put(name.replace("r129m-probe-", "probe-").replace(".json", "-129.json").replace(".txt", "-129.txt"), src))
    else:
        copied.append(f"skip {name} (absent)")
TOOLS = {"r129.py", "r129_field10.py", "r129_messages.py", "r129_title.py", "r129_item_message.py", "r129_doc.sh", "r129_a.sh", "r129_c.sh",
         "r129_spotcheck.py", "r129_evidence.py", "r129_previewdiff.py"}  # r129_rehearse_setup.py runs from the real tmp, not from the workspace
tools = sorted(p.name for p in (W / "tmp").iterdir() if p.is_file() and re.match(r"r129[_a-z0-9]*\.(py|sh)$", p.name) and not p.name.startswith("r129m") and not p.name.startswith("r129-doc"))
assert TOOLS <= set(tools), sorted(TOOLS - set(tools))
fresh(f"tools-{RUN}-sha256.txt", "".join(f"{hashlib.sha256((W / 'tmp' / name).read_bytes()).hexdigest()} *tool-{RUN}-{name}\n" for name in tools))
copied.append(f"tools-{RUN}-sha256.txt")
ledger = git("show", "HEAD:docs/AMC-AUTO-DEV-LEDGER.md")
lock = text(E / "lock-129.txt")
m = re.search(r"Lượt định kỳ (\d{4}-\d\d-\d\d), (\d\d:\d\d) đến (\d\d:\d\d): `AD-59`", ledger)
lk = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", lock)
assert m and lk and m.group(1) == lk.group(1) and m.group(2) == lk.group(2)[:5], (m and m.groups(), lk and lk.groups())
rel = ""
relp = (E / "release-129.log")
if relp.exists():
    mm = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d)", text(relp))
    rel = mm.group(1) if mm else ""
HOLD = (int(rel[0:2]) * 3600 + int(rel[3:5]) * 60 + int(rel[6:8])) - (int(lk.group(2)[0:2]) * 3600 + int(lk.group(2)[3:5]) * 60 + int(lk.group(2)[6:8])) if rel else None
PG, JL, D, F10 = facts["measure"]["pg"], facts["measure"]["journeys"], facts["docs"], facts["field10"]
lines = [
    f"Lượt {RUN} ({LB}), hạng mục AD-59: LƯỢT GHI ĐÓNG — `AD-59` đóng ở mức L3 trong lab trên hai số đo của lượt 128 trên cây `{facts['measure']['tree']}` "
    f"(bộ PostgreSQL đầy đủ {PG['passed']} đạt, {PG['failed']} lỗi đã biết của AD-44, 0 lỗi mới, {PG['skipped']} bỏ qua, {PG['subtests']} subtest; hành trình trên nhánh lab "
    f"{JL['passed']} đạt, {JL['skipped']} bỏ qua, {JL['failed']} lỗi ngoài hạng mục); ba tài liệu của hạng mục ở `{CODE}` ({D['edits']} sửa đổi; "
    f"{D['names_ok']} trên {D['names_total']} tên và {D['statements_ok']} khẳng định đối chiếu bằng lệnh, hai bản in trước và sau commit giống nhau); "
    f"đối chiếu trường 10 bằng lệnh: {F10['met']} trên 14 tiêu chí đạt (`$W/tmp/r129_field10.py`); không đổi mã, không chạy bộ nào, không migrate, "
    f"không gọi mô hình, không fingerprint mới (`docs/` nằm ngoài phạm vi fingerprint; fingerprint runtime giữ `{facts['fingerprint']['fp']}` số {facts['fingerprint']['count']}). "
    f"Mọi số lấy từ tệp số đo của lượt (closing-facts-129.json), Git hoặc log; không gõ tay.",
    f"Commit hạng mục: {git('log', '-1', '--format=%h %ci', CODE).strip()} (ba tệp tài liệu; cha là ghi sổ của lượt 128 ở {PREV}). "
    f"Commit ghi sổ: {git('log', '-1', '--format=%h %ci', REC).strip()}.",
    "Ba sửa đếm được của bản đọc trọn sổ: dòng «Ba hành trình đỏ» của mục 11 nay gọi đúng bốn hành trình từng đỏ và mang phân loại của lượt 129 cho hành trình đỏ mới "
    f"(lỗi thời điểm đo của phép kiểm: {facts['probe_seq']['immediate_failed']} trên {facts['probe_seq']['captures']} lần ngay sau khi chuyển từ sáng sang tối, "
    f"{facts['probe_seq']['captures']} trên {facts['probe_seq']['captures']} đạt sau 1,5 s); câu trang cho phần hai của trường 6 thêm trước khi phiếu chuyển sang lưu trữ phần E; "
    "cụm «mục tiêu SQLite» hết đứng khi dòng «Hạng mục đang làm» được thay trọn.",
    f"Một dòng mới ở lưu trữ phần E khối `AD-59`, một dòng nhật ký (sáu ô, không dòng đính chính: dòng nhật ký của lượt 128 có đủ sáu ô), một dòng quyết định, một dòng số đo; không bài học ({facts['lesson']}).",
    (f"Nhả khóa: nhả khóa lúc {rel} (giữ {HOLD} giây)" if rel else "Nhả khóa: chưa chạy ở bản thử (bước sau khi phát hành)"),
    "Nhãn: " + " | ".join([f"LOCK_STARTED={lk.group(1)}T{lk.group(2)}", f"WRITTEN={m.group(3)}", f"ITEM_COMMIT={CODE}", f"FILES_ITEM=3",
                            f"NAMES={D['names_ok']}", f"STATEMENTS={D['statements_ok']}", f"FIELD10={F10['met']}", f"NEXT_RUN={facts['next_run']}", f"RUN={RUN}", f"LABEL={LB}"]
                           + ([f"RELEASE={rel}", f"HOLD_SECONDS={HOLD}"] if rel else [])
                           + [f"FLOOR={facts['floor'][0]}/{facts['floor'][1]}/{facts['floor'][2]}/{facts['floor'][3]}", "FLOOR_DELTA=0"]),
    f"Bằng chứng chép vào evidence/AD-59 với số lượt {RUN}: {len([c for c in copied if not c.startswith('skip')])} tệp kể cả tệp này (tệp chứa token không chép; bốn log đỏ chỉ có bản tóm tắt đã che, "
    f"quét hình dạng mật trước mỗi lần chép; không đọc tệp run-begin nào); kiểm chéo: chạy bằng r129_spotcheck.py (kết quả ở spotcheck-129.txt).",
]
summary = "\n".join(lines) + "\n"
fresh(f"summary-lines-{RUN}.txt", summary)
copied.append(f"summary-lines-{RUN}.txt")
labels = [f"LOCK_STARTED={lk.group(1)}T{lk.group(2)}", f"WRITTEN={m.group(3)}", f"ITEM_COMMIT={CODE}", f"FILES_ITEM=3",
          f"NAMES={D['names_ok']}", f"STATEMENTS={D['statements_ok']}", f"FIELD10={F10['met']}", f"NEXT_RUN={facts['next_run']}", f"RUN={RUN}", f"LABEL={LB}"]
if rel:
    labels += [f"RELEASE={rel}", f"HOLD_SECONDS={HOLD}"]
labels += [f"FLOOR={facts['floor'][0]}/{facts['floor'][1]}/{facts['floor'][2]}/{facts['floor'][3]}", "FLOOR_DELTA=0"]
fresh(f"labels-{RUN}.txt", "\n".join(labels) + "\n")
copied.append(f"labels-{RUN}.txt")
hashes = "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()} *{p.name}\n" for p in sorted(E.iterdir()) if p.is_file() and p.name != f"hashes-{RUN}.txt")
fresh(f"hashes-{RUN}.txt", hashes)
print(f"evidence of run {RUN}: {len([c for c in copied if not c.startswith('skip')])} files incl. summary-lines-{RUN}.txt and labels-{RUN}.txt; tools hashed: {len(tools)}; evidence files hashed: {hashes.count(chr(10))}; dry logs: {len(DRIES)}")
print("skipped:", [c for c in copied if c.startswith("skip")])

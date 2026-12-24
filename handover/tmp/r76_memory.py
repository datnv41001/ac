"""Run 76, the memory note. (1) One new compact state bullet replaces the bullet of run 75; its part about owner decisions, open
items, housekeeping, known inconsistencies and standing hazards is carried over verbatim. (2) The history line and the order line
of the run before are written again. (3) The index pointer moves to run 76; its standing part is carried over verbatim (one model
sentence grows). Numbers come from the closing facts, the ledger rows, the labels file and Git.
Usage: r76_memory.py <memory dir> <W> <closing facts json> <ledger> <labels file> <records commit> <previous records commit> [--write]"""
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

MEM, W = Path(sys.argv[1]), Path(sys.argv[2])
FACTS = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
LEDGER = Path(sys.argv[4]).read_text(encoding="utf-8")
LABELS = dict(line.split("=", 1) for line in Path(sys.argv[5]).read_text(encoding="utf-8").split("\n") if "=" in line)
HEAD, PREV = sys.argv[6:8]
WRITE = "--write" in sys.argv
NOTE, INDEX = MEM / "amc-project-location-and-env-caveats.md", MEM / "MEMORY.md"
note, index = NOTE.read_bytes(), INDEX.read_bytes()
assert b"\r" not in note and b"\r" not in index, "a memory file holds CR"
lines = note.decode("utf-8").split("\n")
current = [n for n, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 75 ("), current
OLD_STATE = lines[current[0]]


def git(*args):
    return subprocess.run(["git", "-C", str(W / "main"), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


last = git("log", "-2", "--format=%h").split()
backup = (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip()[:7]
assert last == [HEAD, PREV] and HEAD == backup and HEAD != PREV, (last, HEAD, backup)
AHEAD = int(git("rev-list", "--count", "origin/main..HEAD"))


def counter(label):
    return int(re.search(r"^\| " + re.escape(label) + r" \| (\d+) \|", LEDGER, re.M).group(1))


COUNTS = (counter("Lượt đã lấy khóa, tính dồn"), counter("Lượt BUSY hoặc BLOCKED: không có khóa"), counter("Lượt có tiến triển từ review 8 gần nhất"),
          counter("Lượt có tiến triển từ lần rà 32 gần nhất"))
assert COUNTS == (76, 12, 2, 10) == tuple(FACTS["counters_after"][i] for i in (0, 3, 4, 5)), COUNTS
FAILED = counter("Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng")
assert FAILED == 1 == FACTS["counters_after"][2] and FACTS["counters_before"] == [75, 74, 1, 12, 1, 9], (FAILED, FACTS["counters_before"])
items = re.search(r"\| Hạng mục của vòng tự động \| (\d+) hạng mục \(AD-00 đến (AD-\d+)\): DONE (\d+), OPEN (\d+), IN_PROGRESS (\d+), BLOCKED (\d+) ", LEDGER)
assert items and (items.group(1), items.group(2), items.group(6)) == ("62", "AD-61", "3"), items.group(0)
ITEMS = (int(items.group(1)), int(items.group(3)), int(items.group(4)), int(items.group(5)), int(items.group(6)))
assert ITEMS == (62, 20, 38, 1, 3) and re.findall(r"^\| ((?:AD|XD)-\d+) \|.*\| IN_PROGRESS \|$", LEDGER, re.M) == ["AD-56"], ITEMS
assert any(line.startswith("| AD-56 |") and line.endswith("| IN_PROGRESS |") for line in LEDGER.split("\n"))
sheet = [n for n, line in enumerate(LEDGER.replace("\r\n", "\n").split("\n")) if line.startswith("### AD-56 · ")]
assert len(sheet) == 1 and FACTS["run"] == 76, (sheet, FACTS["run"])
schedule = next(line for line in LEDGER.split("\n") if line.startswith("| Lịch |"))
review_no, review_run = (int(value) for value in re.search(r"lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại", schedule).groups())
last_review = int(re.search(r"\(lần thứ (\d+)\), lần thứ \d+ mở ở đầu lượt", schedule).group(1))
next_r32 = int(re.search(r"lần kế ở đầu lượt (\d+)", schedule).groups()[0])
assert (last_review, review_no, review_run, next_r32) == (9, 10, 82, 97), (last_review, review_no, review_run, next_r32)
INV, CALLS = FACTS["inventory"]["webhook_files"], FACTS["calls"]["calls"]
assert INV == {"app": 0, "migrations": 0, "tests": 0, "scripts": 0, "docs": 10} and FACTS["inventory"]["v1_routes"] == 0 and FACTS["decisions"] == 6 and FACTS["sources"] == 3, (INV, FACTS["decisions"])
assert CALLS["used"] == 0 and FACTS["code"] is None and FACTS["floor_code"] == "c483d65", (CALLS, FACTS["code"])
assert "`enabled` 0, trạng thái `paused`" in schedule and "ở đầu ba lượt 74, 75 và 76 liên tiếp" in schedule and FACTS["gap"] == 4, "the ledger must still carry these facts"
san = next(line for line in LEDGER.split("\n") if line.startswith("| Sàn test |"))
FLOOR = re.search(r"(\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt", san)
assert FLOOR and san.index("`c483d65`") < FLOOR.start() and tuple(FLOOR.groups()) == ("1132", "712", "420", "43"), san[:260]
assert (LABELS["DAY"], LABELS["STARTED"], LABELS["AT"], LABELS["RELEASE"]) and FACTS["run"] == 76, (LABELS, FACTS["run"])
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-56a-lock.txt").read_text(encoding="utf-8")).group(1)
assert STARTED_FULL[:5] == LABELS["STARTED"] and LABELS["AT"] == FACTS["at"] and f"{FACTS['day'][6:]}-{FACTS['day'][3:5]}-{FACTS['day'][:2]}" == LABELS["DAY"]
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(STARTED_FULL, "%H:%M:%S")).total_seconds() / 60
assert 10 <= held <= 40, held
lesson_rows = (W / "main" / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
assert [int(line.split(".")[0]) for line in lesson_rows if re.match(r"^\d+\. ", line)][-1] == 125, "run 76 added lesson 125"
NEXT = FACTS["run"] + 1
assert NEXT == 77 and (W / "logs" / "memory-before-r76").is_dir(), "back the memory directory up before writing"


def swap_once(text, old, new):
    assert text.count(old) == 1, (old[:60], text.count(old))
    return text.replace(old, new)


CARRIED_ANCHOR = "Owner decisions still open:"
assert OLD_STATE.count(CARRIED_ANCHOR) == 1 and OLD_STATE.rstrip().endswith("no model calls unless a budget is written first"), OLD_STATE[-120:]
CARRIED = OLD_STATE[OLD_STATE.index(CARRIED_ANCHOR):].rstrip()
STATE = (
    f"- Current state after run 76 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN 76 (`AD-56a`, item `AD-56`) took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']} ({held:.0f} minutes, no stall), {FACTS['gap']} minutes after run 75 released its lock; the app STILL reported the schedule `enabled: 0 | status: paused` while the run was activated (third run in a row), so runs do arrive: "
    "reported to the owner again (the ledger's section 10 already holds the owner's row «Bật lại lịch tự động trên trang Automations»); never create a schedule; keep recording it on the «Lịch» row and reporting it each run. "
    f"AD-56 IS OPEN (the only item IN_PROGRESS) with its 15-field sheet in ledger section 8, written BEFORE any code: the first webhook receiver in the sandbox together with the negative test of mandatory row 5 (a failed or replayed webhook duplicates no ad spend, posting, mail or invoice). "
    f"No code, no test, no migration in run 76; commit `{HEAD}` holds records only (the sheet, one risk row in section 11, {FACTS['decisions']} design decisions in archive part B, {FACTS['sources']} sources in part C, lesson 125). "
    f"INVENTORY at `{PREV}`: {INV['app']} files under app/, migrations/, tests/, scripts/ name webhook ({INV['docs']} docs do); 0 routes under `/v1/` (every route of the app is under `/api/tenants/<tenant_id>/`). "
    "DESIGN DECISIONS (archive part B, newest on top — read them before writing code): route `POST /api/webhooks/<provider>` with the endpoint id in a header, not in the path; HMAC-SHA256 over «timestamp.raw JSON body» with a constant-time compare and a five-minute window; "
    "strict idempotency by a unique key (endpoint, provider event id) plus an effect ledger with a unique key per event (four kinds: spend, post, mail, invoice) and no status change of any other module; the receiver's writes through a transaction setting of its own (the pattern of `amc.sandbox_protocol` and `amc.delivery_protocol` in `app/access.py`), never a borrowed member; "
    "the signing secret kept in the lab table and shown once — a secret store for production stays with the owner (ledger section 10 already holds the row «Triển khai production: KMS, TLS, sao lưu, giám sát», so no new proposal was needed). "
    f"Default floor unchanged: {FLOOR.group(1)} collected, {FLOOR.group(2)} passed, {FLOOR.group(3)} skipped, {FLOOR.group(4)} subtests (tree `{FACTS['floor_code']}`); the full PostgreSQL suite was last measured in run 73 on tree `3f627c5` (1123 passed, 3 known AD-44 failures, 4 skipped); runtime fingerprint `17de091a4f70`. "
    f"Counters: {COUNTS[0]} runs with the lock, {COUNTS[0] - FAILED} with progress, {FAILED} with the lock and no verified result, {COUNTS[1]} without the lock, {COUNTS[2]} since review 9, {COUNTS[3]} since review 32. "
    f"Items {ITEMS[0]}, DONE {ITEMS[1]}, OPEN {ITEMS[2]}, IN_PROGRESS {ITEMS[3]}, BLOCKED {ITEMS[4]}. "
    f"NEXT: run {NEXT} (lock item `AD-56`): write the code per the sheet and the decisions — (1) open the feedback memory on new tables BEFORE code; (2) failing test first (`tests/test_webhooks.py`: the acceptance journey of field 10 and the negative test of row 5); "
    "(3) migration `migrations/webhooks/001_receiver.sql`, `migrations/webhooks_contract.py`, registration in `migrations/apply.py`, `app/database.py` and the startup gate of `app/main.py`; read the policies of `migrations/025_c3_writer_protocol.sql` and `migrations/026_campaign_sandbox_writer.sql` first, then fix the name of the transaction setting; "
    "`auto_runtime_lock.py check` then `append --reason`, fingerprint BEFORE `auto_lab.py migrate`; (4) `app/webhooks.py` and its models; pin every route with id fields in `tests/test_body_identifier_inventory.py` and run that test alone; "
    "(5) the test file on SQLite and with `AMC_TEST_PG=1` on the lab, ruff on the four folders, the default suite; (6) commit the item's files before the guard; the UI and the module doc `docs/WEBHOOK-RECEIVER.md` come in a later run. "
    f"After AD-56: AD-58, AD-57, AD-60, AD-59 (review 9; proposal G-10 awaits the owner); AD-61 comes after that group unless the owner changes it; review 10 opens at the head of run {review_run} (each failed or lock-less run shifts it by one); the next 32-run review at the head of run {next_r32}. "
    "LESSONS: 125 added in run 76 (read the whole table of ledger section 10 before drafting a proposal G-n or an «awaiting the owner» note: the question may already have its row — the reader agent saw it, the session that had read only its own lines did not). "
    "TOOLS OF RUN 76: `$W/tmp/r76.py` (the model of a run that opens an item with its sheet and design decisions and writes no code: `c.add_brief` places the sheet after the sheet of AD-35 which stays in section 8, `c.decision`/`c.source` put each new row on top, one risk row after T-06), "
    "`r76_preview_diff.py`, `r76_labels.py`, `r76_spotcheck.py` (36 checks), `r76_lines.py`, `r76_memory.py`, `r76_rows.py` (the research dump); the closing library is `$W/tmp/run_close.py`. "
    + CARRIED
)
old_history = next(line for line in lines if line.startswith("- History kept below: "))
assert "removed after run 75 (" in old_history and "memory-before-r75/" in old_history, old_history[:200]
HISTORY = old_history.replace("removed after run 75 (", "removed after run 76 (").replace("memory-before-r75/", "memory-before-r76/")
ORDER = (f"- Next run order written in the ledger after run 76: run {NEXT} takes the lock with `AD-56` (the only item IN_PROGRESS; its sheet is in ledger section 8) and writes the code per the sheet and the six design decisions in archive part B — "
         "failing test first, then the migration line, the receiver and the management API; the UI and the module doc in a later run; "
         f"after AD-56: AD-58, AD-57, AD-60, AD-59 (review 9; G-10 awaits the owner), then AD-61; review 10 opens at the head of run {review_run}, the next 32-run review at the head of run {next_r32}; "
         "if the app still reports the schedule paused at the head of the run, record it and report, never create a schedule")
DROP = ("- Superseded detail kept from the state after run ", "- SUPERSEDED after run ", "- Next run order written in the ledger after run ", "- DONE in run ", "- History kept below: ")
removed = [line for line in lines if line.startswith(DROP)]
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 75 (")]
assert len(at) == 1, at
new_lines = kept[:at[0]] + [STATE, HISTORY, ORDER] + kept[at[0] + 1:]
text = "\n".join(new_lines)
assert text.count("\n- Current state after run ") == 1 and text.count("\n- Next run order written in the ledger ") == 1 and text.count("\n- History kept below: ") == 1
assert f"took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']}" in STATE and "{'" not in STATE and "} '" not in STATE
itext = index.decode("utf-8")
iline = [n for n, line in enumerate(itext.split("\n")) if line.startswith("- [AMC project location & env caveats](")]
assert len(iline) == 1, iline
line = itext.split("\n")[iline[0]]
start, end = line.index("«state»") + len("«state»"), line.index("«/state»")
old_pointer = line[start:end]
assert re.match(r" state after run 75 \(2026-12-13 \d\d:\d\d, HEAD `" + re.escape(PREV) + r"`\): ", old_pointer), old_pointer[:120]
STAND = "READ `date` RIGHT AFTER TAKING THE LOCK"
assert old_pointer.count(STAND) == 1
kept_pointer = old_pointer[old_pointer.index(STAND):]
assert "ledger section 10 is protected as a whole" in kept_pointer
kept_pointer = swap_once(kept_pointer, "`r75.py` of a run that closes a documentation item)", "`r75.py` of a run that closes a documentation item; `r76.py` of a run that opens an item with its sheet and design decisions and writes no code)")
kept_pointer = swap_once(kept_pointer, "items 61, DONE 19 ", f"items {ITEMS[0]}, DONE {ITEMS[1]} ")  # stale since run 61 opened AD-56; «/state» is the closing marker
POINTER = (
    f" state after run 76 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`): AD-56 is OPEN (the only item IN_PROGRESS) with its 15-field sheet in ledger section 8, written before code — the first webhook receiver in the sandbox with the negative test of mandatory row 5; "
    "six design decisions in archive part B (route `POST /api/webhooks/<provider>` with the endpoint id in a header; HMAC-SHA256 over timestamp.body with a five-minute window; strict idempotency plus an effect ledger with a unique key per event; writes through a transaction setting of the module, no borrowed member; the signing secret in the lab table while the production secret store is the owner's — section 10 already has the KMS row); "
    f"the app still reports the schedule PAUSED (`enabled: 0`) while runs arrive (third run in a row, {FACTS['gap']} minutes after the previous release) — report it every run, never create a schedule;  default suite {FLOOR.group(1)} collected / {FLOOR.group(2)} passed / {FLOOR.group(3)} skipped / {FLOOR.group(4)} subtests on tree `{FACTS['floor_code']}` (unchanged); review 10 at the head of run {review_run}, 32-run review at run {next_r32}; proposal G-10 awaits the owner. "
    f"Run {NEXT} (lock item `AD-56`): write the code per the sheet — open the feedback memory on new tables first, failing test first, then the migration line (`auto_runtime_lock.py check` then `append --reason`, fingerprint BEFORE `auto_lab.py migrate`), the receiver, the management API, the inventory pin; UI and module doc later; then AD-58, AD-57, AD-60, AD-59, then AD-61; "
    f"counters {COUNTS[0]} with lock ({FAILED} failed), {COUNTS[1]} without lock, {COUNTS[2]} since review 9, {COUNTS[3]} since review 32; " + kept_pointer
)
new_line = line[:start] + POINTER + line[end:]
itext = itext.replace(line, new_line, 1)
assert itext.count("«state»") == itext.count("«/state»") == 1 and f"state after run 76 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext and "state after run 75 (" not in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
else:
    (W / "tmp" / "r76-memory-dry.txt").write_text(text + "\n\n===== INDEX =====\n" + itext, encoding="utf-8")
print(f"{'written' if WRITE else 'dry'} | removed {len(removed)} lines ({sum(len(l) for l in removed)} chars) of {len(lines)}; note {len(note)} -> {len(text.encode('utf-8'))} bytes, "
      f"{len(new_lines)} lines | state {len(STATE)} chars (carried part {len(CARRIED)}) at line {at[0] + 1} | order {len(ORDER)} chars | pointer {len(POINTER)} chars | index {len(index)} -> {len(itext.encode('utf-8'))} bytes")

"""Run 77, the memory note. (1) One new compact state bullet replaces the bullet of run 76; its part about owner decisions, open
items, housekeeping, known inconsistencies and standing hazards is carried over verbatim. (2) The history line and the order line
of the run before are written again. (3) The index pointer moves to run 77; its standing part is carried over verbatim (one model
sentence grows). Numbers come from the closing facts, the ledger rows, the labels file and Git.
Usage: r77_memory.py <memory dir> <W> <closing facts json> <ledger> <labels file> <records commit> <item commit> <previous records commit> [--write]"""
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
HEAD, CODE, PREV = sys.argv[6:9]
WRITE = "--write" in sys.argv
NOTE, INDEX = MEM / "amc-project-location-and-env-caveats.md", MEM / "MEMORY.md"
note, index = NOTE.read_bytes(), INDEX.read_bytes()
assert b"\r" not in note and b"\r" not in index, "a memory file holds CR"
lines = note.decode("utf-8").split("\n")
current = [n for n, line in enumerate(lines) if line.startswith("- Current state after run ")]
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 76 ("), current
OLD_STATE = lines[current[0]]


def git(*args):
    return subprocess.run(["git", "-C", str(W / "main"), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


last = git("log", "-3", "--format=%h").split()
backup = (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip()[:7]
assert last == [HEAD, CODE, PREV] and HEAD == backup and len({HEAD, CODE, PREV}) == 3, (last, HEAD, backup)
AHEAD = int(git("rev-list", "--count", "origin/main..HEAD"))


def counter(label):
    return int(re.search(r"^\| " + re.escape(label) + r" \| (\d+) \|", LEDGER, re.M).group(1))


COUNTS = (counter("Lượt đã lấy khóa, tính dồn"), counter("Lượt BUSY hoặc BLOCKED: không có khóa"), counter("Lượt có tiến triển từ review 8 gần nhất"),
          counter("Lượt có tiến triển từ lần rà 32 gần nhất"))
assert COUNTS == (77, 12, 3, 11) == tuple(FACTS["counters_after"][i] for i in (0, 3, 4, 5)), COUNTS
FAILED = counter("Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng")
assert FAILED == 1 == FACTS["counters_after"][2] and FACTS["counters_before"] == [76, 75, 1, 12, 2, 10], (FAILED, FACTS["counters_before"])
items = re.search(r"\| Hạng mục của vòng tự động \| (\d+) hạng mục \(AD-00 đến (AD-\d+)\): DONE (\d+), OPEN (\d+), IN_PROGRESS (\d+), BLOCKED (\d+) ", LEDGER)
assert items and (items.group(1), items.group(2), items.group(6)) == ("62", "AD-61", "3"), items.group(0)
ITEMS = (int(items.group(1)), int(items.group(3)), int(items.group(4)), int(items.group(5)), int(items.group(6)))
assert ITEMS == (62, 20, 38, 1, 3) and re.findall(r"^\| ((?:AD|XD)-\d+) \|.*\| IN_PROGRESS \|$", LEDGER, re.M) == ["AD-56"], ITEMS
assert any(line.startswith("| AD-56 |") and f"Mã của hạng mục ở `{CODE}`" in line for line in LEDGER.split("\n"))
L = LEDGER.replace("\r\n", "\n").split("\n")
sheet = [n for n, line in enumerate(L) if line.startswith("### AD-56 · ")]
assert len(sheet) == 1 and FACTS["run"] == 77 and FACTS["code"] == CODE, (sheet, FACTS["run"], FACTS["code"])
schedule = next(line for line in LEDGER.split("\n") if line.startswith("| Lịch |"))
review_no, review_run = (int(value) for value in re.search(r"lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại", schedule).groups())
last_review = int(re.search(r"\(lần thứ (\d+)\), lần thứ \d+ mở ở đầu lượt", schedule).group(1))
next_r32 = int(re.search(r"lần kế ở đầu lượt (\d+)", schedule).groups()[0])
assert (last_review, review_no, review_run, next_r32) == (9, 10, 82, 97), (last_review, review_no, review_run, next_r32)
D, CALLS, LAB = FACTS["default"], FACTS["calls"]["calls"], FACTS["lab"]
assert (D["passed"], D["skipped"], D["subtests"], D["exit"]) == (715, 426, 43, 0) and CALLS["used"] == 0 and LAB["3"][1:3] == ["8", "1"] and LAB["1"][0] == "2" and LAB["2"][0] == "1", (D, LAB)
FP, FPC = FACTS["fingerprint"], FACTS["fingerprint_count"]
assert len(FP) == 12 and FPC == 195 and "`enabled` 0, trạng thái `paused`" in schedule and "ở đầu bốn lượt 74, 75, 76 và 77 liên tiếp" in schedule and FACTS["gap"] == 8, (FP, FPC)
assert f"fingerprint mới nhất `{FP}`" in LEDGER and f"{D['passed'] + D['skipped']} phép thử thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua" in LEDGER
assert (LABELS["DAY"], LABELS["STARTED"], LABELS["AT"], LABELS["RELEASE"]) and FACTS["run"] == 77, (LABELS, FACTS["run"])
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-56b-lock.txt").read_text(encoding="utf-8")).group(1)
assert STARTED_FULL[:5] == LABELS["STARTED"] and LABELS["AT"] == FACTS["at"] and f"{FACTS['day'][6:]}-{FACTS['day'][3:5]}-{FACTS['day'][:2]}" == LABELS["DAY"]
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(STARTED_FULL, "%H:%M:%S")).total_seconds() / 60
assert 10 <= held <= 45, held
lesson_rows = (W / "main" / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
assert [int(line.split(".")[0]) for line in lesson_rows if re.match(r"^\d+\. ", line)][-1] == 126, "run 77 added lesson 126"
NEXT = FACTS["run"] + 1
assert NEXT == 78 and (W / "logs" / "memory-before-r77").is_dir(), "back the memory directory up before writing"


def swap_once(text, old, new):
    assert text.count(old) == 1, (old[:60], text.count(old))
    return text.replace(old, new)


CARRIED_ANCHOR = "Owner decisions still open:"
assert OLD_STATE.count(CARRIED_ANCHOR) == 1 and OLD_STATE.rstrip().endswith("no model calls unless a budget is written first"), OLD_STATE[-120:]
CARRIED = OLD_STATE[OLD_STATE.index(CARRIED_ANCHOR):].rstrip()
SECS = D["seconds"].replace(".", ",")
STATE = (
    f"- Current state after run 77 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN 77 (`AD-56b`, item `AD-56`) took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']} ({held:.0f} minutes, no stall), {FACTS['gap']} minutes after run 76 released its lock; the app STILL reported the schedule `enabled: 0 | status: paused` while the run was activated (fourth run in a row), so runs do arrive: "
    "reported to the owner again (section 10 of the ledger keeps the owner's row «Bật lại lịch tự động trên trang Automations» and, under its table, the note that this row was done once — the schedule was on before the check of 11/12/2026 at 10:48; the pause is reported again since run 74); never create a schedule; keep recording it on the «Lịch» row and reporting it each run. "
    f"AD-56 STAYS IN_PROGRESS (the only one) and NOW HAS CODE: item commit `{CODE}`, records `{HEAD}`. `app/webhooks.py`: management router `/api/tenants/{{tenant_id}}/webhooks` (`POST /endpoints` and `POST /endpoints/{{endpoint_id}}/revoke` for the owner only, `GET /endpoints` and `GET /events` for staff only — a client contact gets 404) and the receiver `POST /api/webhooks/{{provider}}` with three headers `X-AMC-Webhook-Endpoint`, `X-AMC-Webhook-Timestamp`, `X-AMC-Webhook-Signature: sha256=<hmac>` over «timestamp.raw body», five-minute window; "
    "first delivery 201, a replay 200 with the first answer, every other refusal 401 with one answer and nothing recorded, a bad body 422, the same id with another body 409. `app/webhook_models.py` (WebhookEndpoint, WebhookEvent, WebhookEffect with SQLite guards), `migrations/webhooks/001_receiver.sql` (row policies: staff read; only the signed receiver writes; one effect per event is a key), `migrations/webhooks_contract.py` (`webhooks_installed`), registration in `migrations/apply.py`, the startup gate in `app/database.py` (the gates live there, not in `app/main.py`), both routers in `app/main.py`, `tests/test_webhooks.py` (5 functions, 9 items). "
    "DESIGN REFINEMENT of run 77 (one decision added to archive part B after the six of run 76): the receiver is the system actor `webhook-receiver` whose transaction proof is signed with the key of the API (`set_context(actor=RECEIVER)` + `sign_actor`), plus the transaction setting `amc.webhook_endpoint`; a transaction setting alone can be set by any raw writer that holds the runtime login, so it is a fence and not a proof; the endpoint lookup runs with an empty tenant (a read policy lets the signed receiver read the one row with that id); no SECURITY DEFINER function. "
    f"RESULTS: SQLite {FACTS['green']['5'][1]} passed / {FACTS['green']['5'][2]} skipped; PostgreSQL lab {LAB['3'][1]} passed / {LAB['3'][2]} skipped at the third run (the first was red on a real bug of the code: the replay answer was read after `db.commit()` → 500 on the lab and green on SQLite; the second on a bug of the test: a positive control named an event the API had already given an effect); "
    f"default floor NOW {D['passed'] + D['skipped']} collected / {D['passed']} passed / {D['skipped']} skipped / {D['subtests']} subtests (tree `{CODE}`, {SECS} s; +3 passed and +6 skipped from the nine items of the new file: three `api`-fixture tests, one lab-only test, one startup-gate test); runtime fingerprint `{FP}` ({FPC} entries in the lock file; two appends in run 77, both before the item commit); the lab was migrated once. "
    f"The full PostgreSQL suite was last measured in run 73 on tree `3f627c5` (1123 passed, 3 known AD-44 failures, 4 skipped). "
    f"Counters: {COUNTS[0]} runs with the lock, {COUNTS[0] - FAILED} with progress, {FAILED} with the lock and no verified result, {COUNTS[1]} without the lock, {COUNTS[2]} since review 9, {COUNTS[3]} since review 32. "
    f"Items {ITEMS[0]}, DONE {ITEMS[1]}, OPEN {ITEMS[2]}, IN_PROGRESS {ITEMS[3]}, BLOCKED {ITEMS[4]}. "
    f"NEXT: run {NEXT} (lock item `AD-56`): the rest of the item per the sheet, in this order — (1) the UI for staff (page of webhook endpoints and events in `app/static`: create with the secret shown once, list, revoke, events) at 1440, 820 and 390 px, light and dark, by keyboard, with a Chromium journey (models `$W/tmp/r64.py`, `r69.py`; import fixture `client` of `tests/browser_c3_content_gate.py`); before a lab migrate or a lab test run after a code change: `auto_runtime_lock.py check`, and when it says APPROVABLE `append --reason` until it says APPROVED (run 77 did this twice: before the first lab migrate and again after the replay fix); "
    "(2) the module document `docs/WEBHOOK-RECEIVER.md` (structure of `docs/PR16-ONBOARDING.md`); (3) the new matrix row for mandatory row 5 in the table of the mandatory rows OUTSIDE the section «Dòng thêm bởi AD-19» (its reading test accepts only the four module files), written with the CRLF-keeping script (model `$W/tmp/r60_matrix.py`); (4) check each criterion of field 10, write «Thách thức dành cho người phản biện», close at L3 in the lab (sheet to archive part E). "
    f"After AD-56: AD-58, AD-57, AD-60, AD-59 (review 9; proposal G-10 awaits the owner); AD-61 comes after that group unless the owner changes it; review 10 opens at the head of run {review_run} (each failed or lock-less run shifts it by one); the next 32-run review at the head of run {next_r32}. "
    "LESSONS: 126 added in run 77 (every return path of a route must read its answer before the commit — the rule of run 63 recurred on the replay path; and without an ORM relationship the insert order of a transaction is the writer's, so flush the parent first). "
    "TOOLS OF RUN 77: `$W/tmp/r77.py` (the model of a run that writes the code of an opened item: five sheet fields grow with `c.brief`, the two floor rows, the fingerprint row, one decision, two measures, one lesson), `r77_widths.py` (every character column next to the longest value, by script), `r77_rows.py` and `r77_rows2.py` (the research dump of the module pattern: registration points, policies, fixtures), `r77_labels.py`, `r77_spotcheck.py` (44 checks), `r77_lines.py`, `r77_memory.py`; the closing library is `$W/tmp/run_close.py`. "
    + CARRIED
)
old_history = next(line for line in lines if line.startswith("- History kept below: "))
assert "removed after run 76 (" in old_history and "memory-before-r76/" in old_history, old_history[:200]
HISTORY = old_history.replace("removed after run 76 (", "removed after run 77 (").replace("memory-before-r76/", "memory-before-r77/")
ORDER = (f"- Next run order written in the ledger after run 77: run {NEXT} takes the lock with `AD-56` (the only item IN_PROGRESS; its code is in `{CODE}`) and does the rest of the item per the sheet — "
         "UI with a browser journey first, then the module document, the matrix row for row 5, then close at L3 in the lab; "
         f"after AD-56: AD-58, AD-57, AD-60, AD-59 (review 9; G-10 awaits the owner), then AD-61; review 10 opens at the head of run {review_run}, the next 32-run review at the head of run {next_r32}; "
         "if the app still reports the schedule paused at the head of the run, record it and report, never create a schedule")
DROP = ("- Superseded detail kept from the state after run ", "- SUPERSEDED after run ", "- Next run order written in the ledger after run ", "- DONE in run ", "- History kept below: ")
removed = [line for line in lines if line.startswith(DROP)]
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 76 (")]
assert len(at) == 1, at
new_lines = kept[:at[0]] + [STATE, HISTORY, ORDER] + kept[at[0] + 1:]
text = "\n".join(new_lines)
assert text.count("\n- Current state after run ") == 1 and text.count("\n- Next run order written in the ledger ") == 1 and text.count("\n- History kept below: ") == 1
assert f"took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']}" in STATE and "{'" not in STATE and "} '" not in STATE and "{{" not in STATE
itext = index.decode("utf-8")
iline = [n for n, line in enumerate(itext.split("\n")) if line.startswith("- [AMC project location & env caveats](")]
assert len(iline) == 1, iline
line = itext.split("\n")[iline[0]]
start, end = line.index("«state»") + len("«state»"), line.index("«/state»")
old_pointer = line[start:end]
assert re.match(r" state after run 76 \(2026-12-13 \d\d:\d\d, HEAD `" + re.escape(PREV) + r"`\): ", old_pointer), old_pointer[:120]
STAND = "READ `date` RIGHT AFTER TAKING THE LOCK"
assert old_pointer.count(STAND) == 1
kept_pointer = old_pointer[old_pointer.index(STAND):]
assert "ledger section 10 is protected as a whole" in kept_pointer and "items 62, DONE 20 " in kept_pointer
kept_pointer = swap_once(kept_pointer, "`r76.py` of a run that opens an item with its sheet and design decisions and writes no code)",
                         "`r76.py` of a run that opens an item with its sheet and design decisions and writes no code; `r77.py` of a run that writes the code of an opened item)")
POINTER = (
    f" state after run 77 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`): AD-56 (the only item IN_PROGRESS) HAS CODE in `{CODE}` — the first webhook receiver of the sandbox (endpoint with a secret shown once; receiver `POST /api/webhooks/<provider>` with an HMAC over timestamp.body; one event and one effect per delivery; effect ledger keyed one per event; the receiver is the system actor `webhook-receiver` with a signed proof); "
    f"tests: SQLite 3 passed / 6 skipped, lab 8 passed / 1 skipped; still to do: UI with a browser journey, module doc `docs/WEBHOOK-RECEIVER.md`, the matrix row for row 5 outside the AD-19 section, closing at L3; "
    f"the app still reports the schedule PAUSED (`enabled: 0`) while runs arrive (fourth run in a row, {FACTS['gap']} minutes after the previous release) — report it every run, never create a schedule;  default suite {D['passed'] + D['skipped']} collected / {D['passed']} passed / {D['skipped']} skipped / {D['subtests']} subtests on tree `{CODE}`; runtime fingerprint `{FP}`; review 10 at the head of run {review_run}, 32-run review at run {next_r32}; proposal G-10 awaits the owner. "
    f"Run {NEXT} (lock item `AD-56`): the rest of the item (UI first; before a lab run after a code change: `auto_runtime_lock.py check`, then `append --reason` while it says APPROVABLE), then AD-58, AD-57, AD-60, AD-59, then AD-61; "
    f"counters {COUNTS[0]} with lock ({FAILED} failed), {COUNTS[1]} without lock, {COUNTS[2]} since review 9, {COUNTS[3]} since review 32; " + kept_pointer
)
new_line = line[:start] + POINTER + line[end:]
itext = itext.replace(line, new_line, 1)
assert itext.count("«state»") == itext.count("«/state»") == 1 and f"state after run 77 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext and "state after run 76 (" not in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
else:
    (W / "tmp" / "r77-memory-dry.txt").write_text(text + "\n\n===== INDEX =====\n" + itext, encoding="utf-8")
print(f"{'written' if WRITE else 'dry'} | removed {len(removed)} lines ({sum(len(l) for l in removed)} chars) of {len(lines)}; note {len(note)} -> {len(text.encode('utf-8'))} bytes, "
      f"{len(new_lines)} lines | state {len(STATE)} chars (carried part {len(CARRIED)}) at line {at[0] + 1} | order {len(ORDER)} chars | pointer {len(POINTER)} chars | index {len(index)} -> {len(itext.encode('utf-8'))} bytes")

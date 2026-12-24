"""Run 78, the memory note. (1) One new compact state bullet replaces the bullet of run 77; its part about owner decisions, open
items, housekeeping, known inconsistencies and standing hazards is carried over verbatim. (2) The history line and the order line
of the run before are written again. (3) The index pointer moves to run 78; its standing part is carried over verbatim (one model
sentence grows). Numbers come from the closing facts, the ledger rows, the labels file and Git.
Usage: r78_memory.py <memory dir> <W> <closing facts json> <ledger> <labels file> <records commit> <item commit> <previous records commit> [--write]"""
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
assert len(current) == 1 and lines[current[0]].startswith("- Current state after run 77 ("), current
OLD_STATE = lines[current[0]]


def git(*args):
    return subprocess.run(["git", "-C", str(W / "main"), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


last = git("log", "-3", "--format=%h").split()
backup = (W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip()[:7]
assert last == [HEAD, CODE, PREV] and HEAD == backup and len({HEAD, CODE, PREV}) == 3, (last, HEAD, backup)


def counter(label):
    return int(re.search(r"^\| " + re.escape(label) + r" \| (\d+) \|", LEDGER, re.M).group(1))


COUNTS = (counter("Lượt đã lấy khóa, tính dồn"), counter("Lượt BUSY hoặc BLOCKED: không có khóa"), counter("Lượt có tiến triển từ review 8 gần nhất"),
          counter("Lượt có tiến triển từ lần rà 32 gần nhất"))
assert COUNTS == (78, 12, 4, 12) == tuple(FACTS["counters_after"][i] for i in (0, 3, 4, 5)), COUNTS
FAILED = counter("Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng")
assert FAILED == 1 == FACTS["counters_after"][2] and FACTS["counters_before"] == [77, 76, 1, 12, 3, 11], (FAILED, FACTS["counters_before"])
items = re.search(r"\| Hạng mục của vòng tự động \| (\d+) hạng mục \(AD-00 đến (AD-\d+)\): DONE (\d+), OPEN (\d+), IN_PROGRESS (\d+), BLOCKED (\d+) ", LEDGER)
assert items and (items.group(1), items.group(2), items.group(6)) == ("62", "AD-61", "3"), items.group(0)
ITEMS = (int(items.group(1)), int(items.group(3)), int(items.group(4)), int(items.group(5)), int(items.group(6)))
assert ITEMS == (62, 20, 38, 1, 3) and re.findall(r"^\| ((?:AD|XD)-\d+) \|.*\| IN_PROGRESS \|$", LEDGER, re.M) == ["AD-56"], ITEMS
assert any(line.startswith("| AD-56 |") and f"Giao diện của hạng mục ở `{CODE}`" in line for line in LEDGER.split("\n"))
L = LEDGER.replace("\r\n", "\n").split("\n")
sheet = [n for n, line in enumerate(L) if line.startswith("### AD-56 · ")]
assert len(sheet) == 1 and FACTS["run"] == 78 and FACTS["code"] == CODE and FACTS["first"] == "6818319", (sheet, FACTS["run"], FACTS["code"])
schedule = next(line for line in LEDGER.split("\n") if line.startswith("| Lịch |"))
review_no, review_run = (int(value) for value in re.search(r"lần thứ (\d+) mở ở đầu lượt (\d+) \(mỗi lượt thất bại", schedule).groups())
last_review = int(re.search(r"\(lần thứ (\d+)\), lần thứ \d+ mở ở đầu lượt", schedule).group(1))
next_r32 = int(re.search(r"lần kế ở đầu lượt (\d+)", schedule).groups()[0])
assert (last_review, review_no, review_run, next_r32) == (9, 10, 82, 97), (last_review, review_no, review_run, next_r32)
D, CALLS, J = FACTS["default"], FACTS["calls"]["calls"], FACTS["journeys"]["journeys-committed"]
assert (D["passed"], D["skipped"], D["subtests"], D["exit"]) == (715, 426, 43, 0) and CALLS["used"] == 0 and J[1] == "3" and FACTS["collected"] == 1141, (D, J)
assert FACTS["pictures"] == 18 and len(FACTS["files"]) == 6 and FACTS["insertions"] == 513 and len(FACTS["steps"]) == 3, (FACTS["pictures"], FACTS["insertions"])
FP, FPC = FACTS["fingerprint"], FACTS["fingerprint_count"]
assert len(FP) == 12 and FPC == 195 and "`enabled` 0, trạng thái `paused`" in schedule and "ở đầu năm lượt 74, 75, 76, 77 và 78 liên tiếp" in schedule and FACTS["gap"] == 13, (FP, FPC)
assert (LABELS["DAY"], LABELS["STARTED"], LABELS["AT"], LABELS["RELEASE"]) and FACTS["run"] == 78, (LABELS, FACTS["run"])
STARTED_FULL = re.search(r"started=\S+T(\d\d:\d\d:\d\d)", (W / "logs" / "AD-56c-lock.txt").read_text(encoding="utf-8")).group(1)
assert STARTED_FULL[:5] == LABELS["STARTED"] and LABELS["AT"] == FACTS["at"] and f"{FACTS['day'][6:]}-{FACTS['day'][3:5]}-{FACTS['day'][:2]}" == LABELS["DAY"]
held = (datetime.strptime(LABELS["RELEASE"], "%H:%M:%S") - datetime.strptime(STARTED_FULL, "%H:%M:%S")).total_seconds() / 60
assert 10 <= held <= 60, held
lesson_rows = (W / "main" / "docs" / "AMC-AUTO-DEV-LESSONS.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
assert [int(line.split(".")[0]) for line in lesson_rows if re.match(r"^\d+\. ", line)][-1] == 127, "run 78 added lesson 127"
NEXT = FACTS["run"] + 1
assert NEXT == 79 and (W / "logs" / "memory-before-r78").is_dir(), "back the memory directory up before writing"


def swap_once(text, old, new):
    assert text.count(old) == 1, (old[:60], text.count(old))
    return text.replace(old, new)


CARRIED_ANCHOR = "Owner decisions still open:"
assert OLD_STATE.count(CARRIED_ANCHOR) == 1 and OLD_STATE.rstrip().endswith("no model calls unless a budget is written first"), OLD_STATE[-120:]
CARRIED = OLD_STATE[OLD_STATE.index(CARRIED_ANCHOR):].rstrip()
SECS = D["seconds"].replace(".", ",")
STATE = (
    f"- Current state after run 78 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`; compact line; read with `grep -m1 \"^- Current state after run\" <note> > <tmp>` then "
    "`$W/tmp/r42_wrap_generic.py <tmp> <out> 1500`): "
    f"RUN 78 (`AD-56c`, item `AD-56`) took the lock {LABELS['DAY']} {STARTED_FULL} and released {LABELS['RELEASE']} ({held:.0f} minutes, no stall), {FACTS['gap']} minutes after run 77 released its lock; the app STILL reported the schedule `enabled: 0 | status: paused` while the run was activated (fifth run in a row), so runs do arrive: "
    "reported to the owner again (section 10 of the ledger keeps the owner's row «Bật lại lịch tự động trên trang Automations» and, under its table, the note that this row was done once — the schedule was on before the check of 11/12/2026 at 10:48; the pause is reported again since run 74); never create a schedule; keep recording it on the «Lịch» row and reporting it each run. "
    f"AD-56 STAYS IN_PROGRESS (the only one) and NOW HAS ITS PAGE: item commit `{CODE}` ({len(FACTS['files'])} files, +{FACTS['insertions']}), records `{HEAD}`; its code is `{FACTS['first']}`. "
    "`app/static/webhook-desk.js` and `webhook-desk.css` (a desk in the style of `influence-desk.js`: `node()` with textContent only, `api(path, method, body)`, `scope(tenant, role, user)`), registered in `index.html` (stylesheet, script, nav link `href=\"#/webhooks\" data-route=\"webhooks\" class=\"nav staff-nav\"`, section `#webhook-desk`), `app.js` (`const webhookDesk = createWebhookDesk(api)` and `webhookDesk.scope(state.tenantId,state.role,state.userId)` inside `render()`), `interface-icons.svg` (symbol `webhooks`); `screens.js` untouched (a client contact is not on its whitelist). "
    "PAGE: the owner creates an endpoint in `details#webhook-new` (the server alone judges the provider name); the secret appears in the panel `#webhook-secret` until «Đã lưu, đóng» is pressed (then the panel is emptied; a change of tenant, role or user closes it too); the copy button uses the clipboard and falls back to selecting the field; `#webhook-list` (cards with a `<details>` revoke form: a required checkbox and «Xác nhận thu hồi», owner only) and `#webhook-events` (newest first, the effect in `p.webhook-effect`); «Đọc lại» reloads both lists; for a client contact the section stays hidden and nothing is requested. "
    f"JOURNEY `tests/browser_webhooks.py` (2 functions; SQLite only through `local_api()` of `tests/browser_c3_content_gate.py`; not part of the default suite): green at the third attempt; on the committed tree together with `tests/browser_influence.py` (1 function): 3 passed in {J[4]} s; {FACTS['pictures']} pictures in `$W/evidence/AD-56/browser-committed/` (three states by three widths by two themes) and `browser-observations.json` (lowest contrast {FACTS['ratio']}, {FACTS['samples']} text samples; create to secret panel {FACTS['steps']['create_to_secret_ms']} ms, reload to events {FACTS['steps']['reload_to_events_ms']} ms, revoke to list {FACTS['steps']['revoke_to_list_ms']} ms); the PostgreSQL branch of the journey was not run. "
    "TEST-WRITING TRAPS of the journey (also in the feedback memory): (1) the workspace of a deep link for an invited member is the tenant of the agency that invited them (`owner[\"tenant\"]`), not `actor[\"tenant\"]` — each registered account owns an agency of their own; (2) the first sign-in of a cold server and browser can need more than the default 5 s of `expect` — wait with `timeout=20000`; (3) the app keeps no session across a reload — the page asks for the sign-in again; (4) looking at the pictures found a defect that the reflow and contrast checks passed (a narrow column at 390 px). "
    f"DEFAULT SUITE unchanged: {FACTS['collected']} collected / {D['passed']} passed / {D['skipped']} skipped / {D['subtests']} subtests on tree `{CODE}` ({SECS} s). "
    f"RUNTIME LOCK: after changes under `app/static` only, `auto_runtime_lock.py check` says APPROVED — the fingerprint does not cover the static files, so a UI-only run appends nothing; the fingerprint stays `{FP}` ({FPC} entries). "
    f"The full PostgreSQL suite was last measured in run 73 on tree `3f627c5` (1123 passed, 3 known AD-44 failures, 4 skipped). "
    f"Counters: {COUNTS[0]} runs with the lock, {COUNTS[0] - FAILED} with progress, {FAILED} with the lock and no verified result, {COUNTS[1]} without the lock, {COUNTS[2]} since review 9, {COUNTS[3]} since review 32. "
    f"Items {ITEMS[0]}, DONE {ITEMS[1]}, OPEN {ITEMS[2]}, IN_PROGRESS {ITEMS[3]}, BLOCKED {ITEMS[4]}. "
    f"NEXT: run {NEXT} (lock item `AD-56`): the rest of the item per the sheet, in this order — (1) the module document `docs/WEBHOOK-RECEIVER.md` (the sheet names a new file) following the structure of `docs/PR16-ONBOARDING.md` (five parts: Journeys and state; Storage and upgrade; API, UI and permission matrix; Threat model and operational boundaries; Acceptance and follow-up), stating the level reached (the sandbox parts at L3 in the lab once the item closes; the journey ran on SQLite only) and what is not done; for the four earlier modules the loop wrote lines into existing module docs (commit `4983d31`), so read how `docs/PR16-ONBOARDING.md` states a level before writing; "
    "(2) the new matrix row for mandatory row 5 in the table of the mandatory rows OUTSIDE the section «Dòng thêm bởi AD-19» (its reading test accepts only the four module files), pointing at `tests/test_webhooks.py` and `tests/browser_webhooks.py`, written with the CRLF-keeping script (model `$W/tmp/r60_matrix.py`); "
    "(3) check each criterion of field 10, write «Thách thức dành cho người phản biện», close at L3 in the lab (sheet to archive part E; closing models `$W/tmp/r61.py`, `r65.py`, `r75.py`; `r69.py` and `r72.py` closed an item after its UI). "
    f"After AD-56: AD-58, AD-57, AD-60, AD-59 (review 9; proposal G-10 awaits the owner); AD-61 comes after that group unless the owner changes it; review 10 opens at the head of run {review_run} (each failed or lock-less run shifts it by one); the next 32-run review at the head of run {next_r32}. "
    "LESSONS: 127 added in run 78 (the automatic checks of a screen do not replace looking at its pictures; open at least one picture at the narrowest width before a commit). "
    "STYLE DEBT of run 78: the measurement row of archive part D writes the newest fingerprint without code marks (the spot check was adjusted to it). "
    "TOOLS OF RUN 78: `$W/tmp/r78.py` (the model of a UI-only run of an opened item: four sheet fields grow with `c.brief`, floor rows with unchanged numbers, one decision, two measures, one lesson), `r78_anchorcheck.py` (print every closing anchor with its count from the real ledger before writing the script), `r78_patch.py` (register a page in the CRLF shared files with count assertions), `r78_preview_delta.py`, `r78_delta_check.py` and `r78_fixcheck.py` (prove that a second preview differs only by named fixes; compare raw previews, not wrapped copies), `r78_lines.py`, `r78_labels.py`, `r78_spotcheck.py` (46 checks), `r78_memory.py`; the closing library is `$W/tmp/run_close.py`. "
    + CARRIED
)
old_history = next(line for line in lines if line.startswith("- History kept below: "))
assert "removed after run 77 (" in old_history and "memory-before-r77/" in old_history, old_history[:200]
HISTORY = old_history.replace("removed after run 77 (", "removed after run 78 (").replace("memory-before-r77/", "memory-before-r78/")
ORDER = (f"- Next run order written in the ledger after run 78: run {NEXT} takes the lock with `AD-56` (the only item IN_PROGRESS; code `{FACTS['first']}`, page `{CODE}`) and does the rest of the item per the sheet — "
         "the module document `docs/WEBHOOK-RECEIVER.md`, the matrix row for row 5, then the challenges and the closing at L3 in the lab; "
         f"after AD-56: AD-58, AD-57, AD-60, AD-59 (review 9; G-10 awaits the owner), then AD-61; review 10 opens at the head of run {review_run}, the next 32-run review at the head of run {next_r32}; "
         "if the app still reports the schedule paused at the head of the run, record it and report, never create a schedule")
DROP = ("- Superseded detail kept from the state after run ", "- SUPERSEDED after run ", "- Next run order written in the ledger after run ", "- DONE in run ", "- History kept below: ")
removed = [line for line in lines if line.startswith(DROP)]
kept = [line for line in lines if not line.startswith(DROP)]
at = [n for n, line in enumerate(kept) if line.startswith("- Current state after run 77 (")]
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
assert re.match(r" state after run 77 \(2026-12-13 \d\d:\d\d, HEAD `" + re.escape(PREV) + r"`\): ", old_pointer), old_pointer[:120]
STAND = "READ `date` RIGHT AFTER TAKING THE LOCK"
assert old_pointer.count(STAND) == 1
kept_pointer = old_pointer[old_pointer.index(STAND):]
assert "ledger section 10 is protected as a whole" in kept_pointer and "items 62, DONE 20 " in kept_pointer
kept_pointer = swap_once(kept_pointer, "`r77.py` of a run that writes the code of an opened item)",
                         "`r77.py` of a run that writes the code of an opened item; `r78.py` of a run that only adds the page of an opened item)")
POINTER = (
    f" state after run 78 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`): AD-56 (the only item IN_PROGRESS) HAS CODE `{FACTS['first']}` AND A PAGE `{CODE}` (the staff page of webhook endpoints and events: the secret shown once in a panel, revoke by the owner with a checkbox on the card, a client contact has no link); "
    f"journey `tests/browser_webhooks.py`: 2 tests green on SQLite (3 with the influence journey on the committed tree), {FACTS['pictures']} pictures, the PostgreSQL branch not run; still to do: module doc `docs/WEBHOOK-RECEIVER.md`, the matrix row for row 5 outside the AD-19 section, challenges, closing at L3; "
    f"the app still reports the schedule PAUSED (`enabled: 0`) while runs arrive (fifth run in a row, {FACTS['gap']} minutes after the previous release) — report it every run, never create a schedule;  default suite {FACTS['collected']} collected / {D['passed']} passed / {D['skipped']} skipped / {D['subtests']} subtests on tree `{CODE}`; fingerprint `{FP}` (static files are not part of it: a UI-only run appends nothing); review 10 at the head of run {review_run}, 32-run review at run {next_r32}; proposal G-10 awaits the owner. "
    f"Run {NEXT} (lock item `AD-56`): the rest of the item (the module document first), then AD-58, AD-57, AD-60, AD-59, then AD-61; "
    f"counters {COUNTS[0]} with lock ({FAILED} failed), {COUNTS[1]} without lock, {COUNTS[2]} since review 9, {COUNTS[3]} since review 32; " + kept_pointer
)
new_line = line[:start] + POINTER + line[end:]
itext = itext.replace(line, new_line, 1)
assert itext.count("«state»") == itext.count("«/state»") == 1 and f"state after run 78 ({LABELS['DAY']} {LABELS['AT']}, HEAD `{HEAD}`)" in itext and "state after run 77 (" not in itext
if WRITE:
    NOTE.write_bytes(text.encode("utf-8"))
    INDEX.write_bytes(itext.encode("utf-8"))
else:
    (W / "tmp" / "r78-memory-dry.txt").write_text(text + "\n\n===== INDEX =====\n" + itext, encoding="utf-8")
print(f"{'written' if WRITE else 'dry'} | removed {len(removed)} lines ({sum(len(l) for l in removed)} chars) of {len(lines)}; note {len(note)} -> {len(text.encode('utf-8'))} bytes, "
      f"{len(new_lines)} lines | state {len(STATE)} chars (carried part {len(CARRIED)}) at line {at[0] + 1} | order {len(ORDER)} chars | pointer {len(POINTER)} chars | index {len(index)} -> {len(itext.encode('utf-8'))} bytes")

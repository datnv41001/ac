"""Run 72: the communication-brief page of AD-09 (MKT-14) with its Chromium journey, then AD-09 is closed at L3 in the lab after the six
stage criteria of ledger section 9 are checked one by one: its sheet leaves section 8 for archive part E with «Kết quả» and «Thách thức
dành cho người phản biện», and the two module docs state the level, what is not done and the decisions waiting for the owner
(written after the ledger, by r72_docs.py). The records are short (decision of the seventh review): the work is described once, in
the journal row; every other row gets one sentence. Every number comes from the test logs, the observations file, the lock logs or
the ledger row it replaces; the day is read from the clock.
Usage: r72.py <repo> <W> [--dry]"""
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER  # noqa: E402

DRY = "--dry" in sys.argv[3:]
PREFIX, CODE, PREV, LABCODE = "AD-09c", "652e8fa", "3164b91", "73eebe9"
BRIEF = "### AD-09 · MKT-14 PR & Influence trong sandbox"
FIELDS = ("6. Scope", "10. Acceptance criteria", "11. Test requirements", "14. Required evidence", "15. Stop, rollback, handoff")
UI = W / "evidence" / "AD-09" / "browser-committed"
UI_PRE = W / "evidence" / "AD-09" / "browser"
SIGNAL_TEST = "test_the_client_approves_rights_claims_and_statements_before_the_brief_is_handed_over"
NEGATIVE_TEST = "test_only_staff_write_and_only_the_contact_of_this_client_reads_and_approves"
AUDIT_TEST = "test_every_staff_write_leaves_one_audit_event_and_a_client_approval_leaves_none"
c = Closing(repo, W, DRY, "r72")
AT = c.clock()["at"]
DAY = c.fact(day=datetime.now().strftime("%d/%m/%Y"))
NOW = datetime.now()


def git(*args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


def d(value):
    """Seconds with a decimal comma."""
    return value.replace(".", ",") if isinstance(value, str) else f"{value:.2f}".replace(".", ",")


def words(value):
    """A count in words, lower case (12 → «mười hai», 72 → «bảy mươi hai»)."""
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    if value < 10:
        return units[value]
    if value < 20:
        return "mười" + ("" if value == 10 else " " + units[value % 10])
    unit = "mốt" if value % 10 == 1 else ("lăm" if value % 10 == 5 else units[value % 10])
    return units[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)


def trust_text(*lines):
    c.trusted.update(m.group(0).replace(" ", "") for line in lines for m in NUMBER.finditer(line))


# --- facts from logs, files and Git ----------------------------------------------------------------------------------------------------------
D = c.pytest_log(f"{PREFIX}-default.log", tree=CODE)["pytest"]
D["failed"] = int((re.search(r"(\d+) failed", D["line"]) or re.search(r"(0) failed", "0 failed")).group(1))
D["xfail"] = int((re.search(r"(\d+) xfailed", D["line"]) or re.search(r"(0) xfailed", "0 xfailed")).group(1))
c.fact(seconds_text=str(D["seconds"]).replace(".", ","))
assert D["exit"] == 0 and D["failed"] == 0 and D["xfail"] == 0, D
assert "All checks passed!" in c.log(f"{PREFIX}-ruff.log") and f"tree {CODE} uncommitted=0" in c.log(f"{PREFIX}-ruff.log")
B = c.pytest_log(f"{PREFIX}-journeys-committed.log", tree=CODE)["pytest"]
assert (B["passed"], B["skipped"], B["exit"]) == (4, 0, 0) and "failed" not in B["line"], B
c.fact(journey_seconds_text=str(B["seconds"]).replace(".", ","))
LAB = c.pytest_log("AD-09a-lab.log", tree=LABCODE)["pytest"]
assert (LAB["passed"], LAB["exit"]) == (33, 0) and "failed" not in LAB["line"], LAB
c.fact(lab_seconds_text=str(LAB["seconds"]).replace(".", ","))
c.fact(flag="AMC_TEST_PG=1", status=[409])


def trace(name):
    return (W / "logs" / name).read_text(encoding="utf-8", errors="replace").split("\n")[0].strip()


MUT = c.fact(audit_sqlite=trace("AD-09a-mutation-audit-trace.txt"), audit_lab=trace("AD-09a-mutation-audit-trace-pg.txt"),
             scope_sqlite=trace("AD-09a-mutation-scope-trace.txt"), scope_lab=trace("AD-09a-mutation-scope-trace-pg.txt"))
assert MUT == {"audit_sqlite": "RED", "audit_lab": "RED", "scope_sqlite": "RED", "scope_lab": "stayed green"}, MUT


def observations(folder):
    data = json.loads((folder / "browser-observations.json").read_text(encoding="utf-8"))
    assert all((row["contrast_failures"], row["unresolved"], row["running_motion"], row["reflow"]) == (0, 0, 0, True) for row in data["readings"]), data["readings"]
    return data


OBS, OBS_PRE = observations(UI), observations(UI_PRE)
ratios = [row["minimum_ratio"] for row in OBS["readings"]]
V = c.fact(browser=OBS["browser"], steps=OBS["steps"], readings=len(OBS["readings"]), min_ratio=min(ratios), min_ratio_text=f"{min(ratios):.3f}".replace(".", ","),
           max_samples=max(row["text_samples"] for row in OBS["readings"]), shots=len(list(UI.glob("*.png"))), shots_pre=len(list(UI_PRE.glob("*.png"))),
           widths=tuple(w for w, _ in OBS["viewports"]), themes=len(OBS["themes"]), stages=sorted({row["stage"] for row in OBS["readings"]}), stages_count=len({row["stage"] for row in OBS["readings"]}))
assert (V["readings"], V["shots"], V["shots_pre"], V["widths"], V["themes"], V["stages_count"]) == (24, 24, 24, (1440, 820, 390), 2, 4), V
assert (len(OBS_PRE["readings"]), sorted({row["stage"] for row in OBS_PRE["readings"]})) == (V["readings"], V["stages"]), "the run before the commit measured the same screens"
assert (OBS_PRE["browser"], OBS["browser"]) == (V["browser"], V["browser"])


def verdict(path):
    """`passed` or `failed` from the last pytest summary line of one journey log."""
    line = next((l for l in path.read_text(encoding="utf-8", errors="replace").splitlines() if re.search(r"^\d+ (passed|failed)", l)), "")
    return "passed" if " passed" in line and "failed" not in line else "failed"


numbered = sorted(((int(re.search(r"attempt(\d)\.log$", p.name).group(1)), p) for p in (W / "logs").glob(f"{PREFIX}-journey-attempt[0-9].log")))
attempts = {n: verdict(p) for n, p in numbered}
J = c.fact(attempts=len(numbered), passed=sorted(n for n, v in attempts.items() if v == "passed"), failed=sorted(n for n, v in attempts.items() if v == "failed"))
assert (J["attempts"], J["passed"], J["failed"]) == (9, [9], [1, 2, 3, 4, 5, 6, 7, 8]), J
texts = {n: p.read_text(encoding="utf-8", errors="replace") for n, p in numbered}
RED = c.log(f"{PREFIX}-journey-red.log")
assert "1 failed" in RED and "#influence-title" in RED, "red first: the journey ran before the page existed"
assert "strict mode violation" in texts[1], "attempt 1: the page (a label matched two selects)"
assert all("'Locator' object is not iterable" in texts[n] for n in (2, 3)), "attempts 2 and 3: the journey used the Locator API wrongly"
assert all("Locator expected to contain text" in texts[n] and "Bản hiện tại: 2" in texts[n] for n in (4, 5)), "attempts 4 and 5: the journey's step order (the page had read the list again)"
assert all("Actual value: None" in texts[n] for n in (6, 7)), "attempts 6 and 7: the journey read a card of a closed page"
assert "Locator expected to contain text" in texts[8] and "Đã bàn giao" in texts[8], "attempt 8: the page (the history did not show the text of an old revision)"
# The ledger of this run was read in full by a read-only reader (the wrapped copy) and checked by this session against the records commit of run 71.
WRAPPED = c.fact(wrapped_lines=(W / "tmp" / "r72-ledger-wrapped.txt").read_text(encoding="utf-8").count("\n"))["wrapped_lines"]
BEFORE = c.log(f"{PREFIX}-lock-check-before.log")
FP_LINE = re.search(r"([0-9a-f]{64})", BEFORE).group(1)
assert "APPROVED" in BEFORE, BEFORE[:200]
registry = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"]
L = c.fact(fingerprints=len(registry), fp_short=FP_LINE[:12], appends=len(list((W / "logs").glob(f"{PREFIX}-lock-append*.log"))))
assert L["appends"] == 0 and FP_LINE in registry and list(registry)[-1] == FP_LINE, L
FP_ROW = c.rows[c._line("| Fingerprint runtime |")]
assert f"fingerprint mới nhất `{L['fp_short']}`" in FP_ROW and f"{L['fingerprints']} fingerprint trong tệp khóa" in FP_ROW, (L, FP_ROW[:160])
TEST = (repo / "tests" / "test_influence.py").read_text(encoding="utf-8")
APP = (repo / "app" / "influence.py").read_text(encoding="utf-8")
SQL = (repo / "migrations" / "influence" / "001_briefs.sql").read_text(encoding="utf-8")
JOURNEY = (repo / "tests" / "browser_influence.py").read_text(encoding="utf-8")
PAGE = (repo / "app" / "static" / "influence-desk.js").read_text(encoding="utf-8")
events = re.findall(r'audit\(db, membership, user, "(influence\.[a-z_]+)"', APP)
tested = set(re.findall(r'"(influence\.[a-z_]+)"', TEST))
breakdown = (repo / "docs" / "AMC-WORK-BREAKDOWN.md").read_text(encoding="utf-8")
SIGNAL = re.search(r"\| MKT-14 \| PR & Influence \| WF-15 \| .{1,14} \| ([^.]+\.) \|", breakdown)
signal = SIGNAL.group(1)
C = c.fact(tests=len(re.findall(r"^def test_", TEST, re.M)), events=len(events), event_names=events, signal_test=SIGNAL_TEST,
           operations=len(re.findall(r"^@router\.(?:get|post|put|patch|delete)\(", APP, re.M)),
           tables=len([name for name in re.findall(r"CREATE TABLE (?:\w+\.)?(\w+)", SQL) if not name.endswith("_versions")]),
           policies=len(re.findall(r"CREATE POLICY", SQL)), journey_stages=len(re.findall(r'\baudit\(\w+, \w+, "', JOURNEY)),
           negative_test=NEGATIVE_TEST, audit_test=AUDIT_TEST, stage=4, fields=15, code="MKT-14", next_item="AD-19")
assert (C["tests"], C["events"], C["operations"], C["tables"], C["policies"], C["journey_stages"]) == (4, 4, 7, 4, 10, 4), C
assert len(events) == len(set(events)) and set(events) == tested == {"influence.brief_created", "influence.item_added", "influence.item_revised", "influence.handed_over"}, (sorted(tested), events)
assert all(name in TEST for name in (SIGNAL_TEST, NEGATIVE_TEST, AUDIT_TEST)), "the three tests named in the result"
assert 'POINTER = "UPDATE influence_items SET current_revision = current_revision + 2 WHERE id = :i"' in TEST and "client_viewer" in APP, "the pointer guard and the client contact rule are tested"
for name in ("app/static/influence-desk.js", "app/static/influence-desk.css", "tests/browser_influence.py"):
    assert (repo / name).exists(), name
assert "role==='client_viewer' && !item.approved" in PAGE and "hand.disabled=!x.ready" in PAGE and "e.status!==409" in PAGE, "the page keeps its three rules"
ROLES = json.loads((repo / "catalog" / "agent_roles.json").read_text(encoding="utf-8"))
WORKFLOWS = json.loads((repo / "catalog" / "workflows.json").read_text(encoding="utf-8"))
TRACE = (repo / "docs" / "PR9-TRACEABILITY.md").read_text(encoding="utf-8")
PR9_TABLE = TRACE[TRACE.index("## 49 module"):] if "## 49 module" in TRACE else ""
module_ids = sorted(set(re.findall(r"\b(?:SAA|AGY|MKT|[A-Z]{3,4})-\d\d\b", PR9_TABLE.split("\n## ")[0])))
K = c.fact(roles=len(ROLES), workflows=len(WORKFLOWS), modules=len(module_ids))
assert (K["roles"], K["workflows"], K["modules"]) == (37, 24, 49), K
floor_row = c.rows[c._line("| Sàn test |")]
old = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây `([0-9a-f]{7})` \([^()]*\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)", floor_row)
assert old, floor_row[:300]
c.fact(floor_at=old.group(1), floor_day=old.group(2), floor_code=old.group(3))
full_row = c.rows[c._line("| Bộ đầy đủ có PostgreSQL |")]
FULL_CLOCK = c.fact(full_clock=int(re.search(r"(\d+) s theo đồng hồ", full_row).group(1)))["full_clock"]
collected, passed, skipped, failed = D["passed"] + D["skipped"] + D["failed"], D["passed"], D["skipped"], D["failed"]
values = [int([r for r in c.rows if r.startswith(f"| {label} |")][0].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [71, 70, 1, 12, 4, 5], values
lich = c.rows[c._line("| Lịch |")]
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở lượt (\d+); lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ hai\), lần kế ở đầu lượt (\d+)", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5), sched.group(8)) == ("8", "9", "74", "97"), (sched and sched.groups())
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == f"Sau review quản trị lần thứ {sched.group(3)}; review gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)}", review_note
c.fact(review8_at=sched.group(1), review8_day=sched.group(2), review_no=int(sched.group(3)), next_review_no=int(sched.group(4)), review8_run=int(sched.group(5)),
       r32_at=sched.group(6), r32_day=sched.group(7), next_r32=int(sched.group(8)))
N = c.fact(
    run=values[0] + 1, prev=values[0], next_run=values[0] + 2, review_no=8, next_review_no=9, review8_run=74, next_r32=97, prefix=PREFIX, code=CODE, prev_code=PREV, lab_run=values[0] - 1,
    collected=collected, passed=passed, skipped=skipped, failed=failed, subtests=D["subtests"], seconds=D["seconds"],
    old_collected=int(old.group(4)), old_passed=int(old.group(5)), old_skipped=int(old.group(6)), old_subtests=int(old.group(7)),
    added_passed=passed - int(old.group(5)), added_skipped=skipped - int(old.group(6)), added_collected=collected - int(old.group(4)),
)
assert (N["old_collected"], N["old_passed"], N["old_skipped"], N["old_subtests"], old.group(3), old.group(2)) == (1130, 710, 420, 43, LABCODE, "13/12/2026"), N
# The journey is not collected by the default suite and this run adds no function to it: the floor keeps its numbers.
assert (N["added_passed"], N["added_skipped"], N["added_collected"]) == (0, 0, 0), N
assert (N["run"], N["prev"], N["next_run"], N["review8_run"], N["next_r32"], N["next_review_no"], N["lab_run"]) == (72, 71, 73, 74, 97, 9, 70), N
started = re.search(r"started=\S+T(\d\d:\d\d):\d\d", (W / "logs" / f"{PREFIX}-lock.txt").read_text(encoding="utf-8")).group(1)
APPF = c.automation(f"{PREFIX}-automation-check.log")
c.tally_folded()
H = c.head()
# The backup holds the records commit of run 71, one commit below HEAD (the code); it is rewritten after this run's records commit.
assert H["head"] == CODE and H["backup"] == PREV, (H, PREV)
c.commits(PREV, {CODE: sorted(["app/static/app.js", "app/static/design-system.css", "app/static/index.html", "app/static/interface-icons.svg", "app/static/screens.js",
                               "app/static/influence-desk.css", "app/static/influence-desk.js", "tests/browser_influence.py"])})
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
assert CALLS["calls"]["used"] == 0, CALLS
assert (words(N["run"]), words(N["prev"]), words(values[3])) == ("bảy mươi hai", "bảy mươi mốt", "mười hai"), (words(N["run"]), words(N["prev"]), words(values[3]))
STEP = V["steps"]
assert sorted(STEP) == sorted(["write_to_list_ms", "add_to_list_ms_1", "add_to_list_ms_2", "add_to_list_ms_3", "approve_to_list_ms", "revise_to_list_ms", "stale_approve_to_list_ms", "handover_to_list_ms"]), STEP
W0, W1, W2 = V["widths"]
RESULTS = (f"Bộ mặc định trên cây `{CODE}`: {N['collected']} thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, {N['subtests']} subtest đạt ({d(N['seconds'])} s); "
           f"bốn hành trình Chromium `tests/browser_influence.py`, `tests/browser_billing.py`, `tests/browser_commercial.py` và `tests/browser_support_desk.py` trên cây đã commit: {B['passed']} đạt ({d(B['seconds'])} s)")
FP = L["fp_short"]
RATIO = V["min_ratio_text"]

# --- the sheet grows by one sentence per field, then leaves ledger section 8 for archive part E -------------------------------------
h = c._line(BRIEF)
e = next(k for k in range(h + 1, len(c.rows)) if c.rows[k].startswith(("### ", "## ")))
before = {field: len(c.rows[k]) for k in range(h, e) for field in FIELDS if c.rows[k].startswith(f"| {field} |")}
assert len(before) == 5, before
for k in range(h, e):
    trust_text(c.rows[k])


def grow(field, text):
    c.brief(BRIEF, field, text)


grow("6. Scope", f"Tiến độ lượt {AT}: giao diện của module có mã (`{CODE}`): mục điều hướng «Brief truyền thông và quyền duyệt» cho nhân viên và cho người liên hệ của khách, màn `influence` trong workspace, trang brief với thao tác theo vai.")
grow("10. Acceptance criteria", f"Tiến độ lượt {AT}: giao diện đạt ở {W0} px, {W1} px và {W2} px, sáng và tối, đi hết bằng bàn phím ({V['readings']} phép đọc tương phản, tỷ lệ nhỏ nhất {RATIO}; không cuộn ngang; giảm chuyển động); bộ mặc định trên sàn; sáu tiêu chí của giai đoạn đối chiếu ở «Kết quả» dưới đây; đóng ở mức L3 trong lab.")
grow("11. Test requirements", f"Tiến độ lượt {AT}: thêm `tests/browser_influence.py` (không thuộc bộ mặc định, chạy riêng bằng tên; {V['stages_count']} màn đo: sau khi thêm ba mục, sau khi lập bản mới, khi khách còn hai mục chờ duyệt, sau khi bàn giao), {J['attempts']} lần chạy thử trước commit: {len(J['passed'])} đạt, {len(J['failed'])} lỗi, trong đó hai lỗi của trang (nhãn «Khách hàng» khớp thêm một select khác vì chữ trong option của nó; lịch sử các bản không hiện nội dung bản cũ) và sáu lỗi của phép thử (hai lỗi dùng API locator, hai lỗi thứ tự bước, hai lỗi biến trỏ trang đã đóng).")
grow("14. Required evidence", f"Thêm ở lượt {AT}: `$W/evidence/AD-09/browser/` và `$W/evidence/AD-09/browser-committed/` (mỗi thư mục {V['shots']} ảnh chụp trang và `browser-observations.json`; thư mục thứ hai chạy trên cây đã commit), `closing-facts-{N['run']}.json`, `summary-lines-{N['run']}.txt`, công cụ của lượt trong danh sách hash; `$W/logs/{PREFIX}-*` (không kể tệp chứa token).")
grow("15. Stop, rollback, handoff", f"Bàn giao từ lượt {AT}: AD-09 đóng; lượt {N['next_run']} kết thúc giai đoạn bốn module (chạy lại bộ mặc định có nhánh PostgreSQL đầy đủ trên lab, báo cáo giai đoạn ở lưu trữ phần A) rồi làm `AD-19`, theo lời bàn giao ở dòng «Việc kế»; phần ngoài tín hiệu nghiệm thu của MKT-14 lập hạng mục riêng khi bắt đầu.")
after = {field: len(c.rows[k]) for k in range(h, e) for field in FIELDS if c.rows[k].startswith(f"| {field} |")}
GROWN = c.fact(grown={field: after[field] - before[field] for field in FIELDS}, lengths=list(after.values()))["grown"]
assert len(GROWN) == 5 and max(GROWN.values()) <= 1500, (GROWN, after)
sheet = list(c.rows[h:e])
while sheet and sheet[-1] == "":
    sheet.pop()
assert len(sheet) == 23 and sheet[1] == "" and sheet[2].startswith("Phiếu mở lúc") and sheet[3] == "" and sheet[4].startswith("Ưu tiên bậc") and sheet[5] == "", sheet[:3]
assert sheet[6] == "| Trường | Nội dung |" and sheet[7] == "|---|---|" and sheet[8].startswith("| 1. Task ID |") and sheet[17].startswith("| 10. Acceptance criteria |") and sheet[22].startswith("| 15. Stop, rollback, handoff |"), [line[:40] for line in sheet[6:9] + sheet[16:18] + sheet[22:]]
assert c.rows[h - 1] == "" and c.rows[e - 1] == "" and c.rows[e].startswith("## 9. Milestone hiện tại và tiêu chí"), (c.rows[h - 1][:40], c.rows[e][:30])
trust_text(*sheet)
del c.rows[h:e]
OPENED = git("log", "--format=%h", "-S", BRIEF, "--", "docs/AMC-AUTO-DEV-LEDGER.md").splitlines()[-1]
assert f"mở AD-09 bằng phiếu (`{OPENED}`)" in c.rows[c._line("| Kế tiếp |")], OPENED
c.fact(opened=OPENED)
CLOSING = (f"Đóng ở lượt định kỳ {AT} ngày {DAY['day']}. Mức đạt: L3 trong lab (tích hợp đã xác minh trong lab: phép thử chạy bằng pytest trên SQLite và PostgreSQL lab; một hành trình Chromium trên máy phát triển); không phải nghiệm thu nghiệp vụ. "
           f"Phiếu mở ở commit `{OPENED}`; phần ghi sổ ở commit của dòng lượt cùng tên.")
RESULT = (f"**Kết quả.** Đóng ở mức L3 trong lab trong lượt có giao diện (lượt thứ ba của hạng mục có kết quả; một lượt giữ khóa mà không ra kết quả kiểm chứng ở giữa). Sáu tiêu chí của giai đoạn bốn module (mục 9 của sổ lúc đóng), đối chiếu cho module này: "
          f"(1) phép thử `{SIGNAL_TEST}` đi hết tín hiệu nghiệm thu «{signal}» (lập brief với ba mục, bàn giao bị từ chối, khách duyệt quyền hình ảnh, bàn giao vẫn bị từ chối, nhân viên sửa claim, khách duyệt claim bằng bản cũ và bằng digest sai bị từ chối rồi bằng bản hiện tại được nhận, khách duyệt phát ngôn, nhân viên sửa quyền hình ảnh nên lần duyệt trước hết hiệu lực, khách duyệt bản hiện tại, bàn giao được nhận, sau đó thêm, sửa, duyệt bản mới đều bị từ chối), đạt trên SQLite (bộ mặc định của lượt này) và trên PostgreSQL lab (bốn tệp phép thử của module hỗ trợ, thương mại, thanh toán và PR & Influence: {LAB['passed']} đạt ở lượt {N['lab_run']}, mã của module không đổi từ đó; tệp `tests/test_influence.py`: {C['tests']} hàm phép thử); "
          f"(2) {C['tables']} bảng của module có {C['policies']} chính sách dòng trên PostgreSQL và phép thử âm `{NEGATIVE_TEST}`: người của tenant khác, người liên hệ của khách khác trong cùng tenant và thương hiệu của khách khác trong thân yêu cầu không đọc, lập, thêm, sửa, duyệt hay bàn giao được (gửi hai lần, không ghi gì, có đối chứng), ở API và ở SQL thô trên lab; nhân viên không tự duyệt được; "
          f"(3) phép thử `{AUDIT_TEST}`: {C['events']} thao tác ghi của nhân viên (lập brief, thêm mục, sửa mục, bàn giao), mỗi thao tác đúng một sự kiện audit, và lần duyệt của khách không để lại sự kiện; tắt ghi audit trong bộ nhớ thì phép thử đỏ ở cả hai nhánh, còn đột biến bỏ bộ lọc theo khách của ứng dụng thì đỏ ở SQLite và được chính sách dòng giữ trên lab (đo ở lượt {N['lab_run']}); "
          f"(4) giao diện trong workspace, hành trình Chromium ở {W0} px, {W1} px và {W2} px, sáng và tối, đi hết bằng bàn phím ({V['readings']} phép đọc tương phản, tỷ lệ nhỏ nhất {RATIO}): nhân viên lập brief cho một khách và một thương hiệu rồi thêm ba mục; người liên hệ của khách duyệt một mục; chủ agency bị từ chối khi lập bản mới mà nội dung không đổi, rồi lập bản mới của một mục; trang của người liên hệ, mở từ trước, bị từ chối khi duyệt bản cũ và hiện bản mới; người liên hệ duyệt các bản hiện tại; chủ agency đọc lại rồi bàn giao; người liên hệ đọc lại thấy mọi mục đã duyệt; người liên hệ của khách khác chỉ thấy brief của khách mình; nhân viên không có ô duyệt nào; "
          f"(5) ruff đạt; bộ mặc định {N['collected']} thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi (không đổi sàn: lượt này không thêm phép thử vào bộ mặc định); fingerprint `{FP}` ghi ở lượt {N['lab_run']}, không đổi trong lượt này vì chỉ có tệp tĩnh của giao diện và tài liệu đổi; "
          f"(6) hai tài liệu của module (`docs/IMPLEMENTATION_STATUS.md`, `docs/PR9-TRACEABILITY.md`) ghi mức L3 trong lab, phần chưa làm và quyết định chờ chủ dự án. Hạn chế còn mở: ở phần «Thách thức» ngay dưới.")
CHALLENGE = ("**Thách thức dành cho người phản biện.** (1) Một mô hình, một phiên; mọi lượt của hạng mục do cùng một phiên làm việc viết và tự đối chiếu sáu tiêu chí; chưa có người phản biện độc lập. "
             "(2) Mức L3 trong lab: chưa có người dùng thật, chưa có khách thật, chưa có nghiệm thu nghiệp vụ. "
             "(3) «Bàn giao» của brief chỉ là một lượt chuyển trạng thái của module: chưa nối vào đường bàn giao bản giao hay đường điều phối thật; đọc «đã bàn giao» thành bản giao đã đi là đọc quá mức. "
             "(4) Người duyệt là người liên hệ của khách trong tenant: tenant không có người liên hệ của khách (in-house) chưa có ai duyệt; chưa có bước duyệt nội bộ của agency; hai điểm này chờ chủ dự án. "
             "(5) Hạng mục đóng, nhưng module MKT-14 mới có tín hiệu nghiệm thu: nghiên cứu và chọn KOL, media list, thông cáo báo chí, thư liên hệ, mẫu phát ngôn và «giữ đúng phạm vi», hợp đồng, giá và thù lao, hậu cần sự kiện, đo lường còn mở, cần hạng mục riêng; đọc «MKT-14 đã làm xong» là đọc quá mức. "
             "(6) Phép thử âm chứng minh bằng mã trạng thái kèm đối chứng dương; đường dương cho người dùng chỉ được cho thấy bởi một hành trình Chromium với tài khoản tổng hợp, chạy trên máy phát triển, không thuộc bộ mặc định và không có CI. "
             "(7) Trên lab, đột biến bỏ bộ lọc theo khách của ứng dụng không làm phép thử đỏ vì chính sách dòng giữ: dữ liệu trên lab không phụ thuộc vào bộ lọc của ứng dụng, nhưng ở nhánh đó phép thử không tự chứng minh được lớp ứng dụng. "
             "(8) Trang không tự cập nhật khi bên kia đổi một mục: người dùng chỉ thấy thay đổi khi tải lại trang hoặc khi một thao tác của mình bị từ chối và trang tải lại; một lần duyệt theo bản vừa đọc vẫn do máy chủ kiểm. "
             "(9) Nút bàn giao có bấm được hay không tính theo dữ liệu trang đã đọc; máy chủ vẫn tự kiểm và từ chối với 409 khi còn mục chưa được duyệt ở bản hiện tại. "
             "(10) Thông báo lỗi trên trang là thông điệp tiếng Anh của máy chủ đặt sau một cụm tiếng Việt. "
             "(11) Bộ PostgreSQL đầy đủ chưa chạy lại sau các thay đổi của AD-06 đến AD-09 (chạy lại khi kết thúc giai đoạn); trong lượt đóng chỉ có số đo lab của lượt trước cho bốn tệp phép thử của module.")
f = next(n for n, line in enumerate(c.arows) if line.startswith("## F. Kiểm chứng lịch tự động"))
assert c.arows[f - 1] == "" and c.arows[f - 2].startswith("**Thách thức dành cho người phản biện.**") and c.arows[f - 3] == "" and c.arows[f - 4].startswith("**Kết quả.**"), c.arows[f - 4][:40]
assert not any(line.startswith("### AD-09 ") for line in c.arows), "AD-09 already has a sheet in the archive"
BLOCK = [sheet[0], "", CLOSING, "", sheet[2], "", sheet[4], "", *sheet[6:], "", RESULT, "", CHALLENGE]
c.arows[f - 1:f - 1] = BLOCK
assert c.arows[next(n for n, line in enumerate(c.arows) if line.startswith("## F. Kiểm chứng lịch tự động")) - 1] == ""
c.fact(block=len(BLOCK))

# --- ledger sections 7, 0, 9, 11, 12 ---------------------------------------------------------------------------------------------------------
c.swap("| AD-09 |", "còn giao diện và phần đóng | IN_PROGRESS |",
       "giao diện trong workspace với hành trình Chromium ở ba độ rộng, sáng và tối, bằng bàn phím; đóng ở mức L3 trong lab sau khi đối chiếu sáu tiêu chí của giai đoạn, phiếu và thách thức phản biện ở lưu trữ phần E | DONE |")
items = [r for r in c.rows if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
blocked = [r.split("|")[1].strip() for r in items if r.rstrip().endswith("| BLOCKED-OWNER |")]
DONE = tally["DONE"]
assert (len(items), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"], blocked) == (58, 19, 36, 0, 3, ["AD-35", "AD-49", "AD-50"]), (len(items), tally, blocked)
c.items(len(items), DONE)
c.fact(tally=dict(tally))
c.replace("| Hạng mục của vòng tự động |",
          f"| Hạng mục của vòng tự động | {len(items)} hạng mục (AD-00 đến AD-57): DONE {DONE}, OPEN {tally['OPEN']}, IN_PROGRESS {tally['IN_PROGRESS']}, BLOCKED {tally['BLOCKED-OWNER']} ({', '.join(blocked)}; chờ chủ dự án) |")
trust_text(c.rows[c._line("**M3 chốt lúc 01:00 ngày")])
c.swap("**M3 chốt lúc 01:00 ngày", "Từ lúc chốt, AD-55, AD-06, AD-07 và AD-08 đã đóng ở mức L3 trong lab (AD-07 đóng ở lượt 09:45 ngày 13/12/2026, AD-08 đóng ở lượt 11:07 ngày 13/12/2026); việc hiện tại là AD-09.",
       f"Từ lúc chốt, AD-55, AD-06, AD-07, AD-08 và AD-09 đã đóng ở mức L3 trong lab (AD-07 đóng ở lượt 09:45 ngày 13/12/2026, AD-08 đóng ở lượt 11:07 ngày 13/12/2026, AD-09 đóng ở lượt {AT} ngày {DAY['day']}); bốn module của giai đoạn đã đóng hạng mục, còn kết thúc giai đoạn (chạy lại bộ có PostgreSQL đầy đủ và báo cáo giai đoạn) rồi AD-19.")
c.replace("| Hạng mục đang làm |",
          f"| Hạng mục đang làm | Không còn hạng mục IN_PROGRESS: AD-09 (MKT-14 PR & Influence trong sandbox) đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY['day']}, trong lượt có giao diện và hành trình Chromium, sau khi đối chiếu sáu tiêu chí của giai đoạn "
          f"(chi tiết ở bảng lượt và phần E của lưu trữ; thách thức phản biện ở ngay dưới phiếu). Việc kế: kết thúc giai đoạn bốn module (bộ có PostgreSQL đầy đủ trên lab, báo cáo giai đoạn ở lưu trữ phần A) rồi `AD-19`, theo dòng «Việc kế». "
          f"Mô tả ở bảng lượt của lưu trữ. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
OPEN = re.search(r"`AD-09` \(MKT-14 PR & Influence, sandbox;.*?giao diện cho đúng người nhận, tài liệu\)", c.rows[c._line("| Việc kế |")]).group(0)
c.fact(opened_in=70)
c.swap("| Việc kế |", OPEN,
       f"`AD-09` đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY['day']} (phiếu ở lưu trữ phần E; phần ngoài tín hiệu nghiệm thu của MKT-14 lập hạng mục riêng khi bắt đầu); kết thúc giai đoạn bốn module trong sandbox: chạy lại bộ mặc định có nhánh PostgreSQL đầy đủ trên lab "
       f"(`AMC_TEST_PG=1`, lược đồ 27; đọc `auto_runtime_lock.py check` trước, chạy migrate nếu lab mới khởi động lại) rồi viết báo cáo giai đoạn ở lưu trữ phần A nêu module nào còn thiếu và vì sao; `AD-19` (threat model cho bốn module mới của giai đoạn 3) mở bằng phiếu ở mục 8 sau báo cáo đó")
OLD_MODELS = "`$W/tmp/r67.py` và `$W/tmp/r69.py` cho lượt có giao diện và hành trình duyệt rồi đóng hạng mục,"
assert c.rows[c._line("| Việc kế |")].count(OLD_MODELS) == 1, OLD_MODELS
NEW_MODELS = f"`$W/tmp/r69.py` và `$W/tmp/r{N['run']}.py` cho lượt có giao diện và hành trình duyệt rồi đóng hạng mục,"
c.fact(tool_runs=sorted({int(x) for x in re.findall(r"/r(\d\d)", NEW_MODELS)}))
c.swap("| Việc kế |", OLD_MODELS, NEW_MODELS)
c.tail("| Việc kế |", "AD-09 vẫn còn giao diện với hành trình duyệt, hai tài liệu và phần đóng.",
       f"AD-09 đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY['day']} (phiếu ở lưu trữ phần E). Việc kế: kết thúc giai đoạn (bộ có PostgreSQL đầy đủ trên lab, báo cáo giai đoạn ở lưu trữ phần A) rồi `AD-19`.")
c.replace("| Lượt trước |",
          f"| Lượt trước | Lượt định kỳ 2026-12-13, {started} đến {AT}: `AD-09` (DONE), không gọi mô hình. Giao diện của module PR & Influence trong workspace với hành trình Chromium và hai dòng tài liệu MKT-14 (`{CODE}`), "
          f"rồi đối chiếu sáu tiêu chí của giai đoạn và đóng AD-09 ở mức L3 trong lab: phiếu chuyển sang lưu trữ phần E, mô tả ở bảng lượt. {RESULTS} |")
c.replace("| Lịch |",
          f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất {DAY['day']} lúc {APPF['app']['checked']}). Ứng dụng báo `enabled` {APPF['app']['enabled']}, trạng thái `{APPF['app']['status']}`. {words(N['run']).capitalize()} lượt định kỳ có khóa tính đến lượt này; "
          f"trong đó {words(N['prev'])} lượt có tiến triển và một lượt có khóa mà không ra kết quả kiểm chứng (lượt 13:13 ngày 13/12/2026); {words(values[3])} lượt không có khóa; "
          f"review 8 gần nhất ở đầu lượt {sched.group(1)} ngày {sched.group(2)} (lần thứ {sched.group(3)}), lần thứ {sched.group(4)} mở ở lượt {sched.group(5)}; "
          f"lần rà 32 gần nhất ở đầu lượt {sched.group(6)} ngày {sched.group(7)} (lần thứ hai), lần kế ở đầu lượt {sched.group(8)} |")
c.counters(values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1, review_note)
# The fingerprint row still says «in this run» about the appends of run 70.
c.swap("| Fingerprint runtime |", "Trong lượt này fingerprint được ghi trước mỗi lần chạy migrate của lab",
       f"Trong lượt {N['lab_run']} fingerprint được ghi trước mỗi lần chạy migrate của lab")
KEEP = "Lý do ghi ở trường 11 của phiếu AD-09, nay ở lưu trữ phần E."
assert floor_row.count("Lý do ghi ở trường 11 của phiếu AD-09.") == 1
second = floor_row.index("Lý do ghi ở trường 11 của phiếu AD-09.", old.end()) + len("Lý do ghi ở trường 11 của phiếu AD-09.")
span = floor_row[old.start():second]
assert span.count("So với sàn trước đó") == 1
c.swap("| Sàn test |", span,
       f"chạy lại ở lượt {AT} ngày {DAY['day']} trên cây `{CODE}` (không thêm phép thử thu thập: lượt này chỉ đổi tệp tĩnh của giao diện và tài liệu; tệp `tests/browser_influence.py` không thuộc bộ mặc định, chạy riêng bằng tên; "
       f"không đổi tệp dưới `app/` ngoài `app/static` và không đổi `migrations/`): "
       f"{N['collected']} phép thử thu thập, {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt ({d(N['seconds'])} s). "
       f"So với sàn trước đó ({N['old_passed']} đạt, {N['old_skipped']} bỏ qua): không đổi. {KEEP}")
c.pipe("| Bộ đầy đủ có PostgreSQL |",
       f"Trong lượt {AT} (AD-09 có giao diện rồi đóng): bộ này vẫn chưa chạy lại sau các thay đổi của AD-06 đến AD-09, chạy lại ở lượt {N['next_run']} khi kết thúc giai đoạn; lượt này không đổi tệp dưới `app/` ngoài `app/static` và không đổi `migrations/`, nên phép thử lab của bốn tệp phép thử của module không chạy lại (số đo gần nhất: {LAB['passed']} đạt ở lượt 12:04 ngày 13/12/2026)")
CP = "**Checkpoint cho lượt kế (ghi lúc"
trust_text(c.rows[c._line(CP)])
REST_START = "sau khi đổi `app/` hay `migrations/`: `auto_runtime_lock.py check`"
rest = c.rows[c._line(CP)]
assert rest.count(REST_START) == 1
REST = rest[rest.index(REST_START):]
assert REST.endswith("không tự tạo lịch mới."), REST[-60:]
# The list of the closing-script models stands in this row too, in parentheses before the part that is kept.
MODELS = re.search(r"\(mẫu: `\$W/tmp/.*?lần rà 32\)", c.rows[c._line(CP)]).group(0)
assert MODELS.startswith("(mẫu: ") and MODELS.endswith(")") and MODELS.count(OLD_MODELS) == 1, MODELS[:120]
NEW_MODELS_CP = MODELS.replace(OLD_MODELS, NEW_MODELS)
c.replace(CP,
          f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY['day']}).** Việc ưu tiên: lượt {N['next_run']} lấy khóa với mã `AD-19` (threat model cho bốn module mới của giai đoạn 3; lượt đó không mở đầu bằng review, lần thứ {N['next_review_no']} mở ở lượt {N['review8_run']}): "
          f"sau khi đọc trọn sổ, khởi động ngay ở nền bộ mặc định có nhánh PostgreSQL đầy đủ trên lab (`AMC_TEST_PG=1`, lược đồ 27; lần gần nhất mất {FULL_CLOCK} s theo đồng hồ; đọc `auto_runtime_lock.py check` trước, chạy migrate nếu lab mới khởi động lại), vì đây là việc kết thúc giai đoạn bốn module mà AD-09 vừa đóng hạng mục cuối. "
          f"Trong lúc bộ chạy: lập phiếu {C['fields']} trường của `AD-19` ở mục 8 trước khi làm rồi commit; soạn báo cáo kết thúc giai đoạn cho lưu trữ phần A (từng module còn thiếu gì và vì sao, đối chiếu sáu tiêu chí; số đo bộ đầy đủ ghi ở dòng «Bộ đầy đủ có PostgreSQL»). "
          f"Khi bộ chạy xong: ghi số đo, viết báo cáo, commit; còn giờ thì bắt đầu AD-19 theo phiếu. Điều kiện thời gian giữ nguyên (đọc `date` sau khi lấy khóa, trước mỗi lần ghi và trước mỗi việc nhiều tệp; đồng hồ nhảy hơn ba mươi phút thì chốt sớm): bộ chạy ở nền nên một lần đứng của lượt không làm mất số đo, chỉ cần nhả khóa trước hai giờ. "
          f"Bắt đầu bằng: phiếu AD-09 đã đóng ở lưu trữ phần E (mẫu một phiếu của giai đoạn này, kèm «Kết quả» và «Thách thức dành cho người phản biện»), đoạn «Tiêu chí của giai đoạn bốn module» ở mục 9, dòng «Bộ đầy đủ có PostgreSQL» của mục 0 (lần chạy bộ đầy đủ gần nhất) và phần A của lưu trữ (báo cáo chốt M3: mẫu một báo cáo kết thúc giai đoạn). "
          f"Việc dang: không còn mã dở; cây sạch sau commit ghi sổ. Khâu chốt: một script mỗi lượt dùng lớp `Closing` của `$W/tmp/run_close.py` {NEW_MODELS_CP}; {REST}")
c.swap("| MKT-14 ở sandbox (AD-09, lượt", "chưa có giao diện nên chưa rà và chưa đóng",
       f"giao diện có từ lượt {AT}; hạng mục AD-09 đóng ở mức L3 trong lab, phần ngoài tín hiệu nghiệm thu của module cần hạng mục riêng")
OLD_TEST = (f"Mặc định {old.group(4)} phép thử trên SQLite: {old.group(5)} đạt, {old.group(6)} bỏ qua, 0 lỗi, 0 xfail, {old.group(7)} subtest đạt (lượt {old.group(1)} ngày {old.group(2)}, cây `{old.group(3)}`; "
            "sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-05, AD-06, AD-07 và AD-08, nay ở lưu trữ phần E, và của phiếu AD-09).")
assert c.rows[c._line("| Kiểm thử |")].count(OLD_TEST) == 1, OLD_TEST
c.swap("| Kiểm thử |", OLD_TEST,
       f"Mặc định {N['collected']} phép thử trên SQLite: {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt (lượt {AT} ngày {DAY['day']}, cây `{CODE}`; sàn và lý do mỗi lần tăng ghi ở dòng «Sàn test» và trường 11 của phiếu AD-05, AD-06, AD-07, AD-08 và AD-09, nay ở lưu trữ phần E).")
OPENED_TXT = "AD-09 mở ở lượt 11:22 ngày 13/12/2026 và đã có dữ liệu, API với phép thử (còn giao diện và phần đóng); hiện tại một module còn lại trong sandbox (AD-09);"
assert c.rows[c._line("| Giai đoạn |")].count(OPENED_TXT) == 1, OPENED_TXT
c.swap("| Giai đoạn |", OPENED_TXT,
       f"AD-09 đóng ở mức L3 trong lab ở lượt {AT} ngày {DAY['day']}; bốn module của giai đoạn đã đóng hạng mục, còn kết thúc giai đoạn (chạy lại bộ có PostgreSQL đầy đủ và báo cáo ở lưu trữ phần A) rồi AD-19;")
c.tail("| Kế tiếp |", "Lượt 71 (13:13): có khóa, không đổi mã, không ra kết quả kiểm chứng (lượt bị đứng khi các kích hoạt định kỳ kế tiếp tới)",
       f"Lượt 71 (13:13): có khóa, không đổi mã, không ra kết quả kiểm chứng (lượt bị đứng khi các kích hoạt định kỳ kế tiếp tới); Lượt {N['run']} ({AT}): giao diện của module PR & Influence với hành trình Chromium và đóng AD-09 ở mức L3 trong lab (`{CODE}`); việc kế: kết thúc giai đoạn (bộ có PostgreSQL đầy đủ trên lab, báo cáo giai đoạn ở lưu trữ phần A) rồi `AD-19`, sau đó `AD-56`")

# --- the archive: the journal row, two decisions, one measurement row; three lessons ------------------------------------------------
c.journal(f"| 2026-12-13, {started} đến {AT} | AD-09 | Giao diện của module PR & Influence (`{CODE}`): mục điều hướng «Brief truyền thông và quyền duyệt» cho nhân viên và cho người liên hệ của khách; màn `influence` trong workspace (`app/static/influence-desk.js`, `app/static/influence-desk.css`): "
          f"mỗi brief một thẻ ghi trạng thái, số mục còn chờ duyệt, các mục theo loại (claim, quyền hình ảnh, phát ngôn) với nội dung bản hiện tại, digest và lịch sử các bản kèm nội dung từng bản. "
          f"Mỗi thao tác chỉ hiện cho vai mà API chấp nhận và khi brief còn nháp: nhân viên từ vai editor thấy biểu mẫu thêm mục, biểu mẫu lập bản mới của từng mục và nút bàn giao (chỉ bấm được khi mọi mục đều đã duyệt ở bản hiện tại; máy chủ vẫn tự kiểm); người liên hệ của khách thấy ô xác nhận và nút «Duyệt bản» của từng mục chưa duyệt; sau khi bàn giao không còn biểu mẫu nào. "
          f"Một bản nháp giữ khóa yêu cầu tới khi được lập, nên gửi lại không tính hai lần. Khi máy chủ trả 409 (mục hoặc brief đã đổi) trang tải lại trước rồi mới đề xuất thao tác kế; lỗi khác giữ nguyên những gì đã gõ. Sau mỗi thao tác, tiêu điểm bàn phím về nút vừa bấm, về tiêu đề mục đó khi thao tác không còn, hoặc về tiêu đề thẻ; mọi chữ ghi bằng `textContent`. "
          f"Hành trình `tests/browser_influence.py` (không thuộc bộ mặc định): nhân viên lập brief cho một khách và một thương hiệu rồi thêm ba mục; người liên hệ của khách duyệt một mục; chủ agency bị từ chối khi lập bản mới mà nội dung không đổi, rồi lập bản mới của quyền hình ảnh; trang của người liên hệ, mở từ trước, bị từ chối khi duyệt bản cũ và hiện bản mới; người liên hệ duyệt các bản hiện tại; chủ agency đọc lại rồi bàn giao bằng phím; người liên hệ đọc lại thấy mọi mục đã duyệt và không còn gì để duyệt; người liên hệ của khách khác chỉ thấy brief của khách mình; phép thử ở cuối đọc lại qua API. "
          f"Đo ở {W0} px, {W1} px và {W2} px, sáng và tối, ở {V['stages_count']} màn (sau khi thêm ba mục, sau khi lập bản mới, khi khách còn hai mục chờ duyệt, sau khi bàn giao): {V['readings']} phép đọc tương phản, tỷ lệ nhỏ nhất {RATIO}, không lỗi, không mẫu chưa đo được, không chuyển động đang chạy, không cuộn ngang; {V['shots']} ảnh chụp trang. "
          f"Thời gian từ thao tác tới thẻ (ms): lập brief {STEP['write_to_list_ms']}, thêm ba mục {STEP['add_to_list_ms_1']}, {STEP['add_to_list_ms_2']} và {STEP['add_to_list_ms_3']}, duyệt {STEP['approve_to_list_ms']}, lập bản mới {STEP['revise_to_list_ms']}, duyệt bản cũ bị từ chối {STEP['stale_approve_to_list_ms']}, bàn giao {STEP['handover_to_list_ms']} (Chromium {V['browser']}). "
          f"{J['attempts']} lần chạy thử trước commit: {len(J['passed'])} đạt, {len(J['failed'])} lỗi; hai lỗi của trang (một nhãn khớp thêm một select khác vì chữ trong option của nó; lịch sử các bản không hiện nội dung bản cũ) và sáu lỗi của phép thử (hai lỗi dùng API locator, hai lỗi thứ tự bước, hai lỗi biến trỏ trang đã đóng). "
          f"Rồi đối chiếu sáu tiêu chí của giai đoạn với bằng chứng; hai tài liệu của module ghi mức L3 trong lab, phần chưa làm và quyết định chờ chủ dự án; phiếu chuyển sang phần E kèm «Kết quả» và «Thách thức dành cho người phản biện»; hạng mục ghi DONE. "
          f"Fingerprint `{FP}` không đổi (chỉ tệp tĩnh và tài liệu). Không chạy lại trong lượt này: bộ PostgreSQL đầy đủ và bốn tệp phép thử trên lab (số đo của lượt {N['lab_run']}). "
          f"Sổ của lượt này do một tác tử chỉ đọc đọc trọn ({WRAPPED} dòng bao), phiên làm việc đối chiếu bằng khác biệt với commit ghi sổ của lượt {N['prev']}: không có điều kiện dừng hay chặn; các chỗ lệch câu chữ đã biết được giữ nguyên và báo ở phần giới hạn của lượt. "
          f"| `{CODE}` (giao diện, hành trình, tài liệu của module), commit tài liệu lúc đóng và commit sổ, lưu trữ, bài học của lượt này | {RESULTS}; `$W/logs/{PREFIX}-*` | "
          f"Lượt {N['next_run']}: kết thúc giai đoạn bốn module (bộ có PostgreSQL đầy đủ trên lab, báo cáo giai đoạn ở lưu trữ phần A), rồi mở `AD-19` với phiếu ở mục 8 trước khi làm |")
c.decision(f"| {DAY['day']} | Trên trang brief, lịch sử các bản của một mục hiện cả nội dung từng bản; chỉ nội dung bản hiện tại nằm ngoài lịch sử | Người liên hệ của khách phải đọc được từng bản trước khi duyệt bản hiện tại, và một bản đã bị thay vẫn là thứ khách từng đọc | Chỉ liệt kê số bản và trạng thái của từng bản | Một brief nhiều bản làm thẻ dài (lịch sử nằm trong một khối xếp lại được) | Vòng tự động (quyết định kỹ thuật, đảo ngược được) |")
c.decision(f"| {DAY['day']} | Nút «Bàn giao brief» chỉ bấm được khi mọi mục đều đã duyệt ở bản hiện tại theo dữ liệu trang vừa đọc; máy chủ vẫn tự kiểm khi nhận lệnh | Một brief còn mục chờ duyệt không bao giờ bàn giao được; trang mở từ trước có thể đã cũ, nên máy chủ là nơi quyết | Luôn cho bấm và hiện lời từ chối của máy chủ | Trang mở từ trước hiện nút khả dụng trong khi một mục đã đổi: máy chủ từ chối với 409 và trang tải lại | Vòng tự động (quyết định kỹ thuật, đảo ngược được) |")
c.measure(f"| Bộ mặc định, cây `{CODE}`, lượt {AT} ngày {DAY['day']} | {N['passed']} đạt, {N['skipped']} bỏ qua, 0 lỗi, 0 xfail, {N['subtests']} subtest đạt ({d(N['seconds'])} s); thu thập {N['collected']} (không đổi sàn). "
          f"Bốn hành trình Chromium trên cây đã commit: {B['passed']} đạt ({d(B['seconds'])} s). Hành trình của trang brief trước commit: {J['attempts']} lần chạy thử, {len(J['passed'])} đạt và {len(J['failed'])} lỗi; {V['readings']} phép đọc tương phản, tỷ lệ nhỏ nhất {RATIO}. "
          f"Ruff trên bốn thư mục đạt. Fingerprint runtime không đổi (`{FP}`, {L['fingerprints']} fingerprint). Lab của bốn tệp phép thử của module: {LAB['passed']} đạt ({LAB['seconds'].replace('.', ',')} s), số đo của lượt {N['lab_run']}, mã của module không đổi từ đó |")
c.lesson(f"Tên truy cập của một select nằm trong label bao bọc gộp cả chữ của các option: một option «Cả khách hàng» làm `get_by_label(\"Khách hàng\")` khớp hai select nên phép thử dừng (chế độ nghiêm ngặt của Playwright). Đặt chữ option không chứa chữ của nhãn khác, hoặc so khớp trong phạm vi hẹp hơn. Lượt {N['run']} mất một lần chạy thử vì điểm này.")
c.lesson(f"Trong hành trình nhiều bên, mọi thao tác thành công của trang đều tải lại danh sách: bước «thao tác trên bản cũ bị từ chối» phải đặt ngay sau thay đổi của bên kia và trước bất kỳ thao tác nào của bên này trên trang đó; sau khi đổi thứ tự bước, biến locator của trang đã đóng phải gán lại. Lượt {N['run']} mất sáu lần chạy thử vì thứ tự bước và biến của phép thử.")
c.lesson(f"Kiểm từng yêu cầu của lời bàn giao bằng một phép đọc ở trạng thái cuối của hành trình: yêu cầu «người liên hệ đọc từng bản» chỉ lộ ra thiếu sót (trang chỉ hiện nội dung bản hiện tại) khi phép thử đòi đọc được nội dung của một bản cũ ở bước cuối. Cũng ở lượt {N['run']}: đếm ký tự xuống dòng bằng số byte đọc trong Python, không bằng grep của Git Bash (grep báo đủ số dòng có CR ở cả tệp chỉ có LF).")
fresh = [line for line in c.rows if line not in c.old] + [line for line in c.arows if line not in c.aold]
assert not any("{'" in line for line in fresh), "a dict repr leaked into a new line"
assert not any("{c." in line for line in fresh), "an expression leaked into a new line"
# The library does not count the cells of a decision or measurement row: a "|" typed inside a cell would break the table.
for line in fresh:
    if line.startswith(f"| {DAY['day']} | "):
        assert line.count(" | ") == 5, ("a decision row must have six cells", line[:90])
    if line.startswith("| Bộ mặc định, cây "):
        assert line.count(" | ") == 1, ("a measurement row must have two cells", line[:90])
    if line.startswith(f"| 2026-12-13, {started} đến "):
        assert line.count(" | ") == 5, ("the journal row must have six cells", line[:90])
    if line.startswith("| MKT-14 ở sandbox (AD-09, lượt"):
        assert line.count(" | ") == 3, ("the risk row must have four cells", line[:90])
STALE = ["còn giao diện và phần đóng", "còn giao diện với hành trình duyệt", "AD-09 đang làm", "hiện tại một module còn lại", "chưa có giao diện nên chưa rà và chưa đóng",
         "AD-09 vẫn còn giao diện", "xem trường 15 của phiếu", "Sáu mươi tám lượt", "Bảy mươi mốt lượt định kỳ có khóa", "Trong lượt này fingerprint được ghi", "hai tài liệu và phần đóng"]
left = [(phrase, n + 1) for phrase in STALE for n, line in enumerate(c.rows) if phrase in line]
assert not left, left
docs_before = {name: len((repo / "docs" / name).read_bytes()) for name in ("IMPLEMENTATION_STATUS.md", "PR9-TRACEABILITY.md")}
DOCS = [str(W / "tmp" / "r72_docs.py"), str(repo), str(UI / "browser-observations.json")] + (["--dry"] if DRY else [])
docs = subprocess.run([sys.executable, "-X", "utf8", *DOCS], capture_output=True, text=True, encoding="utf-8")
assert docs.returncode == 0 and ("written close" if not DRY else "dry | close") in docs.stdout, (docs.stdout[-300:], docs.stderr[-900:])
print(docs.stdout.strip())
print(json.dumps({"N": {k: N[k] for k in ("run", "prev", "next_run", "review8_run", "lab_run", "collected", "passed", "skipped", "added_passed", "added_collected")}, "ui": V, "journey": B, "lab": LAB, "attempts": J,
                  "module": {k: C[k] for k in ("tests", "events", "operations", "tables", "policies", "journey_stages")}, "tally": dict(tally), "counters": [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1],
                  "block": len(BLOCK), "calls": CALLS, "app": APPF["app"], "fp": FP, "opened": OPENED, "started": started, "full_clock": FULL_CLOCK}, ensure_ascii=False, default=str))
print(c.write())
if not DRY:
    facts = {"head": H["head"], "backup": H["backup"], "at": AT, "day": DAY["day"], "read_at": NOW.strftime("%Y-%m-%d %H:%M:%S"), "run": N["run"], "default": D, "journey": B, "lab": LAB, "ui": V,
             "attempts": J, "module": C, "catalog": K, "fingerprint": FP, "fingerprints": L["fingerprints"], "tally": dict(tally), "items": {"total": len(items), "done": DONE},
             "counters": [values[0] + 1, values[1] + 1, values[2], values[3], values[4] + 1, values[5] + 1], "counters_before": values, "part_e_block": len(BLOCK), "sheet_growth": GROWN,
             "collected": N["collected"], "added": [N["added_passed"], N["added_skipped"], N["added_collected"]], "mutations": MUT,
             "docs_bytes": {name: [docs_before[name], len((repo / "docs" / name).read_bytes())] for name in docs_before}, "calls": CALLS, "app": APPF["app"], "started": started, "sheet_commit": OPENED,
             "code": CODE, "prev_code": PREV, "wrapped": WRAPPED, "review": None, "review8_at": sched.group(1), "next_review_run": int(sched.group(5)), "next_r32_run": int(sched.group(8))}
    (W / "evidence" / "AD-09" / f"closing-facts-{N['run']}.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print("docs written; closing-facts written")

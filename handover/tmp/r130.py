"""Run 130 (AD-61a, item AD-61): the RECORDS-ONLY opening run. The item opens by its 15-field sheet in ledger section 8 BEFORE any
code, appended after the sheet of AD-35 (the bottom of section 8); ONE design decision in archive part B (five parts, one per point
of the item row, the line-3 sweep last and waiting for the owner's G-9 answer); THREE verified sources in part C. The item row
becomes IN_PROGRESS; the dashboard, «Việc kế», «Chờ chủ dự án», «Kế tiếp», «Lịch», «Lượt trước» (the carried lists with their
counts re-read by command), «Hạng mục đang làm» and the checkpoint are updated; the counters derive from the previous row plus one.
No file under app/, migrations/ or tests/ changes (tests/ is outside the runtime fingerprint scope), so no test is run and no
fingerprint is appended; the model is not called.
Usage: r130.py <repo> <W> [--dry]"""
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

repo, W = Path(sys.argv[1]), Path(sys.argv[2])
DRY = "--dry" in sys.argv[3:]
sys.path.insert(0, str(W / "tmp"))
from run_close import Closing, NUMBER, git, words_to_number  # noqa: E402
import r130_sheet as S  # noqa: E402

PREFIX, PREV, ITEM, RUN, NEXT, PREV_RUN = "AD-61a", "7dbd3be", "AD-61", 130, 131, 129
EVIDENCE = W / "evidence" / "AD-61"
TMP = W / "tmp"
c = Closing(repo, W, DRY, "r130")
AT = c.clock()["at"]
ITEM_ROW = r"^\| (?:AD|XD)-\d+[a-z]? \| "
FPKEEP = json.loads((repo / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"]
assert (TMP / "r130m-usage-agents.json").exists(), "the usage file of the read-only agents is missing"
c.fact(names=["AD-61", "AD-60", "AD-59", "AD-57", "AD-58", "AD-35", "AD-49", "AD-50", "AD-19", "AD-06", "AD-07", "AD-08", "AD-09",
              "AD-56", "AD-44", "SAA-09", "SAA-05", "AGY-03", "MKT-14", "T-01", "T-02", "T-03", "T-04", "T-05", "T-06", "T-07", "T-08", "T-09",
              "G-9", "G-10", "D-03", "D-05", "WF-24", "AMC_TEST_PG", "env", "sqlstate 42501", "extra=\"forbid\"", "textContent", "innerHTML"],
       tools=["r130.py", "r130_sheet.py", "r130_messages.py", "r130_spotcheck.py", "r130_evidence.py", "r130_a.sh", "r130_c.sh",
              "r130_previewdiff.py", "r76.py", "r99.py", "r107.py", "r115.py", "r129.py", "r72_guard.py", "r117_dupecheck.py",
              "run_close.py", "docs/AMC-THREAT-MODEL-STAGE3.md", "docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md",
              "migrations/commercial/001_sow.sql", "migrations/influence/001_briefs.sql", "migrations/support_desk/001_incidents.sql",
              "migrations/billing/001_subscription.sql", "migrations/billing/002_invoicing.sql", "migrations/billing/003_balance.sql",
              "migrations/billing/004_payments.sql", "migrations/billing/005_refund_note.sql",
              "migrations/support_desk/002_help_tickets.sql", "migrations/support_desk/003_feature_flags.sql",
              "migrations/influence/002_execution.sql", "migrations/influence/003_drafts.sql", "migrations/influence/004_agreements.sql",
              "migrations/influence/005_event_tasks.sql", "migrations/influence/006_outcomes.sql", "migrations/influence/007_withdrawal.sql",
              "tests/agency_fixtures.py", "tests/test_body_identifier_inventory.py", "tests/test_error_response_hygiene.py",
              "tests/test_support_desk.py", "tests/test_commercial.py", "tests/test_billing.py", "tests/test_influence.py",
              "tests/test_threat_model_stage3.py", "app/influence.py", "app/static/support-desk.js", "app/static/commercial-desk.js",
              "app/static/billing-desk.js", "app/static/influence-desk.js", "app/static/app.js", "app/static/knowledge.js",
              "migrations/runtime_bundle.py", "migrations/registry-runtime.lock.json", "scripts/auto_runtime_lock.py",
              "agent-130-read.txt", "r130-clone"], caps=[700, 500], fields_count=15, fields=[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15],
       run=RUN, prev_run=PREV_RUN, next=NEXT)


def words(value):
    units = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    if value < 10:
        return units[value]
    if value < 20:
        unit = "lăm" if value % 10 == 5 else units[value % 10]
        return "mười" + ("" if value == 10 else " " + unit)
    if value < 100:
        unit = "mốt" if value % 10 == 1 else ("lăm" if value % 10 == 5 else units[value % 10])
        return units[value // 10] + " mươi" + ("" if value % 10 == 0 else " " + unit)
    hundreds, rest = divmod(value, 100)
    head = ("một" if hundreds == 1 else units[hundreds]) + " trăm"
    return head if rest == 0 else (head + " lẻ " + units[rest] if rest < 10 else head + " " + words(rest))


def trust_text(*lines):
    c.trusted.update(m.group(0).replace(" ", "") for line in lines for m in NUMBER.finditer(line))


def seconds(hhmmss):
    hour, minute, second = (int(x) for x in hhmmss.split(":"))
    return hour * 3600 + minute * 60 + second


def read_lines(rel):
    return (repo / rel).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")


# --- facts: Git, the lock, the model, the automation, the previous release, the fingerprint -----------------------------------------
H = c.head()
assert H["backup"] == PREV and H["head"] == PREV, H
assert not git(repo, "status", "--porcelain").strip(), "the tree must be clean before the records of this run"
c.commits(PREV, {})  # no commit since the records of run 129
CALLS = c.model_calls(f"{PREFIX}-model-before.txt", f"{PREFIX}-model-after.txt")
assert CALLS["calls"]["used"] == 0, CALLS
APPF = c.automation(f"{PREFIX}-automation.log")
LOCKFULL = re.search(r"item=(\S+)\nstarted=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", c.log(f"{PREFIX}-lock.txt"))
assert LOCKFULL and LOCKFULL.group(1) == ITEM, "the lock of this run is taken with --item AD-61"
LF = c.fact(lock_day=LOCKFULL.group(2), lock_at=LOCKFULL.group(3)[:5])
LOCKDAY, LOCK = LF["lock_day"], LF["lock_at"]
DAY = c.fact(day=f"{LOCKDAY[8:]}/{LOCKDAY[5:7]}/{LOCKDAY[:4]}")["day"]
assert DAY == datetime.now().strftime("%d/%m/%Y"), DAY
LABELS129 = (W / "evidence" / "AD-59" / "labels-129.txt").read_text(encoding="utf-8")
assert f"RUN={PREV_RUN}" in LABELS129, LABELS129[:80]
PREV_RELEASE = c.fact(prev_release=re.search(r"^RELEASE=(\d\d:\d\d:\d\d)$", LABELS129, re.M).group(1))["prev_release"]
assert PREV_RELEASE == "08:28:52", PREV_RELEASE  # guard: the labels of run 129, read by command above
GAP = c.fact(gap=(seconds(LOCKFULL.group(3)) - seconds(PREV_RELEASE)) // 60)["gap"]
assert 0 <= GAP <= 600, GAP
HEADFULL = c.fact(head_full=git(repo, "rev-parse", "HEAD").strip())["head_full"]
assert len(HEADFULL) == 40 and HEADFULL.startswith(PREV)
assert not list((W / "logs").glob(f"{PREFIX}-fp-append*.out")), "this run must NOT append a fingerprint (tests/ is outside the scope)"
HEADCHK = c.log(f"{PREFIX}-fpcheck-head.out")
assert "RESULT: APPROVED" in HEADCHK and "REFUSED" not in HEADCHK and "APPROVABLE" not in HEADCHK, HEADCHK[-200:]
FPFULL = re.search(r"fingerprint                : ([0-9a-f]{64})", HEADCHK).group(1)
KEYS = list(FPKEEP)
FPCOUNT = len(KEYS)
assert KEYS[-1] == FPFULL and len(FPFULL) == 64 and FPCOUNT == 223 and FPFULL[:12] == "8102935b98cf", (FPCOUNT, FPFULL[:12])
FP12 = c.fact(fp=FPFULL[:12], fpfull=FPFULL, fpcount=FPCOUNT, fp_no_append=True)["fp"]

# --- facts: the floor and the full PostgreSQL suite, read from the ledger rows (never typed) ---------------------------------------
SANT = c.rows[c._line("| Sàn test |")]
FM = re.search(r"chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})`(?: \([^)]*\))?: (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt, sàn giữ số", SANT)
assert FM and FM.group(3) == "b850d68", FM and FM.groups()
FLOOR = [int(FM.group(4)), int(FM.group(5)), int(FM.group(6)), int(FM.group(7))]
assert FLOOR == [1319, 798, 521, 43], FLOOR
KT = c.rows[c._line("| Kiểm thử |")]
PM = re.search(r"lần gần nhất ở lượt (\d\d:\d\d) đến (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \((\d+) đạt, (\d+) lỗi \((\d+) phép thử đã biết của AD-44[^)]*\), (\d+) bỏ qua\)", KT)
assert PM and PM.group(4) == "b17a914", PM and PM.groups()
PG = c.fact(pg={"tree": PM.group(4), "clock": f"{PM.group(1)} đến {PM.group(2)} ngày {PM.group(3)}", "passed": int(PM.group(5)),
                "failed": int(PM.group(6)), "known": int(PM.group(7)), "skipped": int(PM.group(8))}, floor=FLOOR, floor_tree=FM.group(3))
assert PG["pg"]["passed"] == 1310 and PG["pg"]["failed"] == 3 and PG["pg"]["skipped"] == 6 and PG["pg"]["known"] == 3, PG["pg"]

# --- facts: the code and tests read by command (every claim of the sheet and of «Chờ chủ dự án») -----------------------------------
INC = read_lines("migrations/support_desk/001_incidents.sql")
assert "NEW.resolved_at := clock_timestamp();" in INC[85] and "NEW.acknowledged_at := clock_timestamp();" in INC[90], (INC[85], INC[90])
assert "The clock is read here, so the" in INC[64] and "acknowledgement and resolution times cannot be written by the caller." in INC[65], (INC[64], INC[65])
SOW = read_lines("migrations/commercial/001_sow.sql")
AUTH = "r.author_id=current_setting('amc.user_id',true)"
assert AUTH in SOW[61] and "42501" in SOW[62], (SOW[61], SOW[62])
assert "current_revision <> OLD.current_revision + 1" in SOW[59] and "55000" in SOW[56], (SOW[59], SOW[56])
INF = read_lines("migrations/influence/001_briefs.sql")
assert "influence_item_step" in INF[113] and AUTH in INF[124] and "42501" in INF[125], (INF[113][:60], INF[124][:60])
assert "NEW.handed_over_at IS NOT NULL" in INF[69] and "clock_timestamp" not in "\n".join(INF), INF[69]
APPI = read_lines("app/influence.py")
assert "handed_over_at" in APPI[282] and "clock(db)" in APPI[282], APPI[282]
TB = read_lines("tests/test_billing.py")
assert "closed_at = ends_at" in TB[353] and "closed_at = now()" in TB[355] and 'sqlstate == "42501"' in TB[356], (TB[353], TB[355], TB[356])
HYG = (repo / "tests/test_error_response_hygiene.py").read_text(encoding="utf-8")
assert 'ROUTES = ("clients", "brands", "campaigns")' in HYG and not re.search(r"support|commercial|billing|influence", HYG), HYG[:80]
STATIC = {}
for name in ("support-desk", "commercial-desk", "billing-desk", "influence-desk"):
    js = (repo / f"app/static/{name}.js").read_text(encoding="utf-8")
    STATIC[name] = {"innerHTML": js.count("innerHTML"), "textContent": js.count("textContent")}
    assert STATIC[name]["innerHTML"] == 0 and STATIC[name]["textContent"] > 0, STATIC[name]
WITH_INNER = sorted(str(p.relative_to(repo)).replace("\\", "/") for p in (repo / "app/static").glob("*.js") if "innerHTML" in p.read_text(encoding="utf-8"))
assert WITH_INNER == ["app/static/app.js", "app/static/knowledge.js"], WITH_INNER  # innerHTML stands only in these two files, outside the four modules
testfiles = sorted(str(p.relative_to(repo)).replace("\\", "/") for p in (repo / "tests").glob("*.py"))
BADTEXT = 0
for path in testfiles:
    text = (repo / path).read_text(encoding="utf-8", errors="replace")
    if re.search(r"ignore previous|bỏ qua người vận hành|<script|innerHTML", text):
        BADTEXT += 1
assert BADTEXT == 0, BADTEXT  # no test of any family sends instruction-like text or an HTML tag
CLOCKROWS = {}
for rel in sorted(str(p.relative_to(repo)).replace("\\", "/") for p in (repo / "migrations").glob("*/*.sql")
                  if p.parent.name in ("support_desk", "commercial", "billing", "influence")):
    CLOCKROWS[rel] = len(re.findall(r"clock_timestamp|now\s*\(|current_timestamp|statement_timestamp|transaction_timestamp|localtimestamp|timeofday|'now'",
                                      (repo / rel).read_text(encoding="utf-8"), re.I))  # the broad, case-insensitive scan (main session finding P4)
assert CLOCKROWS["migrations/support_desk/001_incidents.sql"] == 2 and CLOCKROWS["migrations/commercial/001_sow.sql"] == 0, CLOCKROWS
assert CLOCKROWS["migrations/influence/001_briefs.sql"] == 0 and CLOCKROWS["migrations/billing/001_subscription.sql"] == 0, CLOCKROWS
assert [CLOCKROWS[f"migrations/billing/00{n}_{x}.sql"] for n, x in ((2, "invoicing"), (3, "balance"), (4, "payments"), (5, "refund_note"))] == [5, 2, 2, 0], CLOCKROWS
assert all(v == 0 for k, v in CLOCKROWS.items() if k.startswith("migrations/influence/") or (k.startswith("migrations/support_desk/00") and "001_" not in k)), CLOCKROWS
VOID = read_lines("migrations/billing/004_payments.sql")
assert "voided_at=clock_timestamp()" in VOID[910] and "decided_at=clock_timestamp()" in VOID[912], (VOID[910], VOID[912])
DUN_N = next(n for n, l in enumerate(VOID) if l.lstrip().startswith("CREATE FUNCTION amc_acl.dunning_run("))
assert "p_now timestamptz" in VOID[DUN_N], VOID[DUN_N]  # the dunning function takes a caller time (main session finding F20)
print("dunning_run signature at migrations/billing/004_payments.sql line", DUN_N + 1, ":", VOID[DUN_N].strip())
DUNLINE = c.fact(dunning_run_line=DUN_N + 1, dunning_run_param="p_now")["dunning_run_line"]
assert DUNLINE == 744, DUNLINE  # guard: the same line the texts cite
c.fact(clock_rows=CLOCKROWS, static=STATIC, static_inner_files=WITH_INNER, tests_with_instruction_text=BADTEXT, author_clause=AUTH,
       hyg_routes=["clients", "brands", "campaigns"])
# the raw-SQL helpers the sheet names (fields 4 and 11): defined per test file, nowhere else (main session finding F21)
HELP_S = [h.split(":", 1)[1] for h in git(repo, "grep", "-l", "-E", "^def raw_sqlstate\\(", "HEAD", "--", "tests").split()]
HELP_U = [h.split(":", 1)[1] for h in git(repo, "grep", "-l", "-E", "^def raw_update\\(", "HEAD", "--", "tests").split()]
assert HELP_U == ["tests/test_influence_execution.py"] and {"tests/test_influence.py", "tests/test_billing.py"} <= set(HELP_S), (HELP_U, HELP_S)
assert all(f.startswith(("tests/test_influence", "tests/test_billing")) for f in HELP_S), HELP_S  # not in tests/agency_fixtures.py, commercial or support
c.fact(raw_sqlstate_files=len(HELP_S), raw_update_files=len(HELP_U))
# closed_at of a period: the caller sets the value, once, never before the period's end (the trigger compares it with ends_at and reads
# no clock); the test says the same (main session finding P3)
B001 = read_lines("migrations/billing/001_subscription.sql")
CLRULE = [l for l in B001 if "NEW.closed_at < NEW.ends_at" in l and "OLD.closed_at IS NOT NULL" in l and "NEW.closed_at IS NULL" in l]
assert len(CLRULE) == 1, CLRULE
assert "A period closes once, after its end" in TB[349], TB[349]
c.fact(closed_at_rule_line=B001.index(CLRULE[0]) + 1)
# the citations of field 4: each cited line must still hold the cited words (verified again by the spot check)
SPEC = read_lines("docs/PRODUCT_SPEC_V1.md")
CITES = {"docs/PRODUCT_SPEC_V1.md:85": ("SAA-05", SPEC[84]), "docs/PRODUCT_SPEC_V1.md:89": ("SAA-09", SPEC[88]),
         "docs/PRODUCT_SPEC_V1.md:97": ("AGY-03", SPEC[96]), "docs/PRODUCT_SPEC_V1.md:121": ("MKT-14", SPEC[120])}
TMD = read_lines("docs/AMC-THREAT-MODEL-STAGE3.md")
CITES["docs/AMC-THREAT-MODEL-STAGE3.md:139"] = ("T-03", TMD[138])
CITES["docs/AMC-THREAT-MODEL-STAGE3.md:142"] = ("T-06", TMD[141])
CITES["docs/AMC-THREAT-MODEL-STAGE3.md:124"] = ("D-03", TMD[123])
CITES["docs/AMC-THREAT-MODEL-STAGE3.md:126"] = ("D-05", TMD[125])
MXD = read_lines("docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md")
CITES["matrix:13"] = ("User-controlled IDs in request body", MXD[12])
CITES["matrix:19"] = ("Accidental error/trace/log response", MXD[18])
CITES["matrix:235"] = ("Dòng thêm bởi AD-19", MXD[234])
CITES["matrix:254"] = ("cập nhật ma trận ở đây", MXD[253])
AG = read_lines("AGENTS.md")
CITES["AGENTS.md:24"] = ("Before implementation, the task owner records these fields", AG[23])
CITES["AGENTS.md:42"] = ("For an inapplicable field, record the reason", AG[41])
CITES["AGENTS.md:60"] = ("negative tests for cross-tenant and cross-brand IDOR", AG[59])
CITES["AGENTS.md:69"] = ("Definition of Done for each change", AG[68])
CITES["AGENTS.md:71"] = ("Before modifying code", AG[70])
for key, (needle, line) in CITES.items():
    assert needle in line, (key, line[:80])
RULE = c.rows[c._line("   - Toàn bộ bộ mặc định khi có thay đổi mã")]
RULEW = "Toàn bộ bộ mặc định khi có thay đổi mã"
assert RULEW in RULE, RULE[:120]

# --- the decision row and the three source rows are built FIRST: their counts are facts, never typed (main session finding F7) ------
DECISION_ROW = (f"| {DAY} | Mở `AD-61` bằng phiếu 15 trường ở mục 8 trước khi viết mã và chia hạng mục thành năm phần, mỗi phần gọn trong một lượt, theo "
                f"thứ tự: SQL thô cho con trỏ bản và cho giờ do cơ sở dữ liệu đặt (T-03), rồi sự kiện audit của một tenant không lộ sang tenant khác "
                f"(T-06), rồi thân phản hồi lỗi (T-06), rồi văn bản mang lệnh hoặc thẻ HTML (T-06), rồi quét dòng 3 cho mọi route — phần cuối, độ rộng "
                f"theo G-9, ghi là chờ chủ dự án cho tới khi có quyết "
                f"| T-03 và T-06 ghi các lớp thứ hai «được tin theo cách đọc mã, chưa theo phép thử»; tín hiệu xong của hạng mục đòi «mỗi phần gọn trong "
                f"một lượt»; phần một chứng minh lớp trigger nên đứng trước; phần quét dòng 3 không thể định phạm vi khi G-9 chưa có quyết; bốn phần đầu "
                f"không phụ thuộc G-9 hay G-10 "
                f"| Một lượt cho mọi phần (giữ khóa quá hai giờ và không khớp tín hiệu «mỗi phần gọn trong một lượt»); bắt đầu bằng quét dòng 3 (phụ thuộc "
                f"G-9, không định được phạm vi); chờ G-9 trước khi làm phần nào (trì hoãn bốn phần không phụ thuộc) "
                f"| Phép thử chỉ chứng minh điều nó khẳng định; SQLite không có actor nên nhánh tác giả của hai trigger con trỏ chỉ kiểm được trên "
                f"PostgreSQL lab; độ rộng của quét dòng 3 là quyết định của chủ dự án; lượt mở này không đổi tệp mã nào | Vòng tự động |")
SOURCE_ROWS = [
    f"| {DAY} | Hai chỗ thiếu T-03 và T-06 của bốn module | `docs/AMC-THREAT-MODEL-STAGE3.md` (mục 7: T-03 dòng 139, T-06 dòng 142; mục 6.2: "
    f"D-03 dòng 124, D-05 dòng 126), đọc nguyên văn ở lượt này | Văn bản trong repo, do vòng tự động viết ở lượt 74 và được kiểm bởi "
    f"`tests/test_threat_model_stage3.py` ở mỗi lần chạy bộ; chưa có đánh giá độc lập | Lớp trigger và lớp ứng dụng/trang của bốn module có "
    f"các nhánh chưa có phép thử: mệnh đề tác giả của con trỏ bản, giờ ghi đè của sự cố, audit giữa hai tenant, thân phản hồi lỗi, văn bản "
    f"lệnh, quét dòng 3 | Năm phần của AD-61 và thứ tự của chúng |",
    f"| {DAY} | Trạng thái của ma trận và quy tắc upkeep | `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md` (các dòng ma trận 3 và 8 — dòng 13 và 19 của tệp —, phần «Dòng thêm bởi "
    f"AD-19» dòng 235-250, quy tắc upkeep dòng 254) | Đối chiếu tài liệu trong repo, đọc ở lượt này; kết quả của các phép thử được dẫn lấy từ "
    f"log đã ghi của các lượt trước | Dòng 3 còn «một phần» cho bốn module và dòng 8 chưa có phép thử cho route của bốn module; mỗi phần phải "
    f"ghi dòng mới kèm lượt và commit, không sửa dòng cũ | Dòng ma trận mà mỗi phần của AD-61 phải thêm |",
    f"| {DAY} | Mã và phép thử đọc bằng lệnh | `migrations/commercial/001_sow.sql` (dòng 59-64), `migrations/influence/001_briefs.sql` (dòng "
    f"114-129 và 68-75), `migrations/support_desk/001_incidents.sql` (dòng 64-100), `app/influence.py` (dòng 283), `tests/test_billing.py` "
    f"(dòng 351-357), `tests/test_error_response_hygiene.py` (ROUTES dòng 18), bốn tệp `app/static/*-desk.js`, quét `tests/` | Mã hiện có "
    f"trong repo, đọc bằng lệnh ở lượt này (mỗi dòng được dẫn in ra trước khi ghi vào phiếu) | Nhánh còn thiếu của con trỏ bản là mệnh đề tác "
    f"giả; trigger sự cố ghi đè giờ nhận việc/giải quyết từ `clock_timestamp()`; `handed_over_at` do ứng dụng đặt lấy từ đồng hồ của cơ sở dữ "
    f"liệu và `closed_at` do người gọi đặt một lần, và `dunning_run` nhận `p_now` từ người gọi; quét `tests/` với bốn mẫu (`ignore previous`, "
    f"`bỏ qua người vận hành`, `<script`, `innerHTML`) cho 0 tệp — chưa phép thử nào gửi các văn bản này qua route bốn module; "
    f"bốn script trang dùng `textContent` | Trường 8 của phiếu và phần một đến phần bốn |",
]
for row_ in [DECISION_ROW] + SOURCE_ROWS:
    assert row_.count(" | ") == 5 and "{" not in row_, row_[:60]
NDEC, NSRC = c.fact(decisions=len([DECISION_ROW]), sources=len(SOURCE_ROWS))["decisions"], len(SOURCE_ROWS)
assert (NDEC, NSRC) == (1, 3) and words(NDEC) == "một" and words(NSRC) == "ba", (NDEC, NSRC)  # guards: the rows above are exactly one decision and three sources
c.fact(cites=sorted(CITES), rule_words=RULEW, spec_lines=[85, 89, 97, 121], tm_lines=[139, 142, 124, 126], matrix_lines=[13, 19, 235, 250, 254],
       agents_lines=[24, 42, 60, 69, 71], migration_lines=[59, 64, 86, 91, 114, 129, 68, 75, 283, 351, 357, 18, 100, 19, 37],
       run_lines=[74, 75], subtests=FLOOR[3])
G9B = (repo / "docs/AMC-AUTO-DEV-ARCHIVE.md").read_text(encoding="utf-8")
assert "Vòng tự động làm ngay, không chờ: phương án B" in G9B, "the standing reading B of G-9 moved"
assert "Chưa có lượt gọi mô hình nào kể từ lượt 23:01 ngày 11/12/2026" in G9B, "the G-10 row moved"

# --- facts: the read-only agents (the reader report and the usage record) ------------------------------------------------------------
READTXT = (TMP / "agent-130-read.txt").read_text(encoding="utf-8")
READL = re.search(r"LINES READ: (\d+) of (\d+)", READTXT)
assert READL and READL.group(1) == READL.group(2) == "402", READL and READL.groups()
assert "No owner request to stop, pause or not do something was found anywhere" in READTXT, "the reader does not state the stop-request state"
PREV_RAW = git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md")
assert PREV_RAW.count("\n") == 402, PREV_RAW.count("\n")  # the reader read the ledger of 7dbd3be, every line
META = json.loads((TMP / "r130m-usage-agents.json").read_text(encoding="utf-8"))["reader"]
READUSE = META["per_request"]
READ_TOKENS = READUSE["tokens"] if READUSE["requests"] >= 20 else META["meta_total_tokens"]
READ_TEXT = (f"Sổ đọc trọn bởi một tác tử chỉ đọc ({int(READL.group(1))} dòng; {READ_TOKENS} token, {READUSE['requests']} lần gọi mô hình, "
             f"{META['tool_uses']} lần dùng công cụ)")
READ = c.fact(read_lines=int(READL.group(1)), reader_tokens=READ_TOKENS, reader_requests=READUSE["requests"], reader_tools=META["tool_uses"])

# --- counters, schedule, tally, items ------------------------------------------------------------------------------------------------
values = [int(c.rows[c._line(f"| {label} |")].split("|")[2].strip()) for label in (
    "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
    "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất")]
assert values == [PREV_RUN, PREV_RUN - 2, 2, 45, 6, 30], values
review_note = c.rows[c._line("| Lượt có tiến triển từ review 8 gần nhất |")].split("|")[3].strip()
assert review_note == "Sau review quản trị lần thứ 15; review gần nhất ở đầu lượt 17:46 ngày 17/12/2026", review_note
tally_lines = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
folded_before = int((W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip())
TALLY_DELTA = c.fact(tally_delta=len(tally_lines) - folded_before, tally_before=folded_before, tally_after=len(tally_lines))["tally_delta"]
assert TALLY_DELTA == 0 and values[3] == folded_before == 45, (TALLY_DELTA, folded_before)
NEW_COUNTERS = [values[0] + 1, values[1] + 1, values[2], values[3] + TALLY_DELTA, values[4] + 1, values[5] + 1]
assert NEW_COUNTERS == [RUN, RUN - 2, 2, 45, 7, 31], NEW_COUNTERS
lich = c.rows[c._line("| Lịch |")]
trust_text(lich)
sched = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) ", lich)
assert sched and (sched.group(3), sched.group(4), sched.group(5)) == ("15", "16", "131"), sched and sched.groups()
ra32 = re.search(r"lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\w+)\), lần kế ở đầu lượt (\d+) ", lich)
assert ra32 and ra32.group(4) == "131", ra32 and ra32.groups()
NEXT_R32 = c.fact(next_r32=int(ra32.group(4)))["next_r32"]
VIET_ORD = {1: "nhất", 2: "hai", 3: "ba", 4: "tư", 5: "năm", 6: "sáu", 7: "bảy", 8: "tám", 9: "chín", 10: "mười",
            11: "mười một", 12: "mười hai", 13: "mười ba", 14: "mười bốn", 15: "mười lăm", 16: "mười sáu", 17: "mười bảy",
            18: "mười tám", 19: "mười chín", 20: "hai mươi"}
NEXT_REVIEW_NO, CUR_SCAN_NO = int(sched.group(4)), words_to_number(ra32.group(3))
assert NEXT_REVIEW_NO and CUR_SCAN_NO, (sched.groups(), ra32.groups())
NEXT_SCAN_NO = c.fact(next_review_no=NEXT_REVIEW_NO, cur_scan_no=CUR_SCAN_NO, next_scan_no=CUR_SCAN_NO + 1)["next_scan_no"]
assert (NEXT_REVIEW_NO, CUR_SCAN_NO, NEXT_SCAN_NO) == (16, 3, 4), (NEXT_REVIEW_NO, CUR_SCAN_NO, NEXT_SCAN_NO)  # guards read back from «Lịch»
TOTALS = re.search(r"(Một trăm [\w ]*?) lượt định kỳ có khóa tính đến lượt này; trong đó ([\w ]*?) lượt có tiến triển", lich)
assert TOTALS and TOTALS.group(1) == words(values[0]).capitalize() and TOTALS.group(2) == words(values[1]), TOTALS and TOTALS.groups()
ACTIVE = re.search(r"trạng thái `(\w+)` ở đầu lượt (\d+) và lượt (\d+) \(lượt \3 mở lúc (\d\d:\d\d), (\d+) phút sau khi lượt \2 nhả khóa lúc (\d\d:\d\d:\d\d)\), lượt thứ ([\w ]+?) liên tiếp báo hoạt động trở lại; trước đó `enabled` (\d), trạng thái `(\w+)` ở đầu lượt (\d+), sau một lượt liên tiếp báo tạm dừng", lich)
assert ACTIVE and (ACTIVE.group(1), ACTIVE.group(2), ACTIVE.group(3)) == (APPF["app"]["status"], str(values[0] - 1), str(values[0])), ACTIVE and ACTIVE.groups()
ORD_BEFORE = words_to_number(ACTIVE.group(7))
assert ORD_BEFORE == 8, ORD_BEFORE  # the row of run 129 says «lượt thứ tám liên tiếp» for the heads 128 and 129
assert APPF["app"]["status"] == "active", "run 130 is the ninth consecutive active run only when part A measured active; STOP and rewrite «Lịch»"
ORD_AFTER = c.fact(ordinal_after=ORD_BEFORE + 1)["ordinal_after"]
assert words(ORD_AFTER) == "chín", words(ORD_AFTER)
CHECKEDOLD = re.search(r"\(lần kiểm gần nhất (\d\d/\d\d/\d{4}) lúc (\d\d:\d\d)\)", lich)
assert CHECKEDOLD, lich[:200]
assert words(130) == "một trăm ba mươi" and words(128) == "một trăm hai mươi tám" and words(129) == "một trăm hai mươi chín", (words(130), words(128))
items = [r for r in c.rows if re.match(ITEM_ROW, r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items)
blocked = [r.split("|")[1].strip() for r in items if r.rstrip().endswith("| BLOCKED-OWNER |")]
assert (len(items), tally["DONE"], tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"], blocked) == (62, 26, 33, 0, 3, ["AD-35", "AD-49", "AD-50"]), (len(items), tally)
AD61ROW = next(r for r in c.rows if r.startswith("| AD-61 |"))
trust_text(AD61ROW)
AD61M = re.search(r"\| AD-61 \| \d+ · ([^|]+)\|", AD61ROW)
TITLE = AD61M.group(1).strip()
assert "bốn module giai đoạn 3" in TITLE and "SQL thô" in TITLE, TITLE[:120]
EN, STATUS = APPF["app"]["enabled"], APPF["app"]["status"]

# --- section 8: the sheet of AD-61, appended after the sheet of AD-35 (the bottom of section 8) --------------------------------------
assert not any(line.startswith(f"### {ITEM} · ") for line in c.rows), "AD-61 already has a sheet"
assert any(line.startswith("### AD-35 · ") for line in c.rows), "the sheet of AD-35 must still be in section 8"
s35 = c._line("### AD-35 · ")
LAB35 = [re.match(r"^\| (\d+)\. ([^|]+) \|", c.rows[i]).group(2).strip() for i in range(s35, len(c.rows))
         if re.match(r"^\| \d+\. ", c.rows[i])]
assert LAB35 == [x.split(". ", 1)[1] for x in S.LABELS], LAB35  # the labels without their number prefix
SHEET = S.sheet(AT, DAY, RUN, PREFIX, TITLE, HEADFULL, LOCK, NEXT, NDEC, NSRC, FM.group(3), FLOOR, PG["pg"], {"fp": FP12, "count": FPCOUNT})
assert len(SHEET) == 23 and SHEET[6] == "| Trường | Nội dung |" and SHEET[22].startswith("| 15. Stop, rollback, handoff |"), (len(SHEET), SHEET[6], SHEET[22][:40])
assert [line[2:line.index(".")].strip() for line in SHEET[8:]] == [str(n) for n in range(1, 16)]
assert [re.match(r"^\| \d+\. ([^|]+) \|", line).group(1).strip() for line in SHEET[8:]] == LAB35, "the fifteen labels must be exactly the labels of the AD-35 sheet"
assert all("{" not in line and "}" not in line for line in SHEET)
assert all("hai giờ do người gọi đặt" not in line and "`p_now`" not in line or line.startswith("| 7. ") or line.startswith("| 15. ") for line in SHEET), "p_now must stand in fields 7 and 15 only"
assert not any("hai giờ do người gọi đặt" in line for line in SHEET), "the sheet still counts two caller-set times"


def field_body(lines, number):
    line = next(line for line in lines if line.startswith(f"| {number}. "))
    return " | ".join(line.rstrip()[2:-1].split(" | ")[1:])


FIELD_WIDTHS = [len(field_body(SHEET, n)) for n in (10, 11)]  # a new sheet counts as wholly added: fields 10 and 11 fit the review caps by themselves
assert FIELD_WIDTHS[0] <= 700 and FIELD_WIDTHS[1] <= 500, FIELD_WIDTHS
SHEET_CHARS = c.fact(field10=FIELD_WIDTHS[0], field11=FIELD_WIDTHS[1], sheet_chars=sum(len(x) for x in SHEET))
c.add_brief(SHEET + [""])
h = c._line(f"### {ITEM} · ")
assert c.rows[h - 1] == "" and c.rows[h + 23] == "" and c.rows[h + 24].startswith("## 9. Milestone hiện tại và tiêu chí"), (c.rows[h - 1][:40], c.rows[h + 24][:40])
assert c.rows[h - 2].startswith("| 15. Stop, rollback, handoff |"), "the new sheet must follow the sheet of AD-35"

# --- the ledger: section 7, section 12 ----------------------------------------------------------------------------------------------
i = c._line(f"| {ITEM} |")
row61 = c.rows[i]
assert row61.endswith("| OPEN |"), row61[-60:]
stem = row61[:-len("| OPEN |")].rstrip()
assert "AD-19" in stem and "OPEN" not in stem and stem.endswith("theo quyết định ở lưu trữ phần B"), stem[-90:]
c.rows[i] = stem + f"; mở bằng phiếu 15 trường ở mục 8 ở lượt {RUN} ({AT} ngày {DAY}), trước khi viết mã | IN_PROGRESS |"
items_after = [r for r in c.rows if re.match(ITEM_ROW, r)]
tally = Counter(r.rstrip().split("|")[-2].strip() for r in items_after)
DONE = tally["DONE"]
assert (len(items_after), DONE, tally["OPEN"], tally["IN_PROGRESS"], tally["BLOCKED-OWNER"]) == (62, 26, 32, 1, 3), (len(items_after), tally)
assert blocked == ["AD-35", "AD-49", "AD-50"]
c.items(len(items_after), DONE)
c.fact(tally_after=dict(tally))
c.replace("| Hạng mục của vòng tự động |",
          f"| Hạng mục của vòng tự động | {len(items_after)} hạng mục (AD-00 đến AD-61): DONE {DONE}, OPEN {tally['OPEN']}, IN_PROGRESS {tally['IN_PROGRESS']}, BLOCKED {tally['BLOCKED-OWNER']} ({', '.join(blocked)}; chờ chủ dự án) |")
c.counters(*NEW_COUNTERS, review_note)
NEW_LICH_BEFORE = c.rows[c._line("| Lịch |")]
for old, new in (
        (CHECKEDOLD.group(0), f"(lần kiểm gần nhất {DAY} lúc {APPF['app']['checked']})"),
        (ACTIVE.group(0), f"trạng thái `{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}, {GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}), "
                          f"lượt thứ {words(ORD_AFTER)} liên tiếp báo hoạt động trở lại; trước đó `enabled` {ACTIVE.group(8)}, trạng thái `{ACTIVE.group(9)}` ở đầu lượt {ACTIVE.group(10)}, sau một lượt liên tiếp báo tạm dừng"),
        (TOTALS.group(0), TOTALS.group(0).replace(TOTALS.group(1), words(RUN).capitalize(), 1).replace(TOTALS.group(2), words(values[1] + 1), 1))):
    assert lich.count(old) == 1, old[:70]
    c.swap("| Lịch |", old, new)
NEW_LICH = c.rows[c._line("| Lịch |")]
assert f"ở đầu lượt {values[0]} và lượt {RUN} (lượt {RUN} mở lúc {LOCK}" in NEW_LICH and f"trong đó {words(values[1] + 1)} lượt có tiến triển" in NEW_LICH, NEW_LICH[-700:]
assert f"{words(RUN).capitalize()} lượt định kỳ" in NEW_LICH and f"lượt thứ {words(ORD_AFTER)} liên tiếp" in NEW_LICH, NEW_LICH[:400]
assert "bốn mươi lăm lượt không có khóa" in NEW_LICH and "hai lượt có khóa mà không ra kết quả kiểm chứng" in NEW_LICH, NEW_LICH[300:700]
assert f"lần thứ 16 mở ở đầu lượt 131 " in NEW_LICH and "lần kế ở đầu lượt 131 " in NEW_LICH, NEW_LICH[-400:]
c.pipe("| Chờ chủ dự án |",
       f"Thêm từ lượt {AT} ngày {DAY} (`AD-61`, phép thử âm còn thiếu của bốn module): chỉ trigger sự cố hỗ trợ ghi đè giờ do người gọi đặt bằng "
       f"đồng hồ của cơ sở dữ liệu (`acknowledged_at`, `resolved_at`); `handed_over_at` của brief ở MKT-14 và `closed_at` của kỳ ở SAA-05 do "
       f"người gọi đặt (ứng dụng lấy từ đồng hồ của cơ sở dữ liệu; `closed_at` chỉ đặt được một lần và không sớm hơn giờ hết kỳ), và hàm `dunning_run` của "
       f"nhắc nợ nhận `p_now` từ người gọi — các giờ này có thuộc «giờ do cơ sở dữ liệu đặt» của T-03 không; nếu có thì là việc đổi migration, "
       f"ngoài hạng mục chỉ có phép thử")
CHOROW = c.rows[c._line("| Chờ chủ dự án |")]
assert "hai giờ" not in CHOROW, "the «Chờ chủ dự án» row still counts two caller-set times"
assert "`p_now`" in CHOROW and "`dunning_run`" in CHOROW, CHOROW[-200:]

# --- «Việc kế»: the plan tail swapped, the carried part kept byte for byte, the carried counts asserted after ------------------------
VK = "| Việc kế |"
vk = c.rows[c._line(VK)]
trust_text(vk)
VKT = "Việc kế: lượt 130 mở `AD-61`"
VKE = "lần thứ tư mở ở đầu lượt 131; "
assert vk.count(VKT) == 1 and vk.count(VKE) == 1, (vk.count(VKT), vk.count(VKE))
vk_plan_old = vk[vk.index(VKT):vk.index(VKE) + len(VKE)]
assert vk_plan_old.count("`AD-60` đóng ở mức L3 trong lab ở lượt 114") == 0, "the carried closing clause of AD-60 must not sit inside the removed span"
print("the plan tail of «Việc kế», printed before the swap:")
print(vk_plan_old)
VK_PLAN_NEW = (f"Việc kế: lượt {NEXT} mở bằng review quản trị lần thứ {NEXT_REVIEW_NO} và lần rà 32 lần thứ {VIET_ORD[NEXT_SCAN_NO]}, rồi viết phần một của `AD-61` đang làm "
               f"(SQL thô cho con trỏ bản và cho giờ do cơ sở dữ liệu đặt; T-03, mức trung bình) theo các trường 8, 10 và 11 của phiếu ở mục 8; "
               f"phần nào phụ thuộc đề xuất G-9 hoặc G-10 thì ghi rõ là chờ chủ dự án, không tự quyết; ")
c.swap(VK, vk_plan_old, VK_PLAN_NEW)
VKNEW = c.rows[c._line(VK)]
assert VKNEW.count(VK_PLAN_NEW) == 1, "the new plan sentence must stand once"
VK_AFTER = VKNEW[VKNEW.index(VK_PLAN_NEW) + len(VK_PLAN_NEW):]
assert VK_AFTER.startswith("`AD-60` đóng ở mức L3 trong lab ở lượt 114"), VK_AFTER[:90]
assert "review quản trị lần thứ 16 và lần rà 32 lần thứ tư" in VKNEW, "the review and scan sentence must stand in the new plan"
CARRIED_COUNTS = c.fact(vk_carry={
    "ad070809": [VKNEW.count(t) for t in ("ở lượt 09:45 ngày 13/12/2026", "ở lượt 11:07 ngày 13/12/2026", "ở lượt 14:04 ngày 13/12/2026")],
    "ad575860": [VKNEW.count(t) for t in ("ở lượt 10:37 ngày 14/12/2026", "ở lượt 04:25 ngày 14/12/2026", "22:21 ngày 15/12/2026")],
    "stage": VKNEW.count("lượt 15:21 ngày 13/12/2026"),
    "dec12": VKNEW.count("12 quyết định ở lưu trữ phần B")})
assert CARRIED_COUNTS["vk_carry"]["ad070809"] == [2, 2, 2] and CARRIED_COUNTS["vk_carry"]["ad575860"] == [2, 2, 2], CARRIED_COUNTS
assert CARRIED_COUNTS["vk_carry"]["stage"] == 2 and CARRIED_COUNTS["vk_carry"]["dec12"] == 1, CARRIED_COUNTS

# --- «Kế tiếp»: the journal sentence appended before the closing pipe ----------------------------------------------------------------
KE = "| Kế tiếp |"
knext = c.rows[c._line(KE)]
trust_text(knext)
tailtxt = knext.rstrip()
assert tailtxt.endswith(" |")
cut = tailtxt.rindex(f"; Lượt {values[0]} (") + 2
LASTSEG = tailtxt[cut:-2]
assert LASTSEG.startswith(f"Lượt {values[0]} (") and tailtxt.count(LASTSEG) == 1, LASTSEG[:80]
c.tail(KE, LASTSEG, LASTSEG + f"; Lượt {RUN} ({AT}): mở `AD-61` bằng phiếu 15 trường ở mục 8 trước khi viết mã ({words(NDEC)} quyết định ở lưu trữ phần B, "
                              f"{words(NSRC)} nguồn ở phần C), dòng hạng mục sang IN_PROGRESS, không đổi mã, không chạy test")

# --- «Lượt trước»: the whole row replaced; the carried blocks carried; the counts re-taken and asserted ------------------------------
OLDLP = c.rows[c._line("| Lượt trước |")]
trust_text(OLDLP)
PGTEXT = "bộ PostgreSQL đầy đủ chỉ chạy lại khi kết thúc giai đoạn"
assert sum(r.count(PGTEXT) for r in c.rows if not r.startswith("| Lượt trước |")) == 1, "the live place of the PostgreSQL sentence moved"
i0 = OLDLP.index("Chỉ báo, chưa sửa (")
ENDM = "— số ở dòng giữ nguyên, cách đếm theo tên chưa chặt (câu chữ, số đếm). "
i1 = OLDLP.index(ENDM, i0) + len(ENDM)
CARRIED = OLDLP[i0:i1]
DECITEM = re.search(r"số «(\d+) quyết định ở lưu trữ phần B» ở «Việc kế»: đếm bằng lệnh các dòng có tên AD-59 ở bảng quyết định của phần B "
                    r"cho ra (\d+) dòng \((\d+) dòng trước một dòng của lượt (\d+)\)", CARRIED)
assert DECITEM and DECITEM.group(1) == "12" and DECITEM.group(2) == "14" and DECITEM.group(4) == "129", DECITEM and DECITEM.groups()
DIH = next(i for i, r in enumerate(c.arows) if r.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
DBEFORE = 0
for r in c.arows[DIH + 2:]:
    if not r.startswith("|"):
        break
    if r.startswith("|---") or r.startswith("| Ngày |"):
        continue
    if "AD-59" in r.split("|")[2]:
        DBEFORE += 1
assert DBEFORE == 14, DBEFORE  # the carried item says 14: still true, this run's decision row names AD-61 only
HISTB = "Bản đọc vẫn báo, chưa sửa: "
HISTA = "Sửa trong lượt 126 nhờ bản đọc trọn sổ (lịch sử):"
HISTORY = OLDLP[OLDLP.index(HISTA):OLDLP.index(HISTB)]
STILLRX = re.search(r"Bản đọc vẫn báo, chưa sửa: .*?chưa dòng nào nói rõ\. ", OLDLP)
assert STILLRX, "the carried reader report of run 129 is not where it was"
LP_HEAD = (f"| Lượt trước | Lượt định kỳ {LOCKDAY}, {LOCK} đến {AT}: `{ITEM}` (mở, IN_PROGRESS), không gọi mô hình. "
           f"Lượt mở một hạng mục bằng phiếu 15 trường ở mục 8 trước khi viết mã, không chạy lại test (không tệp nào dưới `app/`, "
           f"`migrations/` hay `tests/` thay đổi, nên không có gì để chạy — mục 5 đòi «{RULEW}»): phiếu vào mục 8 sau phiếu `AD-35`, "
           f"{words(NDEC)} quyết định thiết kế ở lưu trữ phần B (chia `AD-61` thành năm phần, mỗi phần gọn trong một lượt; phần quét dòng 3 cuối cùng "
           f"và chờ chủ dự án theo G-9), {words(NSRC)} nguồn ở phần C; nhánh còn thiếu đọc từ mã ở lượt này: mệnh đề tác giả của hai trigger con trỏ "
           f"(`sow_pointer`, `influence_item_step`) và việc trigger sự cố ghi đè giờ nhận việc/giải quyết từ đồng hồ của cơ sở dữ liệu. ")
READER = (f"Bản đọc trọn sổ của lượt {RUN} chạy trước khi lấy khóa ({READ_TEXT}); không có yêu cầu dừng nào của chủ dự án trong sổ. ")
c.replace("| Lượt trước |", LP_HEAD + READER + CARRIED + HISTORY + STILLRX.group(0).strip() + " " +
          f"Ứng dụng báo lịch `enabled` {EN}, `{STATUS}` ở đầu lượt {RUN} (lượt thứ {words(ORD_AFTER)} liên tiếp báo hoạt động trở lại). |")
NEWLP = c.rows[c._line("| Lượt trước |")]
assert "Chỉ báo, chưa sửa" in NEWLP and "đều đứng trong «Việc kế» hai lần" in NEWLP and "cho ra 14 dòng (13 dòng trước một dòng của lượt 129)" in NEWLP
assert "Sửa trong lượt 126 nhờ bản đọc trọn sổ (lịch sử)" in NEWLP and "Sửa trong lượt 129 nhờ bản đọc trọn sổ" in NEWLP
assert "phép đo PostgreSQL đầy đủ của lượt 113 mang ba nhãn giờ kết thúc" in NEWLP and "1755 phút ở «Lịch» nhưng 1756 phút" in NEWLP
assert NEWLP.rstrip().endswith(f"liên tiếp báo hoạt động trở lại). |")
BI = next(i for i, r in enumerate(c.rows) if r.startswith("| Hạng mục | Blocker | Quyết định cần có | Ai quyết | Điều kiện mở lại |"))


def bcells(row):
    return len(re.sub(r"`[^`]*`", "", row).strip().strip("|").split("|"))


BCOLS = bcells(c.rows[BI])
BBODY = []
for r in c.rows[BI + 2:]:
    if not r.startswith("|"):
        break
    BBODY.append(bcells(r))
assert BBODY.count(BCOLS - 1) == 10, BBODY  # the carried count of the blocker rows is still true
c.fact(blocker_bad=BBODY.count(BCOLS - 1), blocker_cells=BCOLS - 1)
WSTREAK = c.fact(wording_streak=NEW_LICH.count("sau một lượt liên tiếp báo tạm dừng"))["wording_streak"]
assert WSTREAK == 1, WSTREAK
GAPLICH = int(re.search(r"(\d+) phút từ lúc lượt 121 nhả khóa", NEW_LICH).group(1))
assert GAPLICH == 1755, GAPLICH
L113 = [len(re.findall(r"13:58 đến 15:02", "\n".join(c.rows))), len(re.findall(r"13:58 đến 15:10", "\n".join(c.arows))),
        len(re.findall(r"2026-12-15, 13:58 đến 15:15", "\n".join(c.arows)))]
assert L113[0] >= 1 and L113[1] == 2 and L113[2] == 1, L113
c.fact(labels_113_ledger=L113[0], labels_113_partd=L113[1], labels_113_journal=L113[2], gap_121=GAPLICH)
CCOLD = re.search(r"thông điệp commit `([0-9a-f]{7})` nói «archive \+(\d+)» mà `git show --numstat` cho (\d+) dòng thêm ở lưu trữ", NEWLP)
assert CCOLD, "the commit-message item is not in the carried block"
CCARC = int(re.search(r"^(\d+)\t\d+\tdocs/AMC-AUTO-DEV-ARCHIVE\.md$", git(repo, "show", "--numstat", "--format=", CCOLD.group(1)), re.M).group(1))
assert CCARC == int(CCOLD.group(3)) == 18 and int(CCOLD.group(2)) == 17, (CCARC, CCOLD.groups())
c.fact(ccold=CCOLD.group(1), cc_say=int(CCOLD.group(2)), cc_archive_numstat=CCARC)

# --- «Hạng mục đang làm» --------------------------------------------------------------------------------------------------------------
HD = "| Hạng mục đang làm |"
c.replace(HD, f"| Hạng mục đang làm | `{ITEM}` đang làm (IN_PROGRESS) từ lượt {AT} ngày {DAY}: phiếu 15 trường ở mục 8 lập trước khi viết mã "
              f"(năm phần: SQL thô cho con trỏ bản và giờ do cơ sở dữ liệu đặt; sự kiện audit giữa hai tenant; thân phản hồi lỗi; văn bản mang "
              f"lệnh hoặc thẻ HTML; quét dòng 3 — độ rộng chờ G-9; chưa viết mã). Quyết định thiết kế ở lưu trữ phần B. "
              f"Việc kế: lượt {NEXT} mở bằng review quản trị lần thứ {NEXT_REVIEW_NO} và lần rà 32 lần thứ {VIET_ORD[NEXT_SCAN_NO]}, rồi viết phần một theo các trường 8, 10 và 11 "
              f"của phiếu. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng). «từ chối phải có ghi chú» vẫn là câu hỏi của chủ dự án |")

# --- the checkpoint -------------------------------------------------------------------------------------------------------------------
CP = "**Checkpoint cho lượt kế"
cp = c.rows[c._line(CP)]
trust_text(cp)
PRIO = re.search(r"Việc ưu tiên: lượt 130 mở `AD-61` .*?ghi rõ chờ chủ dự án\)\.", cp)
KCG = re.search(r"Không còn hạng mục IN_PROGRESS: `AD-59`[^.]*\.", cp)
L129A = "Lượt 129 đóng `AD-59` ở mức L3 trong lab trên hai số đo của lượt 128"
BD = re.search(r"Bắt đầu bằng: dòng `\| AD-61 \|` ở mục 7, .*?Việc dang: không có mã dở; cây sạch sau commit ghi sổ\. ", cp)
AUTOCHECK = "tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 130,"
CPLICH = f"`{ACTIVE.group(1)}` ở đầu lượt {ACTIVE.group(2)} và lượt {ACTIVE.group(3)} (lượt thứ {ACTIVE.group(7)} liên tiếp)"
SAU61 = "Sau `AD-61`: các hạng mục OPEN còn lại theo thứ tự bảng mục 7, trừ khi chủ dự án đổi."
assert PRIO and KCG and cp.count(L129A) == 1 and BD and cp.count(AUTOCHECK) == 1 and cp.count(SAU61) == 1 and cp.count(CPLICH) == 1, \
    (bool(PRIO), bool(KCG), cp.count(L129A), bool(BD), cp.count(AUTOCHECK), cp.count(CPLICH))
assert words(ORD_BEFORE) in cp, "the checkpoint names another ordinal"
print("the present «Việc ưu tiên:» span of the checkpoint, printed before the replacement:")
print(PRIO.group(0)[:200] + " …")
RUN130C = (f"Lượt {RUN} mở `AD-61` bằng phiếu 15 trường ở mục 8 trước khi viết mã ({words(NDEC)} quyết định ở lưu trữ phần B, {words(NSRC)} nguồn ở phần C), "
           f"dòng hạng mục sang IN_PROGRESS; không đổi mã, không chạy test. ")
BD_NEW = (f"Bắt đầu bằng: phiếu `{ITEM}` ở mục 8 (các trường 8, 10 và 11 của phần một), quyết định thiết kế ở lưu trữ phần B, "
          f"`$W/tmp/r99.py` (lượt có đồng thời review 8 và lần rà 32; mẫu cho các bộ đếm), `$W/tmp/r107.py` (lượt chỉ có review 8), "
          f"`docs/AMC-THREAT-MODEL-STAGE3.md` (T-03, T-06), `docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md`, bốn tệp phép thử "
          f"`tests/test_support_desk.py`, `tests/test_commercial.py`, `tests/test_billing.py`, `tests/test_influence.py`. "
          f"Việc dang: không có mã dở; cây sạch sau commit ghi sổ. ")
PRIO_NEW = (f"Việc ưu tiên: lượt {NEXT} mở bằng review quản trị lần thứ {NEXT_REVIEW_NO} và lần rà 32 lần thứ {VIET_ORD[NEXT_SCAN_NO]} (mẫu `$W/tmp/r99.py` và `$W/tmp/r107.py`: "
            f"số lấy bằng script trong chính lượt), rồi viết phần một của `AD-61` đang làm (SQL thô cho con trỏ bản và cho giờ do cơ sở dữ liệu đặt; T-03, "
            f"mức trung bình) theo các trường 8, 10 và 11 của phiếu ở mục 8: phép thử cháy trước (đỏ trên bản sao giảm nhẹ), đạt trên SQLite "
            f"và PostgreSQL lab, dòng ma trận mới kèm lượt và commit, ruff, bộ mặc định chỉ khi số phép thử đổi; phần phụ thuộc G-9, G-10 "
            f"ghi rõ chờ chủ dự án.")
KCG_NEW = (f"`AD-61` đang làm (IN_PROGRESS): mở bằng phiếu 15 trường ở mục 8 ở lượt {RUN} ({AT} ngày {DAY}), trước khi viết mã; chưa viết mã; "
           f"quyết định thiết kế ở lưu trữ phần B.")
for old, new in (
        (re.match(r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ", cp).group(0), f"**Checkpoint cho lượt kế (ghi lúc {AT} ngày {DAY}).** "),
        (PRIO.group(0), PRIO_NEW),
        (KCG.group(0), KCG_NEW),
        (L129A, RUN130C + L129A),
        (BD.group(0), BD_NEW),
        (AUTOCHECK, f"tiếp tục kiểm bằng `automation_check.py` ở đầu lượt {NEXT},"),
        (CPLICH, f"`{STATUS}` ở đầu lượt {values[0]} và lượt {RUN} (lượt thứ {words(ORD_AFTER)} liên tiếp)")):
    assert cp.count(old) == 1, old[:70]
    c.swap(CP, old, new)
CPNEW = c.rows[c._line(CP)]
assert KCG_NEW in CPNEW and BD_NEW in CPNEW and PRIO_NEW in CPNEW and RUN130C in CPNEW
assert CPNEW.index(RUN130C) < CPNEW.index(L129A), "the run-130 sentence must stand before the run-129 sentence"
assert f"automation_check.py` ở đầu lượt {NEXT}" in CPNEW and SAU61 in CPNEW
assert f"Lần review 8 kế (lần thứ 16) ở đầu lượt 131" in CPNEW and f"lần rà 32 kế (lần thứ tư) ở đầu lượt 131" in CPNEW
assert sum(r.count("lượt thứ tám liên tiếp") for r in c.rows) == 0, "an old ordinal of the eighth consecutive active run remains"
ORDROWS = [r.startswith("| Lượt trước |") or r.startswith("| Lịch |") or r.startswith("**Checkpoint cho lượt kế") for r in c.rows if r.count("lượt thứ chín liên tiếp")]
assert sum(r.count("lượt thứ chín liên tiếp") for r in c.rows) == 3 and all(ORDROWS), sum(r.count("lượt thứ chín liên tiếp") for r in c.rows)
allled = "\n".join(c.rows)
for gone in ("`AD-59` đang làm", "lượt 130 mở `AD-61`", "Không còn hạng mục IN_PROGRESS"):
    assert gone not in allled, gone
# «việc hiện tại là AD-61» of the M3 paragraph (ledger line 262) and of the «Giai đoạn» row (line 379) STAYS (main session, finding F11):
# the item is in progress, so the sentence is still true; assert it positively instead of rewriting those rows.
assert sum(r.count("việc hiện tại là AD-61") for r in c.rows) == 2, sum(r.count("việc hiện tại là AD-61") for r in c.rows)

# --- the archive: the journal row, one decision, three sources -------------------------------------------------------------------------
JHEAD = "| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"


def cells(line):
    return len(line.strip()[1:-1].split("|"))


def bad_rows():
    out = []
    for header in (JHEAD, "| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |", "| Bộ test | Kết quả |"):
        i_ = next(n for n, line in enumerate(c.arows) if line.startswith(header))
        for line in c.arows[i_ + 2:]:
            if not line.startswith("|"):
                break
            if cells(line) != cells(header):
                out.append((header[:12], line[:60]))
    return out


BAD0 = bad_rows()
c.fact(malformed_before=[(h, ln) for h, ln in BAD0])
print("the malformed archive rows before this run (kept as committed; the archive only gains lines):")
for h_, ln in BAD0:
    print("  ", h_, "|", ln[:70])
JROW = (f"| {LOCKDAY}, {LOCK} đến {AT} | {ITEM} | Mở hạng mục bằng phiếu 15 trường ở mục 8 trước khi viết mã, dòng hạng mục sang IN_PROGRESS; "
        f"không đổi mã, không chạy test (không tệp nào dưới `app/`, `migrations/`, `tests/` thay đổi, nên bộ mặc định không có gì để chạy lại "
        f"theo mục 5: «{RULEW}»); sàn giữ số đo trên cây `{FM.group(3)}` ({FLOOR[0]} thu thập, {FLOOR[1]} đạt, {FLOOR[2]} bỏ qua, {FLOOR[3]} "
        f"subtest). Nghiên cứu đọc bằng lệnh: threat model `docs/AMC-THREAT-MODEL-STAGE3.md` (T-03 dòng 139, T-06 dòng 142), ma trận "
        f"`docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md` (các dòng ma trận 3 và 8 — dòng 13 và 19 của tệp —, phần «Dòng thêm bởi AD-19», upkeep dòng 254), ba trigger của bốn module "
        f"(`sow_pointer` dòng 59-64; `influence_item_step` dòng 114-129; `support_incident_transition` dòng 64-100, giờ ghi đè ở dòng 86 và 91), "
        f"`tests/test_error_response_hygiene.py` (ROUTES chỉ khách, nhãn hiệu, chiến dịch; 0 route của bốn module), quét `tests/` với bốn mẫu "
        f"(`ignore previous`, `bỏ qua người vận hành`, `<script`, `innerHTML`) cho 0 tệp, bốn script trang của bốn module dùng `textContent` "
        f"và không có `innerHTML`. "
        f"{words(NDEC).capitalize()} quyết định thiết kế ở lưu trữ phần B: chia `AD-61` thành năm phần, mỗi phần gọn trong một lượt, theo thứ tự SQL thô (con trỏ bản, "
        f"giờ do cơ sở dữ liệu đặt) rồi audit giữa hai tenant rồi thân phản hồi lỗi rồi văn bản lệnh hoặc thẻ HTML rồi quét dòng 3 (cuối, độ "
        f"rộng chờ G-9). {words(NSRC).capitalize()} nguồn ở phần C. {READ_TEXT.strip()}. "
        f"Ứng dụng báo lịch `enabled` {EN}, `{STATUS}` ở đầu lượt, lượt thứ {words(ORD_AFTER)} liên tiếp báo hoạt động trở lại; lấy khóa lúc "
        f"{LOCK} ({GAP} phút sau khi lượt {values[0]} nhả khóa lúc {PREV_RELEASE}). | commit sổ của lượt này | "
        f"`$W/evidence/AD-61/closing-facts-130.json`, `guard-130.log`, `spotcheck-130.txt`; `$W/logs/{PREFIX}-*` (không kể tệp chứa token) "
        f"| Lượt {NEXT}: review quản trị lần thứ {NEXT_REVIEW_NO} và lần rà 32 lần thứ {VIET_ORD[NEXT_SCAN_NO]}, rồi phần một của `AD-61` theo phiếu |")
c.journal(JROW)  # asserts six cells itself; every number of the row is a registered fact (no trusted shortcut: main session finding F12)
assert bad_rows() == BAD0, bad_rows()  # the census is unchanged: my rows are well-formed and no old row was touched
c.fact(decisions_before=DBEFORE, decisions_after=DBEFORE)
c.decision(DECISION_ROW)
for source_row in reversed(SOURCE_ROWS):
    c.source(source_row)  # reversed: each insert lands on top, so the authored order stands at the top (as run 115 did)

# --- facts, guard, write --------------------------------------------------------------------------------------------------------------
assert sum(r.count("lượt 130 mở `AD-61`") for r in c.rows) == 0, "the stale plan sentence of run 129 remains"
FACTS = {"run": RUN, "label": PREFIX, "item": ITEM, "kind": "records-only opening: item opened by its 15-field sheet in section 8 before any code; one design decision in archive part B; three sources in part C; no code, no test run, no model call, no fingerprint append",
         "head": PREV, "prev": PREV, "lock": LOCKFULL.group(0), "lock_day": LOCKDAY, "at": AT, "day": DAY, "gap": GAP, "prev_release": PREV_RELEASE,
         "calls": CALLS["calls"], "app": APPF["app"], "counters_before": values, "counters_after": NEW_COUNTERS, "tally_delta": TALLY_DELTA,
         "items": {"total": len(items_after), "done": DONE, "tally": dict(tally)}, "floor": FLOOR, "floor_tree": FM.group(3), "pg": PG["pg"],
         "fingerprint": {"fp": FP12, "full": FPFULL, "count": FPCOUNT, "no_append": True},
         "sheet": {"field10": FIELD_WIDTHS[0], "field11": FIELD_WIDTHS[1], "chars": SHEET_CHARS["sheet_chars"]}, "decisions": NDEC, "sources": NSRC,
         "decisions_ad59_rows": DBEFORE, "reader": {"lines": READ["read_lines"], "tokens": READ["reader_tokens"], "requests": READ["reader_requests"], "tools": READ["reader_tools"]},
         "carried": CARRIED_COUNTS["vk_carry"], "blocker_bad": BBODY.count(BCOLS - 1), "wording_streak": WSTREAK,
         "caps": [700, 500], "ordinal_after": ORD_AFTER, "next_review_no": NEXT_REVIEW_NO, "next_scan_no": NEXT_SCAN_NO,
         "dunning_run_line": DUNLINE,
         "clock_rows": CLOCKROWS, "static": STATIC, "tests_with_instruction_text": BADTEXT, "cites": sorted(CITES),
         "next_run": NEXT, "next_r32": NEXT_R32, "lesson": "không bài học"}
print("GUARD", RUN, NEW_COUNTERS[1], NEW_COUNTERS[2], NEW_COUNTERS[3], NEW_COUNTERS[4], NEW_COUNTERS[5], len(items_after), DONE)
print(FACTS)
if not DRY:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "closing-facts-130.json").write_text(json.dumps(FACTS, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8", newline="\n")
    print("closing-facts written")
print(c.write())

"""Run 132 (main session): builds the Vietnamese texts file of run 132 (tmp/r132-texts.json) from the texts written here, in the
placeholder grammar of the filler r132_texts_fill.py ({c.NAME} = a key of the closing facts; {AT} {DAY} {START} = the clock and
the lock copy). Six keys: journal, checkpoint_notes, story_tail (the ITEM shape) and their _noitem twins (the NO-ITEM shape).
Checks before anything is written: no marker, no double space, no line break, no pipe; every digit outside backticks and
outside a placeholder matches a shape the filler accepts (run_close.SHAPES plus the identifier shapes of the filler); every
{c.NAME} is a key the closing facts of run 132 have (r132.py writes them: the list below is the contract of the two tools).
The story tail is written here BEFORE the lock; when the reader of this run reports a repair or a new finding, the main
session rewrites this tail (and adds the counted repair to r132.py) before the lock.
Usage: r132m_texts_make.py <tmp dir> check|write      (write refuses to overwrite)"""
import json
import re
import sys
from pathlib import Path

T = Path(sys.argv[1])
MODE = sys.argv[2] if len(sys.argv) > 2 else "check"
sys.path.insert(0, str(T))
import run_close  # noqa: E402  (SHAPES of the lint)

SHAPES = run_close.SHAPES + [r"\b(?:SAA|AGY|MKT|WF|XD|SOW)-\d+\b", r"\bG-\d+\b", r"lần thứ \d+", r"[Rr]à \d+", r"`[A-Za-z_./\\-]*\d+[A-Za-z_./\\-]*`"]
PLACE = re.compile(r"\{c\.([A-Za-z_][A-Za-z0-9_]*)\}|\{(AT|DAY|START)\}")
BACKTICK = re.compile(r"`[^`]*`")
CONTRACT = {"this_run", "next_run", "prev_run", "enabled", "active_streak", "gap_before", "prev_release", "clone_dirs_tmp", "lines_read", "reader_tokens",
            "reader_tool_uses", "fingerprint_no", "agents_count", "next_review_run", "next_r32", "old_floor", "old_head", "item_commit", "item_files",
            "new_tests", "new_functions", "matrix_rows", "kills", "mutants", "mutants_policy", "mutants_route", "controls", "sqlite_passed", "sqlite_skipped",
            "sqlite_seconds", "lab_passed", "lab_seconds", "floor_collected", "floor_passed", "floor_skipped", "floor_failed", "floor_subtests",
            "floor_delta", "floor_delta_passed", "floor_delta_skipped",
            # what the read of this run found (both shapes): the closing reads these numbers from the ledger of the commit before this run
            "ad59_closed_run", "pg_rerun_run", "pg_rerun_from", "pg_rerun_to", "pg_rerun_day", "pg_rerun_tree",
            "hold_total", "hold_progressive", "hold_idle_run", "hold_idle_minutes", "hold_gap"}
ITEM_ONLY = {"item_commit", "item_files", "new_tests", "new_functions", "matrix_rows", "kills", "mutants", "mutants_policy", "mutants_route", "controls",
             "sqlite_passed", "sqlite_skipped", "sqlite_seconds", "lab_passed", "lab_seconds", "floor_collected", "floor_passed", "floor_skipped", "floor_failed",
             "floor_subtests", "floor_delta", "floor_delta_passed", "floor_delta_skipped"}

NO_REVIEW = ("Không có review ở đầu lượt này: review quản trị lần thứ 16 và lần rà 32 lần thứ tư đã viết ở đầu lượt trước, "
             "lần thứ 17 và lần rà 32 lần thứ năm mở ở đầu lượt {c.next_review_run} và {c.next_r32}.")
READ = "Sổ đọc trọn bởi một tác tử chỉ đọc trước khi lấy khóa ({c.lines_read} dòng; {c.reader_tokens} token, {c.reader_tool_uses} lần dùng công cụ)."
APP = ("Ứng dụng báo lịch `enabled` {c.enabled}, `active` ở đầu lượt, lượt thứ {c.active_streak} liên tiếp báo hoạt động trở lại; "
       "lấy khóa lúc {START} ({c.gap_before} phút sau khi lượt {c.prev_run} nhả khóa lúc {c.prev_release}), sau mốc đặt lại hạn mức dùng của nhà cung cấp mô hình. "
       "Không gọi mô hình.")
WHERE = "phép thử đứng trong tệp của module đầu, không mở tệp riêng, vì phép thử đọc ma trận của AD-19 chỉ nhận bốn tệp module"
# the read of this run found three stale sentences (repaired by the closing r132.py in «Việc kế» and in two risk rows of section 11) and one unexplained
# difference of two minutes in a committed review block (recorded only); the numbers of the sentences come from the facts the closing reads from the ledger
FIXNOTE = "Ba câu lỗi thời (ở «Việc kế» và ở hai dòng rủi ro của mục 11) sửa theo bản đọc trọn sổ, ghi ở dòng «Lượt trước». "
STORY_FIX = (
    "Sửa trong lượt này nhờ bản đọc trọn sổ (mỗi chỗ một lệnh, dòng cũ in trước khi thay): ba câu lỗi thời — câu «`AD-61` xếp sau nhóm đó trừ khi chủ dự án đổi» "
    "ở cuối «Việc kế» (hạng mục đang làm; đề xuất G-10 vẫn chờ chủ dự án); ô trạng thái của dòng rủi ro SAA-05 ở mục 11 còn nói AD-59 «còn mở» dù cùng dòng đã ghi "
    "lần đóng ở lượt {c.ad59_closed_run}; câu «bộ PostgreSQL đầy đủ chưa chạy lại trên lab mới» của dòng rủi ro Docker ở mục 11 (bộ đầy đủ đã chạy lại ở lượt {c.pg_rerun_run}). "
    "Mới báo ở lượt này, chưa sửa: ở một khối review của mục 9, hiệu của hai tổng phút giữ khóa ({c.hold_total} trừ {c.hold_progressive}) lệch {c.hold_gap} phút khỏi số phút ghi cho "
    f"lượt {{c.hold_idle_run}} — chưa giải thích, chưa đối chiếu với log, dòng đã commit; bản đọc nêu lại các mục đã có ở «Chỉ báo, chưa sửa» "
    "và xác nhận các ràng buộc còn nguyên hiệu lực (điều kiện dừng, chưa đẩy lên GitHub, tài liệu được bảo vệ, phạm vi AD-61 của lượt này).")

TEXTS = {
    "journal": (
        "Phần hai của `AD-61` có phép thử ở `{c.item_commit}` (thêm vào tệp có sẵn `tests/test_support_desk.py`, {c.new_functions} hàm phép thử mới): "
        "sự kiện audit của một tenant không lộ sang tenant khác — hàm thứ nhất gọi route liệt kê của từng tenant với chủ của tenant đó và khẳng định mọi dòng "
        "thuộc tenant vừa đọc, không dòng nào mang định danh hay đối tượng của tenant kia, trong khi liệt kê của mỗi chủ còn đủ bốn sự kiện của bốn module "
        "(hỗ trợ sự cố, thương mại, thanh toán, PR & Influence); hàm thứ hai chạy trên PostgreSQL lab: với vai chủ của tenant kia, SELECT thô đếm sự kiện audit "
        "của tenant này bằng không, đối chứng trong cùng phép thử: chính vai đó đếm được sự kiện của tenant mình, và chủ của tenant này đếm được sự kiện của "
        "tenant này (route lọc theo tenant và chính sách dòng `audit_read` là hai lớp giữ tách biệt). "
        "Đỏ trên bản sao giảm nhẹ của lab (`q132_mutate.py`): chính sách dòng `audit_read` nhận mọi dòng thì chủ của tenant kia đọc được sự kiện của tenant này; "
        "chính sách bị bỏ thì chỉ phép đối chứng bắt được (chủ của tenant không còn đọc được sự kiện của chính mình); route liệt kê bỏ bộ lọc theo tenant "
        "(đổi trong bộ nhớ bằng `r132mut.py`) bị bắt ở nhánh SQLite, còn ở nhánh lab chính sách dòng vẫn giấu dòng nên đột biến này sống ở nhánh đó "
        "(ghi để đối chiếu, không kể vào số bị bắt): {c.kills} trên {c.mutants} đột biến bị bắt ({c.mutants_policy} của chính sách dòng, {c.mutants_route} của route), "
        "{c.controls} đối chứng xanh, không còn bản sao nháp nào, cây giữ nguyên. "
        "Mục tiêu SQLite {c.sqlite_passed} đạt {c.sqlite_skipped} bỏ qua ({c.sqlite_seconds} s), PostgreSQL lab {c.lab_passed} đạt ({c.lab_seconds} s); ruff đạt; "
        "không fingerprint mới — chỉ tệp phép thử đổi (ngoài phạm vi fingerprint), fingerprint runtime giữ `8102935b98cf` số {c.fingerprint_no}; không migrate; "
        "{c.matrix_rows} dòng ma trận (nhãn `8 (T-06, phần hai)` ở cột «Dòng yêu cầu»; " + WHERE + "). "
        "Bộ mặc định trên cây sạch `{c.item_commit}`: {c.floor_collected} thu thập ({c.floor_passed} đạt, {c.floor_skipped} bỏ qua, {c.floor_failed} lỗi, "
        "{c.floor_subtests} subtest), sàn mới — các phép thử mới thêm {c.floor_delta} phép thử thu thập ({c.floor_delta_passed} đạt, {c.floor_delta_skipped} bỏ qua): "
        "mỗi phép thử có một mục PostgreSQL lab bỏ qua khi `AMC_TEST_PG` không đặt. " + NO_REVIEW + " "
        "Phép thử, phép đo đột biến và công cụ chốt do phiên chính viết và chứng minh trên bản sao nháp trước khi lấy khóa "
        "(không có tác tử phép thử hay tác tử công cụ chốt nào trong lượt này). " + FIXNOTE + READ + " " + APP),
    "journal_noitem": (
        "Phần hai của `AD-61` (phép thử cho sự kiện audit của một tenant không lộ sang tenant khác) chưa vào repo trong lượt này: lý do ghi ở trường 15 của phiếu; "
        "phần hai chuyển sang lượt {c.next_run}. Không đổi mã, không chạy test, không fingerprint mới, không migrate; các dòng sàn giữ nguyên. "
        + NO_REVIEW + " " + FIXNOTE + READ + " " + APP),
    "checkpoint_notes": (
        "Lượt {c.this_run} thêm phép thử của phần hai `AD-61` ở `{c.item_commit}` (trong tệp có sẵn `tests/test_support_desk.py`: {c.new_functions} hàm phép thử "
        "cho sự kiện audit của một tenant không lộ sang tenant khác ở route liệt kê và ở SELECT thô với chính sách dòng `audit_read`; "
        "{c.kills} trên {c.mutants} đột biến bị bắt, {c.controls} đối chứng xanh; {c.matrix_rows} dòng ma trận; sàn {c.floor_collected} thu thập "
        "({c.floor_passed} đạt, {c.floor_skipped} bỏ qua, {c.floor_subtests} subtest); không fingerprint mới, không migrate; không review ở đầu lượt)."),
    "checkpoint_notes_noitem": (
        "Lượt {c.this_run} không thêm được phép thử nào của phần hai `AD-61` (lý do ở trường 15 của phiếu), chuyển sang lượt {c.next_run}; "
        "không đổi mã, không chạy test; không review ở đầu lượt."),
    "story_tail": STORY_FIX,
    "story_tail_noitem": STORY_FIX,
}
problems = []
for name, t in TEXTS.items():
    if "@@" in t:
        problems.append((name, "a marker is left"))
    if "  " in t:
        problems.append((name, "double space"))
    if "\n" in t:
        problems.append((name, "a line break"))
    if name.startswith(("journal", "checkpoint_notes", "story_tail")) and "|" in t:
        problems.append((name, "a pipe in a single-cell text"))
    if not t.rstrip().endswith("."):
        problems.append((name, "does not end with a full stop"))
    glued = re.search(r"[.)](?=[A-ZĐÀ-Ỹ])", t)  # a sentence glued to the next one without a space (the lint of the closing does not see a «).Ứng»)
    if glued:
        problems.append((name, "two sentences glued: …" + t[max(0, glued.start() - 30):glued.end() + 20] + "…"))
    outside = BACKTICK.sub("`»`", PLACE.sub("{}", t))
    for m in run_close.NUMBER.finditer(outside):
        around = outside[max(0, m.start() - 24):m.end() + 12]
        if not any(re.search(shape, around) for shape in SHAPES):
            problems.append((name, "digit outside backticks and shapes: …" + around + "…"))
    for m in PLACE.finditer(t):
        if m.group(1) and m.group(1) not in CONTRACT:
            problems.append((name, "placeholder outside the contract of r132.py: " + m.group(0)))
        if m.group(1) and m.group(1) in ITEM_ONLY and name.endswith("_noitem"):
            problems.append((name, "an item-only placeholder in a no-item text: " + m.group(0)))
# a placeholder inside backticks (`{c.item_commit}`) is the model of run 131: the filler replaces it and the digit rule skips code spans
for name, why in problems:
    print(f"PROBLEM in {name}: {why}")
if MODE == "check":
    print(f"RESULT: {len(problems)} problem(s); nothing written")
    for name, t in TEXTS.items():
        print(f"--- {name} ({len(t)} chars, {len(PLACE.findall(t))} placeholders)")
        print(t)
    raise SystemExit(1 if problems else 0)
if MODE == "write":
    assert not problems, problems
    target = T / "r132-texts.json"
    assert not target.exists(), f"{target} exists: remove it by hand after re-reading what changed"
    target.write_text(json.dumps(TEXTS, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"written {target} ({target.stat().st_size} bytes)")
    raise SystemExit(0)
raise SystemExit("unknown mode")

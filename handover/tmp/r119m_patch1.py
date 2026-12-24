"""Run 119: the patches of the main session to the records agent's r119.py (applied in place, each anchor must stand exactly
once). The findings behind the FIXES block were printed from the ledger of the real repository by r119m_fixes_probe.py.
Usage: r119m_patch1.py <path to r119.py>"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:100])
    s = s.replace(old, new)


# --- A. the item files: migrations/apply.py is part of the item (the publisher registers 003 there); the count follows the list
rep(r'''               "migrations/billing/003_balance.sql", "migrations/billing_contract.py", "tests/test_billing.py",
               "tests/test_billing_balance.py", "tests/test_body_identifier_inventory.py"]  # copied from the code clone (tmp/r119-item-files.txt)
LOCKREC = "migrations/registry-runtime.lock.json"  # produced by the append itself, never copied
FILES = sorted(ITEM_COPIED + [LOCKREC])
UNCOMMITTED = 11  # the tree part FP tested on: the item files plus the lock record the append wrote
''', r'''               "migrations/apply.py", "migrations/billing/003_balance.sql", "migrations/billing_contract.py", "tests/test_billing.py",
               "tests/test_billing_balance.py", "tests/test_body_identifier_inventory.py"]  # copied from the code clone (tmp/r119-item-files.txt)
# migrations/apply.py is part of the item: the publisher registers 003_balance.sql there and it lies inside the fingerprint
# scope. The design brief had omitted it; the main session added the registration on the clone before the lab rehearsal.
LOCKREC = "migrations/registry-runtime.lock.json"  # produced by the append itself, never copied
FILES = sorted(ITEM_COPIED + [LOCKREC])
UNCOMMITTED = len(FILES)  # the tree part FP tested on: the 11 item files plus the lock record the append wrote
''')

# --- C. FIXES: the counted repairs of this run's full read of the ledger
rep(r'''FIXES = []  # counted repairs of this run's read of the ledger; printed and written to the facts
READNOTE = ""
if FIXES:
''', r'''# Every number of a repair is counted here by command, from the rows the closing has not touched yet.
VK0 = c.rows[c._line("| Việc kế |")]
CP0 = c.rows[c._line("**Checkpoint cho lượt kế")]
HD0 = c.rows[c._line("| Hạng mục đang làm |")]
N117 = c.fact(r117_before=VK0.count("`$W/tmp/r117.py` cho lượt vẽ trang"))["r117_before"]
N116 = c.fact(r116_before=VK0.count("`$W/tmp/r116.py` cho lượt viết mã"))["r116_before"]
N78 = c.fact(r78_before=CP0.count("r78.py"))["r78_before"]
assert (N117, N116, N78) == (2, 2, 2), (N117, N116, N78)


def clock_of_commit(short, subject_start):
    assert git(repo, "log", "-1", "--format=%s", short).startswith(subject_start), short
    return git(repo, "show", "-s", "--format=%ci", short).strip()[11:16]


T116 = c.fact(sheet116=clock_of_commit("c42ed19", "AD-59 run 116 sheet:"))["sheet116"]
T117 = c.fact(sheet117=clock_of_commit("5f73371", "AD-59 run 117 sheet:"))["sheet117"]
R116 = c.fact(records116=clock_of_commit("a41a73b", "AD-59 run 116 records:"))["records116"]
assert (T116, T117, R116) == ("00:13", "01:30", "00:30"), (T116, T117, R116)
HDOLD = re.search(r"trường 8 ở lượt (\d\d:\d\d) ngày 16/12/2026 \(hai đường tỷ lệ thuế\) và trường 8, trường 11 ở lượt (\d\d:\d\d) ngày 16/12/2026 \(trang phần một\)", HD0)
assert HDOLD and (HDOLD.group(1), HDOLD.group(2)) == (R116, T117), HDOLD and HDOLD.groups()
FIXES = [  # counted repairs of this run's full read of the ledger; printed and written to the facts
    f"«Việc kế»: câu mẫu của `r117.py` và câu mẫu của `r116.py` mỗi câu đứng hai lần (đếm bằng lệnh: {N117} và {N116}), một lần ở danh sách mẫu chung "
    f"và một lần trong câu kế hoạch của `AD-59`; câu kế hoạch mới của lượt này chỉ gọi mẫu của hạng mục này (`r119.py`, `r118.py`), mỗi câu mẫu còn lại một lần",
    f"checkpoint: `r78.py` đứng hai lần (đếm bằng lệnh: {N78}), trong danh sách «Bắt đầu bằng» và trong danh sách mẫu; danh sách «Bắt đầu bằng» mới bỏ mục đó, còn lại một lần",
    f"«Hạng mục đang làm»: giờ của commit bổ sung phiếu ở lượt 116 ghi {R116} (đó là giờ ghi sổ của lượt 116, commit `a41a73b`) trong khi Git ghi commit phiếu `c42ed19` lúc {T116} "
    f"và trường 8 của phiếu cũng ghi {T116}; dòng mới ghi {T116} và giữ {T117} của lượt 117 (commit phiếu `5f73371`)",
]
READNOTE = ("Sổ đọc trọn bởi một tác tử chỉ đọc; ba lỗi đếm được đã sửa ở lượt này: " + "; ".join(FIXES)
            + "; chỉ báo, chưa sửa: dòng «Lượt trước» ghi ngày hai kiểu trong cùng một dòng (ngày ISO ở phần đầu «Lượt định kỳ», ngày tháng-năm trong các câu), "
              "lượt này giữ nguyên phần đầu vì lượt kế đọc nó bằng mẫu cố định")
if FIXES:
''')

# --- D. the time of the fingerprint record: the clock of the append log, not the committer date of the item commit
rep(r'''# the time of the record is read from the committer date (%ci) of the item commit, which carries the lock file (never from a typed hand)
ITEM_STAMP = git(repo, "show", "-s", "--format=%ci", CODEFULL).strip()
APPEND = c.fact(appended=ITEM_STAMP[11:16])["appended"]
APPEND_DAY = datetime.strptime(ITEM_STAMP[8:10] + "/" + ITEM_STAMP[5:7] + "/" + ITEM_STAMP[0:4], "%d/%m/%Y").strftime("%d/%m/%Y")
''', r'''# the time of the record is the modification time of the append log of this run (the moment the append wrote its last line),
# read from the clock of the file system; the committer date of the item commit lies minutes later, after the two test arms
APPDT = datetime.fromtimestamp((W / "logs" / f"{PREFIX}-fp-append.out").stat().st_mtime)
APPEND = c.fact(appended=APPDT.strftime("%H:%M"))["appended"]
APPEND_DAY = c.fact(append_day=APPDT.strftime("%d/%m/%Y"))["append_day"]
''')

# --- F. the lab already ran 003_balance.sql before the lock (the rehearsal on the clone): said in the records, read from files
rep(r'''assert "Migrations and releases are current." in c.log(f"{PREFIX}-lab-migrate.log"), "the lab is migrated after the fingerprint"
''', r'''assert "Migrations and releases are current." in c.log(f"{PREFIX}-lab-migrate.log"), "the lab is migrated after the fingerprint"
# The lab of this workspace already ran 003_balance.sql BEFORE the lock: the rehearsal of this run applied it from the clone
# (the clone's own lock record had received the fingerprint of the same runtime tree first). The migrate of the lock phase
# therefore ended «current» and applied nothing more. Both facts are read from files, never typed.
REHLOG = W / "tmp" / "r119-w0" / "logs" / "AD-59e-rehearsal-2-lab-migrate.out"
REHDT = datetime.fromtimestamp(REHLOG.stat().st_mtime) if REHLOG.exists() else None
VERLOG = W / "logs" / f"{PREFIX}-labver-after-migrate.out"
LABVER = c.log(VERLOG.name).strip().splitlines()[-1] if VERLOG.exists() else None
assert LABVER is None or LABVER.endswith("[1, 2, 3]"), LABVER
MIGRATED = ((f"migration `003_balance.sql` áp lên lab lần đầu ở lượt tập dượt trước khóa ({REHDT.strftime('%H:%M')} ngày {REHDT.strftime('%d/%m/%Y')}, trên bản sao có bản ghi khóa riêng), "
             f"nên lệnh migrate dưới khóa thấy hiện hành và không áp gì thêm; lab trả `{LABVER}`")
            if REHDT is not None else "migration `003_balance.sql` đã áp lên lab ở lượt tập dượt trước khóa trên bản sao, nên lệnh migrate dưới khóa thấy hiện hành")
c.fact(rehearsal_migrate=(REHDT.strftime("%H:%M") if REHDT else None), labver=LABVER)
''')
rep('''f"Mục tiêu SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua ({SV['seconds'].replace('.', ',')} s), PostgreSQL lab {LV['passed']} đạt ({LV['seconds'].replace('.', ',')} s); ruff đạt; fingerprint runtime `{FP}` ghi trước khi migrate lab ({FPCOUNT} trong tệp khóa), dòng thanh toán lên mức 3. "''',
    '''f"Mục tiêu SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua ({SV['seconds'].replace('.', ',')} s), PostgreSQL lab {LV['passed']} đạt ({LV['seconds'].replace('.', ',')} s); ruff đạt; fingerprint runtime `{FP}` ghi trước khi migrate lab ({FPCOUNT} trong tệp khóa); {MIGRATED}. "''')
rep('''f"mục tiêu SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt; ruff đạt; fingerprint runtime `{FP}` ({FPCOUNT} trong tệp khóa) rồi migrate lab (dòng thanh toán lên mức 3). "''',
    '''f"mục tiêu SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt; ruff đạt; fingerprint runtime `{FP}` ({FPCOUNT} trong tệp khóa) rồi lệnh migrate lab ({MIGRATED}). "''')
rep('''f"fingerprint runtime `{FP}` ghi lúc {APPEND} trước khi migrate lab; migrate kết thúc «Migrations and releases are current.» và dòng thanh toán lên mức 3 |")''',
    '''f"fingerprint runtime `{FP}` ghi lúc {APPEND} trước khi migrate lab; migrate kết thúc «Migrations and releases are current.»; {MIGRATED} |")''')

# --- G. the decision row: the rule found in review and its known limit
rep('''tín dụng là sổ chỉ thêm của một tenant với luật thứ tự (`use` chỉ nhận khi mọi hóa đơn mở có số nhỏ hơn đã được tín dụng đủ và tổng tín dụng của hóa đơn không vượt số tiền của hóa đơn; số dư không bao giờ âm; "
    f"cùng khóa cùng nội dung không ghi lần hai) |''',
    '''tín dụng là sổ chỉ thêm của một tenant với luật thứ tự (`use` chỉ nhận khi mọi hóa đơn mở có số nhỏ hơn đã được tín dụng đủ và tổng tín dụng của hóa đơn không vượt số tiền của hóa đơn; số dư không bao giờ âm; "
    f"cùng khóa cùng nội dung không ghi lần hai; hóa đơn đã dùng tín dụng không vô hiệu được, 409 ở đường `void_invoice` trước mọi lần ghi: luật thêm khi duyệt thiết kế, vì vô hiệu hóa đơn đã trả bằng tín dụng làm mất tín dụng của tenant) |''')
rep('''f"người xem trước đọc kết quả là số sẽ phải trả (note của đáp án nói rõ đây chỉ là phép tính và gói mới có hiệu lực từ kỳ kế tiếp) | Vòng tự động (quyết định kỹ thuật, đảo ngược được) |")''',
    '''f"người xem trước đọc kết quả là số sẽ phải trả (note của đáp án nói rõ đây chỉ là phép tính và gói mới có hiệu lực từ kỳ kế tiếp); "
    f"luật «hóa đơn đã dùng tín dụng không vô hiệu được» nằm ở đường và không khóa dòng: trên PostgreSQL một `use` và một `void` của cùng hóa đơn chạy cùng lúc có thể cùng qua; luật ở mức cơ sở dữ liệu thuộc phần ba | "
    f"Vòng tự động (quyết định kỹ thuật, đảo ngược được) |")''')

# --- E. the agents: a failed agent is reported by its status (no totals exist), never skipped
rep(r'''def agent(name):
    path = W / "tmp" / name
    if not path.exists():
        return None
    meta = json.loads(path.read_text(encoding="utf-8"))
    assert meta["status"] == "completed", (name, meta["status"])
    return c.fact(**{name.split("-")[1] + "_tokens": meta["totalTokens"], name.split("-")[1] + "_tools": meta["totalToolUseCount"]})
''', r'''FAILED = {}  # the agents of this run whose usage file reports another status than completed: named with status and error class


def agent(name):
    path = W / "tmp" / name
    if not path.exists():
        return None
    meta = json.loads(path.read_text(encoding="utf-8"))
    if meta.get("status") != "completed" or meta.get("totalTokens") is None:
        assert meta.get("status") and meta.get("error"), (name, meta.get("status"))  # a failed agent is reported, never hidden
        kind = "usage limit of the model account" if "Usage limit reached" in meta["error"] else "another error"
        key = name.split("-")[1]
        FAILED[key] = c.fact(**{key + "_status": meta["status"], key + "_error": kind})[key + "_status"] + " (" + kind + ")"
        return None
    return c.fact(**{name.split("-")[1] + "_tokens": meta["totalTokens"], name.split("-")[1] + "_tools": meta["totalToolUseCount"]})
''')
rep(r'''else:
    AGENTS_TEXT += "mã phần hai của lượt này do một tác tử viết trên bản sao, không phải trong repo thật (tệp sử dụng của nó chưa có lúc ghi sổ); "
''', r'''elif "code" in FAILED:
    AGENTS_TEXT += (f"mã phần hai do một tác tử viết trên bản sao, không phải trong repo thật, rồi tác tử dừng giữa chừng (tệp sử dụng ghi `{FAILED['code']}`, "
                    "không có tổng token nên chi phí của nó không báo được); phiên chính kiểm mã từng tệp, bổ sung phần đăng ký migration `003` trong `migrations/apply.py` "
                    "mà bản thiết kế bỏ sót, chạy phép thử trên SQLite và tập dượt nhánh lab trên bản sao trước khi lấy khóa; ")
else:
    AGENTS_TEXT += "mã phần hai của lượt này do một tác tử viết trên bản sao, không phải trong repo thật (tệp sử dụng của nó chưa có lúc ghi sổ); "
''')
rep(r'''"agents": {"reader": READER, "code": CODER, "records": RECORDER, "wrapped_lines": READ_LINES},''',
    r'''"agents": {"reader": READER, "code": CODER, "records": RECORDER, "wrapped_lines": READ_LINES, "failed": FAILED},''')

# --- H. «Việc kế»: the new plan sentence names the templates of this item only (the r117 and r116 sentences stand once, in the general list)
rep(r'''f"mẫu `$W/tmp/r119.py` cho lượt viết mã của một phần đã mở kèm bổ sung phiếu trước mã, migration và phiên bản mới, "
                          f"`$W/tmp/r118.py` cho lượt phép thử và đột biến của một phần đã mở, "
                          f"`$W/tmp/r117.py` cho lượt vẽ trang của một phần đã mở kèm một đáp án mới của API hiện có (mục mới của trang, sàn không đổi số, một fingerprint mới), "
                          f"`$W/tmp/r116.py` cho lượt viết mã của một phần đã mở kèm migration và phiên bản mới);")
''', r'''f"mẫu `$W/tmp/r119.py` cho lượt viết mã của một phần đã mở kèm bổ sung phiếu trước mã, migration và phiên bản mới và `$W/tmp/r118.py` cho lượt phép thử và đột biến của một phần đã mở; "
                          "các mẫu khác của dòng này đứng ở danh sách mẫu chung, mỗi mẫu một câu);")
VKNEW = c.rows[c._line(VK)]
assert VKNEW.count("`$W/tmp/r117.py` cho lượt vẽ trang") == 1 and VKNEW.count("`$W/tmp/r116.py` cho lượt viết mã") == 1, "the two template sentences stand once each"
''')

# --- J. «Hạng mục đang làm»: the sheet times read from Git (the committer dates of the two sheet commits)
rep(r'''f"Phiếu bổ sung trước mã: trường 8 ở lượt 00:30 ngày 16/12/2026 (hai đường tỷ lệ thuế), trường 8, trường 11 ở lượt 01:30 ngày 16/12/2026 (trang phần một) và trường 8, trường 9, trường 11 ở lượt {SHEET_AT} ngày {SHEET_DAY} (phần hai). "''',
    r'''f"Phiếu bổ sung trước mã: trường 8 ở lượt {T116} ngày 16/12/2026 (hai đường tỷ lệ thuế; commit phiếu `c42ed19`), trường 8, trường 11 ở lượt {T117} ngày 16/12/2026 (trang phần một; commit phiếu `5f73371`) "
    f"và trường 8, trường 9, trường 11 ở lượt {SHEET_AT} ngày {SHEET_DAY} (phần hai; commit phiếu `{SHEET}`). "''')

# --- I. the checkpoint: the new «Bắt đầu bằng» list omits r78.py (it stands once, in the general list)
rep(r'''f"`$W/tmp/r118.py` (lượt phép thử và đột biến của một phần đã mở), `$W/tmp/r78.py` (lượt chỉ giao diện của một hạng mục đã mở), "
                         f"`$W/tmp/r116.py` (lượt viết mã của một phần đã mở kèm migration và phiên bản mới).")):
''', r'''f"`$W/tmp/r118.py` (lượt phép thử và đột biến của một phần đã mở), `$W/tmp/r116.py` (lượt viết mã của một phần đã mở kèm migration và phiên bản mới).")):
''')
rep(r'''    c.swap(CP, old, new)
assert f"Lần review 8 kế (lần thứ 15) ở đầu lượt 123" in c.rows[c._line(CP)]
''', r'''    c.swap(CP, old, new)
CPNEW = c.rows[c._line(CP)]
assert CPNEW.count("r78.py") == 1, "r78.py stands once in the checkpoint"
assert f"Lần review 8 kế (lần thứ 15) ở đầu lượt 123" in c.rows[c._line(CP)]
''')

# --- K. the file lists of the item name migrations/apply.py too
rep("`app/main.py`, `migrations/billing/003_balance.sql`", "`app/main.py`, `migrations/apply.py`, `migrations/billing/003_balance.sql`", count=3)
rep("({len(FILES)} tệp: mã, migration, hợp đồng, bản ghi khóa runtime, ba tệp phép thử)", "({len(FILES)} tệp: mã, migration, bộ áp migration, hợp đồng, bản ghi khóa runtime, ba tệp phép thử)")

p.write_text(s, encoding="utf-8", newline="\n")
print("patched", p.name, len(s.splitlines()), "lines")

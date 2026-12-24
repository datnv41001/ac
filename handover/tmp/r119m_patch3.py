"""Run 119: third round on r119.py (and the two lines of the spot check and the messages tool that read the same facts) —
the wording faults found by READING the whole preview of the finished-mode rehearsal (r119-reh4/preview.txt):
  1. «Lượt trước» said «Sổ đọc trọn bởi một tác tử chỉ đọc» twice (the read note and the agents text): the read note opens otherwise;
  2. the read note had no full stop before «Bộ mặc định…»;
  3. the failed code agent was named with an English status phrase: the earlier wording of the ledger is used
     («tệp sử dụng của nó ghi trạng thái … không có số token vì bị dừng giữa chừng»);
  4. the opening sentence of AD-59 in «Việc kế» carried the same wrong sheet time of run 116 as «Hạng mục đang làm»: repaired in both;
  5. the migrate clause of «Lượt trước» had parentheses inside parentheses: the clause now follows a colon.
Usage: r119m_patch3.py <W/tmp>"""
import sys
from pathlib import Path

T = Path(sys.argv[1])
MARK = T / "r119m-patch3-applied.txt"
assert not MARK.exists(), "applied once already"
MARK.write_text("applied\n", encoding="utf-8")


def patch(name, pairs):
    path = T / name
    s = path.read_text(encoding="utf-8")
    for old, new in pairs:
        assert s.count(old) == 1, (name, s.count(old), old[:90])
        s = s.replace(old, new)
    path.write_text(s, encoding="utf-8", newline="\n")
    print("patched", name, len(s.splitlines()), "lines")


patch("r119.py", [
    # 1 and 2: the read note
    ('''READNOTE = ("Sổ đọc trọn bởi một tác tử chỉ đọc; ba lỗi đếm được đã sửa ở lượt này: " + "; ".join(FIXES)''',
     '''READNOTE = ("Đọc trọn sổ ở lượt này: ba lỗi đếm được đã sửa: " + "; ".join(FIXES)'''),
    ('''              "lượt này giữ nguyên phần đầu vì lượt kế đọc nó bằng mẫu cố định")''',
     '''              "lượt này giữ nguyên phần đầu vì lượt kế đọc nó bằng mẫu cố định. ")'''),
    # 4: the same wrong time in two rows, counted
    ('''assert (N117, N116, N78) == (2, 2, 2), (N117, N116, N78)
''',
     '''assert (N117, N116, N78) == (2, 2, 2), (N117, N116, N78)
'''),
    ('''assert (T116, T117, R116) == ("00:13", "01:30", "00:30"), (T116, T117, R116)
''',
     '''assert (T116, T117, R116) == ("00:13", "01:30", "00:30"), (T116, T117, R116)
NR116 = c.fact(r116_before=HD0.count(f"trường 8 ở lượt {R116} ngày 16/12/2026") + VK0.count(f"bổ sung hai đường tỷ lệ thuế ở lượt {R116} ngày 16/12/2026"))["r116_before"]
assert NR116 == 2, NR116  # the records time of run 116 stood where the time of its sheet commit belongs, in two rows
'''),
    ('''    f"«Hạng mục đang làm»: giờ của commit bổ sung phiếu ở lượt 116 ghi {R116} (đó là giờ ghi sổ của lượt 116, commit `a41a73b`) trong khi Git ghi commit phiếu `c42ed19` lúc {T116} "
    f"và trường 8 của phiếu cũng ghi {T116}; dòng mới ghi {T116} và giữ {T117} của lượt 117 (commit phiếu `5f73371`)",
''',
     '''    f"«Hạng mục đang làm» và câu mở của `AD-59` trong «Việc kế»: giờ của commit bổ sung phiếu ở lượt 116 ghi {R116} ở {NR116} chỗ (đó là giờ ghi sổ của lượt 116, commit `a41a73b`) "
    f"trong khi Git ghi commit phiếu `c42ed19` lúc {T116} và trường 8 của phiếu cũng ghi {T116}; hai dòng mới ghi {T116}, «Hạng mục đang làm» giữ {T117} của lượt 117 (commit phiếu `5f73371`)",
'''),
    ('''c.swap(VK, OPEN59, f"`AD-59` (phần ngoài tín hiệu nghiệm thu của SAA-05) đã mở bằng phiếu ở mục 8 ở lượt 23:15 ngày 15/12/2026 (bổ sung hai đường tỷ lệ thuế ở lượt 00:30 ngày 16/12/2026, "''',
     '''c.swap(VK, OPEN59, f"`AD-59` (phần ngoài tín hiệu nghiệm thu của SAA-05) đã mở bằng phiếu ở mục 8 ở lượt 23:15 ngày 15/12/2026 (bổ sung hai đường tỷ lệ thuế ở lượt {T116} ngày 16/12/2026, "'''),
    ('''assert VKNEW.count("`$W/tmp/r117.py` cho lượt vẽ trang") == 1 and VKNEW.count("`$W/tmp/r116.py` cho lượt viết mã") == 1, "the two template sentences stand once each"
''',
     '''assert VKNEW.count("`$W/tmp/r117.py` cho lượt vẽ trang") == 1 and VKNEW.count("`$W/tmp/r116.py` cho lượt viết mã") == 1, "the two template sentences stand once each"
assert VKNEW.count("bổ sung hai đường tỷ lệ thuế ở lượt 00:30 ngày 16/12/2026") == 0 and VKNEW.count(f"bổ sung hai đường tỷ lệ thuế ở lượt {T116} ngày 16/12/2026") == 1, "the sheet time of run 116"
'''),
    # 5: the migrate clause after a colon (no parentheses inside parentheses)
    ('''f"mục tiêu SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt; ruff đạt; fingerprint runtime `{FP}` ({FPCOUNT} trong tệp khóa) rồi lệnh migrate lab ({MIGRATED}). "''',
     '''f"mục tiêu SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt; ruff đạt; fingerprint runtime `{FP}` ({FPCOUNT} trong tệp khóa) rồi lệnh migrate lab: {MIGRATED}. "'''),
    # 3: the failed agent in the wording the ledger already used for a stopped agent
    ('''FAILED = {}  # the agents of this run whose usage file reports another status than completed: named with status and error class''',
     '''FAILED, ERRKIND = {}, {}  # the agents of this run whose usage file reports another status than completed: named with status and error'''),
    ('''        kind = "usage limit of the model account" if "Usage limit reached" in meta["error"] else "another error"
        key = name.split("-")[1]
        FAILED[key] = c.fact(**{key + "_status": meta["status"], key + "_error": kind})[key + "_status"] + " (" + kind + ")"
        return None''',
     '''        kind = "hết hạn mức sử dụng của tài khoản mô hình" if "Usage limit reached" in meta["error"] else "lỗi khác"
        key = name.split("-")[1]
        FAILED[key] = c.fact(**{key + "_status": meta["status"], key + "_error": kind})[key + "_status"]
        ERRKIND[key] = kind
        return None'''),
    ('''    AGENTS_TEXT += (f"mã phần hai do một tác tử viết trên bản sao, không phải trong repo thật, rồi tác tử dừng giữa chừng (tệp sử dụng ghi `{FAILED['code']}`, "
                    "không có tổng token nên chi phí của nó không báo được); phiên chính kiểm mã từng tệp, bổ sung phần đăng ký migration `003` trong `migrations/apply.py` "''',
     '''    AGENTS_TEXT += (f"mã phần hai của lượt này do một tác tử viết trên bản sao, không phải trong repo thật (tệp sử dụng của nó ghi trạng thái `{FAILED['code']}` vì {ERRKIND['code']}, "
                    "không có số token vì bị dừng giữa chừng); phiên chính kiểm mã từng tệp, bổ sung phần đăng ký migration `003` trong `migrations/apply.py` "'''),
    ('''"wrapped_lines": READ_LINES, "failed": FAILED},''',
     '''"wrapped_lines": READ_LINES, "failed": {k: {"status": FAILED[k], "error": ERRKIND[k]} for k in FAILED}},'''),
])
patch("r119_spotcheck.py", [
    ('''and "ba lỗi đếm được đã sửa ở lượt này" in prev_row)''',
     '''and "ba lỗi đếm được đã sửa" in prev_row and f"bổ sung hai đường tỷ lệ thuế ở lượt {FX['sheet116']} ngày 16/12/2026" in vk)'''),
    ('''f"tệp sử dụng ghi `{agents['failed']['code']}`" in prev_row))''',
     '''f"tệp sử dụng của nó ghi trạng thái `{agents['failed']['code']['status']}`" in prev_row))'''),
])
patch("r119_messages.py", [
    ('''(usage file: status {A['failed']['code']}; ''', '''(usage file: status {A['failed']['code']['status']}; '''),
])
print("third round applied")

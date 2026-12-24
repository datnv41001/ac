"""Run 118: first patch of the records agent's closing script (applied after the agent finished; every anchor must occur once).
(1) Sheet field 10 carries the fixed acceptance journey of part one itself, compactly, inside the 700-character cap of review 12
    (the decision of 15/12/2026 says «chép vào trường 10 của phiếu ở lượt làm phần đó»); the full eight-point text stays in the
    archive row. The length is measured before the write.
(2) The verdict of each mutation is read per variant from the driver's line and written to the facts and to the archive measure row.
(3) The opening sentence of AD-59 in «Việc kế» stays as it is (no sheet amendment in this run; «9 quyết định» was a hand increment).
(4) The repairs this run's full read asked for, each verified by command inside the script: «bốn đường ghi» (three rows) against
    the POST routes of app/billing_invoicing.py — corrected in field 15 and named in «Lượt trước»; the ten 4-cell rows after the
    blocker row of section 11 — reported as «chỉ báo, chưa sửa» with the counted number.
Usage: r118_patch1.py <path of tmp/r118.py>"""
import sys
from pathlib import Path

path = Path(sys.argv[1])
raw = path.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
text = raw.decode("utf-8").replace("\r\n", "\n")
PAIRS = [
    # (2) per-variant verdicts, after the mutation facts
    ('''c.fact(killed=KILLED, total_mut=TOTALM, controls_green=GREEN, controls_total=TOTALC, mut_ids=[n for n, *_ in MUTS])
''',
     '''c.fact(killed=KILLED, total_mut=TOTALM, controls_green=GREEN, controls_total=TOTALC, mut_ids=[n for n, *_ in MUTS])
# Each variant's outcome, read from the driver's line (the trace file holds the last variant only): a mutant is killed when the
# test is red on the arm its mutated line belongs to; on the other arm the line is not on the path.
ARMS = {int(n): v for n, v in re.findall(r"^mutation (\\d+) \\([^)]*\\): KILLED \\| pytest exit \\d+ \\| (.*)$", MUTTXT, re.M)}
assert len(ARMS) == 10, ARMS
pg = sorted(n for n, v in ARMS.items() if "test_probe[postgres] red" in v and "test_probe[sqlite] red" not in v)
lite = sorted(n for n, v in ARMS.items() if "test_probe[sqlite] red" in v and "test_probe[postgres] red" not in v)
both = sorted(n for n, v in ARMS.items() if "test_probe[sqlite] red" in v and "test_probe[postgres] red" in v)
alone = sorted(n for n, v in ARMS.items() if v == "test_probe red")
assert sorted(pg + lite + both + alone) == list(range(1, 11)) and not both, (pg, lite, both, alone)
c.fact(arms={"postgres_only": pg, "sqlite_only": lite, "lab_only": alone})
ARMSNOTE = (f"đỏ ở nhánh PostgreSQL của fixture `api`: đột biến {', '.join(map(str, pg))}; đỏ ở nhánh SQLite: đột biến {', '.join(map(str, lite))}; "
            f"đỏ ở phép thử chỉ chạy trên lab: đột biến {', '.join(map(str, alone))} (mỗi dòng bị đổi nằm ở một nhánh của route, nên nhánh kia còn xanh)")
'''),
    ('''{GREEN} phép đối chứng không đổi gì thì xanh (replay, race, lost-issue); kết quả «RESULT:''',
     '''{GREEN} phép đối chứng không đổi gì thì xanh (replay, race, lost-issue); {ARMSNOTE}; kết quả «RESULT:'''),
    # (4) facts of the repairs, before section 8 is touched
    ('''# --- section 8: fields 5, 10, 11, 14 and 15 of the AD-59 sheet grow; the caps of review 12 count the whole run (no sheet commit here) -----
''',
     '''# --- the repairs this run's full read asks for: every number counted here, before any row is rewritten ----------------------------------------------
ROUTES = c.fact(writing_routes=len(re.findall(r"^@router\\.post\\(", (repo / "app" / "billing_invoicing.py").read_text(encoding="utf-8"), re.M)))["writing_routes"]
assert ROUTES == 3, ROUTES  # /tax-rates, /invoices/<id>/issue, /invoices/<id>/void: three writing routes, not four
FOURROWS = c.fact(four_rows=[n for n, r in enumerate(c.rows) if "bốn đường ghi" in r])["four_rows"]
assert len(FOURROWS) == 3 and all("lượt 118" in c.rows[n] for n in FOURROWS), FOURROWS  # «Hạng mục đang làm», the checkpoint, field 15
READLINES = c.fact(read_lines=len((W / "tmp" / "r118-ledger-w.txt").read_text(encoding="utf-8").splitlines()))["read_lines"]
BL = c._line("| Hạng mục | Blocker |")
BEND = BL + 1
while BEND < len(c.rows) and c.rows[BEND].startswith("|"):
    BEND += 1
HEADERCELLS = c.fact(header_cells=len(c.rows[BL].rstrip().rstrip("|").split("|")) - 1)["header_cells"]
SHORTROWS = c.fact(short_rows=[r for r in c.rows[BL + 2:BEND] if len(r.rstrip().rstrip("|").split("|")) - 1 == 4])["short_rows"]
SHORTCELLS = c.fact(short_cells=4)["short_cells"]
assert HEADERCELLS == 5 and len(SHORTROWS) == 10, (HEADERCELLS, len(SHORTROWS))
READNOTE = (f"Bản đọc trọn sổ của lượt này ({READLINES} dòng bọc) kiểm bằng lệnh: «bốn đường ghi của phần một» đứng ở {len(FOURROWS)} dòng trong khi `app/billing_invoicing.py` có {ROUTES} route `POST` "
            f"(`/tax-rates`, `/invoices/<id>/issue`, `/invoices/<id>/void`) — sửa ở dòng «Hạng mục đang làm», ở checkpoint và ở trường 15; câu «Việc kế» của lượt {values[0]} bỏ bước ghi hành trình nghiệm thu (câu mới của lượt này ghi đủ). "
            f"Chỉ báo, chưa sửa: ở mục 11, sau dòng «Chưa có» của bảng blocker ({HEADERCELLS} cột) là {len(SHORTROWS)} dòng rủi ro có {SHORTCELLS} ô và không có dòng tiêu đề riêng (sổ trước chỉ ghi dòng thứ hai); "
            f"dòng «Milestone» vẫn ghi «M2 · năng lực AI đang làm» trong khi phần còn lại của M2 chờ chủ dự án; dòng rủi ro của hành trình `browser_billing` ghi người quyết là AD-08 (đã đóng); "
            f"dòng mục 10 «Thanh toán: PSP, hóa đơn, thuế» đã cũ (mục 10 được bảo vệ). ")
FIXES.extend(["«bốn đường ghi» -> «ba đường ghi» (three rows; three POST routes counted)", "the journey step named in the handoff of this run"])

# --- section 8: fields 5, 10, 11, 14 and 15 of the AD-59 sheet grow; the caps of review 12 count the whole run (no sheet commit here) -----
'''),
    # (1) field 10: the journey itself
    ('''c.brief(HEADING, "10. Acceptance criteria",
        f"Tiến độ lượt {RUN} ({AT} ngày {WDAY}, phép thử ở `{CODE}`): phép thử mới về cuộc đua (đối thủ ghi trước giữa lúc đọc và lúc ghi: API trả 409, bên thua không ghi gì) "
        f"và về lỗi cơ sở dữ liệu khác loại (không thành 409); mười đột biến nhánh `except` của ba đường ghi đều bị bắt trên lab, phép đối chứng xanh; "
        f"hành trình nghiệm thu cố định của phần một chốt ở lưu trữ phần B. Phần một đủ: mã, trang, phép thử, đột biến. Chưa làm: phần hai và phần ba.")
''',
     '''JOURNEY = ("Hành trình nghiệm thu cố định của phần một (bản đầy đủ ở lưu trữ phần B): mỗi kỳ một hóa đơn nháp ở giá giả định → thêm tỷ lệ thuế rồi phát hành theo `expected_version` "
           "(tên, tỷ lệ và ba tổng ghi vào hóa đơn, số tăng dần; đổi tỷ lệ về sau không sửa nó) → vô hiệu có lý do; nháp và bản đã vô hiệu không phát được; "
           "phiên bản cũ và đối thủ ghi trước đều trả 409, không ghi gì; chéo tenant và người liên hệ của khách nhận 404; trang `#/billing` ở 1440 px, 820 px, 390 px, sáng và tối, bằng bàn phím.")
FIELD10 = (f"Tiến độ lượt {RUN} ({AT} ngày {WDAY}, phép thử ở `{CODE}`): bốn phép thử mới chỉ chạy trên lab (một cuộc đua, ba lỗi khác loại); mười đột biến nhánh `except` của ba đường ghi đều bị bắt, ba đối chứng xanh. "
           + JOURNEY + " Chưa làm: phần hai và phần ba.")
c.fact(field10_len=len(FIELD10))
assert len(FIELD10) <= 700, len(FIELD10)  # the whole growth of field 10 in this run
c.brief(HEADING, "10. Acceptance criteria", FIELD10)
'''),
    # (4) field 15: the count of the handoff of run 117 corrected where it stands
    ('''c.brief(HEADING, "15. Stop, rollback, handoff",
''',
     '''c.swap("| 15. Stop, rollback, handoff |", "lượt 118 đo đột biến nhánh `except` của bốn đường ghi của phần một trên lab",
       f"lượt 118 đo đột biến nhánh `except` của ba đường ghi của phần một (sửa ở lượt {RUN}: đếm bằng lệnh {ROUTES} route `POST`, bản cũ ghi «bốn») trên lab")
c.brief(HEADING, "15. Stop, rollback, handoff",
'''),
    # (3) the opening sentence of AD-59 stays
    ('''c.swap(VK, OPEN59, f"`AD-59` (phần ngoài tín hiệu nghiệm thu của SAA-05) đã mở bằng phiếu ở mục 8 ở lượt 23:15 ngày 15/12/2026 (bổ sung hai đường tỷ lệ thuế ở lượt 00:30 ngày 16/12/2026, bổ sung trang phần một ở lượt 01:30 ngày 16/12/2026, "
                   f"bổ sung phép thử phần một ở lượt {LOCK} ngày {LOCKDAY}), 9 quyết định ở lưu trữ phần B;")
''',
     '''# the opening sentence of AD-59 in «Việc kế» stays as it is: this run amends no sheet field and adds no design decision
'''),
    # (4) «Lượt trước»: the read's findings
    ('''    f"ba phép đối chứng xanh; hành trình nghiệm thu cố định của phần một chốt ở lưu trữ phần B (quyết định 15/12/2026); ruff đạt; không fingerprint mới, không migrate. "
''',
     '''    f"ba phép đối chứng xanh; hành trình nghiệm thu cố định của phần một chốt ở lưu trữ phần B (quyết định 15/12/2026) và chép vào trường 10; ruff đạt; không fingerprint mới, không migrate. "
    + READNOTE +
'''),
    ('''"verdicts": {n: v for n, _f, _m, v, _e in MUTS},''',
     '''"verdicts": {n: v for n, _f, _m, v, _e in MUTS}, "variants": ARMS,'''),
]
for old, new in PAIRS:
    old = old.replace("\r\n", "\n")  # this script may have CRLF line endings of its own
    new = new.replace("\r\n", "\n")
    assert text.count(old) == 1, (text.count(old), old[:80])
    text = text.replace(old, new)
compile(text, str(path), "exec")
path.write_bytes(text.replace("\n", eol).encode("utf-8"))
print(f"r118.py patched: {len(PAIRS)} replacements (eol {'CRLF' if eol != chr(10) else 'LF'})")

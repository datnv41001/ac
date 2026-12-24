"""Run 120 (main session): patch the records tools of the records agent ONCE, from the untouched originals in
tmp/r120-agent-original/ (the working copies must still equal the originals). Refuses to run twice (marker file).

What the patch changes, each item found by reading every tool against the real order of the lock phase:
  r120.py             the two counted repairs of this run's full read (rows «Lab» and «Kiểm thử») + READNOTE with the
                      report-only findings; the lesson learned for real; the journey file may lose exactly one line (the
                      closing line of the module docstring) while the two old journeys stay byte-identical; the row «Kiểm thử»
                      is compared with its repaired form; the doubled sheet sentence of «Lượt trước» goes; the facts file
                      carries the numbers of the repairs.
  r120_item_message.py the same one-line rule for the item message.
  r120_spotcheck.py    the journey check for one removed line; the rows «Lab» and «Kiểm thử» compared with their repaired
                      forms; the repairs sentence of «Lượt trước»; seeds 7, 8 and 9 for the three new checks.
  r120_evidence.py     the journey line of the summary (one removed line, read from numstat); nine seeds; the lab read before
                      the lock is copied.
  r120_rehearse_setup.py the REAL red log, the REAL observation file's stage names, the REAL usage files and the lab read
                      (byte copies) instead of the fictitious ones of the first rehearsal.
  r120_rehearse.sh     seeds 1 … 9; its header says what the setup copies.
Usage: r120m_patch1.py <tmp>"""
import sys
from pathlib import Path

T = Path(sys.argv[1])
MARK = T / "r120m-patch1.done"
assert not MARK.exists(), "the patch was already applied"
ORIG = T / "r120-agent-original"
LESSON_HEAD = "Trang đã có hành trình khẳng định đúng danh sách nút"


def span(text, start, end, new):
    assert text.count(start) == 1, (start[:70], text.count(start))
    i = text.index(start)
    assert text.count(end) == 1, (end[:70], text.count(end))
    j = text.index(end, i)
    assert j >= i, (start[:50], end[:50])
    return text[:i] + new + text[j + len(end):]


def once(text, old, new):
    assert text.count(old) == 1, (old[:90], text.count(old))
    return text.replace(old, new)


def patch(name, apply):
    source = ORIG / name if (ORIG / name).exists() else T / name  # r120m_post.py is the main session's own file
    raw = source.read_bytes()
    assert (T / name).read_bytes() == raw, f"{name}: the working copy no longer equals the original"
    assert b"\r" not in raw, name
    text = apply(raw.decode("utf-8"))
    (T / name).write_bytes(text.encode("utf-8"))
    print(f"patched {name}: {len(raw)} -> {len(text.encode('utf-8'))} bytes")


DOC_END = "'the zone of the clock of the journey.\"\"\"'"


# ---------------------------------------------------------------- r120.py
def r120(text):
    text = once(text,
                "block keeps the mechanism of r119.py (empty list + READNOTE; the main session fills it from its full read of the\nledger). Every number is read by command",
                "block holds the two counted repairs of this run's full read of the ledger (one stale phrase in the row «Lab», one\nstale clause in the row «Kiểm thử»; every number counted by command) and READNOTE names them with the report-only\nfindings. Every number is read by command")
    text = once(text, "(1270/776/494/43 at `39e913e`): the head of «Sàn test» and the row «Kiểm thử» are NOT moved, one archive measurement",
                "(1270/776/494/43 at `39e913e`): the head of «Sàn test» is NOT moved, one archive measurement")
    text = span(text, 'LESSON_TEXT = ("Trang thêm mục mới', 'phiên chính đọc và vá. Lượt 120.")\n', (
        'LESSON_TEXT = ("' + LESSON_HEAD + " và tra nhãn theo chuỗi con không phân biệt hoa thường thì chỉ lớn được ở ngoài các khối được đếm: \"\n"
        "               \"mọi điều khiển mới đứng trong khu chứa riêng, chỉ hiện khi đã có thuê bao, nhãn mới không chứa từ của một tra cũ, người quyết có còn người xem thì không có nút; \"\n"
        "               \"bằng chứng «đỏ trên trang cũ» chỉ đứng cho đúng tệp phép thử đã chạy, nên sau mỗi sửa tệp (đặt lại đoạn tài liệu, thêm một lượt kiểm) phải chạy đỏ lại với tệp cuối \"\n"
        "               \"trên trang cũ và xanh lại trên trang mới; mọi trạng thái mới của trang, kể cả trang chưa có thuê bao với mẫu đăng ký đã đổi, cần một lượt kiểm ở ba bề rộng, sáng và tối. Lượt 120.\")\n"))
    text = span(text, "# --- FIXES: the counted repairs this run's full read",
                "now: the rehearsal runs with no repair of this kind. The three repairs of run 119 stay repaired (asserted by the counts).\n",
                "# --- FIXES: the two counted repairs this run's full read of the ledger asked for (the reader agent's report; every number counted here) ----\n"
                "# (1) the row «Lab» still said the three migration lines of commerce, billing and the webhook receiver were at level 1: the billing line went\n"
                "#     to level 3 with the code of part two (`39e913e`) and the lab answered so in the read before the lock of this run.\n"
                "# (2) the row «Kiểm thử» still pointed at field 11 of the AD-60 sheet «ở mục 8»: that sheet is in archive part E; section 8 holds AD-35 and AD-59.\n"
                "# The report-only findings (not repaired) are named in READNOTE. The three repairs of run 119 stay repaired (asserted by the counts).\n")
    text = span(text, "FIXES = []  # counted repairs of this run's full read of the ledger", '    READNOTE += " "\n',
                'trust_text(VK0, CP0)\n'
                'PREV_LED = git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-LEDGER.md").replace("\\r\\n", "\\n").split("\\n")\n'
                'PREV_ARC = git(repo, "show", f"{PREV}:docs/AMC-AUTO-DEV-ARCHIVE.md").replace("\\r\\n", "\\n")\n'
                'OPEN_SHEETS = re.findall(r"^### (AD-\\d+) · ", "\\n".join(PREV_LED), re.M)  # the sheets that section 8 holds\n'
                'N60 = c.fact(ad60_in_archive=PREV_ARC.count("| 1. Task ID | AD-60."))["ad60_in_archive"]\n'
                'assert OPEN_SHEETS == ["AD-35", "AD-59"] and N60 == 1, (OPEN_SHEETS, N60)\n'
                'p59 = PREV_LED.index(next(r for r in PREV_LED if r.startswith("### AD-59 · ")))\n'
                'q59 = next(i for i in range(p59 + 1, len(PREV_LED)) if PREV_LED[i].startswith(("### ", "## ")))\n'
                'FIELD6_59 = next(r for r in PREV_LED[p59:q59] if r.startswith("| 6. "))\n'
                'NPAGE = c.fact(page_clauses=FIELD6_59.count("Trang `#/billing` thêm mục"))["page_clauses"]\n'
                'assert NPAGE == 2, NPAGE  # field 6 names the page sections of parts one and three, none of part two\n'
                'VERPATH = W / "logs" / "r120-labver-before-lock.out"  # the main session\'s one SELECT on the lab BEFORE the lock (no DSN printed)\n'
                'LABVER = LABAT = LABDAY = None\n'
                'if VERPATH.exists():\n'
                '    VLINES = c.log(VERPATH.name).strip().split("\\n")\n'
                '    LABVER = VLINES[-1].strip()\n'
                '    VFOUND = re.search(r"read at (\\d\\d:\\d\\d):\\d\\d on (\\d{4})-(\\d\\d)-(\\d\\d) \\|", VLINES[0])\n'
                '    assert VFOUND and LABVER == "billing_versions [1, 2, 3]", (VLINES[0], LABVER)\n'
                '    LABAT = c.fact(lab_read_at=VFOUND.group(1))["lab_read_at"]\n'
                '    LABDAY = f"{VFOUND.group(4)}/{VFOUND.group(3)}/{VFOUND.group(2)}"\n'
                'assert LABVER is not None or REHEARSAL, "the lab read before the lock is missing"\n'
                'LVL = c.fact(billing_level=int(LABVER.rstrip("]").rsplit(",", 1)[1]))["billing_level"] if LABVER else c.fact(billing_level=3)["billing_level"]\n'
                'c.fact(labver=LABVER, lab_read_at=LABAT, open_sheets=OPEN_SHEETS)\n'
                'LAB_ROW, KT_ROW = c.rows[c._line("| Lab |")], c.rows[c._line("| Kiểm thử |")]\n'
                'trust_text(LAB_ROW, KT_ROW)\n'
                'OLDLAB = "ba dòng migration của thương mại, thanh toán và bộ nhận webhook ở mức 1"\n'
                'NEWLAB = f"hai dòng migration của thương mại và bộ nhận webhook ở mức 1, dòng thanh toán ở mức {LVL}" + (f" (đọc lại lúc {LABAT} ngày {LABDAY})" if LABAT else "")\n'
                'OLDKT = "trường 11 của phiếu AD-60 ở mục 8 và của phiếu AD-05, AD-06, AD-07, AD-08, AD-09, AD-19, AD-54, AD-56, AD-57 và AD-58, nay ở lưu trữ phần E"\n'
                'NEWKT = "trường 11 của phiếu AD-59 ở mục 8 và của phiếu AD-05, AD-06, AD-07, AD-08, AD-09, AD-19, AD-54, AD-56, AD-57, AD-58 và AD-60, nay ở lưu trữ phần E"\n'
                'NLAB = c.fact(lab_stale=LAB_ROW.count(OLDLAB))["lab_stale"]\n'
                'NKT = c.fact(kt_stale=KT_ROW.count(OLDKT))["kt_stale"]\n'
                'assert NLAB == 1 and NKT == 1 and NEWLAB not in LAB_ROW and NEWKT not in KT_ROW, (NLAB, NKT)\n'
                'CLOSE_AT = "đóng ở mức L3 trong lab ở lượt 09:45 ngày 13/12/2026"  # the closing sentence of AD-07, AD-08 and AD-09\n'
                'STAGE4_A = "kết thúc giai đoạn bốn module trong sandbox đã làm ở lượt 15:21 ngày 13/12/2026"  # the end of stage four, head of «Việc kế»\n'
                'STAGE4_B = "Giai đoạn bốn module đã kết thúc ở lượt 15:21 ngày 13/12/2026"  # the end of stage four, tail of «Việc kế»\n'
                'SAME_DESC = "cho lượt viết mã của một phần đã mở kèm migration và phiên bản mới (sàn mới, fingerprint mới, không có dòng quyết định)"\n'
                'LOCK78 = "cùng giữ khóa 78 phút với lượt 109"  # the checkpoint\'s comparison of runs 113 and 109\n'
                'NCLOSE = c.fact(close_twice=VK0.count(CLOSE_AT))["close_twice"]\n'
                'NS4A = c.fact(stage4_head=VK0.count(STAGE4_A))["stage4_head"]\n'
                'NS4B = c.fact(stage4_tail=VK0.count(STAGE4_B))["stage4_tail"]\n'
                'NDESC = c.fact(desc_twice=VK0.count(SAME_DESC))["desc_twice"]\n'
                'N78 = c.fact(lock78=CP0.count(LOCK78))["lock78"]\n'
                'assert (NCLOSE, NS4A, NS4B, NDESC, N78) == (2, 1, 1, 2, 1), (NCLOSE, NS4A, NS4B, NDESC, N78)\n'
                'FIXES = [\n'
                '    f"dòng «Lab»: cụm «{OLDLAB}» ({NLAB} chỗ, đếm bằng lệnh) đã cũ từ commit `{ITEM39}` của lượt trước; lần đọc lab trước khóa của lượt này trả `{LABVER}` (lúc {LABAT} ngày {LABDAY}); sửa thành hai dòng ở mức 1 và dòng thanh toán ở mức {LVL}",\n'
                '    f"dòng «Kiểm thử»: cụm «trường 11 của phiếu AD-60 ở mục 8» ({NKT} chỗ, đếm bằng lệnh) đã cũ vì phiếu AD-60 nằm ở lưu trữ phần E ({N60} phiếu, đếm bằng lệnh) mà mục 8 chỉ còn phiếu {\' và \'.join(OPEN_SHEETS)} (đọc bằng lệnh); sửa thành phiếu AD-59 ở mục 8, AD-60 về nhóm các phiếu ở lưu trữ phần E",\n'
                ']\n'
                'READNOTE = ("Hai lỗi đếm được đã sửa sau khi đọc trọn sổ ở lượt này: " + "; ".join(FIXES) + ". "\n'
                '            f"Chỉ báo, chưa sửa: câu đóng của AD-07, AD-08 và AD-09 ({NCLOSE} chỗ) và việc kết thúc giai đoạn bốn module ({NS4A} chỗ ở đầu dòng, {NS4B} chỗ ở cuối dòng) đều đứng trong «Việc kế» cả ở đầu lẫn cuối; "\n'
                '            f"`$W/tmp/r116.py` và `$W/tmp/r109.py` mang cùng một câu mô tả mẫu ({NDESC} chỗ); câu của checkpoint về {LOCK78} ({N78} chỗ) không kiểm được từ sổ; "\n'
                '            f"trường 6 của phiếu AD-59 có câu «Trang `#/billing` thêm mục» cho phần một và phần ba ({NPAGE} chỗ) nhưng chưa có cho phần hai (bổ sung trường 8 của lượt này là câu đó). ")\n'
                'c.swap("| Lab |", OLDLAB, NEWLAB)\n'
                'c.swap("| Kiểm thử |", OLDKT, NEWKT)\n'
                'FIXNUMS = {"lab_stale": NLAB, "kt_stale": NKT, "ad60_in_archive": N60, "open_sheets": OPEN_SHEETS, "billing_level": LVL, "labver": LABVER,\n'
                '           "lab_read_at": LABAT, "close_twice": NCLOSE, "stage4_head": NS4A, "stage4_tail": NS4B, "desc_twice": NDESC, "lock78": N78,\n'
                '           "page_clauses": NPAGE, "lab_old": OLDLAB, "lab_new": NEWLAB, "kt_old": OLDKT, "kt_new": NEWKT}\n')
    text = span(text, 'assert DELES_J == 0, (ADDS_J, DELES_J)  # the two existing journeys stay byte-identical (append only)\n', "(append only)\n",
                'REMOVED_J = [line[1:].rstrip("\\r") for line in git(repo, "diff", "-U0", f"{PREV}..{CODEFULL}", "--", "tests/browser_billing.py").split("\\n")\n'
                '             if line.startswith("-") and not line.startswith("---")]  # the lines the item commit removed from the journey file\n'
                'OLD_J = git(repo, "show", f"{PREV}:tests/browser_billing.py").replace("\\r\\n", "\\n")\n'
                'NEW_J = (repo / "tests" / "browser_billing.py").read_text(encoding="utf-8").replace("\\r\\n", "\\n")\n'
                'MARK_J = \'@pytest.mark.parametrize("api", ["sqlite"], indirect=True)\'  # the decorator of the first journey: from here on nothing old may change\n'
                'assert MARK_J in OLD_J and NEW_J[NEW_J.index(MARK_J):].startswith(OLD_J[OLD_J.index(MARK_J):]), "the two existing journeys stay byte-identical"\n'
                'assert DELES_J == len(REMOVED_J) <= 1 and all(line.endswith(' + DOC_END + ') for line in REMOVED_J), (ADDS_J, DELES_J, REMOVED_J)  # at most the closing line of the module docstring goes\n')
    text = once(text, "journey_append=ADDS_J, ", "journey_append=ADDS_J, journey_deletions=DELES_J, ")
    text = once(text, 'KT_ROW_BEFORE = c.rows[c._line("| Kiểm thử |")]\n', "")
    text = once(text, "# --- the ledger: counters (the floor rows, the row «Kiểm thử» and the row «Fingerprint runtime» stay as run 119 wrote them) ---------------",
                "# --- the ledger: counters (the floor row and the row «Fingerprint runtime» stay as run 119 wrote them; «Lab» and «Kiểm thử» carry only their repaired phrase and clause) ---")
    text = once(text, 'assert c.rows[c._line("| Kiểm thử |")] == KT_ROW_BEFORE, "the row «Kiểm thử» stays"\n',
                'assert c.rows[c._line("| Kiểm thử |")] == KT_ROW.replace(OLDKT, NEWKT), "the row «Kiểm thử» stays except for the repaired clause"\n'
                'assert c.rows[c._line("| Lab |")] == LAB_ROW.replace(OLDLAB, NEWLAB), "the row «Lab» stays except for the repaired phrase"\n')
    text = once(text, 'phiếu bổ sung trường 8 và trường 11 trước trang ({SHEET_AT} ngày {SHEET_DAY}); "',
                'phiếu được bổ sung ở trường 8 và trường 11 trước khi vẽ trang ({SHEET_AT} ngày {SHEET_DAY}; trường 8 có trang phần hai, trường 11 có hành trình thứ ba); "')
    text = once(text, '    + f"Phiếu được bổ sung trước trang ({SHEET_AT} ngày {SHEET_DAY}): trường 8 có trang phần hai, trường 11 có hành trình thứ ba. " + AGENTS_TEXT + ',
                '    + AGENTS_TEXT + ')
    text = once(text, '"sheet116": T116, "sheet117": T117}}', '"sheet116": T116, "sheet117": T117, **FIXNUMS}}')
    return text


# ---------------------------------------------------------------- r120_item_message.py
def item_message(text):
    text = once(text, "assert DELES == 0, (ADDS, DELES)  # the two existing journeys stay byte-identical: the file only gained the third journey\n",
                'REMOVED = [line[1:].rstrip("\\r") for line in git("diff", "-U0", "--", "tests/browser_billing.py").splitlines() if line.startswith("-") and not line.startswith("---")]\n'
                'OLD_J = git("show", f"{PREV}:tests/browser_billing.py").replace("\\r\\n", "\\n")\n'
                'NEW_J = (repo / "tests" / "browser_billing.py").read_text(encoding="utf-8").replace("\\r\\n", "\\n")\n'
                'MARK_J = \'@pytest.mark.parametrize("api", ["sqlite"], indirect=True)\'  # the decorator of the first journey: from here on nothing old may change\n'
                'assert MARK_J in OLD_J and NEW_J[NEW_J.index(MARK_J):].startswith(OLD_J[OLD_J.index(MARK_J):]), "the two existing journeys stay byte-identical"\n'
                'assert DELES == len(REMOVED) <= 1 and all(line.endswith(' + DOC_END + ') for line in REMOVED), (ADDS, DELES, REMOVED)  # at most the closing line of the module docstring goes\n')
    text = once(text,
                'f"a THIRD journey appended ({JFUNCS} journeys in the file); the two existing journeys are byte-identical (append only: "\n'
                '                    f"{DELES} deleted lines read from the diff); the third journey ran red against the old page ({FAILED} failed, "',
                'f"a THIRD journey appended ({JFUNCS} journeys in the file); the two existing journeys are byte-identical (from the first decorator on, "\n'
                '                    f"the new file starts with the whole old tail, read from Git); {DELES} line removed, read from the diff: the closing line of the module "\n'
                '                    f"docstring, replaced by the paragraph of the third journey; the third journey ran red against the old page ({FAILED} failed, "')
    return text


# ---------------------------------------------------------------- r120_spotcheck.py
REPAIRS = "Hai lỗi đếm được đã sửa sau khi đọc trọn sổ ở lượt này"


def spotcheck(text):
    text = once(text, "ONE per run (--seed=1 … 6: a counter", "ONE per run (--seed=1 … 9: a counter")
    text = once(text, "a changed journey count, a wrong fingerprint count) and at least one check",
                "a changed journey count, a wrong fingerprint count, the stale phrase of «Lab» or the stale clause of «Kiểm thử» put back, the repairs\nsentence of «Lượt trước» removed) and at least one check")
    text = once(text, 'T, F_ = facts["tests"], facts["fingerprint"]\n',
                'T, F_ = facts["tests"], facts["fingerprint"]\n'
                'FX = facts["fixes_numbers"]  # the two repairs of this run\'s full read: their old and new phrases (read from the facts file, never typed)\n')
    text = once(text, '    6: lambda led, arc: (led.replace("220 fingerprint trong tệp khóa", "221 fingerprint trong tệp khóa", 1), arc),\n}',
                '    6: lambda led, arc: (led.replace("220 fingerprint trong tệp khóa", "221 fingerprint trong tệp khóa", 1), arc),\n'
                '    7: lambda led, arc: (led.replace(FX["lab_new"], FX["lab_old"], 1), arc),  # the stale phrase of «Lab» put back\n'
                '    8: lambda led, arc: (led.replace(FX["kt_new"], FX["kt_old"], 1), arc),  # the stale clause of «Kiểm thử» put back\n'
                '    9: lambda led, arc: (led.replace("' + REPAIRS + '", "Không lỗi đếm được nào đã sửa ở lượt này", 1), arc),  # the repairs sentence of «Lượt trước» removed\n'
                '}')
    text = once(text, '               "6": lambda: led.count("220 fingerprint trong tệp khóa") == 1}[str(SEED)]()',
                '               "6": lambda: led.count("220 fingerprint trong tệp khóa") == 1,\n'
                '               "7": lambda: led.count(FX["lab_new"]) == 1,\n'
                '               "8": lambda: led.count(FX["kt_new"]) == 1,\n'
                '               "9": lambda: led.count("' + REPAIRS + '") == 1}[str(SEED)]()')
    text = once(text, 'DIFFJ = git("diff", f"{PREV}..{ITEM}", "--numstat", "--", "tests/browser_billing.py").strip()\n'
                     'check("the journey file of the item commit keeps the two old journeys byte-identical (0 deleted lines)",\n'
                     '      (int(DIFFJ.split("\\t")[1]) if DIFFJ else 0) == 0)\n',
                'DIFFJ = git("diff", f"{PREV}..{ITEM}", "--numstat", "--", "tests/browser_billing.py").strip()\n'
                'REMOVEDJ = [l[1:].rstrip("\\r") for l in git("diff", "-U0", f"{PREV}..{ITEM}", "--", "tests/browser_billing.py").splitlines() if l.startswith("-") and not l.startswith("---")]\n'
                'OLDJ = git("show", f"{PREV}:tests/browser_billing.py").replace("\\r\\n", "\\n")\n'
                'NEWJ = git("show", f"{ITEM}:tests/browser_billing.py").replace("\\r\\n", "\\n")\n'
                'MARKJ = \'@pytest.mark.parametrize("api", ["sqlite"], indirect=True)\'  # the decorator of the first journey\n'
                'check("the journey file of the item commit keeps the two old journeys byte-identical (from the first decorator on the new file starts with the whole old tail; at most one line removed: the closing line of the module docstring)",\n'
                '      (int(DIFFJ.split("\\t")[1]) if DIFFJ else 0) == len(REMOVEDJ) <= 1 and all(l.endswith(' + DOC_END + ') for l in REMOVEDJ)\n'
                '      and MARKJ in OLDJ and NEWJ[NEWJ.index(MARKJ):].startswith(OLDJ[OLDJ.index(MARKJ):]))\n')
    text = once(text, 'kt = row(led_lines, "| Kiểm thử |")\nkt_prev = row(prev_led, "| Kiểm thử |")\n',
                'kt = row(led_lines, "| Kiểm thử |")\nkt_prev = row(prev_led, "| Kiểm thử |")\n'
                'lab = row(led_lines, "| Lab |")\nlab_prev = row(prev_led, "| Lab |")\n')
    text = once(text, 'check("«Kiểm thử» stays as run 119 wrote it (the floor did not move)", kt == kt_prev)\n',
                'check("«Lab» and «Kiểm thử» differ from the previous commit\'s rows by their repaired phrase and clause only (AD-59 in section 8, AD-60 with the archived sheets; the billing line at level 3 with the time of its re-read)",\n'
                '      kt == kt_prev.replace(FX["kt_old"], FX["kt_new"]) and kt_prev.count(FX["kt_old"]) == 1 and "phiếu AD-59 ở mục 8" in FX["kt_new"] and FX["kt_new"].endswith("AD-60, nay ở lưu trữ phần E")\n'
                '      and lab == lab_prev.replace(FX["lab_old"], FX["lab_new"]) and lab_prev.count(FX["lab_old"]) == 1 and f"dòng thanh toán ở mức {FX[\'billing_level\']}" in FX["lab_new"]\n'
                '      and "thanh toán và bộ nhận webhook ở mức 1" not in lab and (FX["lab_read_at"] is None or f"đọc lại lúc {FX[\'lab_read_at\']}" in lab))\n')
    text = once(text, '      len(facts["fixes"]) == 0 and f"trường 8 ở lượt', '      len(facts["fixes"]) == 2 and f"trường 8 ở lượt')
    text = once(text, '      and f"bổ sung trang phần một ở lượt 01:30 ngày 16/12/2026" in vk)\n',
                '      and f"bổ sung trang phần một ở lượt 01:30 ngày 16/12/2026" in vk)\n'
                'check("«Lượt trước» tells the two counted repairs of this run\'s full read (rows «Lab» and «Kiểm thử»), names the report-only findings and states the sheet amendment once",\n'
                '      prev_row.count("' + REPAIRS + '") == 1 and prev_row.count("dòng «Lab»:") == 1 and prev_row.count("dòng «Kiểm thử»:") == 1\n'
                '      and prev_row.count("Chỉ báo, chưa sửa:") == 1 and prev_row.count(f"({facts[\'sheet\'][\'at\']} ngày {facts[\'sheet\'][\'day\']}") == 1)\n')
    text = once(text, 'last.startswith("168. Trang thêm mục mới")', 'last.startswith("168. ' + LESSON_HEAD + '")')
    return text


# ---------------------------------------------------------------- r120_evidence.py
def evidence(text):
    text = once(text, 'kiểm chéo đúng với sáu lỗi gieo đều bị bắt ở cả hai hình dạng', 'kiểm chéo đúng với chín lỗi gieo đều bị bắt ở cả hai hình dạng')
    text = once(text, 'numstat = {line.split("\\t")[2]: (int(line.split("\\t")[0]), int(line.split("\\t")[1])) for line in git("show", "--numstat", "--format=", REC).strip().split("\\n")}\n',
                'numstat = {line.split("\\t")[2]: (int(line.split("\\t")[0]), int(line.split("\\t")[1])) for line in git("show", "--numstat", "--format=", REC).strip().split("\\n")}\n'
                'DELJ = next(int(line.split("\\t")[1]) for line in git("show", "--numstat", "--format=", CODE).strip().split("\\n") if line.endswith("tests/browser_billing.py"))  # lines the item commit removed from the journey file\n')
    text = once(text, "hai hành trình cũ giữ nguyên từng byte (0 dòng bị xóa, đọc từ diff). \"",
                "hai hành trình cũ giữ nguyên từng byte (từ dòng trang trí đầu tiên, tệp mới bắt đầu bằng toàn bộ phần đuôi của tệp cũ, đọc từ Git); \"\n"
                "    f\"{DELJ} dòng bị xóa (đọc từ numstat của commit hạng mục): dòng kết thúc tài liệu của mô-đun, nhường chỗ cho đoạn tài liệu của hành trình thứ ba. \"")
    text = once(text, "if DESIGN.exists():\n    copied.append(put(\"design-brief-120.txt\", DESIGN))\n",
                "if DESIGN.exists():\n    copied.append(put(\"design-brief-120.txt\", DESIGN))\n"
                "LABVER = W / \"logs\" / \"r120-labver-before-lock.out\"  # the main session's one SELECT on the lab before the lock: the repair of the row «Lab» cites it\n"
                "if LABVER.exists():\n    copied.append(put(\"labver-before-lock-120.txt\", LABVER))\n")
    return text


# ---------------------------------------------------------------- r120_rehearse_setup.py
def setup(text):
    text = once(text,
                "The usage file of the reader agent is a\nsynthetic completed file; the page agent gets a FAILED file on purpose (the closing must name it with its status and error,\nnever skip it); the records agent has none, so the closing names it in words.",
                "The usage files of the agents are byte\ncopies of the REAL files of this run when they exist (the synthetic ones of the first rehearsal stand otherwise).")
    text = once(text, "# 3. the public logs the script reads (under the label of run 119 where this run reads them)\n",
                "# the lab read before the lock (the repair of the row «Lab» cites it): a byte copy into the rehearsal workspace\n"
                "LABVER = LOGS / \"r120-labver-before-lock.out\"\n"
                "if LABVER.exists():\n"
                "    shutil.copyfile(LABVER, WS / \"logs\" / LABVER.name)\n"
                "    out.append(f\"input copy {LABVER.name}: sha256[:16] {sha(WS / 'logs' / LABVER.name)}\")\n"
                "# 3. the public logs the script reads (under the label of run 119 where this run reads them)\n")
    text = once(text, "# the GREEN journey log placeholder (the real three-journey run writes its own; the tree line is rewritten by r120_rehearse.sh)\n",
                "# the REAL red log of the main session (the final journey file on the OLD page, produced on the code clone before the lock): a byte copy when it exists\n"
                "REAL_RED = SRC / \"r120-journey-red.log\"\n"
                "if REAL_RED.exists():\n"
                "    shutil.copyfile(REAL_RED, WS / \"tmp\" / \"r120-journey-red.log\")\n"
                "    out.append(f\"red log: byte copy of the real red log of the main session ({sha(REAL_RED)})\")\n"
                "# the GREEN journey log placeholder (the real three-journey run writes its own; the tree line is rewritten by r120_rehearse.sh)\n")
    text = once(text, 'STAGES = ["trial", "preview-trial", "credited", "read"]\n',
                "REAL_OBS = SRC / \"r120-shots-main-3\" / \"browser-observations-balance.json\"  # the real observation file of the main session's last green run\n"
                "REAL = json.loads(REAL_OBS.read_text(encoding=\"utf-8\")) if REAL_OBS.exists() else None\n"
                "STAGES = sorted({str(r[\"stage\"]) for r in REAL[\"readings\"]}) if REAL else [\"trial\", \"preview-trial\", \"credited\", \"read\"]\n")
    text = once(text, 'obs = {"browser": "159.0.8154.6", "steps": {"preview_to_lines_ms": 95, "credit_to_ledger_ms": 110},\n',
                'obs = {"browser": (REAL or {}).get("browser") or "159.0.8154.6", "steps": (REAL or {}).get("steps") or {"preview_to_lines_ms": 95, "credit_to_ledger_ms": 110},\n')
    text = span(text, "# 7. the agent usage files: the reader completed (synthetic), the page FAILED on purpose (the closing must name it), the records absent\n",
                'out.append("agent usage: r120-records-agent-meta.json absent on purpose (the closing names the records agent in words)")\n',
                "# 7. the agent usage files: byte copies of the REAL files of this run when they exist; the synthetic ones of the first rehearsal stand otherwise\n"
                "for name in (\"r120-agent-meta.json\", \"r120-page-agent-meta.json\", \"r120-records-agent-meta.json\"):\n"
                "    if (SRC / name).exists():\n"
                "        shutil.copyfile(SRC / name, WS / \"tmp\" / name)\n"
                "        assert sha(SRC / name) == sha(WS / \"tmp\" / name), name\n"
                "        out.append(f\"agent usage: {name} (byte copy of the real usage file, sha256[:16] {sha(WS / 'tmp' / name)})\")\n"
                "SYNTH = [name for name in (\"r120-agent-meta.json\", \"r120-page-agent-meta.json\", \"r120-records-agent-meta.json\") if not (SRC / name).exists()]\n"
                "if \"r120-agent-meta.json\" in SYNTH:\n"
                "    (WS / \"tmp\" / \"r120-agent-meta.json\").write_text(json.dumps(\n"
                "        {\"status\": \"completed\", \"totalTokens\": 309112, \"totalToolUseCount\": 11, \"createdAt\": \"2026-12-16T05:20:00Z\", \"completedAt\": \"2026-12-16T05:31:00Z\", \"totalDurationMs\": 660000},\n"
                "        indent=1) + \"\\n\", encoding=\"utf-8\", newline=\"\\n\")\n"
                "    out.append(\"agent usage: r120-agent-meta.json (synthetic, status completed)\")\n"
                "if \"r120-page-agent-meta.json\" in SYNTH:\n"
                "    (WS / \"tmp\" / \"r120-page-agent-meta.json\").write_text(json.dumps(\n"
                "        {\"status\": \"failed\", \"error\": \"Usage limit reached\", \"createdAt\": \"2026-12-16T05:32:00Z\", \"totalTokens\": None, \"totalToolUseCount\": 4}, indent=1) + \"\\n\", encoding=\"utf-8\", newline=\"\\n\")\n"
                "    out.append(\"agent usage: r120-page-agent-meta.json (synthetic, status failed on purpose: the closing must name it with its status and error)\")\n"
                "if \"r120-records-agent-meta.json\" in SYNTH:\n"
                "    out.append(\"agent usage: r120-records-agent-meta.json absent on purpose (the closing names the records agent in words)\")\n")
    return text


# ---------------------------------------------------------------- r120_rehearse.sh
def rehearse(text):
    text = once(text, "and synthetic agent usage files (the reader completed,\n# the page FAILED on purpose, the records absent — the closing must name each accordingly).",
                "and the agent usage files (byte copies of the\n# real ones when they exist, else the synthetic ones of the first rehearsal — the closing names each accordingly).")
    text = once(text, "for s in 1 2 3 4 5 6; do", "for s in 1 2 3 4 5 6 7 8 9; do")
    return text


# ---------------------------------------------------------------- r120m_post.py (the main session's own driver)
def post(text):
    return once(text, "for seed in range(1, 7):", "for seed in range(1, 10):")


for name, apply in (("r120.py", r120), ("r120_item_message.py", item_message), ("r120_spotcheck.py", spotcheck), ("r120_evidence.py", evidence),
                    ("r120_rehearse_setup.py", setup), ("r120_rehearse.sh", rehearse), ("r120m_post.py", post)):
    patch(name, apply)
MARK.write_text("applied\n", encoding="utf-8")
print("patch applied once; marker", MARK.name)

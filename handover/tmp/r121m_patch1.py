"""Run 121 (main session): patch the records tools ONCE, from the untouched originals in tmp/r121-agent-original/ (the working
copies must still equal the originals; marker file). The records agent was parked after 17 rehearsals of one mode; this patch
finishes what its report left open:
  r121.py        the counted repair of this run's full read (the amendment sentence of «Hạng mục đang làm» names three sheet
                 amendments, the sheet has four: the one of run 119 is added, its time read from Git), READNOTE with the
                 report-only findings (each counted by command); an agent parked at the request of the main session is named with
                 its status and the totals of the system notification; the sentence about the two repairs of the lab-only tests
                 (numbers from the pre-lock rehearsal logs); «phép thử nhắm tới» instead of «mục tiêu» in the new texts; the lesson.
  r121_spotcheck.py  seed 5 returns the tuple in the right order; the repair check; a check for the repair sentence and the
                 repairs of the tests; seed 9 for the amendment sentence.
  r121_rehearse.sh    seeds 1 … 9.
  r121_rehearse_setup.py  byte copies of the main session's three pre-lock rehearsal logs.
  r121_commit.sh  a fingerprint check of the committed tree after the item commit (its own log).
Usage: r121m_patch1.py <tmp>"""
import sys
from pathlib import Path

T = Path(sys.argv[1])
MARK = T / "r121m-patch1.done"
assert not MARK.exists(), "the patch was already applied"
ORIG = T / "r121-agent-original"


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
    raw = (ORIG / name).read_bytes()
    assert (T / name).read_bytes() == raw, f"{name}: the working copy no longer equals the original"
    assert b"\r" not in raw, name
    text = apply(raw.decode("utf-8"))
    (T / name).write_bytes(text.encode("utf-8"))
    print(f"patched {name}: {len(raw)} -> {len(text.encode('utf-8'))} bytes")


FIXBLOCK = r'''# --- the counted repair of this run's full read: the amendment sentence of «Hạng mục đang làm» --------------------------------
trust_text(VK0, CP0)
HD0 = c.rows[c._line("| Hạng mục đang làm |")]
trust_text(HD0)
AMEND = re.search(r"Phiếu bổ sung trước mã và trước trang:(.*?)\. Việc kế:", HD0)
assert AMEND, "the amendment sentence of «Hạng mục đang làm» is not in the known form"
NAMED = c.fact(amendments_named=AMEND.group(1).count("commit phiếu `"))["amendments_named"]
_h59 = c._line(f"### {ITEM} · ")
_e59 = next(i for i in range(_h59 + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
F8 = next(r for r in c.rows[_h59:_e59] if r.startswith("| 8. "))
SHEETN = c.fact(amendments_in_sheet=len(re.findall(r"Bổ sung ở lượt \d+", F8)))["amendments_in_sheet"]
assert (NAMED, SHEETN) == (3, 4) and "4a01c99" not in AMEND.group(1), (NAMED, SHEETN)
CI119 = git(repo, "show", "-s", "--format=%ci", "4a01c99").strip()
assert git(repo, "log", "-1", "--format=%s", "4a01c99").startswith("AD-59 run 119 sheet:"), "4a01c99 is the sheet commit of run 119"
T119 = c.fact(sheet119=CI119[11:16])["sheet119"]
D119 = f"{CI119[8:10]}/{CI119[5:7]}/{CI119[0:4]}"
OLDAMEND = "trường 8, trường 11 ở lượt 01:30 ngày 16/12/2026 (trang phần một; commit phiếu `5f73371`) và trường 8, trường 11 ở lượt 06:30 ngày 16/12/2026 (trang phần hai; commit phiếu `e6ab58f`)."
NEWAMEND = ("trường 8, trường 11 ở lượt 01:30 ngày 16/12/2026 (trang phần một; commit phiếu `5f73371`), trường 8, trường 9, trường 11 ở lượt "
            + T119 + " ngày " + D119 + " (phần hai; commit phiếu `4a01c99`) và trường 8, trường 11 ở lượt 06:30 ngày 16/12/2026 (trang phần hai; commit phiếu `e6ab58f`).")
assert HD0.count(OLDAMEND) == 1, HD0.count(OLDAMEND)
c.swap("| Hạng mục đang làm |", OLDAMEND, NEWAMEND)
c.fact(amend_old=OLDAMEND, amend_new=NEWAMEND)
N60CP = c.fact(close60=VK0.count("đóng ở mức L3 trong lab ở lượt 114 (22:21 ngày 15/12/2026"))["close60"]
N57CP = c.fact(close57=VK0.count("đóng ở mức L3 trong lab ở lượt 10:37 ngày 14/12/2026"))["close57"]
N58CP = c.fact(close58=VK0.count("đóng ở mức L3 trong lab ở lượt 04:25 ngày 14/12/2026"))["close58"]
assert (N60CP, N57CP, N58CP) == (2, 2, 2), (N60CP, N57CP, N58CP)
FULLPG = "bộ PostgreSQL đầy đủ chỉ chạy lại khi kết thúc giai đoạn"
NPG = c.fact(fullpg=VK0.count(FULLPG))["fullpg"]
ROWFULL = next(r for r in c.rows if "chạy lại ở lượt" in r and "cho lần đóng `AD-60`" in r)  # the risk row of section 11 that records the re-run at the closing of AD-60
trust_text(ROWFULL)
FULLPG_RUN = c.fact(fullpg_run=int(re.search(r"chạy lại ở lượt (\d+) ngày 15/12/2026 cho lần đóng `AD-60`", ROWFULL).group(1)))["fullpg_run"]
BLKHEAD = "| Hạng mục | Blocker | Quyết định cần có | Ai quyết | Điều kiện mở lại |"
_b = c._line(BLKHEAD)
BLK2 = c.rows[_b + 3]
NBLK = c.fact(blocker_row_cells=len(BLK2.strip()[1:-1].split("|")))["blocker_row_cells"]
assert NBLK == 4, (NBLK, BLK2[:80])
FIXES = [
    f"ở dòng «Hạng mục đang làm», câu về các lần bổ sung phiếu kể {NAMED} lần (đếm bằng lệnh) trong khi trường 8 của phiếu có {SHEETN} lần «Bổ sung ở lượt» (đếm bằng lệnh): "
    f"lần của lượt 119 (trường 8, trường 9, trường 11; commit phiếu `4a01c99`, {T119} ngày {D119}, giờ đọc từ Git) đã được thêm vào câu",
]
READNOTE = ("Một lỗi đếm được đã sửa sau khi đọc trọn sổ ở lượt này: " + "; ".join(FIXES) + ". "
            f"Chỉ báo, chưa sửa: câu đóng của AD-07, AD-08 và AD-09 ({NCLOSE} chỗ), của AD-57, AD-58 và AD-60 (mỗi câu {N57CP} chỗ) và việc kết thúc giai đoạn bốn module "
            f"({NS4A} chỗ ở đầu dòng, {NS4B} chỗ ở cuối dòng) đều đứng trong «Việc kế» hai lần; `$W/tmp/r116.py` và `$W/tmp/r109.py` mang cùng một câu mô tả ({NDESC} chỗ); "
            f"câu «{FULLPG}» ({NPG} chỗ) chưa nói đến lần chạy lại ở lượt {FULLPG_RUN} khi đóng AD-60; câu của checkpoint về việc {LOCK78} ({N78CP} chỗ) không kiểm được từ sổ; "
            f"trường 6 của phiếu AD-59 chưa có câu trang cho phần hai; dòng thứ hai của bảng blocker ở mục 11 có {NBLK} ô cho năm cột. ")
c.fact(fix_one="Một lỗi đếm được đã sửa sau khi đọc trọn sổ ở lượt này")
'''

REHBLOCK = r'''REPAIRS_TEXT, REH = "", None  # the pre-lock lab rehearsal of the main session on the code clone (its three logs), when they exist
_w0 = W / "tmp" / "r121-w0" / "logs"
if all((_w0 / _n).exists() for _n in ("AD-59g-lab-rehearsal-1.log", "AD-59g-lab-rehearsal-3.log", "AD-59g-mut-lab-rehearsal-1.log")):
    _r1 = re.search(r"(\d+) failed, (\d+) passed in", (_w0 / "AD-59g-lab-rehearsal-1.log").read_text(encoding="utf-8", errors="replace"))
    _r3 = re.search(r"(\d+) passed in", (_w0 / "AD-59g-lab-rehearsal-3.log").read_text(encoding="utf-8", errors="replace"))
    _rm = re.search(r"RESULT: (\d+) of (\d+) mutations killed; controls that stayed green: (\d+) of (\d+)", (_w0 / "AD-59g-mut-lab-rehearsal-1.log").read_text(encoding="utf-8", errors="replace"))
    assert _r1 and _r3 and _rm, "the pre-lock rehearsal logs are not in the known shape"
    RF, RP, RA, RK, RT, RC_, RN = (int(x) for x in _r1.groups() + _r3.groups() + _rm.groups())
    REH = c.fact(reh_failed=RF, reh_passed_before=RP, reh_passed_after=RA, reh_killed=RK, reh_total=RT, reh_controls=RC_, reh_controls_n=RN)
    REPAIRS_TEXT = (f"trên bản sao trước khóa, lần tập dượt nhánh lab đầu tiên cho {RP} đạt và {RF} lỗi ở hai phép thử chỉ lab; phiên chính sửa hai chỗ "
                    f"(câu INSERT của đối thủ gửi qua psycopg thô phải dùng tham số %s, và id của dòng tín dụng lấy từ thân JSON của câu trả lời), "
                    f"lần sau {RA} đạt và {RK} trong {RT} đột biến bị bắt với {RC_} trong {RN} phép đối chứng xanh; ")
AGENTS_TEXT = ""
if READER:
'''

LESSON = ('LESSON_TEXT = ("Một phép thử chỉ chạy trên môi trường đích phải được chạy thật trên môi trường đó trước khi kết luận: tác tử không có lab viết hai phép thử chỉ lab '
          'đều đỏ trên PostgreSQL (câu INSERT của đối thủ gửi qua psycopg thô mang tham số của SQLAlchemy; id của dòng lấy từ một câu trả lời chưa đọc thân), '
          'và tác tử đó viết trong báo cáo rằng mình chưa kiểm được; lần tập dượt nhánh lab trước khóa trên bản sao bắt hai lỗi đó trong một phút, và lần đo sau đó bắt đủ mọi đột biến. '
          'Một tác tử chốt sửa mỗi lần tập một khẳng định, mười bảy lần liên tiếp mà chưa tới hình dạng thứ hai: dừng nó ở một trạng thái ổn định, lấy báo cáo, và tự làm phần còn lại. Lượt 121.")\n')


def r121(text):
    text = once(text, "if FIXES:\n    pass  # the main session adds the c.swap calls of its repairs here (one per FIXES entry), then sets READNOTE above the «Lượt trước» write\n", FIXBLOCK)
    text = once(text, "FAILED, ERRKIND = {}, {}  # the agents of this run whose usage file reports another status than completed: named with status and error, never skipped\n",
                "FAILED, ERRKIND, PARKED = {}, {}, {}  # an agent with another status than completed is named with its status; a parked one (stopped by the main session) with the totals the system reported\n")
    text = once(text, '    if meta.get("status") != "completed" or meta.get("totalTokens") is None:\n        assert meta.get("status") and meta.get("error"), (name, meta.get("status"))  # a failed agent is reported, never hidden\n',
                '    if meta.get("status") == "parked" and meta.get("totalTokens") is not None and meta.get("totalToolUseCount") is not None:\n'
                '        key = name.split("-")[1]\n'
                '        PARKED[key] = c.fact(**{key + "_status": "parked"})[key + "_status"]\n'
                '        return c.fact(**{key + "_tokens": meta["totalTokens"], key + "_tools": meta["totalToolUseCount"]})\n'
                '    if meta.get("status") != "completed" or meta.get("totalTokens") is None:\n'
                '        assert meta.get("status") and meta.get("error"), (name, meta.get("status"))  # a failed agent is reported, never hidden\n')
    text = once(text, 'AGENTS_TEXT = ""\nif READER:\n', REHBLOCK)
    text = once(text, 'f"tác tử đó không có lab — nhánh lab của phép thử và trình đột biến do phiên chính chạy dưới khóa); ")',
                'f"tác tử đó không có lab — nhánh lab của phép thử và trình đột biến do phiên chính chạy dưới khóa); " + REPAIRS_TEXT)')
    text = once(text, "if RECORDER:\n    AGENTS_TEXT += f\"script chốt của lượt do một tác tử viết trên bản sao ({RECORDER['records_tokens']} token và {RECORDER['records_tools']} lần dùng công cụ); \"\nelse:\n",
                "if RECORDER and \"records\" in PARKED:\n"
                "    NREH = c.fact(records_rehearsals=len(list((W / \"tmp\").glob(\"r121-rehearse-*.log\"))))[\"records_rehearsals\"]\n"
                "    AGENTS_TEXT += (f\"script chốt của lượt do một tác tử viết trên bản sao ({RECORDER['records_tokens']} token và {RECORDER['records_tools']} lần dùng công cụ theo thông báo của hệ thống; \"\n"
                "                    f\"tệp sử dụng ghi trạng thái `parked`: phiên chính dừng nó sau {NREH} lần tập dượt của một hình dạng và tự làm phần còn lại — lỗi gieo, hình dạng thứ hai, công cụ bằng chứng); \")\n"
                "elif RECORDER:\n    AGENTS_TEXT += f\"script chốt của lượt do một tác tử viết trên bản sao ({RECORDER['records_tokens']} token và {RECORDER['records_tools']} lần dùng công cụ); \"\nelse:\n")
    text = once(text, "f\"mục tiêu SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt; hành trình nghiệm thu cố định của phần hai chốt ở lưu trữ phần B (quyết định {DAY})",
                "f\"phép thử nhắm tới SQLite {SV['passed']} đạt {SV['skipped']} bỏ qua, PostgreSQL lab {LV['passed']} đạt; hành trình nghiệm thu cố định của phần hai chốt ở lưu trữ phần B (quyết định {DAY})")
    text = once(text, "f\"ba hành trình Chromium đạt; mục tiêu SQLite 20 đạt 21 bỏ qua, PostgreSQL lab 41 đạt; ruff đạt; không fingerprint mới — fingerprint runtime giữ `{FP}`), phép thử và đột biến của phần hai {PIECE} từ lượt {AT} ngày {WDAY} \"",
                "f\"ba hành trình Chromium đạt; phép thử nhắm tới SQLite 20 đạt 21 bỏ qua, PostgreSQL lab 41 đạt; ruff đạt; không fingerprint mới — fingerprint runtime giữ `{FP}`), phép thử và đột biến của phần hai {PIECE} từ lượt {AT} ngày {WDAY} \"")
    text = span(text, 'LESSON_TEXT = ("GIỮ CHỖ BÀI HỌC CỦA LƯỢT 121', 'không phải bài học. Lượt 121.")\n', LESSON)
    text = once(text, '"failed": {k: {"status": FAILED[k], "error": ERRKIND[k]} for k in FAILED}},',
                '"failed": {k: {"status": FAILED[k], "error": ERRKIND[k]} for k in FAILED}, "parked": sorted(PARKED), "pre_lock_rehearsal": REH, "amend_new": NEWAMEND},')
    return text


AMENDNOTE = " Một lỗi đếm được đã sửa sau khi đọc trọn sổ ở lượt này"


def spotcheck(text):
    text = once(text, "    5: lambda led, arc: (arc.replace(MUTCOUNT, MUTCOUNT.replace(f\"{MU['killed']} trong\", f\"{MU['killed'] - 1} trong\"), 1), arc),  # the journey row's killed count\n",
                "    5: lambda led, arc: (led, arc.replace(MUTCOUNT, MUTCOUNT.replace(f\"{MU['killed']} trong\", f\"{MU['killed'] - 1} trong\"), 1)),  # the journey row's killed count\n"
                "    9: lambda led, arc: (led.replace(AMEND119, \"\", 1), arc),  # the amendment of run 119 removed from the sentence of «Hạng mục đang làm»\n")
    text = once(text, "OLDLINK = re.search(", "AMEND119 = re.search(r\"trường 8, trường 9, trường 11 ở lượt \\d\\d:\\d\\d ngày \\d\\d/\\d\\d/\\d{4} \\(phần hai; commit phiếu `4a01c99`\\)\", row(led.split(\"\\n\"), \"| Hạng mục đang làm |\")).group(0)\n"
                "OLDLINK = re.search(")
    text = once(text, "               \"8\": lambda: f\". Trước đó, lượt {OLDLINK.group(1)} ngày {OLDLINK.group(2)} trên cây sạch `{OLDLINK.group(3)}`\" in led}[str(SEED)]()",
                "               \"8\": lambda: f\". Trước đó, lượt {OLDLINK.group(1)} ngày {OLDLINK.group(2)} trên cây sạch `{OLDLINK.group(3)}`\" in led,\n"
                "               \"9\": lambda: led.count(AMEND119) == 1}[str(SEED)]()")
    text = once(text, "      len(facts[\"fixes\"]) == 0 and f\"dòng thanh toán ở mức 3 theo lần đọc lúc 05:48 ngày 16/12/2026\" in row(led_lines, \"| Lab |\")",
                "      len(facts[\"fixes\"]) == 1 and f\"dòng thanh toán ở mức 3 theo lần đọc lúc 05:48 ngày 16/12/2026\" in row(led_lines, \"| Lab |\")")
    text = once(text, "check(\"«Lượt trước» names the three agents of the run in the shapes the facts hold (a failed one with its status, no invented numbers)\",\n",
                "check(\"the repair of this run's full read stands: the amendment sentence of «Hạng mục đang làm» names four sheet amendments with the one of run 119, «Lượt trước» tells the repair and the report-only findings\",\n"
                "      led.count(AMEND119) == 1 and hd.count(\"commit phiếu `\") == 4 and \"trường 8 ở lượt 00:13 ngày 16/12/2026 (hai đường tỷ lệ thuế; commit phiếu `c42ed19`)\" in hd\n"
                "      and prev_row.count(\"" + AMENDNOTE + "\") == 1 and prev_row.count(\"Chỉ báo, chưa sửa:\") == 1 and len(facts[\"fixes\"]) == 1)\n"
                "check(\"«Lượt trước» tells the two repairs of the lab-only tests exactly when the pre-lock rehearsal logs were there (numbers from the facts)\",\n"
                "      ((facts.get(\"pre_lock_rehearsal\") or {}).get(\"reh_failed\") == 2 and prev_row.count(\"sửa hai chỗ\") == 1 and f\"{facts['pre_lock_rehearsal']['reh_killed']} trong {facts['pre_lock_rehearsal']['reh_total']} đột biến bị bắt\" in prev_row)\n"
                "      or (facts.get(\"pre_lock_rehearsal\") is None and \"sửa hai chỗ\" not in prev_row))\n"
                "check(\"a parked agent is named with its status and the totals of the system notification, never as failed\",\n"
                "      all(f\"trạng thái `parked`\" in prev_row for k in facts[\"agents\"].get(\"parked\", [])) and not any(k in (facts[\"agents\"].get(\"failed\") or {}) for k in facts[\"agents\"].get(\"parked\", [])))\n"
                "check(\"«Lượt trước» names the three agents of the run in the shapes the facts hold (a failed one with its status, no invented numbers)\",\n")
    return text


def rehearse(text):
    return once(text, "for s in 1 2 3 4 5 6 7 8; do", "for s in 1 2 3 4 5 6 7 8 9; do")


def setup(text):
    return once(text, "    shutil.copyfile(REAL_SQLARM[-1], WS / \"tmp\" / \"r121-w0\" / \"logs\" / REAL_SQLARM[-1].name)\n",
                "    shutil.copyfile(REAL_SQLARM[-1], WS / \"tmp\" / \"r121-w0\" / \"logs\" / REAL_SQLARM[-1].name)\n"
                "for name in (\"AD-59g-lab-rehearsal-1.log\", \"AD-59g-lab-rehearsal-3.log\", \"AD-59g-mut-lab-rehearsal-1.log\"):  # the main session's pre-lock lab rehearsal on the code clone\n"
                "    if (SRC / \"r121-w0\" / \"logs\" / name).exists():\n"
                "        (WS / \"tmp\" / \"r121-w0\" / \"logs\" / name).write_bytes((SRC / \"r121-w0\" / \"logs\" / name).read_bytes())\n")


def commit(text):
    return once(text, "git rev-parse --short HEAD > \"$OUT\"\n",
                "# the committed tree must still answer APPROVED (tests lie outside the scope; its own log, so no reader takes it for the check before the commit)\n"
                "\"$PY\" -X utf8 scripts/auto_runtime_lock.py check > \"$L/$LB-fp-check-committed-tree.out\" 2>&1 || echo \"committed-tree check exit $?\"\n"
                "grep -q \"RESULT: APPROVED\" \"$L/$LB-fp-check-committed-tree.out\" || { echo \"COMMITTED TREE NOT APPROVED\"; tail -3 \"$L/$LB-fp-check-committed-tree.out\" | cut -c1-200; exit 1; }\n"
                "git rev-parse --short HEAD > \"$OUT\"\n")


for name, apply in (("r121.py", r121), ("r121_spotcheck.py", spotcheck), ("r121_rehearse.sh", rehearse), ("r121_rehearse_setup.py", setup), ("r121_commit.sh", commit)):
    patch(name, apply)
MARK.write_text("applied\n", encoding="utf-8")
print("patch 1 applied once; marker", MARK.name)

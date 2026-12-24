"""Run 116, reviewer's third patch of r116.py and r116_messages.py, under the lock after the lab arm refused the first draft of
the migration: the records must tell the truth of this run — the fingerprint was recorded twice (a draft, then the corrected
file), the draft objects of version 2 were removed from the lab, the lab was migrated twice, the lab arm was red twice before
it was green. Every number comes from the logs of the run. When the files of the first record are absent the script keeps its
one-record shape (the branch is rehearsed in both shapes).
Usage: r116_patch6.py <W>"""
import re
import sys
from pathlib import Path

T = Path(sys.argv[1]) / "tmp"
path = T / "r116.py"
text = path.read_text(encoding="utf-8")


def swap(old, new):
    global text
    assert text.count(old) == 1, (repr(old[:70]), text.count(old))
    text = text.replace(old, new)


swap("assert FPCOUNT == OLDFPCOUNT + 1, (FPCOUNT, OLDFPCOUNT)\n",
     "# A first record whose draft the lab refused (run 109 had the same): the draft is the key before the newest one.\n"
     "DRAFTLOG = W / \"logs\" / f\"{PREFIX}-fp-append-1.out\"\n"
     "if DRAFTLOG.exists():\n"
     "    FPD = re.search(r\"recorded ([0-9a-f]{64}) for\", DRAFTLOG.read_text(encoding=\"utf-8\")).group(1)\n"
     "    assert KEYS[-2] == FPD and FPD != FPFULL and FPCOUNT == OLDFPCOUNT + 2, \"the draft fingerprint is the key before the newest\"\n"
     "    RED1, RED2 = c.pytest_log(f\"{PREFIX}-lab-0-red.log\")[\"pytest\"], c.pytest_log(f\"{PREFIX}-lab-1-2-red.log\")[\"pytest\"]\n"
     "    RED1F, RED2F = (int(re.search(r\"(\\d+) failed\", R[\"line\"]).group(1)) for R in (RED1, RED2))\n"
     "    REIN = c.log(f\"{PREFIX}-lab-reinstall.log\")\n"
     "    REINROWS = {t: int(re.search(rf\"into {t}, removed with it: (\\d+)\", REIN).group(1)) for t in (\"billing_tax_rates\", \"billing_invoices\", \"billing_invoice_lines\")}\n"
     "    assert \"billing versions now: [(1,)]\" in REIN, REIN[-200:]\n"
     "    APPEND1 = c.fact(appended_first=datetime.fromtimestamp(DRAFTLOG.stat().st_mtime).strftime(\"%H:%M\"))[\"appended_first\"]\n"
     "    c.fact(fp_draft=FPD[:12], red1_failed=RED1F, red1_passed=RED1[\"passed\"], red2_failed=RED2F, red2_passed=RED2[\"passed\"], rein_rows=list(REINROWS.values()),\n"
     "           draft_no=FPCOUNT - 1, red_total=sum(REINROWS.values()))\n"
     "    assert RED1[\"exit\"] != 0 and RED2[\"exit\"] != 0 and RED1F > RED2F > 0, (RED1[\"line\"], RED2[\"line\"])\n"
     "    c.trusted.update(m.group(0) for m in re.finditer(r\"\\d+\", FPD))\n"
     "else:\n"
     "    assert FPCOUNT == OLDFPCOUNT + 1, (FPCOUNT, OLDFPCOUNT)\n"
     "    FPD = None\n")
lines = text.split("\n")
idx = [i for i, line in enumerate(lines) if line.startswith("c.arows[di + 2:di + 2] = [f\"| {FPCOUNT} | trước `{CODE}`")]
assert len(idx) == 1, idx
old_row = lines[idx[0]]
new_rows = (
    "FPREASON = \"AD-59: mã phần một (bảng tỷ lệ thuế của tenant chỉ thêm, hóa đơn từng kỳ với số tăng dần và phát hành/vô hiệu có lý do, giá giả định của ba gói) của `migrations/billing/002_invoicing.sql`\"\n"
    "FPROWS = [f\"| {FPCOUNT} | trước `{CODE}` (cây chưa commit lúc ghi fingerprint, được kiểm bởi bộ mặc định tại `{CODE}`) | {PY} | `{FPFULL}` | {FPREASON}; bản ghi lần hai sau khi lab bắt lỗi bản nháp |\"]\n"
     "if FPD:\n"
    "    FPROWS.append(f\"| {FPCOUNT - 1} | bản nháp của mã phần một trước khi vào lab (`{FPD[:12]}`; lab bắt lỗi ở hàm `invoice_open_draft` — biến cục bộ trùng tên cột — nên các đối tượng nháp của phiên bản 2 được gỡ khỏi lab bằng `$W/tmp/r116_reinstall.py`, rồi ghi fingerprint lần hai và migrate lần hai) | {PY} | `{FPD}` | {FPREASON} |\")\n"
    "c.arows[di + 2:di + 2] = FPROWS")
lines[idx[0]] = new_rows
text = "\n".join(lines)
swap("{FPCOUNT} fingerprint trong tệp khóa; \"\n       f\"trước đó fingerprint `{FPOLDHEAD.group(1)}`",
     "{FPCOUNT} fingerprint trong tệp khóa; \"\n       + (f\"trước đó fingerprint nháp `{FPD[:12]}` ghi ở lượt {APPEND1} ngày {APPEND_DAY} cho bản nháp trước khi vào lab (bị lab bắt lỗi; các đối tượng nháp của phiên bản 2 gỡ khỏi lab bằng `$W/tmp/r116_reinstall.py`); \" if FPD else \"\")\n"
     "       + f\"trước đó fingerprint `{FPOLDHEAD.group(1)}`")
swap("fingerprint runtime `{FP}` ghi lúc {APPEND} ({FPCOUNT} trong tệp khóa) rồi migrate lab. \"\n",
     "fingerprint runtime `{FP}` ghi lúc {APPEND} ({FPCOUNT} trong tệp khóa) rồi migrate lab. \"\n"
     "    + (DRAFT_JOURNAL if FPD else \"\")\n")
swap("# --- archive: the fingerprint table (part D), the journal row, the measurements, one lesson",
     "DRAFT_JOURNAL = \"\"\n"
     "if FPD:\n"
     "    DRAFT_JOURNAL = (f\"Fingerprint ghi hai lần và lab migrate hai lần: nhánh lab bắt lỗi bản nháp `{FPD[:12]}` (ghi lúc {APPEND1}) ở hàm `invoice_open_draft` — biến cục bộ `id` và `number` trùng tên cột nên PostgreSQL trả 500 ({RED1F} lỗi, {RED1['passed']} đạt); \"\n"
     "                    f\"gỡ các đối tượng nháp của đúng phiên bản 2 khỏi lab bằng `$W/tmp/r116_reinstall.py` ({RED_TOTAL} dòng thử đã ghi qua bản nháp bị xóa cùng nó), sửa, ghi `{FP}` rồi migrate lại; \"\n"
     "                    f\"lần hai còn {RED2F} lỗi vì hai phép thử mong sai mã trạng thái và cổng khởi động đổi hai dòng phiên bản về cùng một số (sửa phép thử, không sửa luật); lần ba {LV['passed']} đạt. \")\n"
     "\n"
     "# --- archive: the fingerprint table (part D), the journal row, the measurements, one lesson")
swap("phiên bản dòng thanh toán `[1, 2]` |\")\n",
     "phiên bản dòng thanh toán `[1, 2]` |\")\n"
     "if FPD:\n"
     "    c.measure(f\"| Nhánh lab của mục tiêu AD-59 phần một, hai lần đỏ trước lần xanh (cây chưa commit lúc chạy, được commit ở `{CODE}`) | \"\n"
     "              f\"Lần một ({RED1['seconds'].replace('.', ',')} s): {RED1F} lỗi, {RED1['passed']} đạt — hàm `invoice_open_draft` của migration có biến cục bộ `id` và `number` trùng tên cột (PostgreSQL báo cột mơ hồ); gỡ các đối tượng nháp của phiên bản 2 khỏi lab (`$W/tmp/r116_reinstall.py`, {RED_TOTAL} dòng thử bị xóa cùng nó), ghi fingerprint lần hai, migrate lần hai. \"\n"
     "              f\"Lần hai ({RED2['seconds'].replace('.', ',')} s): {RED2F} lỗi, {RED2['passed']} đạt — hai phép thử mong sai mã (55000 так với 42501 ở một câu SQL thô; cổng khởi động đổi hai dòng phiên bản về cùng một số); sửa phép thử, không sửa luật. Lần ba: {LV['passed']} đạt |\")\n")
text = text.replace("55000 так với 42501", "55000 so với 42501")
swap("fingerprint runtime `{FP}` ({FPCOUNT} trong tệp khóa). \"\n    + (f\"Bộ mặc định trên cây",
     "fingerprint runtime `{FP}` ({FPCOUNT} trong tệp khóa). \"\n"
     "    + (f\"Lab bắt lỗi bản nháp `{FPD[:12]}` của migration: ghi fingerprint và migrate lab hai lần, nhánh lab xanh ở lần chạy thứ ba (xem nhật ký). \" if FPD else \"\")\n"
     "    + (f\"Bộ mặc định trên cây")
swap("\"fixes\": FIXES, \"agents\": AG,",
     "\"draft\": ({\"fp\": FPD[:12], \"full\": FPD, \"red1\": [RED1F, RED1[\"passed\"]], \"red2\": [RED2F, RED2[\"passed\"]], \"rows\": REINROWS, \"appended_first\": APPEND1} if FPD else None), \"fixes\": FIXES, \"agents\": AG,")
path.write_text(text, encoding="utf-8", newline="\n")
compile(text, str(path), "exec")
print("r116.py patched for the draft record")

path = T / "r116_messages.py"
text = path.read_text(encoding="utf-8")
old = "        f\"Agents on scratch copies (tokens, tool uses):"
assert text.count(old) == 1, text.count(old)
new = ("        (f\"The lab arm refused the first draft of the migration ({F['draft']['fp']}: {F['draft']['red1'][0]} failures, an ambiguous column reference in invoice_open_draft) \"\n"
       "         f\"and the second pass ({F['draft']['red2'][0]} failures, two test expectations): the draft objects of version 2 were removed from the lab, the fingerprint was recorded a second time, \"\n"
       "         f\"the lab migrated a second time, the third lab run passed. \" if F[\"draft\"] else \"\") +\n"
       "        f\"Agents on scratch copies (tokens, tool uses):")
text = text.replace(old, new)
path.write_text(text, encoding="utf-8", newline="\n")
compile(text, str(path), "exec")
print("r116_messages.py patched")

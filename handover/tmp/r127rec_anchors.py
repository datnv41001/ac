"""Run 127 records rehearsal: print the REAL anchors of docs/AMC-AUTO-DEV-LEDGER.md at 38ab5ce from $W/main (read-only,
git show). Every anchor the closing tool will match is printed here before it is used. No file under main is written.
Usage: r127rec_anchors.py"""
import re
import subprocess
import sys

W = r"C:/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01"
LEDGER = "docs/AMC-AUTO-DEV-LEDGER.md"


def git(*args):
    return subprocess.run(["git", "-C", W + "/main", *args], capture_output=True, check=True, encoding="utf-8").stdout


head = git("rev-parse", "--short", "HEAD").strip()
print("HEAD:", head)
assert head == "38ab5ce", head
raw = git("show", f"{head}:{LEDGER}")
text = raw.replace("\r\n", "\n")
lines = text.split("\n")
print("lines:", len(lines) - (1 if lines[-1] == "" else 0), "| chars no CRLF:", len(raw) - raw.count("\r") - raw.count("\n"), "| bytes:", len(raw.encode('utf-8')))
# the reader's arithmetic: 307118 chars by wc -m minus 426 CR minus 426 LF = 306266
CHARS = len(raw) - raw.count("\r") - raw.count("\n")
print("CRLF lines:", raw.count("\r\n"), "| CR total:", raw.count("\r"), "| LF total:", raw.count("\n"))
print("READER ARITH: 307118 - 426 - 426 =", 307118 - 426 - 426, "| measured:", CHARS, "(the blob of 38ab5ce is LF-only; the CR count of the reader came from the CRLF working-tree copy — both give 306266 content chars)")
assert raw.count("\r") == 0 and raw.count("\n") == 426 and CHARS == 306266, (raw.count("\r"), raw.count("\n"), CHARS)

def row(prefix):
    found = [l for l in lines if l.startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    return found[0]

def printspan(name, s, width=300):
    print(f"--- {name} ({len(s)} chars):")
    print(s if len(s) <= width else s[:width] + " …TAIL… " + s[-width:])

# counters
for label in ("Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng",
              "Lượt BUSY hoặc BLOCKED: không có khóa", "Lượt có tiến triển từ review 8 gần nhất", "Lượt có tiến triển từ lần rà 32 gần nhất"):
    print(row(f"| {label} |"))
# Lich (line 18)
lich = row("| Lịch |")
printspan("Lịch", lich, 700)
m = re.search(r"trạng thái `(\w+)` ở đầu lượt (\d+) và lượt (\d+) \(lượt \3 mở lúc (\d\d:\d\d), (\d+) phút sau khi lượt \2 nhả khóa lúc (\d\d:\d\d:\d\d)\), lượt thứ ([\w ]+?) liên tiếp báo hoạt động trở lại; trước đó `enabled` (\d), trạng thái `(\w+)` ở đầu lượt (\d+), sau một lượt liên tiếp báo tạm dừng", lich)
print("Lich ACTIVE:", m and m.groups())
t = re.search(r"(Một trăm [\w ]*?) lượt định kỳ có khóa tính đến lượt này; trong đó ([\w ]*?) lượt có tiến triển và (hai) lượt có khóa mà không ra kết quả kiểm chứng \(lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) và lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4})\); ([\w ]+?) lượt không có khóa;", lich)
print("Lich TOTALS:", t and t.groups())
s8 = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) ", lich)
s32 = re.search(r"lần rà 32 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) \(lần thứ (\w+)\), lần kế ở đầu lượt (\d+) ", lich)
ck = re.search(r"\(lần kiểm gần nhất (\d\d/\d\d/\d{4}) lúc (\d\d:\d\d)\)", lich)
print("Lich review8:", s8 and s8.groups(), "| ra32:", s32 and s32.groups(), "| checked:", ck and ck.groups())
print("Lich streak phrase count:", lich.count("sau một lượt liên tiếp báo tạm dừng"), "| lượt thứ năm liên tiếp in Lich:", lich.count("lượt thứ năm liên tiếp"))
# Lượt trước (17)
lp = row("| Lượt trước |")
printspan("Lượt trước", lp, 400)
i0 = lp.index("Chỉ báo, chưa sửa (")
ENDM = "— số ở dòng giữ nguyên, cách đếm theo tên chưa chặt (câu chữ, số đếm). "
i1 = lp.index(ENDM, i0) + len(ENDM)
print("carried block length:", i1 - i0)
print("carried block:", lp[i0:i1])
btail = re.search(r"Bản đọc vẫn báo, chưa sửa: .*?chưa dòng nào nói rõ\. ", lp)
print("Bản đọc vẫn báo:", btail and btail.group(0))
print("LP ends with:", lp[-160:])
# San test head
san = row("| Sàn test |")
hm = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \((.*?)\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt, sàn mới (\d+)\. ", san)
print("SAN head:", hm and hm.groups()[:9])
print("SAN head full span:", hm and hm.group(0))
print("san 'Trước đó, lượt' count:", san.count("Trước đó, lượt "))
# Fingerprint / Kiem thu / Lab / Bo day du
for prefix in ("| Fingerprint runtime |", "| Kiểm thử |", "| Lab |", "| Bộ đầy đủ có PostgreSQL |", "| Hạng mục của vòng tự động |"):
    r = row(prefix)
    printspan(prefix, r, 200)
fp12 = re.search(r"fingerprint mới nhất `([0-9a-f]{12})`", row("| Fingerprint runtime |"))
print("FP12:", fp12 and fp12.group(1))
# Hang muc dang lam
hd = row("| Hạng mục đang làm |")
AFTER = "Tài liệu vận hành `docs/BILLING-OPERATIONS.md` và dòng SAA-05 của hai tài liệu trạng thái ở `2d778ea` từ lượt 01:04 ngày 18/12/2026 (theo `docs/PR16-ONBOARDING.md`; 310 tên khác nhau đối chiếu bằng lệnh với mã; không đổi mã, không fingerprint mới). "
print("HD insert_after count:", hd.count(AFTER))
plan = re.search(r"Việc kế: lượt 127 là một lượt trang cho trang hiện ghi chú của quyết định hoàn tiền \(sửa câu «trang chưa hiện ghi chú» của `docs/BILLING-OPERATIONS\.md` trong cùng lượt\), rồi lượt đóng hạng mục; ", hd)
print("HD plan count:", plan and hd.count(plan.group(0)))
print("HD 'mục tiêu SQLite' count:", hd.count("mục tiêu SQLite"))
print("HD starts:", hd[:120])
# Viec ke
vk = row("| Việc kế |")
vkhead = "Việc kế: lượt 127 là một lượt trang cho trang hiện ghi chú của quyết định hoàn tiền (`app/static/billing-desk.js`, `tests/browser_billing.py`, mẫu `$W/tmp/r120.py`; sửa câu «trang chưa hiện ghi chú» của `docs/BILLING-OPERATIONS.md` ở `2d778ea` trong cùng lượt), rồi lượt đóng hạng mục (phần ba đủ: "
print("VK head count:", vk.count(vkhead))
d12 = re.search(r"\), (\d+) quyết định ở lưu trữ phần B;", vk)
print("VK dec count:", d12 and d12.groups())
# Kế tiếp last segment
ke = row("| Kế tiếp |")
tailtxt = ke.rstrip()
cut = tailtxt.rindex("; Lượt 126 (") + 2
lastseg = tailtxt[cut:-2]
print("KE last seg starts:", lastseg[:100], "| count:", tailtxt.count(lastseg))
# Checkpoint
cp = row("**Checkpoint cho lượt kế")
printspan("Checkpoint", cp, 200)
prio = re.search(r"Việc ưu tiên: lượt 127 là một lượt trang cho trang hiện ghi chú của quyết định hoàn tiền \(đang IN_PROGRESS sau khi tài liệu vận hành ở `2d778ea` từ lượt 01:04 ngày 18/12/2026; .*?chờ chủ dự án\);", cp)
print("CP prio found:", bool(prio), "| count:", cp.count(prio.group(0)) if prio else 0)
if prio:
    print("CP prio FULL:", prio.group(0))
r126row = re.search(r"Lượt 126 viết tài liệu vận hành `docs/BILLING-OPERATIONS\.md` và dòng SAA-05 của hai tài liệu trạng thái ở `2d778ea` \(theo `docs/PR16-ONBOARDING\.md`; 310 tên khác nhau đối chiếu bằng lệnh với mã; không đổi mã, không fingerprint mới, không chạy lại bộ mặc định\)\. ", cp)
print("CP run126 row count:", r126row and cp.count(r126row.group(0)))
lichcp = re.search(r"Lịch: ứng dụng báo `enabled` (\d), `active` ở đầu lượt 125 và lượt 126 \(lượt thứ năm liên tiếp\), trước đó `paused` ở đầu lượt 121", cp)
print("CP lich:", lichcp and lichcp.groups())
auto_old = "tiếp tục kiểm bằng `automation_check.py` ở đầu lượt 127, không tự tạo lịch mới."
beg1_old = "(trường 8: ghi chú của quyết định trên trang; trường 10 và trường 15: việc của lượt 127)"
beg2_old = "tài liệu ở `2d778ea`: `docs/BILLING-OPERATIONS.md`, `docs/IMPLEMENTATION_STATUS.md`, `docs/PR9-TRACEABILITY.md`; phần ba có mã ở `c054c7b`, "
print("CP auto/beg1/beg2 counts:", cp.count(auto_old), cp.count(beg1_old), cp.count(beg2_old))
print("CP header:", re.match(r"^\*\*Checkpoint cho lượt kế \(ghi lúc \d\d:\d\d ngày \d\d/\d\d/\d{4}\)\.\*\* ", cp).group(0))
print("CP r78 count:", cp.count("r78.py"))
# section 7 AD-59 row
r59 = row("| AD-59 | ")
printspan("AD-59 row tail", r59[-260:], 260)
# sheet fields
HEADING = "### AD-59 · "
start = next(i for i, l in enumerate(lines) if l.startswith(HEADING))
end = next(i for i in range(start + 1, len(lines)) if lines[i].startswith(("### ", "## ")))
for n in (8, 10, 11, 13, 14, 15):
    fr = next(l for l in lines[start:end] if l.startswith(f"| {n}. "))
    print(f"--- field {n} ({len(fr)} chars) HEAD: {fr[:140]}")
    print(f"--- field {n} TAIL: {fr[-170:]}")
# items tally
items = [l for l in lines if re.match(r"^\| (?:AD|XD)-\d+[a-z]? \| ", l)]
tb = {}
for r in items:
    key = r.rstrip().split("|")[-2].strip()
    tb[key] = tb.get(key, 0) + 1
print("items:", len(items), tb)
# journal table top
arc = subprocess.run(["git", "-C", W + "/main", "show", f"{head}:docs/AMC-AUTO-DEV-ARCHIVE.md"], capture_output=True, check=True, encoding="utf-8").stdout.replace("\r\n", "\n").split("\n")
ji = next(i for i, r in enumerate(arc) if r.startswith("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |"))
print("journal top row (the run-126 row):", arc[ji + 2][:200])
di = next(i for i, r in enumerate(arc) if r.startswith("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |"))
db = 0
for r in arc[di + 2:]:
    if not r.startswith("|"):
        break
    if r.startswith("|---") or r.startswith("| Ngày |"):
        continue
    if "AD-59" in r.split("|")[2]:
        db += 1
print("decisions AD-59 rows in part B:", db)
# blocker table
BI = next(i for i, r in enumerate(lines) if r.startswith("| Hạng mục | Blocker | Quyết định cần có | Ai quyết | Điều kiện mở lại |"))
def bcells(row):
    return len(re.sub(r"`[^`]*`", "", row).strip().strip("|").split("|"))
bb = []
for r in lines[BI + 2:]:
    if not r.startswith("|"):
        break
    bb.append(bcells(r))
print("blocker rows:", len(bb), "bad:", bb.count(4), "good:", bb.count(5), "head_pos:", (bb.index(4) + 1 if 4 in bb else 0))
# san test head (raw print; the earlier -c probe lost its backticks to bash)
sanr = row("| Sàn test |")
printspan("SAN head", sanr[:820], 820)
hm2 = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây sạch `([0-9a-f]{7})` \((.*?)\): (\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt", sanr)
print("HEADM:", hm2 and hm2.groups())
print("SAN 'sàn mới' span:", re.search(r"sàn mới [\d, ]+\. ", sanr) and re.search(r"sàn mới [\d, ]+\. ", sanr).group(0))
# field 15 handoff wording
f15 = next(l for l in lines[start:end] if l.startswith("| 15. "))
bg = [m.start() for m in re.finditer(r"Bàn giao", f15)]
print("F15 'Bàn giao' hits:", len(bg))
for i in bg[:6]:
    print("  …" + f15[max(0, i - 60):i + 200].replace("\n", " ")[:260])
print("F15 'lượt 127 là một lượt trang' count:", f15.count("lượt 127 là một lượt trang"))
pg = re.search(r"chưa nói đến lần chạy lại ở lượt (\d+) khi đóng AD-60", lp)
print("LP pg rerun run:", pg and pg.group(1), "| PG sentence outside LP:", sum(l.count("bộ PostgreSQL đầy đủ chỉ chạy lại khi kết thúc giai đoạn") for l in lines if not l.startswith("| Lượt trước |")))
# field 15 handoff of run 126 (the brief's «Bàn giao từ lượt 126: …» wording checked verbatim)
j = f15.index("lượt 127 là một lượt trang")
printspan("F15 around 'lượt 127 là một lượt trang'", f15[max(0, j - 320):j + 480], 800)
f13r = next(l for l in lines[start:end] if l.startswith("| 13. "))
print("F13 'Lượt 126:' count:", f13r.count("Lượt 126:"))
print("ANCHORS DONE")

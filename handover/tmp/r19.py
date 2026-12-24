"""Run 19: AD-36 closes at L2. OpenAI model names and the Gemini table go into the XD-02 package; the brief moves to archive part E.
Usage: r19.py <repo> <W> [--dry]"""
import html
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_close  # noqa: E402
from run_close import Closing  # noqa: E402
from run_docs_lib import load, num  # noqa: E402

REPO, W = Path(sys.argv[1]), Path(sys.argv[2])
WEB = W / "evidence" / "AD-36" / "web"
c = Closing(REPO, W, "--dry" in sys.argv[3:], "r19")
app, calls = c.automation("AD-36c-automation-check.log")["app"], c.model_calls("AD-36c-model-before.txt", "AD-36c-model-after.txt")["calls"]
at, head = c.clock()["at"], c.head()["head"]
c.tally_folded()
started = c.fact(started=re.search(r"started=2026-12-12T(\d\d:\d\d)", c.log("AD-36c-lock.txt")).group(1))["started"]
assert calls["used"] == 0, calls
T = c.fact(today=datetime.now().strftime("%d/%m/%Y"), day="11/12/2026", stop="01/01/2027", until="31/12/2026", thousand=1000, level="L2")
flat = lambda text: text.replace("\r\n", "\n")
vi = lambda value, places=2: f"{value:.{places}f}".replace(".", ",")
BS = chr(92)
read = lambda name: (WEB / name).read_text(encoding="utf-8", errors="replace")
money = lambda text: [float(x) for x in re.findall(r"[$]([\d.]+)", text)]

# --- OpenAI: the model name is the h2 that stands before each price card -----------------------------------------------------
oa = read("openai.html").replace(BS + BS + "n", "\n").replace(BS + '"', '"')
names = [(m.end(), m.group(1)) for m in re.finditer('"[$]","h2",null,[{][^{}]*?"children":"([^"]+)"', oa)]
GROUPS = {}
for m in re.finditer(r'"current":"Input:\n[$]([\d.]+) / 1M tokens\n+(?:Cached input|Cache read):\n[$]([\d.]+) / 1M tokens\n+Output:\n[$]([\d.]+) / 1M tokens', oa):
    before = [n for n in names if n[0] <= m.start()]
    GROUPS.setdefault(before[-1][1] if before else None, []).append([m.group(1), m.group(2), m.group(3)])
assert len(GROUPS) == 4 and [len(g) for g in GROUPS.values()] == [3, 3, 3, 3] and list(GROUPS) == ["GPT-6.2 Astra", "GPT-6.2 Sol", "GPT-6.1 Terra", "GPT-6 Luna"], GROUPS
assert GROUPS["GPT-6 Luna"][0] == ["0.10", "0.01", "0.50"] and GROUPS["GPT-6 Luna"][1] == ["0.05", "0.005", "0.25"], GROUPS["GPT-6 Luna"]
oat = re.search(r"<title>(.*?)</title>", oa, re.S).group(1).replace(" | ", " " + BS + "| ")
P = c.fact(groups=GROUPS, oat=oat, prices=sum(len(g) for g in GROUPS.values()), models=len(GROUPS), per_model=3)
openai_text = "; ".join(f"{model}: " + ", ".join(" / ".join(p) for p in groups) for model, groups in GROUPS.items())

# --- Gemini: the tables sit in a noscript text block; paid tier of the Standard tab -----------------------------------------
pre = re.sub(r"[ \t]+", " ", html.unescape(re.search(r"(?is)<noscript><pre>(.*?)</pre></noscript>", read("gemini.html")).group(1)))
heads = [(x.start(), x.group(0).strip()) for x in re.finditer(r"^## .*$", pre, re.M)]


def gemini(name):
    i = next(k for k, (_, h) in enumerate(heads) if h.startswith("## " + name + " "))
    s = pre[heads[i][0]:heads[i + 1][0] if i + 1 < len(heads) else len(pre)]
    std = s[s.find('tab title="Standard"'):]
    lines = [x.strip() for x in std[:std.find("{% /tab %}")].splitlines() if x.strip()]

    def cell(key):
        k, out = lines.index(key), []
        for x in lines[k + 2:]:
            if x == "---":
                break
            out.append(x[2:] if x.startswith("* ") else x)
        return " ".join(out).rstrip("."), lines[k + 1].lstrip("* ").lower()

    return {"in": cell("* Input price"), "out": cell("* Output price (including thinking tokens)")}


GEM = {name: gemini(name) for name in ("Gemini 4 Carbon", "Gemini 3.8 Flash", "Gemini 3.6 Flash", "Gemini 3.5 Flash-Lite")}
c.fact(gem=GEM)
assert money(GEM["Gemini 3.8 Flash"]["in"][0]) == [0.75, 1.5] and money(GEM["Gemini 3.8 Flash"]["out"][0]) == [3.75, 7.5], GEM["Gemini 3.8 Flash"]
gem_text = "; ".join(f"{name}: vào {v['in'][0]}, ra {v['out'][0]}, bậc miễn phí {v['in'][1]}" for name, v in GEM.items())

# --- cost of one WF-03 run, from the tokens measured on the demo model ------------------------------------------------------
comparison = json.loads((W / "evidence" / "AD-35" / "cold" / "comparison.json").read_text(encoding="utf-8"))["all_totals"]["default"]
tin, tout = comparison["tokens_in"] / comparison["runs"], comparison["tokens_out"] / comparison["runs"]
anth = re.sub(r"\s+", " ", html.unescape(re.sub(r"(?s)<[^>]+>", " ", re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", read("anthropic.html")))))
ANTH = {}
for name, (pin, pout) in {"Haiku 4.5": (1.0, 5.0), "Sonnet 4.5": (3.0, 15.0), "Opus 4.5": (5.0, 25.0), "Sonnet 5.5": (2.0, 10.0), "Opus 5.5": (4.0, 20.0)}.items():  # the saved page still says so
    m = next(x for x in re.finditer(re.escape(name), anth) if len(re.findall(r"[$]([\d.]+) / MTok", anth[x.end():x.end() + 900])) >= 4)
    got = [float(x) for x in re.findall(r"[$]([\d.]+) / MTok", anth[m.end():m.end() + 900])[:4]]
    assert got[2:] == [pin, pout], (name, got)
    ANTH[f"Anthropic {name}"] = (pin, pout)
API = {"OpenAI GPT-6 Luna, nhóm in thứ hai": (0.05, 0.25), "OpenAI GPT-6 Luna, nhóm in thứ nhất": (0.10, 0.50), "Gemini 3.5 Flash-Lite": (money(GEM["Gemini 3.5 Flash-Lite"]["in"][0])[0], money(GEM["Gemini 3.5 Flash-Lite"]["out"][0])[0]),
       "Gemini 3.8 Flash đến 31/12/2026": (0.75, 3.75), "Gemini 3.8 Flash từ 01/01/2027": (1.5, 7.5), **ANTH}
COST = {name: ((tin * pin + tout * pout) / 1e6, (tin * pin + tout * pout) / 1e6 * 1000) for name, (pin, pout) in API.items()}
TEXT = {name: (vi(v[0], 4), vi(v[1], 2)) for name, v in COST.items()}
LOW, HIGH = min(COST, key=lambda n: COST[n][0]), max(COST, key=lambda n: COST[n][0])
K = c.fact(cost=COST, text=TEXT, tokens_in=round(tin), tokens_out=round(tout))
per_run = "; ".join(f"{name}: {TEXT[name][0]}" for name in COST)
per_thousand = "; ".join(f"{name}: {TEXT[name][1]}" for name in COST)


def trust(line):
    c.trusted.update(m.group(0).replace(" ", "") for m in run_close.NUMBER.finditer(line))


# --- the XD-02 package -------------------------------------------------------------------------------------------------------
PACKAGE = REPO / "docs" / "AMC-DECISION-PACKAGES.md"
text = load(REPO / "docs", "AMC-DECISION-PACKAGES.md")
eol = "\r\n" if "\r\n" in text else "\n"
old_rows, rows = set(flat(text).split("\n")), flat(text).split("\n")


XD = (next(i for i, line in enumerate(rows) if line.startswith("## XD-02 ·")), next(i for i, line in enumerate(rows) if line.startswith("## Số đo máy phát triển")))


def row(prefix, within=None):
    lo, hi = within or (0, len(rows))
    found = [i for i in range(lo, hi) if rows[i].startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    trust(rows[found[0]])
    return found[0]


i = row("| Chi phí |", XD)
a, b = rows[i].index("D, mỗi lần chạy, USD: "), rows[i].index(" E: thuê theo giờ")
assert a < b
rows[i] = rows[i][:a] + f"D, mỗi lần chạy, USD: {per_run}; mỗi 1 000 lần chạy, USD: {per_thousand}." + rows[i][b:]
old_missing = "Chưa tra: bảng giá Gemini (trang tải về không trích được bằng script trong lượt này) và giá mua phần cứng mới (không nằm trong sáu phương án)."
assert rows[i].count(old_missing) == 1
rows[i] = rows[i].replace(old_missing, f"Chưa tra: giá mua phần cứng mới (không nằm trong sáu phương án). Giá Gemini ở trên là giá in trên trang; trang ghi giá khác từ {T['stop']} ở một số model.")
i = row("| [openai.com/api/pricing]")
rows[i] = (f"| [openai.com/api/pricing](https://openai.com/api/pricing/) | OpenAI API, {P['models']} model văn bản, mỗi model {P['per_model']} nhóm giá in theo thứ tự này; USD mỗi 1M token (vào, vào từ cache, ra) | {openai_text} | "
           f"Tên model ở thẻ đứng ngay trước thẻ giá; trang không ghi nhãn nhóm ở chỗ giá; tiêu đề trang khi tải: «{oat}» |")
i = row("| [ai.google.dev/gemini-api/docs/pricing]")
rows[i] = (f"| [ai.google.dev/gemini-api/docs/pricing](https://ai.google.dev/gemini-api/docs/pricing) | Gemini API, bậc trả tiền của tab Standard, USD mỗi 1M token | {gem_text} | "
           f"Bảng nằm trong khối văn bản `noscript` của trang; trang ghi giá của một số model đổi từ {T['stop']} |")
i = row("| XD-02 |")
rows[i] = f"| XD-02 | Model mạnh hơn và phần cứng | Đủ số đo nền và giá của Anthropic, OpenAI, RunPod, Gemini (tra ngày {T['day']}; AD-36 đóng ở mức {T['level']}); chờ chủ dự án quyết định |"
i = row("| Phương án đề xuất |", XD)
assert rows[i].count("USD một lần chạy với model đắt nhất trong trường «Chi phí»)") == 1
rows[i] = re.sub(r"\(đến [\d,]+ USD một lần chạy", f"(đến {TEXT[HIGH][0]} USD một lần chạy", rows[i])
new_package = [line for line in rows if line not in old_rows]
problems = [(n, issue) for n, line in enumerate(new_package) for issue in c._check(line)]

# --- ledger: the brief of AD-36 moves to archive part E ----------------------------------------------------------------------
first, last = c._line("### AD-36 · Gói XD-02"), c._line("## 9. Milestone hiện tại và tiêu chí")
block = c.rows[first:last]
assert block[-1] == "" and sum(1 for line in block if line.startswith("| ")) == 16, (len(block), sum(1 for line in block if line.startswith("| ")))
del c.rows[first:last]
c.aold.update(block)
k10 = next(n for n, line in enumerate(block) if line.startswith("| 10. Acceptance criteria |"))
block[k10] = block[k10].rstrip()[:-1].rstrip() + f" Đóng ở lượt {at} ngày {T['today']}: đã gắn tên model OpenAI, đã trích bảng Gemini, số trong gói kiểm lại bằng script; mức {T['level']} |"
e = next(n for n, line in enumerate(c.arows) if line.startswith("## F. Kiểm chứng lịch tự động"))
c.arows[e:e] = [block[0], f"Đóng ở lượt định kỳ {at} ngày {T['today']}. Mức đạt: {T['level']} (kiểm kỹ thuật): mọi số trong gói do script đọc từ trang đã lưu ở `$W/evidence/AD-36/web/`; không có tích hợp nào để xác minh nên không ghi L3."] + block[1:] + [
    f"**Kết quả.** Gói XD-02 có số đo nền của AD-25 và AD-35, giá của Anthropic, OpenAI, RunPod và Gemini tra ngày {T['day']} kèm nguồn và bản lưu trang, kích thước tệp Qwen 7B ở revision đã ghim và Qwen 14B. "
    f"Cỡ chi phí một lần chạy WF-03 với {num(K['tokens_in'])} token vào và {num(K['tokens_out'])} ra: từ {TEXT[LOW][0]} USD ({LOW}) đến {TEXT[HIGH][0]} USD ({HIGH}); chi phí theo token không là trở ngại của phương án D. "
    "Chưa có: số đo chất lượng, RAM cần và tốc độ của model ứng viên; giá mua phần cứng mới; nhãn của ba nhóm giá OpenAI. Quyết định chọn phương án thuộc chủ dự án.", "",
    "**Thách thức dành cho người phản biện.** (1) Giá do script đọc từ bản lưu trang ở một thời điểm, có thể đã đổi; nên mở lại các trang trước khi quyết. (2) Cỡ chi phí lấy token của model 0,5B; model lớn hơn có thể dùng nhiều token hơn cho cùng một việc. "
    "(3) Cỡ chi phí và kích thước tệp không trả lời được «model mạnh hơn có đủ tốt không»: chưa có phép đo nào trên model ứng viên. (4) Cách đọc tên model đứng trước bốn ô giá của Anthropic được kiểm ở ba model cũ khớp giá tôi đã biết trước, không phải số trong repo. "
    "(5) Tự kiểm của cùng một phiên, chưa có người đọc độc lập.", ""]
c.counters(19, 19, 0, 5, 3, 19, "Sau một lần review 8; review gần nhất ở đầu lượt 23:42 ngày 11/12/2026")
c.tail("| AD-36 |", "còn gắn tên model cho giá OpenAI, bảng giá Gemini, rồi đóng | IN_PROGRESS",
       f"lượt {at} ngày {T['today']}: gắn tên model cho giá OpenAI, trích bảng giá Gemini, điền nốt gói, kiểm lại số bằng script; đóng ở mức {T['level']} | DONE")
kept = c.rows[c._line("| Việc kế |")]
kept = kept[kept.index("Kế thừa:"):].rstrip()[:-1].rstrip()
c.replace("| Hạng mục đang làm |", f"| Hạng mục đang làm | Không có hạng mục đang làm. `AD-36` đóng ở mức {T['level']} ở lượt {at}; gói XD-02 chờ chủ dự án quyết định. Lượt kế: ghi tiêu chí của M3 vào mục 9, mở phiếu 15 trường cho `AD-04` rồi làm `AD-04`. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
c.replace("| Việc kế |", f"| Việc kế | Mở M3 «bảo mật bắt buộc», vì phần làm được của M2 đã tạm đủ và phần còn lại chờ chủ dự án: (1) Ghi tiêu chí của M3 vào mục 9 (thẻ M3 ghi «Ghi tiêu chí vào đây trước khi bắt đầu»). (2) Mở phiếu 15 trường cho `AD-04` ở mục 8 rồi làm: đối chiếu tám phép thử âm bắt buộc với phép thử hiện có, ma trận phép thử → test, dòng thiếu được nêu. (3) `AD-05`: viết phép thử âm còn thiếu, mỗi dòng có test trên SQLite và PostgreSQL. "
         f"Chờ chủ dự án: XD-02 (chọn phương án; nếu D hoặc E thì khóa API, ngân sách, dữ liệu rời máy), AD-49, AD-50, AD-51 và AD-35 (hai brief, cách đọc câu cổng). {kept} |")
c.swap("| Chờ chủ dự án |", "gói đã có số đo nền và giá tra ngày 11/12/2026 (AD-36); cần quyết chọn phương án", f"gói đã có số đo nền và giá của Anthropic, OpenAI, RunPod, Gemini (tra ngày 11/12/2026; AD-36 đóng ở mức {T['level']}); cần quyết chọn phương án")
c.replace("| Lượt trước |", f"| Lượt trước | Lượt định kỳ 2026-12-12, {started} đến {at}: AD-36 nốt phần tra giá rồi đóng ở mức {T['level']}, không gọi mô hình ({calls['before']} trước, {calls['after']} sau), không tải trang mới. Đọc lại hai trang đã lưu bằng script: OpenAI gắn được tên cho cả {P['prices']} mức giá ({P['models']} model văn bản, mỗi model ba nhóm giá, nhãn nhóm không đọc được); "
         f"Gemini trích được bảng ở khối văn bản `noscript` (bốn model dẫn vào gói; trang ghi giá của một số model đổi từ {T['stop']}). Cỡ chi phí một lần chạy WF-03 ({num(K['tokens_in'])} token vào, {num(K['tokens_out'])} ra): từ {TEXT[LOW][0]} USD ({LOW}) đến {TEXT[HIGH][0]} USD ({HIGH}). "
         f"Gói XD-02 cập nhật trường «Chi phí», trạng thái và hai dòng bảng giá; phiếu của AD-36 chuyển sang lưu trữ phần E kèm kết quả và thách thức phản biện. Không đổi mã; bộ mặc định không chạy lại |")
c.replace("| Lịch |", f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất {T['today']} lúc {app['checked']}). Ứng dụng báo `enabled` {app['enabled']}, trạng thái `{app['status']}`. Mười chín lượt định kỳ có tiến triển tính đến lượt này; năm lượt không có khóa; review 8 gần nhất ở đầu lượt 23:42 ngày 11/12/2026, review kế tiếp sau năm lượt có tiến triển nữa |")
c.swap("| Sàn test |", "các lượt từ 23:01 đến 00:01 không đổi mã nên không chạy lại", f"các lượt từ 23:01 ngày 11/12/2026 đến {at} ngày {T['today']} không đổi mã nên không chạy lại")
c.swap("| Sàn test |", "từ đó đến lượt 00:01 không lượt nào", f"từ đó đến lượt {at} ngày {T['today']} không lượt nào")
checkpoint = next(line for line in flat(c.ledger).split("\n") if line.startswith("**Checkpoint cho lượt kế (ghi lúc "))
kept_tail = checkpoint[checkpoint.index("Điều kiện cần kiểm đầu lượt:"):].rstrip()
c.replace("**Checkpoint cho lượt kế (ghi lúc ", f"**Checkpoint cho lượt kế (ghi lúc {at} ngày {T['today']}).** Việc ưu tiên: mở M3 bằng `AD-04` theo dòng «Việc kế»; khóa lượt kế lấy bằng mã `AD-04`. Bắt đầu bằng: dòng «Việc kế», dòng `AD-04` và `AD-05` ở mục 7, thẻ M3 ở mục 9, phần liên quan của Master Instructions về phép thử âm. "
         "Việc của lượt: ghi tiêu chí M3 vào mục 9, mở phiếu 15 trường cho AD-04 ở mục 8, dựng ma trận tám phép thử âm bắt buộc → phép thử hiện có. Không gọi mô hình. Không có thao tác dang dở trong repo; cây sạch sau commit ghi sổ. Lab: hai container đang chạy, cơ sở dữ liệu ở lược đồ 27. "
         f"Bài học cần giữ: đọc ở [`AMC-AUTO-DEV-LESSONS.md`](AMC-AUTO-DEV-LESSONS.md); khâu chốt dùng `$W/tmp/run_close.py`, không viết script chốt mới. {kept_tail}")
c.swap("**M2 · Năng lực AI: đo thật và quyết định model.**", "`AD-36` (đang làm từ lượt 23:42).", f"`AD-36` đóng ở lượt {at} ngày {T['today']}, mức {T['level']}; phần còn lại của M2 chờ chủ dự án.")
c.swap("- AD-36: gói XD-02 đủ 11 trường", "và giá đã tra, có nguồn.", f"và giá đã tra, có nguồn. Đạt ở lượt định kỳ {at} ngày {T['today']}, mức {T['level']}: `docs/AMC-DECISION-PACKAGES.md` (XD-02 và bảng giá), nguồn ở lưu trữ phần C, chi tiết ở phần E.")
states = {}
for line in c.rows:
    m = re.match(r"^\| (AD-[0-9A-Z]+) \|.*\| (DONE|OPEN|IN_PROGRESS|BLOCKED-\w+) \|$", line)
    if m:
        states[m.group(2)] = states.get(m.group(2), 0) + 1
I = c.fact(items=sum(states.values()), done=states.get("DONE", 0), opened=states.get("OPEN", 0), working=states.get("IN_PROGRESS", 0), blocked=states.get("BLOCKED-OWNER", 0))
assert I["items"] == 52 and I["done"] == 12 and I["working"] == 0, I
c.replace("| Hạng mục của vòng tự động |", f"| Hạng mục của vòng tự động | {I['items']} hạng mục (AD-00 đến AD-51): DONE {I['done']}, OPEN {I['opened']}, IN_PROGRESS {I['working']}, BLOCKED {I['blocked']} (AD-35, AD-49, AD-50; chờ chủ dự án) |")
c.replace("| Kế tiếp |", "| Kế tiếp | M3: ghi tiêu chí vào mục 9, rồi AD-04 (ma trận phép thử âm) → AD-05. Chờ chủ dự án: XD-02, AD-49, AD-50, AD-51 và AD-35 (hai brief, cách đọc câu cổng). Kế thừa: AD-39 đến AD-45 theo thứ tự ưu tiên ở mục 5 |")

# --- archive ---------------------------------------------------------------------------------------------------------------
flash = GEM["Gemini 3.8 Flash"]
c.journal(f"| 2026-12-12, {started} đến {at} | AD-36 | AD-36 đóng ở mức {T['level']}, không gọi mô hình ({calls['before']} trước, {calls['after']} sau). Đọc lại hai trang đã lưu bằng script: OpenAI {P['models']} model văn bản ({openai_text}); Gemini bốn model dẫn vào gói, ví dụ Gemini 3.8 Flash vào {flash['in'][0]}, ra {flash['out'][0]}. "
          f"Cỡ chi phí một lần chạy WF-03 ({num(K['tokens_in'])} vào, {num(K['tokens_out'])} ra): từ {TEXT[LOW][0]} USD ({LOW}) đến {TEXT[HIGH][0]} USD ({HIGH}). Gói XD-02: trường «Chi phí», trạng thái, hai dòng bảng giá; phiếu chuyển sang phần E kèm kết quả và thách thức phản biện. | commit của lượt này | Không đổi mã nên không chạy lại bộ mặc định: sàn vẫn 972 thu thập, 635 đạt, 337 bỏ qua trên cây `b10ce4e` | "
          "M3: ghi tiêu chí vào mục 9, mở phiếu AD-04, dựng ma trận phép thử âm |")
c.decision(f"| 2026-12-12 | AD-36 đóng ở mức {T['level']}, không phải L3; mở M3 trong lúc phần còn lại của M2 chờ chủ dự án | Thang ở mục 4: L3 là «tích hợp đã xác minh»; gói XD-02 là tài liệu với số do script đối chiếu, không có tích hợp để xác minh. M3 không phụ thuộc quyết định XD-02 | Ghi L3 cho một gói tài liệu (như các hạng mục tài liệu trước đây); đợi chủ dự án quyết XD-02 rồi mới làm M3 (đứng im, không tạo giá trị) | "
           "Người đọc có thể coi M3 «chưa tới lúc» vì M2 chưa đóng; tiêu chí M3 phải ghi ở mục 9 trước khi bắt đầu | Vòng tự động, trong thẩm quyền; chủ dự án có thể bác |")
c.source(f"| 2026-12-12 | Tên model của {P['prices']} mức giá OpenAI; bảng giá Gemini | Bản lưu của hai trang tải lúc 23:49 ngày {T['day']}: `$W/evidence/AD-36/web/openai.html`, `gemini.html` (không tải lại) | Cao: đọc bằng script từ bản lưu; OpenAI: tên ở thẻ `h2` đứng trước thẻ giá; Gemini: bảng trong khối `noscript` dạng văn bản | OpenAI, USD mỗi 1M token (vào, vào từ cache, ra): {openai_text}. Gemini, bậc trả tiền của tab Standard: {gem_text} | XD-02 trường «Chi phí» và bảng giá |")
c.measure(f"| Cỡ chi phí một lần chạy WF-03, bổ sung ngày {T['today']} sau khi gắn tên OpenAI và trích Gemini (token của model 0,5B: {num(K['tokens_in'])} vào, {num(K['tokens_out'])} ra; giá ở `$W/evidence/AD-36/web/`) | "
          + "; ".join(f"{name}: {TEXT[name][0]} USD một lần chạy, {TEXT[name][1]} USD mỗi 1 000 lần" for name in COST) + ". |")

draft = subprocess.run(["git", "-C", str(REPO), "show", "2cd7959:docs/AMC-DECISION-PACKAGES.md"], capture_output=True, check=True).stdout.decode("utf-8").replace("\r\n", "\n")
c.trusted.update(m.group(0).replace(" ", "") for m in run_close.NUMBER.finditer(draft))  # numbers of the owner's draft before AD-36 are quoted, not written here
xd0 = next(i for i, line in enumerate(rows) if line.startswith("## XD-02 ·"))
full = [(n, issue) for n, line in enumerate(rows[xd0:]) for issue in c._check(line)]
print("whole package from XD-02: lines", len(rows) - xd0, "problems", len(full))
for n, issue in full:
    print("  FULL", n, issue)
print("package lines", len(new_package), "problems", len(problems))
for n, issue in problems:
    print("  ", n, issue)
if c.dry:
    for line in new_package:
        print(f"  NEW {line[:150]} … {line[-90:]}")
if not c.dry:
    assert not problems and not full, "fix the package lines first"
outcome = c.write()
if outcome == "written":
    with open(PACKAGE, "w", newline="") as handle:
        handle.write(eol.join(rows))
    print("package written")

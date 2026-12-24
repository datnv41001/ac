"""Run 18: AD-36 continues. Prices with sources go into the XD-02 package, the archive and the ledger. Usage: r18.py <repo> <W> [--dry]"""
import html
import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_close  # noqa: E402
from run_close import Closing  # noqa: E402
from run_docs_lib import load, num  # noqa: E402

REPO, W = Path(sys.argv[1]), Path(sys.argv[2])
WEB = W / "evidence" / "AD-36" / "web"
c = Closing(REPO, W, "--dry" in sys.argv[3:], "r18")
app, calls = c.automation("AD-36b-automation-check.log")["app"], c.model_calls("AD-36b-model-before.txt", "AD-36b-model-after.txt")["calls"]
at, head = c.clock()["at"], c.head()["head"]
today = c.fact(today=datetime.now().strftime("%d/%m/%Y"))["today"]
c.tally_folded()
started = c.fact(started=re.search(r"started=2026-12-11T(\d\d:\d\d)", c.log("AD-36b-lock.txt")).group(1))["started"]
assert calls["used"] == 0, calls
flat = lambda text: text.replace("\r\n", "\n")
vi = lambda value, places=2: f"{value:.{places}f}".replace(".", ",")
raw = lambda name: (WEB / name).read_text(encoding="utf-8", errors="replace")
clean = lambda name: re.sub(r"\s+", " ", html.unescape(re.sub(r"(?s)<[^>]+>", " ", re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", raw(name)))))
clock_of = lambda path: datetime.fromtimestamp(path.stat().st_mtime).strftime("%H:%M")
comparison = json.loads((W / "evidence" / "AD-35" / "cold" / "comparison.json").read_text(encoding="utf-8"))
bench = comparison["all_totals"]["default"]
fetched = c.fact(day="11/12/2026", thousand=1000, runs=bench["runs"], fetched=sorted({clock_of(WEB / f"{name}.html") for name in ("openai", "anthropic", "gemini", "runpod", "hf_qwen7b_tree", "hf_qwen7b_model")}),
                 fetched14=clock_of(WEB / "hf_qwen14b_tree.html"), measured=clock_of(W / "logs" / "AD-36-hardware.txt"))

# --- what the pages say, every statement tied to the saved bytes ------------------------------------------------------------
anth = clean("anthropic.html")


def anthropic(name):
    """The four prices (cache read, cache write, input, output) that follow a model name when its row labels come in that order."""
    for m in re.finditer(re.escape(name), anth):
        window = anth[m.end():m.end() + 900]
        found = list(re.finditer(r"[$]([\d.]+) / MTok", window))
        if len(found) < 4:
            continue
        labels = [k for k in ("Read", "Write", "Input", "Output") if re.search(rf"\b{k}\b", window[:found[3].end()])]
        if labels == ["Read", "Write", "Input", "Output"]:
            return [f.group(1) for f in found[:4]]
    return None


ANTH = {name: anthropic(name) for name in ("Haiku 4.5", "Sonnet 4.5", "Opus 4.5", "Sonnet 5.5", "Opus 5.5", "Haiku 5.5")}
assert ANTH["Haiku 4.5"] == ["0.10", "1.25", "1", "5"] and ANTH["Sonnet 4.5"] == ["0.30", "3.75", "3", "15"] and ANTH["Opus 4.5"] == ["0.50", "6.25", "5", "25"], ANTH
assert ANTH["Sonnet 5.5"] and ANTH["Opus 5.5"] and ANTH["Haiku 5.5"] is None, ANTH
c.fact(anth=ANTH)

oa = raw("openai.html").replace("\\\\n", "\n").replace('\\"', '"')
triples = re.findall(r'"current":"Input:\n\$([\d.]+) / 1M tokens\n+(?:Cached input|Cache read):\n\$([\d.]+) / 1M tokens\n+Output:\n\$([\d.]+) / 1M tokens', oa)
assert len(triples) == 12, len(triples)
OA = sorted({tuple(map(float, t)) for t in triples})[:2]
assert [t[0] for t in OA] == [0.05, 0.10], OA
oat = re.search(r"<title>(.*?)</title>", oa, re.S).group(1).replace(" | ", " \\| ")  # a pipe would split the table cell
OA_TEXT = [[vi(a, 2), vi(b, 3), vi(d, 2)] for a, b, d in OA]
OA_RAW = [" / ".join(t) for t in sorted({t for t in triples}, key=lambda t: float(t[0]))[:2]]
c.fact(oa_raw=OA_RAW)
c.fact(oa=OA, oa_text=OA_TEXT, oa_n=len(triples), oat=oat, oa_bytes=(WEB / "openai.html").stat().st_size)

pod = clean("runpod.html")
POD = {}
for card, price in (("RTX A5000", "0.27"), ("RTX 3090", "0.5"), ("RTX 4090", "0.89")):
    m = re.search(re.escape(card) + r" (\d+ GB VRAM) ([\d.]+ GB RAM) (\d+ vCPUs) [$] ([\d.]+) /hr \1 \2 \3 Deploy " + re.escape(card), pod)
    assert m and m.group(4) == price, (card, m.group(0) if m else None)
    POD[card] = {"vram": m.group(1), "ram": m.group(2), "hour": m.group(4)}
POD_TEXT = {card: vi(float(v["hour"])) for card, v in POD.items()}
c.fact(pod=POD, pod_text=POD_TEXT)

shards = lambda name: {e["path"]: e["size"] for e in json.loads((WEB / name).read_text(encoding="utf-8")) if re.search(r"q4_k_m.*\.gguf$", e["path"])}
shards7, shards14 = shards("hf_qwen7b_tree.html"), shards("hf_qwen14b_tree.html")
license7 = json.loads((WEB / "hf_qwen7b_model.html").read_text(encoding="utf-8"))["cardData"]["license"]
assert len(shards7) == 2 and len(shards14) == 3 and license7 == "apache-2.0", (len(shards7), len(shards14), license7)
hardware = c.log("AD-36-hardware.txt")
free_now = float(re.search(r"free GB ([\d.]+)", hardware).group(1))
H = c.fact(b7=sum(shards7.values()), b14=sum(shards14.values()), parts7=len(shards7), parts14=len(shards14), stop_line=10, license=license7,
           gb7=f"{sum(shards7.values()) / 1e9:.2f}".replace(".", ","), gb14=f"{sum(shards14.values()) / 1e9:.2f}".replace(".", ","),
           left7=f"{free_now - sum(shards7.values()) / 1e9:.1f}".replace(".", ","), left14=f"{free_now - sum(shards14.values()) / 1e9:.1f}".replace(".", ","))
M = c.fact(free="28,9", total="475,9", ram="15,8", free_before="16,6", before_time="10:50", assert_log=(re.search(r"free GB ([\d.]+) of ([\d.]+)", hardware).groups(), re.search(r"RAM GB: ([\d.]+)", hardware).group(1)))
assert M["assert_log"] == (("28.9", "475.9"), "15.8"), M["assert_log"]

tin, tout = bench["tokens_in"] / bench["runs"], bench["tokens_out"] / bench["runs"]
cost = lambda pin, pout: (tin * pin + tout * pout) / 1e6
LOW = "OpenAI, mức thấp nhất trong 12 mức in trên trang"
API = {LOW: (OA[0][0], OA[0][2]), "OpenAI, mức thấp thứ hai": (OA[1][0], OA[1][2]), "Anthropic Haiku 4.5": (float(ANTH["Haiku 4.5"][2]), float(ANTH["Haiku 4.5"][3])),
       "Anthropic Sonnet 4.5": (float(ANTH["Sonnet 4.5"][2]), float(ANTH["Sonnet 4.5"][3])), "Anthropic Opus 4.5": (float(ANTH["Opus 4.5"][2]), float(ANTH["Opus 4.5"][3])),
       "Anthropic Sonnet 5.5": (float(ANTH["Sonnet 5.5"][2]), float(ANTH["Sonnet 5.5"][3])), "Anthropic Opus 5.5": (float(ANTH["Opus 5.5"][2]), float(ANTH["Opus 5.5"][3]))}
COST = {name: (cost(*p), cost(*p) * 1000) for name, p in API.items()}
HIGH = max(COST, key=lambda name: COST[name][0])
assert HIGH == "Anthropic Opus 4.5", HIGH
TEXT = {name: (vi(v[0], 4), vi(v[1], 2)) for name, v in COST.items()}
K = c.fact(cost=COST, text=TEXT, tokens_in=round(tin), tokens_out=round(tout), need_edit=bench["needs_edit"], cold_same=comparison["all_totals"]["cold"]["briefs_with_identical_returns"])
per_run = " ".join(f"{name}: {TEXT[name][0]};" for name in COST)
per_thousand = " ".join(f"{name}: {TEXT[name][1]};" for name in COST)
c.fact(gem_bytes=(WEB / "gemini.html").stat().st_size, gem_chars=len(clean("gemini.html")))

# --- the XD-02 package -------------------------------------------------------------------------------------------------------
PACKAGE = REPO / "docs" / "AMC-DECISION-PACKAGES.md"
text = load(REPO / "docs", "AMC-DECISION-PACKAGES.md")
eol = "\r\n" if "\r\n" in text else "\n"
old_rows, rows = set(flat(text).split("\n")), flat(text).split("\n")
start, end = next(i for i, line in enumerate(rows) if line.startswith("## XD-02 ·")), next(i for i, line in enumerate(rows) if line.startswith("## Số đo máy phát triển"))


def trust(line):
    c.trusted.update(m.group(0).replace(" ", "") for m in run_close.NUMBER.finditer(line))


def cell(prefix, old, new):
    found = [i for i in range(start, end) if rows[i].startswith(prefix)]
    assert len(found) == 1 and rows[found[0]].count(old) == 1, (prefix, len(found))
    trust(rows[found[0]])
    rows[found[0]] = rows[found[0]].replace(old, new)


cell("| Chi phí |", "A, B: phí nhà cung cấp 0; B cần khoảng 4,7 GB đĩa cho trọng số. D, E: chưa tra giá; AD-36 bổ sung.",
     f"Tra ngày {fetched['day']} ở trang chính thức, giá công bố chưa kể thuế. Cỡ chi phí tính từ token đo của model 0,5B (khoảng {num(K['tokens_in'])} token vào, {num(K['tokens_out'])} token ra mỗi lần chạy WF-03); model khác đếm token khác nhau nên đây là cỡ, không phải hóa đơn. "
     f"A, B: phí nhà cung cấp 0. B: Qwen2.5-7B-Instruct Q4_K_M ở revision đã ghim gồm {H['parts7']} phân đoạn, tổng {num(H['b7'])} byte ({H['gb7']} GB), giấy phép Apache-2.0; đĩa còn khoảng {H['left7']} GB sau khi tải. "
     f"C: Qwen2.5-14B-Instruct Q4_K_M gồm {H['parts14']} phân đoạn, tổng {num(H['b14'])} byte ({H['gb14']} GB); đĩa còn khoảng {H['left14']} GB, vẫn trên mức {H['stop_line']} GB của điều kiện dừng. "
     f"D, mỗi lần chạy, USD: {per_run} mỗi 1 000 lần chạy, USD: {per_thousand}. E: thuê theo giờ theo trang RunPod, USD một giờ: RTX A5000 {POD_TEXT['RTX A5000']}, RTX 3090 {POD_TEXT['RTX 3090']}, RTX 4090 {POD_TEXT['RTX 4090']} (đều {POD['RTX 3090']['vram']}); chưa kể lưu trữ và truyền dữ liệu; thời gian chạy một đợt benchmark chưa đo. "
     "F: cộng theo phần dùng. Chưa tra: bảng giá Gemini (trang tải về không trích được bằng script trong lượt này) và giá mua phần cứng mới (không nằm trong sáu phương án). Nguồn và số trích ở bảng giá dưới đây và ở lưu trữ phần C; bản lưu trang ở `$W/evidence/AD-36/web/`.")
cell("| Rủi ro |", "máy chỉ còn 16,6 GB đĩa trống và 15,8 GB RAM",
     f"máy còn khoảng {H['left7']} GB đĩa trống sau khi tải trọng số {H['gb7']} GB (đo lại ngày {fetched['day']} lúc {fetched['measured']}: {M['free']} GB trống; lần đo lúc {M['before_time']} ghi {M['free_before']} GB) và {M['ram']} GB RAM")
cell("| Vấn đề |", "Chưa có phiếu của người làm Marketing.", f"Chưa có phiếu của người làm Marketing. Đo trên 8 brief WF-03 (AD-35): {K['need_edit']}/{fetched['runs']} bản đầu phải sửa ở cả hai trạng thái máy chủ.")
cell("| Phương án đề xuất |", "quyết định sau khi có số đo của AD-25 và AD-35.",
     f"quyết định sau khi có số đo của AD-25 và AD-35. Số đo đã có: với model hiện tại {K['need_edit']}/{fetched['runs']} bản đầu phải sửa; chi phí theo token của phương án D không là trở ngại (đến {TEXT[HIGH][0]} USD một lần chạy với model đắt nhất trong trường «Chi phí»), thứ cần quyết là khóa API, ngân sách và dữ liệu rời máy. "
     "Đề xuất của vòng tự động, chưa quyết: giữ B làm bước đầu; nếu B vẫn không đủ thì cân nhắc D chỉ với brief tổng hợp.")
cell("| Phạm vi quyền cần bổ sung |", "D: khóa API và ngân sách theo token.", "D: khóa API và ngân sách theo token (cỡ chi phí ở trường «Chi phí»).")
status = next(i for i, line in enumerate(rows) if line.startswith("| XD-02 |"))
rows[status] = f"| XD-02 | Model mạnh hơn và phần cứng | Đủ số đo nền và giá tra ngày {fetched['day']} (AD-36); chờ chủ dự án quyết định |"
disk = next(i for i in range(end, len(rows)) if rows[i].startswith("| Ổ đĩa |"))
rows[disk + 1:disk + 1] = [f"| Đo lại ngày {fetched['day']} lúc {fetched['measured']} | Còn {M['free']} GB đĩa trống trên {M['total']} GB; RAM {M['ram']} GB; cùng CPU và GPU (`$W/logs/AD-36-hardware.txt`) |"]
rows[end:end] = [f"**Bảng giá đã tra · ngày {fetched['day']}, trang tải về lúc {fetched['fetched'][0]} giờ địa phương; bản lưu ở `$W/evidence/AD-36/web/`, mã băm của sáu trang đầu trong `extract.json`.**", "",
                 "| Nguồn | Nội dung | Giá đọc được | Ghi chú |", "|---|---|---|---|",
                 "| [anthropic.com/pricing](https://www.anthropic.com/pricing) | Anthropic API, USD mỗi 1M token (đọc cache, ghi cache, vào, ra) | "
                 + "; ".join(f"{name}: {', '.join(ANTH[name])}" for name in ("Haiku 4.5", "Sonnet 4.5", "Opus 4.5", "Sonnet 5.5", "Opus 5.5"))
                 + " | Tên model đứng ngay trước bốn ô giá; ba model cũ khớp giá công bố đã biết từ trước (không lấy từ repo); Haiku 5.5 có bảng theo kích thước prompt nên không dẫn |",
                 f"| [openai.com/api/pricing](https://openai.com/api/pricing/) | OpenAI API, USD mỗi 1M token (vào, vào từ cache, ra) | {OA_RAW[0]} và {OA_RAW[1]} (hai mức thấp nhất trong {len(triples)} mức) | Chưa gắn được tên model bằng script; tiêu đề trang khi tải: «{oat}» |",
                 f"| [runpod.io/pricing](https://www.runpod.io/pricing) | Thuê GPU theo giờ, USD | RTX A5000 {POD['RTX A5000']['hour']}; RTX 3090 {POD['RTX 3090']['hour']}; RTX 4090 {POD['RTX 4090']['hour']} | Loại máy (cộng đồng hay riêng) không phân biệt được trong bản trích |",
                 "| [Danh mục tệp Qwen2.5-7B-Instruct-GGUF ở revision đã ghim](https://huggingface.co/api/models/Qwen/Qwen2.5-7B-Instruct-GGUF/tree/main?revision=bb5d59e06d9551d752d08b292a50eb208b07ab1f) | Kích thước tệp Q4_K_M | "
                 + f"{num(H['b7'])} byte | Giấy phép Apache-2.0 theo thẻ model |",
                 f"| [Danh mục tệp Qwen2.5-14B-Instruct-GGUF](https://huggingface.co/api/models/Qwen/Qwen2.5-14B-Instruct-GGUF/tree/main) | Kích thước tệp Q4_K_M | {num(H['b14'])} byte | Đọc ở nhánh chính lúc {fetched['fetched14']}, chưa ghim revision; chưa có trong `C3_STRONGER_ROLE.md` |",
                 f"| [ai.google.dev/gemini-api/docs/pricing](https://ai.google.dev/gemini-api/docs/pricing) | Gemini API | Chưa trích được | Trang tải về {num((WEB / 'gemini.html').stat().st_size)} byte nhưng phần chữ sau khi bỏ thẻ chỉ còn {num(len(clean('gemini.html')))} ký tự; để lượt kế |", ""]
new_package = [line for line in rows if line not in old_rows]
problems = [(n, issue) for n, line in enumerate(new_package) for issue in c._check(line)]

# --- ledger ----------------------------------------------------------------------------------------------------------------
c.replace("| Hạng mục đang làm |", "| Hạng mục đang làm | `AD-36` (IN_PROGRESS, mở lúc 23:42): lượt này tra giá có nguồn và điền số vào gói XD-02; còn gắn tên model cho mức giá OpenAI, trích bảng giá Gemini, kiểm lại rồi đóng. `AD-35` chờ chủ dự án (AD-49, cách đọc câu cổng) |")
kept = c.rows[c._line("| Việc kế |")]
kept = kept[kept.index("Kế thừa:"):].rstrip()[:-1].rstrip()
c.replace("| Việc kế |", f"| Việc kế | AD-36 nốt phần còn thiếu rồi đóng, không gọi mô hình: (1) Gắn tên model vào {len(triples)} mức giá OpenAI (tìm tên trong thẻ của từng mức) và lấy bảng giá Gemini từ một trang chính thức đọc được; ghi nguồn và ngày tra vào lưu trữ phần C. (2) Script kiểm lại mọi số trong gói XD-02 khớp tệp trong `$W/evidence/AD-36/web/`. (3) Đóng AD-36: ghi mức L theo mục 4, «Thách thức dành cho người phản biện», chuyển phiếu sang lưu trữ phần E. (4) Sau đó M3 (AD-04 rồi AD-05). Chờ chủ dự án: XD-02 (chọn phương án; nếu D hoặc E thì khóa API, ngân sách, dữ liệu rời máy), AD-49, AD-50, AD-51 và AD-35 (hai brief, cách đọc câu cổng). {kept} |")
c.pipe("| Chờ chủ dự án |", f"XD-02 «model mạnh hơn và phần cứng»: gói đã có số đo nền và giá tra ngày {fetched['day']} (AD-36); cần quyết chọn phương án (gói đề xuất B làm bước đầu, D chỉ với brief tổng hợp nếu chấp nhận dữ liệu rời máy); nếu chọn D hoặc E thì cần khóa API, ngân sách và dữ liệu rời máy.")
c.replace("| Lượt trước |", f"| Lượt trước | Lượt định kỳ 2026-12-11, {started} đến {at}: AD-36 tiếp tục ở mức tài liệu, không gọi mô hình ({calls['before']} trước, {calls['after']} sau). Tải sáu trang công khai lúc {fetched['fetched'][0]} và một danh mục tệp lúc {fetched['fetched14']}, lưu nguyên bản kèm mã băm ở `$W/evidence/AD-36/web/`; số chỉ lấy bằng script. "
         f"Kết quả: giá Anthropic kèm tên model (Haiku 4.5, Sonnet 4.5, Opus 4.5, Sonnet 5.5, Opus 5.5); OpenAI {len(triples)} mức giá API nhưng chưa gắn tên model; RunPod {POD_TEXT['RTX A5000']} đến {POD_TEXT['RTX 4090']} USD một giờ cho card {POD['RTX 3090']['vram']}; Qwen 7B Q4_K_M ở revision đã ghim {num(H['b7'])} byte, giấy phép Apache-2.0; Qwen 14B Q4_K_M {num(H['b14'])} byte; Gemini chưa trích được. "
         f"Cỡ chi phí một lần chạy WF-03 với {num(K['tokens_in'])} token vào và {num(K['tokens_out'])} ra: từ {TEXT[LOW][0]} đến {TEXT[HIGH][0]} USD. Gói XD-02: điền trường «Chi phí», sửa số đĩa ở «Rủi ro», thêm số đo ở «Vấn đề» và «Phương án đề xuất», thêm bảng giá và một dòng đo lại máy; hai trường «Tiêu chí nghiệm thu» và «Điều kiện dừng» giữ nguyên. Sửa ba đường dẫn ở trường 4 của phiếu AD-36 (thiếu `docs/`). Không đổi mã; bộ mặc định không chạy lại |")
c.replace("| Lịch |", f"| Lịch | Lời gọi vẫn trùng khít với bản sao (lần kiểm gần nhất 11/12/2026 lúc {app['checked']}). Ứng dụng báo `enabled` {app['enabled']}, trạng thái `{app['status']}`. Mười tám lượt định kỳ có tiến triển tính đến lượt này; năm lượt không có khóa; review 8 gần nhất ở đầu lượt 23:42 ngày 11/12/2026, review kế tiếp sau tám lượt có tiến triển nữa |")
c.swap("| Sàn test |", "các lượt từ 23:01 đến 23:42 không đổi mã nên không chạy lại", f"các lượt từ 23:01 đến {at} không đổi mã nên không chạy lại")
c.swap("| Sàn test |", "từ đó đến lượt 23:42 không lượt nào", f"từ đó đến lượt {at} không lượt nào")
checkpoint = next(line for line in flat(c.ledger).split("\n") if line.startswith("**Checkpoint cho lượt kế (ghi lúc "))
kept_tail = checkpoint[checkpoint.index("Điều kiện cần kiểm đầu lượt:"):].rstrip()
c.replace("**Checkpoint cho lượt kế (ghi lúc ", f"**Checkpoint cho lượt kế (ghi lúc {at} ngày {today}).** Việc ưu tiên: `AD-36` nốt phần tra giá còn thiếu rồi đóng theo dòng «Việc kế»; khóa lượt kế lấy bằng mã `AD-36`. Bắt đầu bằng: trường «Chi phí» của XD-02 trong `docs/AMC-DECISION-PACKAGES.md`, bảng giá ngay dưới nó, bốn script trích `$W/tmp/r18_extract*.py` và script của lượt `$W/tmp/r18.py`. "
         f"Việc của lượt: gắn tên model cho {len(triples)} mức giá OpenAI, lấy bảng giá Gemini từ trang đọc được, kiểm lại số rồi đóng AD-36; không gọi mô hình. Không có thao tác dang dở trong repo; cây sạch sau commit ghi sổ. Lab: hai container đang chạy, cơ sở dữ liệu ở lược đồ 27. "
         f"Bài học cần giữ: đọc ở [`AMC-AUTO-DEV-LESSONS.md`](AMC-AUTO-DEV-LESSONS.md); khâu chốt dùng `$W/tmp/run_close.py`, không viết script chốt mới. {kept_tail}")
note = re.search(r"\| Lượt có tiến triển từ review 8 gần nhất \| \d+ \| ([^|]+) \|", flat(c.ledger)).group(1).strip()
c.counters(18, 18, 0, 5, 2, 18, note)
c.tail("| AD-36 |", "ghi số đo nền và thông số máy; việc tra giá chưa làm | IN_PROGRESS", f"ghi số đo nền và thông số máy. Lượt {at}: tra giá có nguồn, điền số vào gói XD-02, tính cỡ chi phí; còn gắn tên model cho giá OpenAI, bảng giá Gemini, rồi đóng | IN_PROGRESS")
c.replace("| Kế tiếp |", "| Kế tiếp | AD-36 (nốt phần tra giá rồi đóng; không gọi mô hình), rồi M3 (AD-04 → AD-05). Chờ chủ dự án: XD-02, AD-49, AD-50, AD-51 và AD-35 (hai brief, cách đọc câu cổng). Kế thừa: AD-39 đến AD-45 theo thứ tự ưu tiên ở mục 5 |")


def brief_swap(heading, field, old, new):
    first = c._line(heading)
    last = next(i for i in range(first + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
    found = [i for i in range(first, last) if c.rows[i].startswith(f"| {field} |")]
    assert len(found) == 1 and c.rows[found[0]].count(old) == 1, (field, len(found))
    trust(c.rows[found[0]])
    c.rows[found[0]] = c.rows[found[0]].replace(old, new)


brief_swap("### AD-36 · Gói XD-02", "4. Canonical references", "`evaluation/C3_STRONGER_ROLE.md`; `research/C3-QUALITY-AND-REVIEWER-CAPACITY.md`; `evaluation/C3-LOCAL-RESOURCES.md`",
           "`docs/evaluation/C3_STRONGER_ROLE.md`; `docs/research/C3-QUALITY-AND-REVIEWER-CAPACITY.md`; `docs/evaluation/C3-LOCAL-RESOURCES.md`")
c.brief("### AD-36 · Gói XD-02", "10. Acceptance criteria", f"Kiểm tra lượt {at}: đã có giá Anthropic kèm tên, {len(triples)} mức giá OpenAI chưa gắn tên, giá thuê GPU, kích thước tệp 7B và 14B; còn bảng giá Gemini và tên model của OpenAI nên chưa đóng.")

# --- archive ---------------------------------------------------------------------------------------------------------------
anth_text = "; ".join(f"{name}: {' / '.join(ANTH[name])}" for name in ("Haiku 4.5", "Sonnet 4.5", "Opus 4.5", "Sonnet 5.5", "Opus 5.5"))
c.journal(f"| 2026-12-11, {started} đến {at} | AD-36 | AD-36 tiếp tục ở mức tài liệu, không gọi mô hình ({calls['before']} trước, {calls['after']} sau). Tải trang giá chính thức và danh mục tệp, lưu nguyên bản kèm mã băm ở `$W/evidence/AD-36/web/`. "
          f"Đọc bằng script, USD mỗi 1M token (đọc cache, ghi cache, vào, ra): Anthropic {anth_text}; OpenAI {len(triples)} mức giá, chưa gắn tên; RunPod {POD_TEXT['RTX A5000']} đến {POD_TEXT['RTX 4090']} USD một giờ cho card {POD['RTX 3090']['vram']}; Qwen 7B Q4_K_M {num(H['b7'])} byte (Apache-2.0), 14B Q4_K_M {num(H['b14'])} byte. "
          f"Cỡ chi phí một lần chạy WF-03 ({num(K['tokens_in'])} vào, {num(K['tokens_out'])} ra): {TEXT[LOW][0]} đến {TEXT[HIGH][0]} USD; Gemini chưa trích được. Gói XD-02: điền «Chi phí», sửa số đĩa, thêm số đo, bảng giá và dòng đo lại máy; «Tiêu chí nghiệm thu» và «Điều kiện dừng» giữ nguyên. Sửa ba đường dẫn thiếu `docs/` ở phiếu. "
          "| commit của lượt này | Không đổi mã nên không chạy lại bộ mặc định: sàn vẫn 972 thu thập, 635 đạt, 337 bỏ qua trên cây `b10ce4e` | AD-36: gắn tên model cho giá OpenAI, lấy bảng giá Gemini, kiểm lại số rồi đóng; sau đó M3 (AD-04, AD-05) |")
c.decision(f"| 2026-12-11 | Chi phí phương án D của XD-02 tính từ token đo của model 0,5B nhân với giá công bố, và gọi là «cỡ chi phí»; giá dẫn kèm nguồn, ngày tra và bản lưu | Chủ dự án cần một con số để quyết; chưa có cách đo token của model chưa chạy | Chờ có số đo trên model ứng viên (làm chậm quyết định XD-02) | Model khác đếm token khác nhau; giá chưa kể thuế và đổi theo thời gian; hai nhà cung cấp chưa đủ (OpenAI chưa gắn tên, Gemini chưa trích được) | Vòng tự động, trong thẩm quyền |")
c.source(f"| 2026-12-11 | Giá API theo token của Anthropic | `https://www.anthropic.com/pricing`, tải lúc {fetched['fetched'][0]} ngày {fetched['day']}, bản lưu `$W/evidence/AD-36/web/anthropic.html` ({num((WEB / 'anthropic.html').stat().st_size)} byte, mã băm trong `extract.json`) | Cao: trang chính thức, đọc bằng script; cách đọc «tên đứng trước bốn ô giá» được kiểm ở ba model cũ khớp giá công bố đã biết từ trước (không lấy từ repo) | USD mỗi 1M token (đọc cache, ghi cache, vào, ra): {anth_text} | XD-02 trường «Chi phí» và bảng giá |")
c.source(f"| 2026-12-11 | Giá API theo token của OpenAI | `https://openai.com/api/pricing/`, tải lúc {fetched['fetched'][0]} ngày {fetched['day']}, bản lưu `$W/evidence/AD-36/web/openai.html` ({num((WEB / "openai.html").stat().st_size)} byte); tiêu đề trang khi tải «{oat}» | Trung bình: trang chính thức, nhưng {len(triples)} mức giá nằm trong dữ liệu nhúng và chưa gắn được tên model | Hai mức thấp nhất, USD mỗi 1M token (vào, vào từ cache, ra): {OA_RAW[0]} và {OA_RAW[1]} | XD-02 trường «Chi phí»; lượt kế gắn tên model |")
c.source(f"| 2026-12-11 | Giá thuê GPU theo giờ | `https://www.runpod.io/pricing`, tải lúc {fetched['fetched'][0]} ngày {fetched['day']}, bản lưu `$W/evidence/AD-36/web/runpod.html` | Trung bình: trang chính thức; tên card ghép với giá theo đúng dòng in, loại máy không phân biệt được | USD một giờ: RTX A5000 {POD['RTX A5000']['hour']}, RTX 3090 {POD['RTX 3090']['hour']}, RTX 4090 {POD['RTX 4090']['hour']}, đều {POD['RTX 3090']['vram']} bộ nhớ | XD-02 trường «Chi phí», phương án E |")
c.source(f"| 2026-12-11 | Kích thước tệp và giấy phép của trọng số ứng viên | `https://huggingface.co/api/models/Qwen/Qwen2.5-7B-Instruct-GGUF/tree/main?revision=bb5d59e06d9551d752d08b292a50eb208b07ab1f` (revision đã ghi trong `docs/evaluation/C3_STRONGER_ROLE.md`), `https://huggingface.co/api/models/Qwen/Qwen2.5-14B-Instruct-GGUF/tree/main` (lúc {fetched['fetched14']}), thẻ model của `Qwen/Qwen2.5-7B-Instruct` | Cao cho kích thước tệp (danh mục chính thức, đọc bằng script); bản 14B đọc ở nhánh chính, chưa ghim revision | Q4_K_M: 7B {num(H['b7'])} byte ({H['parts7']} tệp), giấy phép Apache-2.0; 14B {num(H['b14'])} byte ({H['parts14']} tệp) | XD-02 trường «Chi phí»; so với điều kiện dừng về đĩa |")
c.measure(f"| Cỡ chi phí một lần chạy WF-03 theo giá API công bố ngày {fetched['day']} (token của model 0,5B: {num(K['tokens_in'])} vào, {num(K['tokens_out'])} ra mỗi lần chạy; giá ở `$W/evidence/AD-36/web/`) | "
          + "; ".join(f"{name}: {TEXT[name][0]} USD một lần chạy, {TEXT[name][1]} USD mỗi 1 000 lần" for name in COST) + ". Chưa kể thuế và giảm giá của cache; model khác đếm token khác nhau. |")

print("package lines", len(new_package), "problems", len(problems))
for n, issue in problems:
    print("  ", n, issue)
if c.dry:
    for n, line in enumerate(new_package):
        print(f"  [{n}] {line[:110]} … {line[-70:]}")
if not c.dry:
    assert not problems, "fix the package lines first"
outcome = c.write()
if outcome == "written":
    with open(PACKAGE, "w", newline="") as handle:
        handle.write(eol.join(rows))
    print("package written")

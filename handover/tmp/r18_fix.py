"""Run-18 wording fixes applied by exact context (several small edits, each asserted). Usage: r18_fix.py <tmp folder>"""
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "r18.py"
text = open(path, encoding="utf-8", newline="").read()


def swap(old, new, count=1):
    global text
    assert text.count(old) == count, (old[:70], text.count(old))
    text = text.replace(old, new)


swap('OA_TEXT = [[vi(a, 2), vi(b, 3), vi(d, 2)] for a, b, d in OA]',
     'OA_TEXT = [[vi(a, 2), vi(b, 3), vi(d, 2)] for a, b, d in OA]\nOA_RAW = [" / ".join(t) for t in sorted({t for t in triples}, key=lambda t: float(t[0]))[:2]]\nc.fact(oa_raw=OA_RAW)')
swap('c.fact(pod=POD)', 'POD_TEXT = {card: vi(float(v["hour"])) for card, v in POD.items()}\nc.fact(pod=POD, pod_text=POD_TEXT)')
swap('LOW, HIGH = "OpenAI, mức thấp nhất trong 12 mức in trên trang", "Anthropic Opus 5.5"\nAPI = {LOW: (OA[0][0], OA[0][2]),',
     'LOW = "OpenAI, mức thấp nhất trong 12 mức in trên trang"\nAPI = {LOW: (OA[0][0], OA[0][2]),')
swap('       "Anthropic Sonnet 5.5": (float(ANTH["Sonnet 5.5"][2]), float(ANTH["Sonnet 5.5"][3])), HIGH: (float(ANTH["Opus 5.5"][2]), float(ANTH["Opus 5.5"][3]))}',
     '       "Anthropic Sonnet 5.5": (float(ANTH["Sonnet 5.5"][2]), float(ANTH["Sonnet 5.5"][3])), "Anthropic Opus 5.5": (float(ANTH["Opus 5.5"][2]), float(ANTH["Opus 5.5"][3]))}')
swap('TEXT = {name: (vi(v[0], 4), vi(v[1], 2)) for name, v in COST.items()}',
     'HIGH = max(COST, key=lambda name: COST[name][0])\nassert HIGH == "Anthropic Opus 4.5", HIGH\nTEXT = {name: (vi(v[0], 4), vi(v[1], 2)) for name, v in COST.items()}')
swap("RTX A5000 {POD['RTX A5000']['hour']}, RTX 3090 {POD['RTX 3090']['hour']}, RTX 4090 {POD['RTX 4090']['hour']} (đều {POD['RTX 3090']['vram']})",
     "RTX A5000 {POD_TEXT['RTX A5000']}, RTX 3090 {POD_TEXT['RTX 3090']}, RTX 4090 {POD_TEXT['RTX 4090']} (đều {POD['RTX 3090']['vram']})")
swap("RunPod {POD['RTX A5000']['hour']} đến {POD['RTX 4090']['hour']} USD một giờ cho card {POD['RTX 3090']['vram']}", "RunPod {POD_TEXT['RTX A5000']} đến {POD_TEXT['RTX 4090']} USD một giờ cho card {POD['RTX 3090']['vram']}", count=2)
swap('f"| [runpod.io/pricing](https://www.runpod.io/pricing) | Thuê GPU theo giờ, USD | RTX A5000 {POD[\'RTX A5000\'][\'hour\']}; RTX 3090 {POD[\'RTX 3090\'][\'hour\']}; RTX 4090 {POD[\'RTX 4090\'][\'hour\']} |',
     'f"| [runpod.io/pricing](https://www.runpod.io/pricing) | Thuê GPU theo giờ, USD | RTX A5000 {POD[\'RTX A5000\'][\'hour\']}; RTX 3090 {POD[\'RTX 3090\'][\'hour\']}; RTX 4090 {POD[\'RTX 4090\'][\'hour\']} |')
swap('f"| [openai.com/api/pricing](https://openai.com/api/pricing/) | OpenAI API, USD mỗi 1M token (vào, vào từ cache, ra) | {\' / \'.join(OA_TEXT[0])} và {\' / \'.join(OA_TEXT[1])} (hai mức thấp nhất trong {len(triples)} mức) |',
     'f"| [openai.com/api/pricing](https://openai.com/api/pricing/) | OpenAI API, USD mỗi 1M token (vào, vào từ cache, ra) | {OA_RAW[0]} và {OA_RAW[1]} (hai mức thấp nhất trong {len(triples)} mức) |')
swap('(vào, vào từ cache, ra): {\' / \'.join(OA_TEXT[0])} và {\' / \'.join(OA_TEXT[1])} |', '(vào, vào từ cache, ra): {OA_RAW[0]} và {OA_RAW[1]} |')
swap('+ " | Tên model đứng ngay trước bốn ô giá; ba model cũ khớp giá công bố đã biết; Haiku 5.5 có bảng theo kích thước prompt nên không dẫn |"',
     '+ " | Tên model đứng ngay trước bốn ô giá; ba model cũ khớp giá công bố đã biết từ trước (không lấy từ repo); Haiku 5.5 có bảng theo kích thước prompt nên không dẫn |"')
swap('cách đọc «tên đứng trước bốn ô giá» được kiểm ở ba model có giá đã biết |', 'cách đọc «tên đứng trước bốn ô giá» được kiểm ở ba model cũ khớp giá công bố đã biết từ trước (không lấy từ repo) |')
swap('anth_text = "; ".join(f"{name} {\', \'.join(ANTH[name])}" for name in', 'anth_text = "; ".join(f"{name}: {\' / \'.join(ANTH[name])}" for name in')
open(path, "w", encoding="utf-8", newline="").write(text)
print("fixed")

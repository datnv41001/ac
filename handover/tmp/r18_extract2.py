"""Second pass: model names next to the Anthropic prices, and price patterns in the raw bytes of the OpenAI and Gemini pages.
Usage: r18_extract2.py <evidence web folder> <out json>"""
import json
import re
import sys
from pathlib import Path

D, OUT = Path(sys.argv[1]), Path(sys.argv[2])
result = {}

raw = (D / "anthropic.html").read_text(encoding="utf-8", errors="replace")
raw = re.sub(r"(?is)<(script|style|noscript|svg)\b.*?</\1>", " ", raw)
raw = re.sub(r"(?i)</t[dh]>", " ¦ ", raw)
raw = re.sub(r"(?i)</tr>|<br\s*/?>|</p>|</li>|</h\d>", "\n", raw)
raw = re.sub(r"(?s)<[^>]+>", " ", raw)
import html
lines = [re.sub(r"\s+", " ", line).strip() for line in html.unescape(raw).split("\n")]
lines = [line for line in lines if line]
pairs = []
for i, line in enumerate(lines):
    m = re.search(r"\$(\d+(?:\.\d+)?) / MTok", line)
    if m:
        before = [x for x in lines[max(0, i - 6):i] if not re.search(r"\$|MTok|Prompt cache|batch", x)][-2:]
        after = [x for x in lines[i + 1:i + 5] if "MTok" not in x][:1]
        pairs.append({"price": m.group(1), "before": before, "after": after, "line": line[:160]})
result["anthropic"] = pairs
print("== anthropic price cells with neighbours")
for p in pairs:
    print("   ", p["price"], "<-", p["before"], "| after:", p["after"])

for name in ("openai", "gemini"):
    text = (D / f"{name}.html").read_text(encoding="utf-8", errors="replace")
    found = {}
    for m in re.finditer(r"\$\d+(?:\.\d+)?\s?(?:/|per)\s?1M|\$\d+\.\d{2}\s*/\s*(?:1M|1M tokens|million)", text):
        ctx = re.sub(r"\s+", " ", text[max(0, m.start() - 90):m.end() + 60])
        found.setdefault(ctx, 0)
        found[ctx] += 1
    print(f"== {name} raw: price patterns {sum(found.values())}, distinct {len(found)}; title:", re.search(r"<title>(.*?)</title>", text, re.S).group(1)[:90] if "<title>" in text else "none")
    for ctx in list(found)[:40]:
        print("   ", ctx[:210])
    result[name + "_raw"] = list(found)[:80]
OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
print("wrote", OUT.name)

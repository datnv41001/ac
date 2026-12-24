"""Fourth pass: OpenAI model names after unescaping the embedded data, Gemini model headings with the prices that follow, RunPod GPU names.
Usage: r18_extract4.py <evidence web folder> <out json>"""
import html
import json
import re
import sys
from pathlib import Path

D, OUT = Path(sys.argv[1]), Path(sys.argv[2])
result = {}

# OpenAI
raw = (D / "openai.html").read_text(encoding="utf-8", errors="replace")
t = raw.replace("\\\\n", "\n").replace('\\"', '"')
openai = []
for m in re.finditer(r'"current":"Input:\n+\$(\d+(?:\.\d+)?) / 1M tokens\n+(.*?)Output:\n+\$(\d+(?:\.\d+)?) / 1M tokens', t, re.S):
    before = t[max(0, m.start() - 300):m.start()]
    strings = re.findall(r'"([^"\n]{2,70})"', before)
    name = next((s for s in reversed(strings) if not s.startswith("$") and not re.fullmatch(r"[0-9a-z]{6,}", s) and not s.startswith("children")), None)
    cached = re.search(r"\$(\d+(?:\.\d+)?) / 1M tokens", m.group(2))
    openai.append({"model": name, "input": m.group(1), "cached": cached.group(1) if cached else None, "output": m.group(3)})
result["openai"] = openai
print("== openai rows", len(openai))
for row in openai:
    print("   ", row)

# Gemini: every model heading and the prices in the text that follows it
g = (D / "gemini.html").read_text(encoding="utf-8", errors="replace")
g = re.sub(r"(?is)<(script|style|noscript|svg)\b.*?</\1>", " ", g)
g = html.unescape(re.sub(r"(?s)<[^>]+>", " ", g))
g = re.sub(r"\s+", " ", g)
gem = []
heads = [(m.start(), m.group(1)) for m in re.finditer(r"(Gemini \d(?:\.\d)? [A-Za-z]*(?: ?-[A-Za-z]+)?(?: ?(?:Flash|Pro|Nano)[A-Za-z-]*| Embedding \d?))", g)]
for i, (pos, name) in enumerate(heads):
    end = heads[i + 1][0] if i + 1 < len(heads) else min(len(g), pos + 3000)
    window = g[pos:end]
    prices = re.findall(r"\$(\d+(?:\.\d+)?)(?: ?/ ?1M| per 1M)?", window)
    if prices:
        gem.append({"model": name, "prices_in_order": prices[:12], "text": window[:700]})
result["gemini"] = gem
print("== gemini headings with prices", len(gem), "of", len(heads))
for row in gem[:8]:
    print("   ", row["model"], row["prices_in_order"])
    print("      ", row["text"][:520])

# RunPod: "$ X /hr <specs> Deploy <GPU name> <next card name>"
NAMES = ["Pro 6000 MIG 48GB", "Pro 6000 MIG 24GB", "RTX Pro 6000", "RTX 6000 Ada", "RTX A6000", "RTX 5090", "RTX 3090", "RTX 4090", "RTX A5000", "H100 NVL", "H100 PCIe", "H100 SXM",
         "A100 PCIe", "A100 SXM", "L40S", "B300", "B200", "H200", "A40", "L40", "L4"]
r = (D / "runpod.html").read_text(encoding="utf-8", errors="replace")
r = re.sub(r"(?is)<(script|style|noscript|svg)\b.*?</\1>", " ", r)
r = html.unescape(re.sub(r"(?s)<[^>]+>", " ", r))
pods = []
for m in re.finditer(r"\$ (\d+(?:\.\d+)?) /hr\s+([\d.]+ GB (?:VRAM|HBM3e)) ([\d.]+ GB RAM) (\d+ vCPUs) Deploy (.{0,60})", r):
    rest = m.group(5)
    gpu = next((n for n in NAMES if rest.startswith(n)), None)
    if gpu and (not pods or pods[-1]["gpu"] != gpu):
        pods.append({"gpu": gpu, "vram": m.group(2), "ram": m.group(3), "vcpus": m.group(4), "usd_per_hour": m.group(1)})
result["runpod"] = pods
print("== runpod pods", len(pods))
for pod in pods:
    print("   ", pod)
OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
print("wrote", OUT.name)

"""Third pass: model names for the OpenAI prices, the Gemini text table, GPU names for the RunPod prices, the 14B file sizes.
Usage: r18_extract3.py <evidence web folder> <out json>"""
import hashlib
import html
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

D, OUT = Path(sys.argv[1]), Path(sys.argv[2])
result = {}

# OpenAI: the embedded data holds "model name" then a node whose description reads "Input:\n$X / 1M tokens ... Output:\n$Y / 1M tokens"
raw = (D / "openai.html").read_text(encoding="utf-8", errors="replace")
openai = []
for m in re.finditer(r'"current":"Input:(?:\\\\n|\\n)+\$(\d+(?:\.\d+)?) / 1M tokens(.*?)Output:(?:\\\\n|\\n)+\$(\d+(?:\.\d+)?) / 1M tokens', raw):
    before = raw[max(0, m.start() - 400):m.start()]
    strings = re.findall(r'"([^"\\]{2,70})"', before)
    name = next((s for s in reversed(strings) if not s.startswith("$") and not re.fullmatch(r"[0-9a-z]{6,}", s)), None)
    cached = re.search(r"\$(\d+(?:\.\d+)?) / 1M tokens", m.group(2))
    openai.append({"model": name, "input": m.group(1), "cached": cached.group(1) if cached else None, "output": m.group(3)})
result["openai"] = openai
print("== openai")
for row in openai:
    print("   ", row)

# Gemini: cut the page into lines before block tags and keep the rows of the text models
g = (D / "gemini.html").read_text(encoding="utf-8", errors="replace")
g = re.sub(r"(?is)<(script|style|noscript|svg)\b.*?</\1>", " ", g)
g = re.sub(r"(?i)<t[dh]\b[^>]*>", " ¦ ", g)
g = re.sub(r"(?i)</tr>|<br\s*/?>|</p>|</li>|</h\d>|<tr\b[^>]*>|<h\d\b[^>]*>|<li\b[^>]*>", "\n", g)
g = re.sub(r"(?s)<[^>]+>", " ", g)
rows = [re.sub(r"\s+", " ", html.unescape(line)).strip() for line in g.split("\n")]
rows = [line for line in rows if line]
gem = [line[:300] for line in rows if re.search(r"\$\d", line) and re.search(r"Flash|Pro|Gemini|Input|Output|input|output", line)]
result["gemini_rows"] = gem
print("== gemini rows with a price:", len(gem))
for line in gem[:30]:
    print("   ", line)

# RunPod: "<specs> $ X /hr <specs> Deploy <GPU>"
r = (D / "runpod.html").read_text(encoding="utf-8", errors="replace")
r = re.sub(r"(?is)<(script|style|noscript|svg)\b.*?</\1>", " ", r)
r = re.sub(r"(?i)</t[dh]>", " ¦ ", r)
r = re.sub(r"(?i)</tr>|<br\s*/?>|</p>|</li>|</h\d>", "\n", r)
r = re.sub(r"(?s)<[^>]+>", " ", r)
pods = []
for line in re.sub(r"\s+", " ", html.unescape(r)).split("\n"):
    m = re.search(r"\$ (\d+(?:\.\d+)?) /hr\s+(.*?) Deploy ([A-Za-z0-9 ]+?)(?=\s+[A-Z][A-Za-z0-9 ]+\s*$|\s*$|\s+Thank|\s+Serverless|\s+[A-Z]{2,}\d)", line)
    if m:
        pods.append({"price_per_hour": m.group(1), "gpu": m.group(3).strip(), "spec": re.sub(r"\s+", " ", m.group(2))[:70]})
result["runpod"] = pods
print("== runpod pods:", len(pods))
for pod in pods[:30]:
    print("   ", pod)

# Hugging Face listing of the 14B quantisation (for option C)
path = D / "hf_qwen14b_tree.html"
if path.exists():
    tree = json.loads(path.read_text(encoding="utf-8"))
    sizes = sorted(((e.get("size") or 0), e["path"]) for e in tree if re.search(r"q4_k_m.*\.gguf$", e.get("path", "")))
    result["qwen14b_q4_k_m"] = [{"path": p, "bytes": s} for s, p in sizes]
    result["hf_qwen14b_tree"] = {"url": "https://huggingface.co/api/models/Qwen/Qwen2.5-14B-Instruct-GGUF/tree/main", "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                                 "bytes": path.stat().st_size, "mtime_utc": datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    print("== 14B q4_k_m files:")
    for s, p in sizes:
        print(f"    {p}: {s}")
OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
print("wrote", OUT.name)

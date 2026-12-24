"""Turn the downloaded pricing pages into table rows and print the lines that carry a price. Reads the pages as text only.
Usage: r18_extract.py <evidence web folder> <out json>"""
import hashlib
import html
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

D = Path(sys.argv[1])
OUT = Path(sys.argv[2])
URLS = {
    "openai": "https://openai.com/api/pricing/",
    "anthropic": "https://huggingface.co" and "https://www.anthropic.com/pricing",
    "gemini": "https://ai.google.dev/gemini-api/docs/pricing",
    "hf_qwen7b_tree": "https://huggingface.co/api/models/Qwen/Qwen2.5-7B-Instruct-GGUF/tree/main?revision=bb5d59e06d9551d752d08b292a50eb208b07ab1f",
    "hf_qwen7b_model": "https://huggingface.co/api/models/Qwen/Qwen2.5-7B-Instruct",
    "runpod": "https://www.runpod.io/pricing",
}


def rows(name):
    raw = (D / f"{name}.html").read_text(encoding="utf-8", errors="replace")
    raw = re.sub(r"(?is)<(script|style|noscript|svg)\b.*?</\1>", " ", raw)
    raw = re.sub(r"(?i)</t[dh]>", " ¦ ", raw)
    raw = re.sub(r"(?i)</tr>|<br\s*/?>|</p>|</li>|</h\d>", "\n", raw)
    raw = re.sub(r"(?s)<[^>]+>", " ", raw)
    lines = [re.sub(r"\s+", " ", line).strip() for line in html.unescape(raw).split("\n")]
    return [line for line in lines if line]


result = {"fetched": {}, "files": {}}
for name, url in URLS.items():
    path = D / f"{name}.html"
    data = path.read_bytes()
    result["fetched"][name] = {"url": url, "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data),
                               "mtime_utc": datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}

tree = json.loads((D / "hf_qwen7b_tree.html").read_text(encoding="utf-8"))
shards = [(entry["path"], entry.get("size")) for entry in tree if entry.get("path", "").endswith(".gguf")]
result["files"]["qwen7b_gguf_at_pinned_revision"] = shards
model = json.loads((D / "hf_qwen7b_model.html").read_text(encoding="utf-8"))
result["files"]["qwen7b_model"] = {"id": model.get("id"), "sha": model.get("sha"), "license": (model.get("cardData") or {}).get("license"),
                                   "tags": [t for t in model.get("tags", []) if "license" in t or "arxiv" not in t][:12]}
print("== HF tree (pinned revision) gguf files:")
for path, size in sorted(shards, key=lambda s: s[1] or 0):
    print(f"   {path}: {size} bytes" if size else f"   {path}: (no size)")
print("== HF model:", json.dumps(result["files"]["qwen7b_model"], ensure_ascii=False)[:400])

PRICE = re.compile(r"\$\s?\d|\b\d+(?:\.\d+)?\s?(?:USD|usd)\b|\b\d+(?:\.\d+)?\s?€")
for name in ("openai", "anthropic", "gemini", "runpod"):
    lines = rows(name)
    hits = [line[:330] for line in lines if PRICE.search(line)]
    result.setdefault("price_lines", {})[name] = {"lines": len(lines), "hits": len(hits)}
    print(f"== {name}: text lines {len(lines)}, lines with a price {len(hits)}")
    for line in hits[:int(sys.argv[3]) if len(sys.argv) > 3 else 24]:
        print("   ", line)
OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
print("wrote", OUT.name)

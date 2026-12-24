"""Run 111: show the structure of the runtime registry lock (keys only, no secrets) to find where the current fingerprint is recorded.
Usage: r111_lockshape.py <repo>"""
import json
import sys
from pathlib import Path

lock = json.loads((Path(sys.argv[1]) / "migrations" / "registry-runtime.lock.json").read_text(encoding="utf-8"))
print("top keys:", list(lock))
fp = lock["fingerprints"]
print("fingerprints type:", type(fp).__name__, "| keys:", list(fp)[:6] if isinstance(fp, dict) else len(fp))
for key, value in (fp.items() if isinstance(fp, dict) else []):
    print(" ", key, type(value).__name__, (list(value)[:4] if isinstance(value, dict) else (len(value), [v[:16] if isinstance(v, str) else v for v in value[:3]])))
    if isinstance(value, dict):
        for k2, v2 in list(value.items())[:3]:
            print("     ", k2, "->", (v2[:20] if isinstance(v2, str) else type(v2).__name__))
    elif isinstance(value, list):
        for v in value[:4]:
            print("     ", v if not isinstance(v, dict) else {k: (x[:20] if isinstance(x, str) else x) for k, x in list(v.items())[:4]})

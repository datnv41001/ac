"""Top-level keys of a closing spec with their short values, and the last measure rows of the archive."""
import json, sys
spec = json.load(open(sys.argv[1], encoding="utf-8"))
for key, value in spec.items():
    text = json.dumps(value, ensure_ascii=False)
    print(f"{key}: {text[:230]}{' …' if len(text) > 230 else ''}")
rows = open(sys.argv[2], encoding="utf-8", newline="").read().replace("\r\n", "\n").split("\n")
print("--- last measure rows")
measure = [r for r in rows if r.startswith("| Bộ mặc định, cây")]
for row in measure[-2:]:
    print(row[:600])

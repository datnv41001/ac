"""Run 113: read the collection of a pytest --collect-only -q output and count the tests per file.

usage: r113_collect.py <collected file> [<out>]
"""
import collections
import sys

source = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else None
ids = []
for line in open(source, encoding="utf-8", errors="replace"):
    text = line.strip()
    if "::" in text and (text.startswith("tests/") or text.startswith("tests\\")):
        ids.append(text.replace("\\", "/"))
per = collections.Counter(i.split("::")[0] for i in ids)
browser = {k: v for k, v in per.items() if "/browser_" in k}
lines = [f"collected ids {len(ids)}; files {len(per)}; browser files {len(browser)}; browser ids {sum(browser.values())}"]
lines += [f"{v:4d} {k}" for k, v in sorted(browser.items(), key=lambda kv: (-kv[1], kv[0]))]
lines.append("NOT IN BROWSER SET: " + ", ".join(sorted(set(per) - set(browser))))
text = "\n".join(lines) + "\n"
sys.stdout.write(text)
if out:
    open(out, "w", encoding="utf-8", newline="\n").write(text)

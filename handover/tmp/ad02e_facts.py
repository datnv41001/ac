"""Collect this run's measured facts from evidence, logs and Git. Nothing is typed by hand."""
import json
import re
import subprocess
from pathlib import Path

W = Path(sys_arg := __import__("sys").argv[1])
E = W / "evidence" / "AD-02"
def log(name):
    return (W / "logs" / name).read_text(encoding="utf-8", errors="replace")
def result(name):
    match = re.findall(r"(\d+) (passed|failed)[^\n]*in ([\d.]+)s", log(name))
    return match[-1] if match else None
print("code:", subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip())
d = log("AD-02d-default-pytest.log")
m = re.search(r"(\d+) passed, (\d+) skipped(?:, (\d+) xfailed)?, (\d+) subtests passed in ([\d.]+)s", d)
print("default:", m.groups() if m else d[-300:], "| exit line:", [l for l in d.splitlines() if "exit=" in l])
for name in ("AD-02-run6-pytest.log", "AD-02-run6b-pytest.log", "AD-02-run6c-pytest.log", "AD-02-run6d-pytest.log",
             "AD-02-run6-startup-failure.log", "AD-02-red-plan-pytest.log", "AD-02d-plan-context-pg.log", "AD-02d-plan-context-sqlite.log"):
    print(name, "->", result(name))
for run in ("run6b-2026-12-11T1338", "run6c-2026-12-11T1342", "run6d-2026-12-11T1344"):
    a = json.loads((E / run / "after-run.json").read_text(encoding="utf-8"))["attempts"]
    print(run, "model calls:", len(a), "in/out tokens:", sum(x.get("input_tokens") or 0 for x in a), sum(x.get("output_tokens") or 0 for x in a), "| errors:", [x.get("error") for x in a if x.get("error")])
final = E / "run6d-2026-12-11T1344"
pc = json.loads((final / "plan-context.json").read_text(encoding="utf-8"))
print("plan-context: review==expected", pc["review"] == pc["expected"], "| opened==expected", pc["opened"] == pc["expected"], "| keys:", sorted(pc["expected"]))
rp = json.loads((final / "recipient-page.json").read_text(encoding="utf-8"))
print("recipient-page: reads", sorted(rp["reads"]), "| proofs", sorted(rp["proofs"]), "| page_errors", rp["page_errors"])
for key, text in rp["reads"].items():
    print("  ", key, "has objective:", "Tăng yêu cầu báo giá tấm gỗ cho dự án phòng thu" in text, "| 'Bản gốc 1 · 14 ngày':", "Bản gốc 1 · 14 ngày" in text, "| 'Bản gốc 2':", "Bản gốc 2" in text, "| chars:", len(text))
shots = sorted(p.name for p in (final / "recipient").glob("*.png"))
print("screenshots:", len(shots), shots[0], "...", shots[-1])
print("evidence files:", sorted(p.name for p in final.iterdir()))

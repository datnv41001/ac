"""Run 125 (main session), post-release: the labels file of run 124 is MISSING in the evidence (the docstring of r124_evidence.py
promised labels-124.txt, nothing wrote it; found by the full ledger read of run 125). This composes it from the real artifacts
of run 124 — the masked lock copy, the release log, closing-facts-124.json — in the format of labels-123.txt; nothing is typed
by hand. Refuses to overwrite a file that exists with another content. No token is read (the lock copy is the masked one).
Usage: r125m_labels124.py <W>"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

W = Path(sys.argv[1])
E = W / "evidence" / "AD-59"
facts = json.loads((E / "closing-facts-124.json").read_text(encoding="utf-8"))
assert facts["run"] == 124 and facts["label"] == "AD-59j"
lock = (W / "logs" / "AD-59j-lock.txt").read_text(encoding="utf-8")
release = (W / "logs" / "AD-59j-release.log").read_text(encoding="utf-8")
started = re.search(r"^started=(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)$", lock, re.M).group(1)
assert "token=<masked" in lock and re.search(r"^token=[0-9a-f]{16,}$", lock, re.M) is None, "the lock copy must be the masked one"
rel = re.search(r"nhả khóa lúc (\d\d:\d\d:\d\d) bằng run-end với token của chính lượt này", release).group(1)
assert "run lock released" in release
begin = datetime.fromisoformat(started)
end = datetime.combine(begin.date(), datetime.strptime(rel, "%H:%M:%S").time())
hold = int((end - begin).total_seconds())
assert 0 < hold < 7200, hold
default = facts["default"]
review = re.search(r"^REVIEW_NO=(\d+)$", (E / "labels-123.txt").read_text(encoding="utf-8"), re.M).group(1)  # run 124 held no review
lines = [f"LOCK_STARTED={started}", f"WRITTEN={facts['at']}", f"SHEET_COMMIT={facts['sheet_commit']}", f"ITEM_COMMIT={facts['head']}",
         f"REVIEW_NO={review}", f"NEXT_REVIEW_RUN={facts['next_r32']}",
         f"FINGERPRINT_NEW={facts['fingerprint']['fp']}_NO_{facts['fingerprint']['count']}", f"FILES_ITEM={facts['files_count']}",
         f"NEXT_RUN={facts['next_run']}", f"RELEASE={rel}", f"HOLD_SECONDS={hold}",
         f"FLOOR={default['collected']}/{default['passed']}/{default['skipped']}/{default['subtests']}"]
print("default keys:", sorted(default))
target = E / "labels-124.txt"
if target.exists():
    print("labels-124.txt already exists:", target.stat().st_size, "bytes — not overwritten")
    sys.exit(0)
target.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print("written", target.name, "|", len(lines), "lines")
print("\n".join(lines))

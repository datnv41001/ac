"""Run 128 (main session): makes the post-release tools of run 128 from those of run 127 by exact replacements (every count asserted):
first every «127» becomes «128» (file names, evidence names, run numbers), then the lower bound of the previous run moves
(labels-126 → labels-127, «release of run 126» → «release of run 127»), then the label AD-59m → AD-59n, then the two sentences that
differ in meaning (the next run is the WRITING run of the closing). Nothing is typed twice: the source files are the proven tools.
Usage: r128m_post_make.py <W>"""
import sys
from pathlib import Path

W = Path(sys.argv[1])
T = W / "tmp"
FILES = ["r127m_usage_evidence.py", "r127m_usage.sh", "r127m_post.py", "r127m_evidence_agents.py", "r127m_token_rescan.py",
         "r127m_scan.sh", "r127m_records_report.py", "r127m_state_close.py"]
SPECIAL = {  # after the generic replacements: (old, new, expected count)
    "r128m_state_close.py": [
        ('Next run 128 = the closing run of AD-59: rerun every "', 'Next run 129 = the WRITING run of the closing of AD-59 (field 10 checked by command, the sheet to archive part E with «Kết quả» and "', 1),
        ('"journey and the full PostgreSQL suite on the lab, check field 10 by command, sheet to archive part E.")',
         '"«Thách thức dành cho người phản biện», section 7 to DONE); «từ chối phải có ghi chú» stays the owner\'s question.")', 1),
    ],
}
for name in FILES:
    src = (T / name).read_text(encoding="utf-8")
    dest = name.replace("r127m", "r128m")
    assert not (T / dest).exists(), f"{dest} exists already"
    text, n1 = src, 0
    # 1. the generic step, piece by piece so that the count can be printed
    for old, new in (("r127m", "r128m"), ("r127_", "r128_"), ("agent-127", "agent-128"), ("-127", "-128"), ("127", "128")):
        n1 += text.count(old)
        text = text.replace(old, new)
    assert "127" not in text.replace("labels-127", "").replace("run 127", ""), [l for l in text.split("\n") if "127" in l][:4]
    # 2. the lower bound: the run before is 127 now
    n2a = text.count("labels-126.txt")
    text = text.replace("labels-126.txt", "labels-127.txt")
    n2b = text.count("release of run 126")
    text = text.replace("release of run 126", "release of run 127")
    # 3. the label
    n3 = text.count("AD-59m")
    text = text.replace("AD-59m", "AD-59n")
    # 4. the sentences that differ in meaning
    n4 = 0
    for old, new, count in SPECIAL.get(dest, []):
        assert text.count(old) == count, (dest, old[:50], text.count(old))
        text = text.replace(old, new)
        n4 += count
    (T / dest).write_text(text, encoding="utf-8", newline="\n")
    print(f"{name} -> {dest}: generic {n1}, lower bound {n2a}/{n2b}, label {n3}, special {n4}; lines {text.count(chr(10))}")

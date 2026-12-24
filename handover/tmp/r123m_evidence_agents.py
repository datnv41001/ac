"""Run 123, main session, post-release: the reports of the three subagents of the run go into the evidence (verbatim copies of
what the agents returned), with a sha256 list of the copies and of their sources. Runs AFTER r123_post.py (whose token scan
read the sources under tmp first). Never prints an agent id; the metadata copies are not among the files copied here
(r123_evidence.py writes agent-123-metadata.json without ids).
Usage: r123m_evidence_agents.py <W>"""
import hashlib
import shutil
import sys
from pathlib import Path

W = Path(sys.argv[1])
E = W / "evidence" / "AD-59"
PLAN = [
    ("agent-123-read.txt", "tmp/agent-123-read.txt"),
    ("agent-123-page.txt", "tmp/agent-123-page-report-verbatim.txt"),
    ("agent-123-records.txt", "tmp/agent-123-records-report-verbatim.txt"),
]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


lines = ["sha256 of the agent reports of run 123 (verbatim copies; source under $W, copy under evidence/AD-59)"]
for dest, src in PLAN:
    source, target = W / src, E / dest
    assert source.exists(), source
    if target.exists():
        assert sha(target) == sha(source), f"{dest} exists with another content"
    else:
        shutil.copyfile(source, target)
    assert sha(target) == sha(source)
    lines.append(f"{sha(source)}  evidence/AD-59/{dest}  <-  $W/{src}  ({source.stat().st_size} bytes)")
(E / "agent-123-reports-sha256.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print("\n".join(lines[1:]))
print(f"agent reports of run 123 in the evidence: {len(PLAN)} files + agent-123-reports-sha256.txt")

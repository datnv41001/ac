"""Run 124, main session, post-release: the reports of the subagents of the run go into the evidence (verbatim copies of what the
agents returned), with a sha256 list of the copies and of their sources. Runs AFTER r124m_post.py (whose token scan read the
sources under tmp first). Never prints an agent id; the metadata copies are not among the files copied here (r124_evidence.py
writes agent-124-metadata.json without ids). Model: r123m_evidence_agents.py.
Usage: r124m_evidence_agents.py <W>"""
import hashlib
import shutil
import sys
from pathlib import Path

W = Path(sys.argv[1])
E = W / "evidence" / "AD-59"
PLAN = [
    ("agent-124-read.txt", "tmp/agent-124-read.txt"),
    ("agent-124-records.txt", "tmp/agent-124-records-report-verbatim.txt"),
]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


lines = ["sha256 of the agent reports of run 124 (verbatim copies; source under $W, copy under evidence/AD-59)"]
for dest, src in PLAN:
    source, target = W / src, E / dest
    assert source.exists(), source
    if target.exists():
        assert sha(target) == sha(source), f"{dest} exists with another content"
    else:
        shutil.copyfile(source, target)
    assert sha(target) == sha(source)
    lines.append(f"{sha(source)}  evidence/AD-59/{dest}  <-  $W/{src}  ({source.stat().st_size} bytes)")
(E / "agent-124-reports-sha256.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print("\n".join(lines[1:]))
print(f"agent reports of run 124 in the evidence: {len(PLAN)} files + agent-124-reports-sha256.txt")

"""Run 125, main session, post-release: the reports of the subagents of the run go into the evidence (verbatim copies of what the
agents returned), with a sha256 list of the copies and of their sources. Runs AFTER the post driver (whose token scan read the
sources under tmp first). Never prints an agent id; the metadata copies are not among the files copied here (r125_evidence.py
writes agent-125-metadata.json without ids). Model: r124m_evidence_agents.py.
Usage: r125m_evidence_agents.py <W>"""
import hashlib
import shutil
import sys
from pathlib import Path

W = Path(sys.argv[1])
E = W / "evidence" / "AD-59"
PLAN = [
    ("agent-125-read.txt", "tmp/agent-125-read.txt"),
    ("agent-125-records.txt", "tmp/agent-125-records-report-verbatim.txt"),
]
# not a copy: the usage numbers of the run's agents, summed by this tool from the application's own records (the sources
# hold ids and are live files, so they are not hashed here; the tool is)
DERIVED = [
    ("agents-usage-125.txt", "tmp/r125m_usage_evidence.py"),
]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


lines = ["sha256 of the agent reports of run 125 (verbatim copies; source under $W, copy under evidence/AD-59)"]
for dest, src in PLAN:
    source, target = W / src, E / dest
    assert source.exists(), source
    if target.exists():
        assert sha(target) == sha(source), f"{dest} exists with another content"
    else:
        shutil.copyfile(source, target)
    assert sha(target) == sha(source)
    lines.append(f"{sha(source)}  evidence/AD-59/{dest}  <-  $W/{src}  ({source.stat().st_size} bytes)")
for dest, tool in DERIVED:
    target, source = E / dest, W / tool
    assert target.exists() and source.exists(), (dest, tool)
    lines.append(f"{sha(target)}  evidence/AD-59/{dest}  <-  written by $W/{tool} (sha256 {sha(source)}); numbers summed from the "
                 "application's records, cross-checked by assertions")
(E / "agent-125-reports-sha256.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print("\n".join(lines[1:]))
print(f"agent reports of run 125 in the evidence: {len(PLAN)} files + {len(DERIVED)} usage file(s) + agent-125-reports-sha256.txt")

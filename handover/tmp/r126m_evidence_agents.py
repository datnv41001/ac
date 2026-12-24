"""Run 126, main session, post-release: the reports of the subagents of the run go into the evidence (verbatim copies of what the
agents returned), with a sha256 list of the copies and of their sources. Runs AFTER the post driver (whose token scan read the
sources under tmp first). Never prints an agent id; the raw metadata files of the application are not among the files copied
here (they hold ids and the prompts). Model: r125m_evidence_agents.py.
Usage: r126m_evidence_agents.py <W>"""
import hashlib
import shutil
import sys
from pathlib import Path

W = Path(sys.argv[1])
E = W / "evidence" / "AD-59"
PLAN = [
    ("agent-126-read.txt", "tmp/agent-126-read.txt"),
    ("agent-126-facts.txt", "tmp/agent-126-facts.txt"),
    ("agent-126-records.txt", "tmp/agent-126-records-report-verbatim.txt"),
]
# not a copy: the usage numbers of the run's agents, summed by tmp/r126m_usage_evidence.py from the application's own records (the
# sources hold ids and are live files, so they are not hashed here; the tool is)
DERIVED = [
    ("agents-usage-126.txt", "tmp/r126m_usage_evidence.py"),
]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


lines = ["sha256 of the agent reports of run 126 (verbatim copies; source under $W, copy under evidence/AD-59)"]
for dest, src in PLAN:
    source, target = W / src, E / dest
    assert source.exists(), source
    text = source.read_bytes().decode("utf-8", errors="replace")
    for role, agent in {"reader": "agent_4103b802-2c2f-4d4a-9a29-e6ceb7fcf6ab",
                             "facts": "agent_fe87435f-e50d-4a8d-9ea8-4176fe921344",
                             "records": "agent_5f7a9d77-5399-4ed3-beb8-13487bc70a23"}.items():
        assert agent not in text, (dest, "an agent id must not stand in a report copied to the evidence:", role)
    assert "sess_subagent_" not in text and "sess_75dbaddb" not in text, (dest, "a session id must not stand in a report")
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
(E / "agent-126-reports-sha256.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print("\n".join(lines[1:]))
print(f"agent reports of run 126 in the evidence: {len(PLAN)} files + {len(DERIVED)} usage file(s) + agent-126-reports-sha256.txt")

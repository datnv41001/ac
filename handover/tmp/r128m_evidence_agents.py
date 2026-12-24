"""Run 128, main session, post-release: the reports of the subagents of the run go into the evidence (verbatim copies of what the
agents returned), with a sha256 list of the copies and of their sources. Runs AFTER the post driver (whose token scan read the
sources under tmp first) and AFTER the usage evidence was written (it needs the live application records, which the token
scan of the whole W does not touch). Never prints an agent id; the ids to check against are READ from the usage tool of this
run (tmp/r128m_usage_agents.py), never copied here; the raw metadata files of the application are not among the files copied
here (they hold ids and the prompts). Model: r126m_evidence_agents.py.
Usage: r128m_evidence_agents.py <W>"""
import hashlib
import re
import shutil
import sys
from pathlib import Path

W = Path(sys.argv[1])
E = W / "evidence" / "AD-59"
PLAN = [
    ("agent-128-read.txt", "tmp/agent-128-read.txt"),
    ("agent-128-facts.txt", "tmp/agent-128-facts.txt"),
    ("agent-128-records.txt", "tmp/agent-128-records.txt"),  # the records agent, first pass (its GREEN report with the caveat)
    ("agent-128-records-2.txt", "tmp/agent-128-records-2.txt"),  # the same agent, second pass (the red-journeys rehearsals)
]
# not a copy: the usage numbers of the run's agents, summed by tmp/r128m_usage_evidence.py from the application's own records (the
# sources hold ids and are live files, so they are not hashed here; the tool is)
DERIVED = [
    ("agents-usage-128.txt", "tmp/r128m_usage_evidence.py"),
]
SOURCE = (W / "tmp" / "r128m_usage_agents.py").read_text(encoding="utf-8")
IDS = re.findall(r'"(agent_[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})"', SOURCE)
assert len(IDS) == len(set(IDS)) == 3 and len(PLAN) == 4, (len(IDS), "one agent per ROLE of the usage tool (reader, facts, records); the records agent reported twice")
OWNER = IDS[:3] + [IDS[2]]  # the agent whose report each copy is: the fourth copy is the second report of the records agent


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


lines = ["sha256 of the agent reports of run 128 (verbatim copies; source under $W, copy under evidence/AD-59)"]
for (dest, src), agent in zip(PLAN, OWNER):
    source, target = W / src, E / dest
    assert source.exists(), source
    text = source.read_bytes().decode("utf-8", errors="replace")
    assert agent not in text, (dest, "an agent id must not stand in a report copied to the evidence")
    assert "sess_subagent_" not in text and "sess_75dbaddb" not in text, (dest, "a session id must not stand in a report")
    assert "agent_" not in text, (dest, "the shape of an agent id must not stand in a report")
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
(E / "agent-128-reports-sha256.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print("\n".join(lines[1:]))
print(f"agent reports of run 128 in the evidence: {len(PLAN)} files + {len(DERIVED)} usage file(s) + agent-128-reports-sha256.txt")

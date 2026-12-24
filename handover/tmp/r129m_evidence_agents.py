"""Run 129, main session, post-release: the reports of the subagents of the run go into the evidence (verbatim copies of what the
agents returned), with a sha256 list of the copies and of their sources. Runs AFTER the post driver (whose token scan read the
sources under tmp first) and AFTER the usage evidence was written (it needs the live application records). Never prints an agent
id; the ids to check against are READ from tmp/r129m-roles.json (role -> [description, id]), never copied here; the raw metadata
files of the application are not among the files copied here (they hold ids and the prompts). A second report of a role (an agent
that was resumed) is copied when tmp/agent-129-<role>-2.txt exists.
Model: tmp/r128m_evidence_agents.py.
Usage: r129m_evidence_agents.py <W>"""
import hashlib
import json
import re
import sys
from pathlib import Path

W = Path(sys.argv[1])
E = W / "evidence" / "AD-59"
ROLES = json.loads((W / "tmp" / "r129m-roles.json").read_text(encoding="utf-8"))
assert set(ROLES) == {"reader", "facts", "docs", "records"}, list(ROLES)
PLAN = [("agent-129-read.txt", "tmp/agent-129-read.txt", "reader"), ("agent-129-facts.txt", "tmp/agent-129-facts.txt", "facts"),
        ("agent-129-docs.txt", "tmp/agent-129-docs.txt", "docs"), ("agent-129-records.txt", "tmp/agent-129-records.txt", "records")]
for role, target in (("docs", "agent-129-docs-2.txt"), ("records", "agent-129-records-2.txt")):  # a resumed agent's second report, when there is one
    if (W / "tmp" / target).exists():
        PLAN.append((target, f"tmp/{target}", role))
# not a copy: the usage numbers of the run's agents, summed by tmp/r129m_usage_evidence.py from the application's own records (the
# sources hold ids and are live files, so they are not hashed here; the tool is)
DERIVED = [("agents-usage-129.txt", "tmp/r129m_usage_evidence.py")]
ID = re.compile(r"agent_[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


lines = ["sha256 of the agent reports of run 129 (verbatim copies; source under $W, copy under evidence/AD-59)"]
for dest, src, role in PLAN:
    source, target, agent = W / src, E / dest, ROLES[role][1]
    assert source.exists(), source
    text = source.read_bytes().decode("utf-8", errors="replace")
    assert agent not in text, (dest, "an agent id must not stand in a report copied to the evidence")
    assert "sess_subagent_" not in text and "sess_75dbaddb" not in text, (dest, "a session id must not stand in a report")
    assert not ID.search(text), (dest, "the shape of an agent id must not stand in a report")
    if target.exists():
        assert sha(target) == sha(source), f"{dest} exists with another content"
    else:
        target.write_bytes(source.read_bytes())
    assert sha(target) == sha(source)
    lines.append(f"{sha(source)}  evidence/AD-59/{dest}  <-  $W/{src}  ({source.stat().st_size} bytes; the {role} agent)")
for dest, tool in DERIVED:
    target, source = E / dest, W / tool
    assert target.exists() and source.exists(), (dest, tool)
    lines.append(f"{sha(target)}  evidence/AD-59/{dest}  <-  written by $W/{tool} (sha256 {sha(source)}); numbers summed from the "
                 "application's records, cross-checked by assertions")
(E / "agent-129-reports-sha256.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print("\n".join(lines[1:]))
print(f"agent reports of run 129 in the evidence: {len(PLAN)} files + {len(DERIVED)} usage file(s) + agent-129-reports-sha256.txt")

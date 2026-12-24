"""Run 133, main session, post-release: the reports of the subagents of the run go into the evidence (verbatim copies of what the
agents returned), with a sha256 list of the copies and of their sources. Runs AFTER the post driver (whose token scan read the
sources under tmp first) and AFTER the usage evidence was written (it needs the live application records). Never prints an agent
id; the ids to check against are READ from tmp/r133m-roles.json (role -> [description, id]), never copied here; the raw metadata
files of the application are not among the files copied here (they hold ids and the prompts). A second report of a role (an agent
that was resumed) is copied when tmp/agent-133-<role>-2.txt exists.
Model: tmp/r132m_evidence_agents.py.
Usage: r133m_evidence_agents.py <W>"""
import hashlib
import json
import re
import sys
from pathlib import Path

W = Path(sys.argv[1])
E = W / "evidence" / "AD-61"
E.mkdir(parents=True, exist_ok=True)  # run 133 opens the folder of its item
ROLES = json.loads((W / "tmp" / "r133m-roles.json").read_text(encoding="utf-8"))
assert set(ROLES) == {"reader"}, list(ROLES)  # run 133 has ONE subagent: the reader (the tests, the proofs and the records are the main session's own work)
STATUS = {role: json.loads(Path(spec["meta"]).read_bytes().decode("utf-8")).get("status")
          for role, spec in json.loads((W / "tmp" / "r133m-usage-agents.json").read_text(encoding="utf-8")).items()}  # the application's metadata
PLAN = []
for role, name in (("reader", "read"),):  # the reader's report is filed as agent-133-read.txt
    report = f"tmp/agent-133-{name}.txt"
    if (W / report).exists():
        PLAN.append((f"agent-133-{name}.txt", report, role, "report"))
    else:  # an agent that stopped before returning a report: the main session's factual note stands in, marked as a note (never a text as if it were the agent's)
        note = f"tmp/agent-133-{role}-STOPPED.txt"
        assert (W / note).exists() and STATUS[role] != "completed", (role, STATUS[role], "no report and no note of a stopped agent")
        PLAN.append((f"agent-133-{role}-STOPPED.txt", note, role, "note"))
for role in sorted(ROLES):  # a resumed agent's second report and the final message the main session saved, when there is one
    for target in (f"agent-133-{role}-2.txt", f"agent-133-{role}-final.txt"):
        if (W / "tmp" / target).exists():
            PLAN.append((target, f"tmp/{target}", role, "report"))
# not a copy: the usage numbers of the run's agents, summed by tmp/r133m_usage_evidence.py from the application's own records (the
# sources hold ids and are live files, so they are not hashed here; the tool is)
DERIVED = [("agents-usage-133.txt", "tmp/r133m_usage_evidence.py")]
ID = re.compile(r"agent_[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


lines = ["sha256 of the agent reports of run 133 (verbatim copies; source under $W, copy under evidence/AD-61)",
         "a file marked NOTE is the main session's factual note about an agent that stopped before returning a report — not an agent report"]
for dest, src, role, kind in PLAN:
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
    lines.append(f"{sha(source)}  evidence/AD-61/{dest}  <-  $W/{src}  ({source.stat().st_size} bytes; "
                 + (f"the {role} agent)" if kind == "report" else f"NOTE of the main session about the {role} agent: it stopped on the model provider's usage limit and returned no final report)"))
for dest, tool in DERIVED:
    target, source = E / dest, W / tool
    assert target.exists() and source.exists(), (dest, tool)
    lines.append(f"{sha(target)}  evidence/AD-61/{dest}  <-  written by $W/{tool} (sha256 {sha(source)}); numbers summed from the "
                 "application's records, cross-checked by assertions")
(E / "agent-133-reports-sha256.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print("\n".join(lines[1:]))
print(f"agent reports of run 133 in the evidence: {sum(1 for p in PLAN if p[3] == 'report')} report(s) + {sum(1 for p in PLAN if p[3] == 'note')} note(s) + {len(DERIVED)} usage file(s) + agent-133-reports-sha256.txt")

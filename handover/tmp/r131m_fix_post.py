"""Run 131 (main session, post-release): repairs of the two drivers of the main session, measured before their first real run:
  tmp/r131m_post.py — the seed table of the spot check holds seed 9, plantable ONLY without an item commit («not HI and …»); in
      the item shape (the real run) the spot check refuses it with a non-zero exit, so the driver's «every seed goes RED» assertion
      would stop it. Now the seeds bound to one shape are READ from the tool's plantable table and, in the other shape, the driver
      requires the refusal (non-zero exit + the tool's «not plantable» message) and records it as such.
  tmp/r131m_evidence_agents.py — the records agent STOPPED (status failed) and returned no report: its verbatim report cannot exist.
      A role without a report is filed with the main session's factual note (tmp/agent-131-<role>-STOPPED.txt), marked as a note —
      never as an agent report — and only when the application's metadata says the agent is not completed.
Usage: r131m_fix_post.py <tmp dir>"""
import ast
import sys
from pathlib import Path

T = Path(sys.argv[1])


def patch(name, edits):
    path = T / name
    t = path.read_text(encoding="utf-8")
    for n, (old, new) in enumerate(edits, 1):
        assert t.count(old) == 1, (name, n, t.count(old), old[:80])
        t = t.replace(old, new)
    ast.parse(t)
    path.write_text(t, encoding="utf-8", newline="\n")
    print(f"{name} repaired: {len(edits)} edits; {len(t.splitlines())} lines")


patch("r131m_post.py", [
    ("import re\nimport subprocess\n", "import json\nimport re\nimport subprocess\n"),
    ('''seeded = []
for seed in SEEDS:
''',
     '''# seeds bound to ONE shape are read from the tool's plantable table («"<n>": lambda: not HI and …» / «… HI and …»), never copied from a previous run
SHAPE_ONLY = {int(n): cond for n, cond in re.findall(r'^\\s+"(\\d+)": lambda: (not HI|HI) and ', SPOT, re.M)}
HAS_ITEM = json.loads((E / "closing-facts-131.txt").read_text(encoding="utf-8"))["has_item"]
print("seeds bound to one shape:", SHAPE_ONLY, "| the real run has an item commit:", HAS_ITEM)
seeded = []
for seed in SEEDS:
'''),
    ('''    print(f"seed {seed}: exit {code} | {last[:150]}")
    seeded += [last, f"seed {seed} exit {code}"]
''',
     '''    print(f"seed {seed}: exit {code} | {last[:150]}")
    if (SHAPE_ONLY.get(seed) == "not HI" and HAS_ITEM) or (SHAPE_ONLY.get(seed) == "HI" and not HAS_ITEM):
        # the seed belongs to the other shape: the tool must REFUSE it (non-zero exit and its «not plantable» message), never run green
        assert code != 0 and "not plantable" in text, f"seed {seed} is bound to the other shape but was not refused (exit {code})"
        seeded += [last, f"seed {seed} exit {code} — bound to the other shape: the spot check refuses to plant it"]
        continue
    seeded += [last, f"seed {seed} exit {code}"]
'''),
])
patch("r131m_evidence_agents.py", [
    ('''PLAN = [("agent-131-read.txt", "tmp/agent-131-read.txt", "reader"), ("agent-131-tests.txt", "tmp/agent-131-tests.txt", "tests"),
        ("agent-131-review.txt", "tmp/agent-131-review.txt", "review"), ("agent-131-records.txt", "tmp/agent-131-records.txt", "records")]
''',
     '''STATUS = {role: json.loads(Path(spec["meta"]).read_bytes().decode("utf-8")).get("status")
          for role, spec in json.loads((W / "tmp" / "r131m-usage-agents.json").read_text(encoding="utf-8")).items()}  # the application's metadata
PLAN = []
for role, name in (("reader", "read"), ("tests", "tests"), ("review", "review"), ("records", "records")):  # the reader's report is filed as agent-131-read.txt
    report = f"tmp/agent-131-{name}.txt"
    if (W / report).exists():
        PLAN.append((f"agent-131-{name}.txt", report, role, "report"))
    else:  # an agent that stopped before returning a report: the main session's factual note stands in, marked as a note (never a text as if it were the agent's)
        note = f"tmp/agent-131-{role}-STOPPED.txt"
        assert (W / note).exists() and STATUS[role] != "completed", (role, STATUS[role], "no report and no note of a stopped agent")
        PLAN.append((f"agent-131-{role}-STOPPED.txt", note, role, "note"))
'''),
    ('''        PLAN.append((target, f"tmp/{target}", role))
''',
     '''        PLAN.append((target, f"tmp/{target}", role, "report"))
'''),
    ('''lines = ["sha256 of the agent reports of run 131 (verbatim copies; source under $W, copy under evidence/AD-61)"]
for dest, src, role in PLAN:
''',
     '''lines = ["sha256 of the agent reports of run 131 (verbatim copies; source under $W, copy under evidence/AD-61)",
         "a file marked NOTE is the main session's factual note about an agent that stopped before returning a report — not an agent report"]
for dest, src, role, kind in PLAN:
'''),
    ('''    lines.append(f"{sha(source)}  evidence/AD-61/{dest}  <-  $W/{src}  ({source.stat().st_size} bytes; the {role} agent)")
''',
     '''    lines.append(f"{sha(source)}  evidence/AD-61/{dest}  <-  $W/{src}  ({source.stat().st_size} bytes; "
                 + (f"the {role} agent)" if kind == "report" else f"NOTE of the main session about the {role} agent: it stopped on the model provider's usage limit and returned no final report)"))
'''),
    ('''print(f"agent reports of run 131 in the evidence: {len(PLAN)} files + {len(DERIVED)} usage file(s) + agent-131-reports-sha256.txt")
''',
     '''print(f"agent reports of run 131 in the evidence: {sum(1 for p in PLAN if p[3] == 'report')} report(s) + {sum(1 for p in PLAN if p[3] == 'note')} note(s) + {len(DERIVED)} usage file(s) + agent-131-reports-sha256.txt")
'''),
])

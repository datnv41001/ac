"""Print the measured facts of AD-25 for the ledger text (read-only).

Usage: ad25_facts.py <W> <name of the M1 re-run evidence folder>
"""

import json
import re
import sys
from collections import Counter
from pathlib import Path

W = Path(sys.argv[1])
E = W / "evidence" / "AD-25"
LOGS = W / "logs"
summary = json.loads((E / "summary.json").read_text(encoding="utf-8"))
runs = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(E.glob("run-*.json"), key=lambda item: int(item.stem.split("-")[1]))]
print("runs", summary["runs"], "states", summary["states"], "attempts", summary["attempts"], "failed", summary["failed_attempts"])
print("tokens in/out", summary["tokens"]["in"], summary["tokens"]["out"], "per run", [(r["number"], r["in"], r["out"]) for r in summary["tokens"]["per_run"]])
print("latency call", summary["latency_s"]["per_call"])
print("latency skill", json.dumps(summary["latency_s"]["per_skill"]))
print("latency run", summary["latency_s"]["per_run"])
print("seconds per run", [r["runtime_s"] for r in runs])
print("review", json.dumps(summary["review"], ensure_ascii=False))
print("agreement", json.dumps(summary["agreement"], ensure_ascii=False))
print("preview", summary["model_values_in_preview"])
for run in runs:
    fields = {f"{group}.{field}": value for group, fields in run["studio"]["groups"].items() for field, value in fields.items()}
    differing = sorted(name for name in fields if name not in run["editorial_fields"])
    issues = Counter(f"{issue['group']}.{issue['field']}:{issue['reason']}" for issue in run["studio"]["quality_issues"])
    findings = Counter(finding["outcome"] for finding in run["findings"])
    values = {name: value for name, value in fields.items() if isinstance(value, str)}
    same = sorted(name for name, value in values.items() if name != "strategy.positioning" and value == fields["strategy.positioning"] and "positioning" not in name)
    print(f"run {run['run'] and run['number']}: doc={run['document']['digest'][:12]} issue={dict(issues)} findings={dict(findings)} editorial={run['editorial_fields']} differing={differing}")
    print(f"    fields equal to the objective/positioning text: {same} | objectives={run['brief']['objective']!r} | positioning={fields['strategy.positioning']!r}")
    print(f"    research_question={fields['research.research_question']!r} test_hypothesis={fields['measurement.test_hypothesis']!r} rationale={fields['strategy.rationale']!r}")
m1 = W / "evidence" / "AD-02" / sys.argv[2]
after = json.loads((m1 / "after-run.json").read_text(encoding="utf-8"))
print("M1 re-run: attempts", [(a["skill"], a.get("input_tokens"), a.get("output_tokens"), a.get("seconds")) for a in after["attempts"]], "tokens", sum(a["input_tokens"] for a in after["attempts"]), sum(a["output_tokens"] for a in after["attempts"]))
print("M1 re-run: doc digest", after["document"]["content_digest"][:12], "issues", after["studio"]["quality_issues"], "findings", dict(Counter(f["outcome"] for f in after["findings"])))
edited = json.loads((m1 / "edited.json").read_text(encoding="utf-8"))
print("M1 re-run: replaced", edited["replaced"])
shared = json.loads((m1 / "shared.json").read_text(encoding="utf-8"))
print("M1 re-run: shared keys", sorted(shared)[:8])
inbox = json.loads((m1 / "recipient-inbox.json").read_text(encoding="utf-8"))
print("M1 re-run: inbox", [(row.get("id"), (row.get("plan") or {}).get("objective")) for row in inbox["inbox"]][:2])
for name in ("AD-25-journey-1.log", "AD-25-journey-2.log", "AD-25-m1-journey.log"):
    text = (LOGS / name).read_text(encoding="utf-8", errors="replace")
    print(name, re.findall(r"\d+ passed in [\d.]+s|pytest exit=\d+|runs [\d-]+|re-run \S+", text))
print("model blocks", (LOGS / "AD-25-model-before.txt").read_text().strip(), "->", (LOGS / "AD-25-model-after.txt").read_text().strip())

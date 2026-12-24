"""Run 125 (main session): lengths of the texts of tmp/r125-page/texts.json as the tools will read them ({SHEET_TIME} replaced
by a time of the real length). Read-only. Usage: r125m_measure.py <texts.json>"""
import json
import sys
from pathlib import Path

t = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
stamp = "21:55 ngày 17/12/2026"
print("field8", len(t["field8"].replace("{SHEET_TIME}", stamp)), "| field11", len(t["field11"].replace("{SHEET_TIME}", stamp)),
      "| note budget after the amendment", 500 - len(t["field11"].replace("{SHEET_TIME}", stamp)) - 1)
print("journey_field10", len(t["journey_field10"]), "| journey cells", {k: len(v) for k, v in t["journey"].items()},
      "| decision cells", {k: len(v) for k, v in t["decision"].items()})
print("subjects", {k: len(v) for k, v in t["subjects"].items()})

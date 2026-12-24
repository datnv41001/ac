#!/usr/bin/env bash
# Run 133 (main session), post-release: runs the usage-evidence tool of run 133. The ids stay inside the agents json of this
# run (never printed). Usage: r133m_usage.sh <target W>     (the real W, or a temporary folder for a rehearsal)
set -u
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
Z=/c/Users/PC/.zcode/cli
"$PY" -X utf8 "$W/tmp/r133m_usage_evidence.py" \
  "$(cygpath -m "$Z/log/zcode-2026-12-18.jsonl")" \
  "sess_75dbaddb-edee-4e0e-99f3-390fddebf949" \
  "$(cygpath -m "$1")" \
  "$(cygpath -m "$W/tmp/r133m-usage-agents.json")"

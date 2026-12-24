#!/usr/bin/env bash
# Run 125 (main session), post-release: runs the usage-evidence tool of run 125. The ids stay inside this script (never printed).
# Usage: r125m_usage.sh <target W>     (the real W, or a temporary folder for a rehearsal)
set -u
W=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01
PY=/c/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-MAIN-RUNTIME-QUAL/python/python.exe
Z=/c/Users/PC/.zcode/cli
A="$Z/agents/sess_75dbaddb-edee-4e0e-99f3-390fddebf949"
"$PY" -X utf8 "$W/tmp/r125m_usage_evidence.py" \
  "$(cygpath -m "$Z/log/zcode-2026-12-17.jsonl")" \
  "sess_75dbaddb-edee-4e0e-99f3-390fddebf949" \
  "$(cygpath -m "$Z/rollout/model-io-sess_subagent_agent_66b0bc36-f580-447a-9b3f-5e5a11cf030a.jsonl")" \
  "$(cygpath -m "$Z/rollout/model-io-sess_subagent_agent_66e5890e-1da0-48df-b461-6037b464e3e0.jsonl")" \
  "$(cygpath -m "$A/agent_66b0bc36-f580-447a-9b3f-5e5a11cf030a/metadata.json")" \
  "$(cygpath -m "$W/tmp/r125-reader1-agent-meta.json")" \
  "$(cygpath -m "$1")"

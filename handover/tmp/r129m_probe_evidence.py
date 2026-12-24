"""Run 129 (main session), post-release: the tools of the two probes of the preparation go into the evidence, so that the classification
of the red journey (probe-seq-*-129.json, probe-summary-129.txt, copied by tmp/r129_evidence.py) can be repeated: the exclusion probe
(tmp/r129m_probe.sh: the three static files of ec7f755 put back on a shared clone), the instrumented rerun of the journey's steps
(tmp/r129m_probe_seq.sh and the untracked probe file tests/browser_zz_r129_probe.py of the shared clone tmp/r129m-probe-clone) and the
reader of its JSON files (tmp/r129m_probe_read.py). Each copy is scanned for secret-like shapes first (the regex of tmp/r129_evidence.py)
and is never overwritten with another content. Runs after the post driver (the token scan reads the sources under tmp first).
Usage: r129m_probe_evidence.py <W>"""
import hashlib
import re
import sys
from pathlib import Path

W = Path(sys.argv[1])
E = W / "evidence" / "AD-59"
T = W / "tmp"
SECRET_RX = re.compile(r"(?i)password|bearer |authorization|postgres(ql)?://\S+:\S+@|amc_[a-z_]*:\S+@|HF_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,}|token[=:\s\"']+[0-9a-f]{16,}")
SOURCES = {"r129m_probe.sh": T / "r129m_probe.sh", "r129m_probe_seq.sh": T / "r129m_probe_seq.sh", "r129m_probe_read.py": T / "r129m_probe_read.py",
           "browser_zz_r129_probe.py": T / "r129m-probe-clone" / "tests" / "browser_zz_r129_probe.py"}
assert not (W / "lab" / "RUN.lock").exists(), "the lock must be released before the post-release steps"
lines = ["sha256 of the tools of the two probes of the preparation of run 129 (verbatim copies; source under $W)"]
for name, source in SOURCES.items():
    data = source.read_bytes()
    assert data and not SECRET_RX.search(data.decode("utf-8", errors="replace")), f"empty or secret-like text in {source}"
    target = E / f"probe-tool-129-{name}"
    if target.exists():
        assert target.read_bytes() == data, f"{target.name} exists with another content"
    else:
        target.write_bytes(data)
    assert target.read_bytes() == data
    lines.append(f"{hashlib.sha256(data).hexdigest()}  evidence/AD-59/{target.name}  <-  {source.relative_to(W).as_posix()}  ({len(data)} bytes)")
out = E / "probe-tools-129-sha256.txt"
text = "\n".join(lines) + "\n"
if out.exists():
    assert out.read_text(encoding="utf-8") == text, "the list exists with another content"
else:
    out.write_text(text, encoding="utf-8", newline="\n")
print("\n".join(lines[1:]))
print(f"probe tools of run 129 in the evidence: {len(SOURCES)} files + {out.name}")

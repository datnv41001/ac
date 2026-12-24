"""Run 128: the redacted summary of one RED arm log (the full PostgreSQL log or the journeys log keeps lab fixture lines
that may name authentication material — so the red log is NOT copied into evidence; this builds logs/AD-59n-redacted-<arm>.txt
with the verdict line, the FAILED lines and the SKIPPED lines only). For a FAILED/ERROR/SKIPPED line the test id plus at
most the first 160 characters of the message are kept; if the secret-like regex still matches that kept text, the message
is dropped and the id kept alone (counted in the output as «messages dropped: n») — this NEVER stops the run. The header
line, the summary line, «pytest exit=», «journeys end», «files:» are kept as they are. A reason naming an environment
VARIABLE (AMC_LOCAL_MODEL_URL, AMC_BENCHMARK_EVIDENCE, …) is kept: a variable's name is not a secret, only a value is.
Usage: r128_redacted.py <W> <log name>  (writes <W>/logs/AD-59n-redacted-<name>.txt, prints the line counts)"""
import re
import sys
from pathlib import Path

W = Path(sys.argv[1])
NAME = sys.argv[2]
src = (W / "logs" / NAME).read_text(encoding="utf-8", errors="replace")
out = [f"redacted summary of {NAME} (the red log itself is not copied into evidence: it may keep authentication lines of the lab fixture)"]
dropped = 0
for line in src.split("\n"):
    if re.match(r"^tree \S+ uncommitted=0 \|", line) or re.search(r"\d+ (failed|passed|skipped|error)", line) and " in " in line and re.search(r"in [\d.]+s", line) \
            or re.match(r"^(pytest exit=|journeys end |files:)", line):
        out.append(line.rstrip())
        continue
    m = re.match(r"^(FAILED|SKIPPED|ERROR) (\S+)(?: - (.*))?$", line.strip())
    if m:
        kept = f"{m.group(1)} {m.group(2)}"
        msg = (m.group(3) or "")[:160]
        cand = kept + (f" - {msg}" if msg else "")
        if re.search(r"(?i)password|bearer |authorization|postgres(ql)?://\S+:\S+@|amc_[a-z_]*:\S+@|HF_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,}", cand) \
                or re.search(r"token[=:\s\"']+[0-9a-f]{16,}", cand):
            dropped += 1
            cand = kept
        out.append(cand)
text = "\n".join(out) + "\n"
assert not re.search(r"(?i)password|bearer |authorization|postgres(ql)?://\S+:\S+@|amc_[a-z_]*:\S+@|HF_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,}", text), "secret-like text in the redacted summary"
assert not re.search(r"token[=:\s\"']+[0-9a-f]{16,}", text), "token-like text in the redacted summary"
dest = W / "logs" / ("AD-59n-redacted-" + NAME.replace("AD-59n-", ""))
dest.write_text(text, encoding="utf-8", newline="\n")
print(f"redacted {NAME}: {len(out) - 1} lines kept of {len(src.split(chr(10))) - 1}, messages dropped: {dropped} -> {dest.name}")

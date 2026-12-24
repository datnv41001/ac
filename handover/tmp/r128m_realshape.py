"""Run 128 (main session), read-only: the two regexes of r128.py (progress lines, summary line, FAILED, SKIPPED) applied to a REAL
pytest log, to prove they read a real shape: the run-113 PostgreSQL log (long tracebacks, -q) and the run-113 journeys log (--tb=short).
Usage: r128m_realshape.py <log>..."""
import re
import sys
SUMMARY_RX = r"^((?:\d+ (?:failed|passed|skipped|xfailed|xpassed|errors?|warnings|deselected|subtests passed)(?:, )?)+) in ([\d.]+)s(?: \([\d:]+\))?$"
for name in sys.argv[1:]:
    text = open(name, encoding="utf-8", errors="replace").read().replace("\r\n", "\n")
    lines = text.split("\n")
    progress = "".join(re.findall(r"^([.sFxEX]+)(?: +\[\s*\d+%\])?$", text, re.M))
    summ = [m.group(0) for m in (re.match(SUMMARY_RX, line) for line in lines) if m]
    failed = re.findall(r"^FAILED (\S+)", text, re.M)
    print(name.rsplit("/", 1)[-1], "| lines", len(lines), "| progress chars", len(progress), {c: progress.count(c) for c in "FsxE"},
          "| summary matches", len(summ), summ[:1], "| FAILED", len(failed), "| first line:", lines[0][:90])
    stray = [l for l in lines if re.fullmatch(r"[.sFxEX]+(?: +\[\s*\d+%\])?", l) and not re.search(r"\[ *\d+%\]$", l)]
    print("   progress-shaped lines WITHOUT a percent tail:", len(stray), stray[:5])

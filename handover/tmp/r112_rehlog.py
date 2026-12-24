"""Run 112: compose what remains of the rehearsal dry runs of the closing script (run on a temporary clone with a temporary W folder,
before the lock). The standard outputs of those eight attempts were lost by a cleanup command that ran on after a failed composition
(a mistake of this session, recorded in the evidence): what remains is the traceback file of each attempt. The file of attempt 1 was
overwritten by the real dry run 1, so that attempt is described from the terminal output seen at the time.
Usage: r112_rehlog.py <tmp dir> <out>"""
import sys
from pathlib import Path

T, OUT = Path(sys.argv[1]), Path(sys.argv[2])
HOW = {1: "stopped on a check of the script: FileNotFoundError for backup/HEAD.txt of the temporary folder (seen in the terminal at 13:32:25; "
          "its traceback file was overwritten by the real dry run 1 at 13:40:02, so the traceback itself is not kept)",
       2: "stopped on a check of the script", 3: "stopped on a check of the script", 4: "stopped on a check of the script", 5: "stopped on a check of the script",
       6: "stopped on a check of the script", 7: "ran through (the lint reported four numbers of a reader's remark that were not facts yet)", 8: "ran through, problems 0"}
parts = ["Rehearsal dry runs of $W/tmp/r112.py before the lock (temporary clone r112-clone, temporary folder r112-w2), attempts 13:32 to 13:34.\n"
         "Their standard outputs were lost: the command that was to compose them stopped on a failed check and the removal of the temporary folder, "
         "chained to it, ran anyway (mistake of this session). The traceback files below are what remains; attempt 1 lost its file as well.\n\n"]
stopped = 0
for n in range(1, 9):
    err = T / f"r112-dry{n}-err.txt"
    trace = err.read_text(encoding="utf-8", errors="replace") if n > 1 else ""
    ran = n in (7, 8)
    assert n == 1 or ran == ("Traceback" not in trace), (n, ran)
    stopped += not ran
    parts.append(f"===== rehearsal dry {n}: {HOW[n]} =====\n{trace if trace.strip() else '(no traceback kept)'}\n")
OUT.write_text("".join(parts), encoding="utf-8", newline="\n")
print(f"rehearsal record written: 8 attempts, 2 ran through, {stopped} stopped; tracebacks kept for attempts 2 to 8")

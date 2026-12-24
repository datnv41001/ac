"""Closing of a test-adding run of AD-05, driven by a JSON specification: one script for every such run.
The specification holds the texts (with {placeholders} filled from measured facts) and the numbers the run must meet;
this script measures, checks against them and writes. Nothing is written in dry mode.
Usage: test_run_close.py <repo> <W> <spec.json> [--dry]
Specification keys: tag, log_prefix, item, run, test_file, brief_heading, numbers_below, codes,
  expect {head, record_commit_before, code_commit, code_commit_before, code_commits (optional: every commit since record_commit_before, each
          touching only the test file; default [code_commit]), default {passed, skipped, subtests},
          floor_before {old_passed, old_skipped, old_collected}, new {functions, passed_added, skipped_added},
          postgres {log, passed}, arms {name: {log, passed, failed}}, items [total, done, opened, working, blocked]},
  facts {name: value}, floor, swaps [{prefix, old, new}], replace {prefix: text}, counters [7 values, the last a text;
  the fourth is the count of fires without a lock already folded], checkpoint, brief {field: text}, journal, decision,
  proposal {row, detail [lines]}, measure, lessons [texts], matrix [lines].
Placeholders: T (today, run, prefix), C (code, previous), D (default suite), OLD (floor before), S (new tests),
  P (PostgreSQL arm), each arm of `expect.arms` under its name and its duration under that name with the suffix `sec`,
  B (unfolded fires without a lock), I (ledger items), X (facts), at, started, calls, sec, psec, TEST, F (test file
  with ::), head."""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_close import Closing, NUMBER
from run_docs_lib import summary_of

REPO, W, SPEC = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
dry = "--dry" in sys.argv[4:]
spec = json.loads(SPEC.read_text(encoding="utf-8"))
TAG, PREFIX, E = spec["tag"], spec["log_prefix"], spec["expect"]
TEST, MATRIX, HEAD = spec["test_file"], "docs/AMC-SECURITY-NEGATIVE-TEST-MATRIX.md", spec["brief_heading"]
c = Closing(REPO, W, dry, TAG)
app = c.automation(PREFIX + "-automation-check.log")["app"]
calls = c.model_calls(PREFIX + "-model-before.txt", PREFIX + "-model-after.txt")["calls"]
at, head = c.clock()["at"], c.head()["head"]
# A fire without a lock leaves one tally line; the run with the lock adds the lines after the folded number to the
# "without a lock" counters (ledger section 0) and records the folded number once its own record is written.
tally = [line for line in (W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines() if line.strip()]
folded_file = W / "logs" / "run-tally.folded"
folded = int(folded_file.read_text(encoding="utf-8").strip()) if folded_file.exists() else 0
unfolded = [line for line in tally[folded:] if " BUSY " in line or " BLOCKED " in line]
B = c.fact(unfolded=len(unfolded), times=[line[11:16] for line in unfolded])
assert all(len(line) > 19 and line[10] == "T" for line in unfolded), unfolded
started = c.fact(started=re.search(r"started=\d{4}-\d\d-\d\dT(\d\d:\d\d)", c.log(PREFIX + "-lock.txt")).group(1))["started"]
T = c.fact(today=datetime.now().strftime("%d/%m/%Y"), run=spec["run"], numbers=list(range(0, spec["numbers_below"])), codes=spec["codes"], prefix=PREFIX)
assert head == E["head"] and calls["used"] == 0, (head, calls)
c.commits(E["record_commit_before"], {commit: [TEST] for commit in E.get("code_commits", [E["code_commit"]])})
C = c.fact(code=E["code_commit"], previous=E["code_commit_before"])
flat = lambda rel: open(REPO / rel, encoding="utf-8", newline="").read().replace("\r\n", "\n")


def count(pattern, line):
    found = re.search(pattern, line)
    return int(found.group(1)) if found else 0


def arm(log):
    line, seconds = summary_of(c.log(log))
    return c.fact(**{log: {"passed": count(r"(\d+) passed", line), "failed": count(r"(\d+) failed", line),
                           "skipped": count(r"(\d+) skipped", line), "seconds": float(seconds)}})[log]


text = c.log(PREFIX + "-default.log")
D = arm(PREFIX + "-default.log")
assert re.search(r"default suite exit=0", text) and D["failed"] == 0, (D, text[-300:])
assert (D["passed"], D["skipped"]) == (E["default"]["passed"], E["default"]["skipped"]), D
D["subtests"] = int(re.search(r"(\d+) subtests passed", text).group(1))
assert D["subtests"] == E["default"]["subtests"], D
D["collected"] = c.fact(collected=D["passed"] + D["skipped"])["collected"]
OLD = c.fact(**E["floor_before"])
assert OLD["old_collected"] == OLD["old_passed"] + OLD["old_skipped"] and D["collected"] - OLD["old_collected"] == E["new"]["passed_added"] + E["new"]["skipped_added"], (OLD, D)
S = c.fact(functions=len(re.findall(r"^def test_", flat(TEST), re.M)), passed_added=D["passed"] - OLD["old_passed"], skipped_added=D["skipped"] - OLD["old_skipped"])
assert (S["functions"], S["passed_added"], S["skipped_added"]) == (E["new"]["functions"], E["new"]["passed_added"], E["new"]["skipped_added"]), S
P = arm(E["postgres"]["log"])
assert (P["passed"], P["failed"]) == (E["postgres"]["passed"], 0), P
ARMS = {name: arm(where["log"]) for name, where in E["arms"].items()}
for name, where in E["arms"].items():
    assert (ARMS[name]["passed"], ARMS[name]["failed"]) == (where["passed"], where["failed"]), (name, ARMS[name])
X = {name: c.fact(**{name: value})[name] for name, value in spec.get("facts", {}).items()}
sec = f"{D['seconds']:.2f}".replace(".", ",")
# Each arm is known under its name (passed, failed, skipped, seconds) and its duration under the name with the suffix `sec`.
seconds = {name + "sec": f"{values['seconds']:.2f}".replace(".", ",") for name, values in ARMS.items()}
names = dict(T=T, C=C, D=D, OLD=OLD, S=S, P=P, X=X, B=B, at=at, started=started, calls=calls, TEST=TEST, F=TEST + "::", head=head,
             sec=sec, psec=f"{P['seconds']:.2f}".replace(".", ","), **ARMS, **seconds)


def fill(template):
    return template.format_map(names)


# --- the matrix document: new lines only, added to the part of AD-05 before the re-check section --------------------------
matrix = open(REPO / MATRIX, encoding="utf-8", newline="").read()
meol = "\r\n" if "\r\n" in matrix else "\n"
mrows = matrix.split(meol)
# A run that changes an already recorded test file must say so; by default the matrix must not name the test file yet.
assert TEST not in matrix or spec.get("matrix_names_test", False), "the matrix already names the test file"
at_kiem = next(n for n, line in enumerate(mrows) if line.startswith("## Kiểm lại"))
ADD = [fill(line) for line in spec["matrix"]]
problems = [issue for line in ADD if line for issue in c._check(line)]
assert not problems, problems
mrows[at_kiem:at_kiem] = ADD
if dry:
    (W / "tmp" / f"{TAG}_matrix_preview.txt").write_text("\n".join(ADD), encoding="utf-8")

# --- the ledger --------------------------------------------------------------------------------------------------------------
i = c._line("| Sàn test |")
row = c.rows[i]
a, b = row.index("Mặc định (SQLite): "), row.index("Lý do ghi ở trường 11 của phiếu AD-05.") + len("Lý do ghi ở trường 11 của phiếu AD-05.")
c.swap("| Sàn test |", row[a:b], fill(spec["floor"]))
for step in spec.get("swaps", []):
    c.swap(step["prefix"], fill(step["old"]), fill(step["new"]))
for prefix, template in spec["replace"].items():
    c.replace(prefix, fill(template))
schedule = c.rows[c._line("| Lịch |")]
previous = re.search(r"\(lần kiểm gần nhất (\d\d/\d\d/\d{4}) lúc \d\d:\d\d\)", schedule)
c.swap("| Lịch |", previous.group(0), f"(lần kiểm gần nhất {previous.group(1)} lúc {app['checked']})")
counters = [fill(value) if isinstance(value, str) else value for value in spec["counters"]]
assert len(counters) == 7, counters
counters[3] += B["unfolded"]
c.counters(*counters)
i7, i8 = (next(n for n, line in enumerate(c.rows) if line.startswith(heading)) for heading in ("## 7.", "## 8."))
states = [line.rstrip().rstrip("|").rstrip().rsplit("|", 1)[-1].strip() for line in c.rows[i7:i8] if line.startswith("| AD-")]
I = c.fact(items=len(states), done=states.count("DONE"), opened=states.count("OPEN"), working=states.count("IN_PROGRESS"), blocked=states.count("BLOCKED-OWNER"))
assert [I[key] for key in ("items", "done", "opened", "working", "blocked")] == E["items"], I
names["I"] = I


def brief_line(field):
    start = c._line(HEAD)
    end = next(i for i in range(start + 1, len(c.rows)) if c.rows[i].startswith(("### ", "## ")))
    found = [i for i in range(start, end) if c.rows[i].startswith(f"| {field} |")]
    assert len(found) == 1, (field, len(found))
    return c.rows[found[0]]


for field, template in spec["brief"].items():
    c.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(brief_line(field)))
    c.brief(HEAD, field, fill(template))

# --- the archive and the lessons ----------------------------------------------------------------------------------------------
c.journal(fill(spec["journal"]))
if spec.get("decision"):
    c.decision(fill(spec["decision"]))
c.measure(fill(spec["measure"]))
for lesson in spec.get("lessons", []):
    c.lesson(fill(lesson))
if spec.get("proposal"):
    # A proposal to the owner (archive part G): one row of the table, then its detail at the end of the archive.
    table = next(n for n, line in enumerate(c.arows) if line.startswith("| Mã | Chỗ sửa | Vấn đề | Trạng thái |"))
    assert c.arows[table + 1].startswith("|---"), c.arows[table + 1]
    last = max(n for n in range(table + 2, len(c.arows)) if c.arows[n].startswith("| G-"))
    c.arows[last + 1:last + 1] = [fill(spec["proposal"]["row"])]
    c.arows += [fill(line) for line in spec["proposal"]["detail"]]
written = c.write()
assert written == ("dry run complete" if dry else "written"), written
if dry:
    print("dry run: nothing written")
    sys.exit(0)
open(REPO / MATRIX, "w", encoding="utf-8", newline="").write(meol.join(mrows))
folded_file.write_text(str(len(tally)), encoding="utf-8")
print("matrix written; tally folded through line", len(tally))

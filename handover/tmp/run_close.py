"""One closing tool for every scheduled run: the operations and the checks live here, a run supplies its facts and its text.

A per-run script:
    from run_close import Closing
    c = Closing(repo, W, dry="--dry" in sys.argv)          # loads the ledger and the archive, reads the lock-free facts it can
    floor = c.fact(pytest=c.pytest_log("AD-36-default.log"))  # every number that will appear in a text goes through fact()
    c.replace("| Hạng mục đang làm |", f"... {floor.pytest} ...") ; c.tail(prefix, old, new) ; c.pipe(prefix, text)
    c.brief("### AD-36 · ", "6. Scope", text) ; c.counters(...) ; c.journal(row) ; c.decision(row) ; c.source(row) ; c.measure(row)
    c.review(lines) ; c.lesson(text)                       # the eight-run review (archive A) and a lesson for the lessons file
    c.write()                                               # or nothing: the dry run only writes the preview

Checks on every new or changed line: a table row keeps its closing pipe; no braces of any case are left; no double spaces and no glued
sentences; every number is a registered fact or has an allowed shape (item code, time, date, commit, section number, list marker).
"""

import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_docs_lib import eol_of, git, load, num, one, summary_of  # noqa: E402

LEDGER, ARCHIVE, LESSONS = "docs/AMC-AUTO-DEV-LEDGER.md", "docs/AMC-AUTO-DEV-ARCHIVE.md", "docs/AMC-AUTO-DEV-LESSONS.md"
SHAPES = [r"\b(?:AD|XD)-\d+[A-Z]?\b", r"\bv2-\d\d\b", r"\b\d\d:\d\d\b", r"\b\d{1,2}/\d{1,2}/\d{4}\b", r"\b\d{4}-\d\d-\d\d\b", r"\b[0-9a-f]{7,40}\b", r"\bL\d\b",
          r"mục \d+", r"trường \d+", r"bước \d+", r"phần [A-N]\b", r"\(\d+\)", r"^\d+\. ", r"\b\d+(?:[.,]\d+)?B\b", r"lược đồ \d+",
          r"\bWF-\d\d\b", r"\bv\d\b", r"C3_", r"Qwen[\d.]*", r"rà \d+", r"review \d+", r"\| \d+\. ", r"Apache-\d+\.\d+", r"\b(?:Haiku|Sonnet|Opus) \d\.\d\b", r"\bRTX A?\d{4}\b", r"\b(?:GPT|Gemini)[- ]?\d(?:\.\d+)?\b"]
BRACES, DOUBLE, GLUED = re.compile(r"\{[A-Za-z_0-9]+\}"), re.compile(r"[^\s]  +[^\s]"), re.compile(r"[a-zà-ự]\.[A-ZĐỞÀ-Ự0-9]")
NUMBER = re.compile(r"(?<!\d)(?:\d{1,3}(?: \d{3})+(?:[.,]\d+)*|\d+(?:[.,]\d+)*)(?!\d)")  # a number, or one written with thousands separators
DIGITS = {"không": 0, "một": 1, "hai": 2, "ba": 3, "bốn": 4, "năm": 5, "sáu": 6, "bảy": 7, "tám": 8, "chín": 9, "mốt": 1, "lăm": 5}


def cells(line):
    """The number of cells of a table row: «| a | b |» has two (no cell of these documents holds a pipe)."""
    return len(line.strip()[1:-1].split("|"))


def words_to_number(text):
    """A natural number written in Vietnamese words («một trăm mười lăm», «hai mươi bảy», «một trăm lẻ năm»); None for an unknown word."""
    total = value = 0
    for token in text.lower().split():
        if token in ("lẻ", "linh"):
            continue
        if token in ("mươi", "trăm"):
            value = (value or 1) * (10 if token == "mươi" else 100)
            total, value = total + value, 0
        elif token == "mười":
            total += 10
        elif token in DIGITS:
            value = DIGITS[token]
        else:
            return None
    return total + value


class Closing:
    def __init__(self, repo, W, dry, tag):
        self.repo, self.W, self.dry, self.tag = Path(repo), Path(W), dry, tag
        self.ledger, self.archive = load(self.repo, LEDGER), load(self.repo, ARCHIVE)
        self.eol = eol_of(self.ledger)
        self.rows, self.arows = self.ledger.split(self.eol), self.archive.split(self.eol)
        self.old, self.aold = set(self.rows), set(self.arows)
        self.values, self.trusted, self.lessons = set(), set(), []
        lessons_text = load(self.repo, LESSONS) if (self.repo / LESSONS).exists() else ""
        self.lesson_rows = lessons_text.split(eol_of(lessons_text)) if lessons_text else ["# AMC · Bài học của vòng tự động", "",
            "Mỗi bài học do vòng tự động ghi lại sau khi trả giá bằng thời gian. Gốc của các bài học từ (1) đến (29) là dòng «Checkpoint» của sổ điều hành (chuyển sang đây ở lượt 17); "
            "sổ giữ một con trỏ tới tệp này. Bài học là ghi chú của người làm, không phải quy tắc: quy tắc ở `AGENTS.md` và sổ điều hành.", ""]

    # --- facts ----------------------------------------------------------------------------------------------------------------
    def fact(self, **named):
        """Register values whose numbers may appear in texts; a string, number or any nesting of them; returns them as a dict."""
        return self._facts(**named)

    def _facts(self, **named):
        def add(value):
            if isinstance(value, dict):
                for item in value.values():
                    add(item)
            elif isinstance(value, (list, tuple, set)):
                for item in value:
                    add(item)
            elif value is not None:
                self.values.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(str(value)))
                if isinstance(value, float):
                    self.values.update({f"{value:.2f}".replace(".", ","), f"{value:.1f}".replace(".", ","), num(value)})
                if isinstance(value, int):
                    self.values.add(num(value))
        for value in named.values():
            add(value)
        return named

    def log(self, name):
        return (self.W / "logs" / name).read_text(encoding="utf-8", errors="replace")

    def pytest_log(self, name, tree=None):
        """The summary line, the seconds and the exit code of one pytest log; the tree named in its first line is checked when given."""
        text = self.log(name)
        if tree is not None:
            assert f"tree {tree}" in text.split("\n")[0] and "uncommitted=0" in text.split("\n")[0], text.split("\n")[0]
        code = int(re.search(r"pytest exit=(\d+)", text).group(1))
        line, seconds = summary_of(text)
        return self._facts(pytest={"line": line, "seconds": seconds, "exit": code, "passed": int(re.search(r"(\d+) passed", line).group(1)),
                                 "skipped": int((re.search(r"(\d+) skipped", line) or re.search(r"(0) skipped", "0 skipped")).group(1)),
                                 "subtests": int((re.search(r"(\d+) subtests passed", line) or re.search(r"(0) subtests", "0 subtests")).group(1))})

    def model_calls(self, before, after):
        """Model call counts read from two log files that each hold `before: N` or `after: N`."""
        first, last = (int(re.search(r"(?:before|after): (\d+)", self.log(name)).group(1)) for name in (before, after))
        return self._facts(calls={"before": first, "after": last, "used": last - first})

    def automation(self, name):
        text = self.log(name)
        assert text.count("IDENTICAL") == 1 and "DIFFERENT" not in text, text[:200]
        enabled, status = re.search(r"enabled: (\d) \| status: (\w+)", text).groups()
        return self._facts(app={"enabled": int(enabled), "status": status, "checked": datetime.fromtimestamp((self.W / "logs" / name).stat().st_mtime).strftime("%H:%M")})

    def commits(self, since, expected):
        """The commits since ``since`` must be exactly the short hashes of ``expected`` (hash -> list of files); returns them."""
        history = git(self.repo, "rev-list", "--reverse", f"{since}..HEAD").splitlines()
        files = {line[:7]: sorted(git(self.repo, "show", "--name-only", "--format=", line).split()) for line in history}
        assert files == expected, files
        return self._facts(history=list(expected))

    def tally_folded(self):
        lines = (self.W / "logs" / "run-tally.log").read_text(encoding="utf-8").splitlines()
        assert len(lines) == int((self.W / "logs" / "run-tally.folded").read_text(encoding="utf-8").strip()), len(lines)
        return self._facts(tally=len(lines))

    def clock(self):
        return self._facts(at=datetime.now().strftime("%H:%M"))

    def head(self):
        return self._facts(head=git(self.repo, "rev-parse", "HEAD").strip()[:7], backup=(self.W / "backup" / "HEAD.txt").read_text(encoding="utf-8").strip()[:7])

    # --- ledger ---------------------------------------------------------------------------------------------------------------
    def _line(self, prefix):
        return one(self.rows, prefix)

    def replace(self, prefix, text):
        i = self._line(prefix)
        assert text.startswith(prefix) and (not prefix.startswith("|") or text.rstrip().endswith("|")), prefix
        self.rows[i] = text

    def tail(self, prefix, old, new):
        """Replace the end of a line (of a table row: the end before its closing pipe)."""
        i = self._line(prefix)
        self.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(self.rows[i]))
        body = self.rows[i].rstrip()
        closing = " |" if prefix.startswith("|") else ""
        assert closing == "" or body.endswith(closing), prefix
        core = body[:-len(closing)].rstrip() if closing else body
        assert core.endswith(old), core[-160:]
        self.rows[i] = core[:-len(old)] + new + closing

    def pipe(self, prefix, text):
        """Add a sentence before the closing pipe of a table row; the sentence already there gets its full stop."""
        i = self._line(prefix)
        self.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(self.rows[i]))
        body = self.rows[i].rstrip()
        assert body.endswith(" |"), prefix
        kept = body[:-1].rstrip()
        if kept and not kept.endswith((".", ":", ";", "?", "!")):
            kept += "."
        self.rows[i] = kept + " " + text + " |"

    def after(self, prefix, lines):
        i = self._line(prefix)
        self.rows[i + 1:i + 1] = lines

    def swap(self, prefix, old, new):
        """Replace one occurrence inside a line."""
        i = self._line(prefix)
        assert self.rows[i].count(old) == 1, (prefix, self.rows[i].count(old))
        self.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(self.rows[i]))
        self.rows[i] = self.rows[i].replace(old, new)

    def note(self, prefix, text):
        """Add a sentence at the end of a line that is not a table row."""
        i = self._line(prefix)
        assert not self.rows[i].startswith("|") and self.rows[i].rstrip().endswith("."), prefix
        self.trusted.update(m.group(0).replace(" ", "") for m in NUMBER.finditer(self.rows[i]))
        self.rows[i] = self.rows[i].rstrip() + " " + text

    def before(self, prefix, lines):
        i = self._line(prefix)
        self.rows[i:i] = lines

    def brief(self, heading, field, text):
        """Append to one field of one brief in section 8, found by its heading."""
        start = self._line(heading)
        end = next(i for i in range(start + 1, len(self.rows)) if self.rows[i].startswith(("### ", "## ")))
        found = [i for i in range(start, end) if self.rows[i].startswith(f"| {field} |")]
        assert len(found) == 1, (field, len(found))
        body = self.rows[found[0]].rstrip()
        assert body.endswith(" |"), field
        self.rows[found[0]] = body[:-1].rstrip() + " " + text + " |"

    def add_brief(self, lines):
        """A new brief, written whole before section 9."""
        self.before("## 9. Milestone hiện tại và tiêu chí", lines)

    def counters(self, productive, progressed, failed, nolock, since8, since32, review_note):
        self.fact(counters=[productive, progressed, failed, nolock, since8, since32])
        for prefix, value, reset in (("| Lượt đã lấy khóa, tính dồn |", productive, "Không"), ("| Trong đó có tiến triển |", progressed, "Không"),
                                     ("| Trong đó thất bại: có khóa mà không ra kết quả kiểm chứng |", failed, "Không"), ("| Lượt BUSY hoặc BLOCKED: không có khóa |", nolock, "Không"),
                                     ("| Lượt có tiến triển từ review 8 gần nhất |", since8, review_note), ("| Lượt có tiến triển từ lần rà 32 gần nhất |", since32, "Chỉ sau một lần rà 32; review 8 không đổi số này")):
            self.replace(prefix, f"{prefix} {value} | {reset} |")

    def items(self, total, done):
        self.fact(items=total, done=done)

    # --- archive and lessons ---------------------------------------------------------------------------------------------------
    def _table(self, header, check):
        i = one(self.arows, header)
        assert check(self.arows[i + 1]), self.arows[i + 1]
        return i

    def journal(self, row):
        assert cells(row) == 6, f"the journal row has {cells(row)} cells for 6 columns (run 113 lost a cell here)"
        i = self._table("| Lượt | Hạng mục | Kết quả | Commit | Test | Việc kế |", lambda s: s == "|---|---|---|---|---|---|")
        self.arows[i + 2:i + 2] = [row]

    def _simple(self, header, row):
        assert cells(row) == cells(header), f"the row has {cells(row)} cells for {cells(header)} columns of {header[:40]}"
        i = self._table(header, lambda s: s.startswith("|---"))
        self.arows[i + 2:i + 2] = [row]

    def decision(self, row):
        self._simple("| Ngày | Việc quyết | Lý do | Phương án đã loại | Rủi ro còn lại | Người quyết |", row)

    def source(self, row):
        self._simple("| Ngày | Chủ đề | Nguồn | Độ tin cậy | Điều rút ra | Áp dụng |", row)

    def measure(self, row):
        self._simple("| Bộ test | Kết quả |", row)

    def review(self, lines):
        """The eight-run review goes above the earlier reviews, right under the run table."""
        i = next((n for n, line in enumerate(self.arows) if line.startswith("**Review quản trị")), None)
        if i is None:
            i = self._table("| Ngày | Việc quyết |", lambda s: s.startswith("|---"))
        self.arows[i:i] = lines + [""]

    def lesson(self, text):
        self.lessons.append(text)

    def _schedule_problems(self):
        """«Lịch» must agree with the counters of section 0 and with the newest review block (review 14, point 8c): the totals in
        words, the two latest runs, the review clause, its note, the next review run (run + 8 - runs since the review: a failed run
        takes a run number and shifts the review by one, so it cancels out). Returns the sentences that do not hold."""
        found = []
        text = "\n".join(self.rows)
        counters = {label: re.search(rf"\| {re.escape(label)}[^|]*\| (\d+) \|", text) for label in (
            "Lượt đã lấy khóa, tính dồn", "Trong đó có tiến triển", "Lượt có tiến triển từ review 8 gần nhất")}
        if not all(counters.values()):
            return ["SCHEDULE: a counter of section 0 is missing"]
        run, progress, since8 = (int(m.group(1)) for m in counters.values())
        lich = self.rows[self._line("| Lịch |")]
        totals = re.search(r"([A-Za-zÀ-Ỹà-ỹ ]+?) lượt định kỳ có khóa tính đến lượt này; trong đó ([A-Za-zÀ-Ỹà-ỹ ]+?) lượt có tiến triển", lich)
        if not totals or words_to_number(totals.group(1).strip()) != run or words_to_number(totals.group(2).strip()) != progress:
            found.append(f"SCHEDULE: the totals in words of «Lịch» ({totals.group(1).strip() if totals else '?'}, {totals.group(2).strip() if totals else '?'}) do not read {run} and {progress}")
        latest = re.search(r"ở đầu lượt (\d+) và lượt (\d+) \(lượt \2 mở lúc \d\d:\d\d, \d+ phút sau khi lượt \1 nhả khóa", lich)
        if latest and (int(latest.group(1)), int(latest.group(2))) != (run - 1, run):
            found.append(f"SCHEDULE: «Lịch» names runs {latest.group(1)} and {latest.group(2)} as the two latest; the counter reads {run}")
        review = re.search(r"review 8 gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d)/(\d\d)/(\d{4}) \(lần thứ (\d+)\), lần thứ (\d+) mở ở đầu lượt (\d+) ", lich)
        note = re.search(r"Sau review quản trị lần thứ (\d+); review gần nhất ở đầu lượt (\d\d:\d\d) ngày (\d\d)/(\d\d)/(\d{4})", self.rows[self._line("| Lượt có tiến triển từ review 8 gần nhất |")])
        newest = next((line for line in self.arows if line.startswith("**Review quản trị")), "")
        block = re.search(r"\(lần thứ (\d+)\) · viết lúc (\d\d:\d\d) ngày (\d\d)/\d\d/(\d{4})", newest)
        if not review or not note or not block:
            return found + ["SCHEDULE: the review clause of «Lịch», the note of the review counter or the newest review block is not in the known form"]
        time_, day_, month_, year_ = review.group(1), review.group(2), review.group(3), review.group(4)
        if (note.group(1), note.group(2), note.group(3), note.group(4)) != (review.group(5), time_, day_, month_):
            found.append("SCHEDULE: the note of the review counter names another review or another day or month than «Lịch»")
        if (block.group(1), block.group(2), block.group(3), block.group(4)) != (review.group(5), time_, day_, year_):
            found.append("SCHEDULE: the newest review block of the archive is not the review that «Lịch» names")
        if int(review.group(7)) != run + 8 - since8:
            found.append(f"SCHEDULE: «Lịch» opens the next review at run {review.group(7)}; run {run} with {since8} counted since the review gives {run + 8 - since8}")
        return found

    # --- checks, preview, write -------------------------------------------------------------------------------------------------
    def _check(self, line):
        found = []
        if line.startswith("|") and not line.endswith("|"):
            found.append("ROW WITHOUT ITS CLOSING PIPE")
        if line.rstrip().endswith("| |"):
            found.append("EMPTY LAST CELL")
        found += [f"BRACES {m.group(0)}" for m in BRACES.finditer(line)]
        found += ["DOUBLE SPACE"] if DOUBLE.search(line) else []
        found += [f"GLUED …{line[max(0, m.start() - 20):m.end() + 20]}…" for m in GLUED.finditer(line)]
        for m in NUMBER.finditer(line):
            value = m.group(0).replace(" ", "")
            around = line[max(0, m.start() - 24):m.end() + 12]
            if value not in self.values and value not in self.trusted and not any(re.search(shape, around) for shape in SHAPES):
                found.append(f"NUMBER NOT A FACT: {m.group(0)} in …{around}…")
        return found

    def _finish(self, rows, old, name):
        new = [line for line in rows if line not in old]
        problems = [(n, issue) for n, line in enumerate(new) for issue in self._check(line)]
        return new, problems

    def write(self):
        new, problems = self._finish(self.rows, self.old, LEDGER)
        anew, aproblems = self._finish(self.arows, self.aold, ARCHIVE)
        lnew = ([f"{n}. {text}" for n, text in enumerate(self.lessons, start=len([r for r in self.lesson_rows if re.match(r"^\d+\. ", r)]) + 1)] if self.lessons else [])
        problems += [(len(new) + n, issue) for n, line in enumerate(lnew) for issue in self._check(line)]
        # Archive rows are linted like the others: until run 80 this list was computed and then left out, so «problems 0» said
        # nothing about the run table, the decisions and the sources.
        problems += [(len(new) + len(lnew) + n, issue) for n, issue in aproblems]
        problems += [(len(new) + len(lnew) + len(anew) + n, issue) for n, issue in enumerate(self._schedule_problems())]
        preview = [f"{self.tag}: ledger lines {len(new)}, archive lines {len(anew)}, lesson lines {len(lnew)}, problems {len(problems)}", ""]
        preview += ["LEDGER", ""] + new + ["", "ARCHIVE", ""] + anew + ["", "LESSONS", ""] + lnew
        preview += ["", "PROBLEMS", ""] + [f"{n}: {issue}" for n, issue in problems]
        (Path(__file__).resolve().parent / f"{self.tag}_preview.txt").write_text("\n".join(preview), encoding="utf-8")
        print(preview[0])
        for n, issue in problems:
            print(f"  line {n}: {issue}")
        if self.dry:
            return "dry run complete"
        assert not problems, "fix the problems above before writing"
        if lnew:
            # The file ends with a line ending, so its last element is empty: lessons go after the last lesson, not after it.
            base = list(self.lesson_rows)
            while base and base[-1] == "":
                base.pop()
            text = self.eol.join(base + lnew) + self.eol
            (self.repo / LESSONS).write_text(text, encoding="utf-8", newline="")
        if new:
            with open(self.repo / LEDGER, "w", newline="") as handle:
                handle.write(self.eol.join(self.rows))
        if anew:
            with open(self.repo / ARCHIVE, "w", newline="") as handle:
                handle.write(self.eol.join(self.arows))
        return "written"

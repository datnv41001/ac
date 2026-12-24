"""Run 96: measure the facts that the closing script asserts, from the real files. Read-only.
Usage: r96_probe.py <repo> <W> <out>"""
import json
import re
import sys
from pathlib import Path

repo, W, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
lines = []
P = lines.append


def verdicts(name):
    found = []
    for part in (W / "logs" / name).read_text(encoding="utf-8", errors="replace").split("\n"):
        if re.search(r"\d+ (passed|failed|error)(?:, \d+ \w+)* in [\d.]+s", part):
            def take(pattern, line=part):
                hit = re.search(pattern, line)
                return hit.group(1) if hit else None
            found.append((take(r"(\d+) failed"), take(r"(\d+) passed"), take(r"(\d+) skipped"), take(r"(\d+) errors?"), take(r"in ([\d.]+)s")))
    return found


P(f"red: {verdicts('AD-60e-red.log')}")
P(f"red head: {(W / 'logs' / 'AD-60e-red.log').read_text(encoding='utf-8', errors='replace').split(chr(10))[0][:200]}")
P(f"sqlite-6: {verdicts('AD-60e-sqlite-6.log')}")
P(f"lab-2: {verdicts('AD-60e-lab-2.log')}")
lab_logs = [n for n in range(1, 60) if (W / "logs" / f"AD-60e-lab-{n}.log").exists()]
sq_logs = [n for n in range(1, 60) if (W / "logs" / f"AD-60e-sqlite-{n}.log").exists()]
P("lab logs: " + str([(n, verdicts(f"AD-60e-lab-{n}.log")) for n in lab_logs]))
P("sqlite logs: " + str([(n, verdicts(f"AD-60e-sqlite-{n}.log")) for n in sq_logs]))
_sql = (repo / "migrations/influence/005_event_tasks.sql").read_text(encoding="utf-8")
_app = (repo / "app/influence_execution.py").read_text(encoding="utf-8")
_mod = (repo / "app/influence_execution_models.py").read_text(encoding="utf-8")
_tst = (repo / "tests/test_influence_execution.py").read_text(encoding="utf-8")
_line_app = _app[_app.index("STAFF = ("):]
_line_mod = _mod[_mod.index("TASK_GUARDS = ("):]
P("code counts: " + str({
    "tables": len(re.findall(r"^CREATE TABLE ", _sql, re.M)),
    "policies": len(re.findall(r"^CREATE POLICY ", _sql, re.M)),
    "functions": len(re.findall(r"^CREATE FUNCTION ", _sql, re.M)),
    "triggers": len(re.findall(r"^CREATE TRIGGER ", _sql, re.M)),
    "guards": _line_mod.count("CREATE TRIGGER IF NOT EXISTS "),
    "routes": len(re.findall(r"^@router\.", _line_app, re.M)),
    "excepts": len(re.findall(r"^\s*except\b", _line_app, re.M)),
    "test_funcs": len(re.findall(r"^def test_", _tst, re.M)),
}))
P("guards list: " + str(re.findall(r"CREATE TRIGGER IF NOT EXISTS (\w+)", _line_mod)))
keys = list(json.loads((repo / "migrations/registry-runtime.lock.json").read_text(encoding="utf-8"))["fingerprints"])
P(f"keys: {len(keys)} tail {[k[:12] for k in keys[-4:]]}")
WD = (W / "logs/AD-60e-widths-2.log").read_text(encoding="utf-8", errors="replace")
P(f"widths ok lines: {sum(1 for line in WD.split(chr(10)) if line.startswith('ok '))} | BAD in text: {'BAD widths: 0' in WD}")
ledger = (repo / "docs/AMC-AUTO-DEV-LEDGER.md").read_text(encoding="utf-8").split("\n")
sec11 = next(i for i, line in enumerate(ledger) if line.startswith("## 11."))
sec12 = next(i for i, line in enumerate(ledger) if line.startswith("## 12."))
for i in range(sec11, sec12):
    line = ledger[i]
    P(f"11|{i + 1}|{len(line)}|{line[:150]}")
san = next(line for line in ledger if line.startswith("| Sàn test |"))
HEAD = re.search(r"Mặc định \(SQLite\): chạy lại ở lượt (\d\d:\d\d) ngày (\d\d/\d\d/\d{4}) trên cây (?:sạch )?`([0-9a-f]{7})` \((.*)$", san)
P(f"san head: {HEAD.groups()[:3]}")
OLDNUM = re.search(r"(\d+) phép thử thu thập, (\d+) đạt, (\d+) bỏ qua, 0 lỗi, 0 xfail, (\d+) subtest đạt \(([\d,]+) s\)", HEAD.group(4))
P(f"old floor: {[OLDNUM.group(n) for n in (1, 2, 3, 4)]}")
lab = next(line for line in ledger if line.startswith("| Lab |"))
for needle in ("Đo ở lượt 15:16 ngày 14/12/2026:", "dòng PR & Influence ở mức 4,", "`$W/logs/AD-60d-lab-versions.log`)",
               "Lượt 95 (AD-60): `auto_lab.py migrate` đạt ở lần đầu (`$W/logs/AD-60d-lab-migrate.log`, `amc_acl.influence_versions=[1, 2, 3, 4]`); fingerprint được ghi trước migrate. Về lượt 94 (AD-60):"):
    P(f"lab row has {needle[:50]!r}: {lab.count(needle)}")
at = lab.find("Lượt 95 (AD-60):")
P("lab row around Lượt 95: " + lab[at:at + 420])
knext = next(line for line in ledger if line.startswith("| Kế tiếp |"))
at = knext.find("Lượt 94 (15:16)")
P("knext tail: " + knext[at:at + 330])
P("knext ends with: " + knext[-200:])
wrap = (W / "tmp/r96-ledger-wrap.txt").read_text(encoding="utf-8")
P(f"wrap lines {len(wrap.splitlines())} nonempty {sum(1 for row in wrap.splitlines() if row.strip())}")
k = next(i for i, line in enumerate(ledger) if line.startswith("**Checkpoint cho lượt kế"))
CP = ledger[k]
for pattern in (r"Lịch: ứng dụng báo `enabled` \d, `\w+` ở đầu lượt (\d+) và lượt (\d+) \(sau chuỗi 15 lượt 74\.\.88 báo tạm dừng\); tiếp tục kiểm bằng `automation_check\.py` ở đầu lượt (\d+), không tự tạo lịch mới\.",
                r"của PR & Influence ở mức (\d),", r"Việc ưu tiên:", r"Khâu chốt: tệp của hạng mục"):
    m = re.search(pattern, CP)
    P(f"checkpoint {pattern[:40]!r}: {m.groups() if m else None} count {len(re.findall(pattern, CP))}")
vk = next(line for line in ledger if line.startswith("| Việc kế |"))
TAILOLD = re.search(r"Việc kế: viết mã phần ba của `AD-60` \(hồ sơ quyền, hợp đồng, giá và thù lao: phép thử cháy trước, migration v4, API\), rồi các phần bốn và năm, trang `#/influence`, tài liệu `docs/INFLUENCE-OPERATIONS\.md` và đóng ở mức L3 trong lab \(mã phần một ở `7f27941`, phần hai ở `08940d2`\), rồi AD-59 theo review 8 lần thứ \d+;", vk)
P(f"vk tail: {TAILOLD.group(0) if TAILOLD else None}")
P(f"vk wait list count: {vk.count('Chờ chủ dự án: XD-02, AD-49, AD-50, AD-51, AD-52, AD-35 (hai brief, cách đọc câu cổng), đề xuất G-7, G-8 và G-9.')}")
mil = next(line for line in ledger if line.startswith("| Milestone |"))
P(f"milestone anchor count: {mil.count('phần còn thiếu có hạng mục AD-56, AD-52)')}")
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("written", len(lines), "lines")

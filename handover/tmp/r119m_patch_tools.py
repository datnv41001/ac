"""Run 119: the patches of the main session to the records agent's tools (applied in place; every anchor must stand as often
as the patch says). Covers the second round on r119.py, the commit messages, the evidence tool, the spot check and the two
rehearsal tools. Usage: r119m_patch_tools.py <W/tmp>"""
import sys
from pathlib import Path

T = Path(sys.argv[1])
MARK = T / "r119m-patch-tools-applied.txt"
assert not MARK.exists(), "this patch was applied once; restore the agent's originals (tmp/r119-agent-original/) before applying it again"
MARK.write_text("applied\n", encoding="utf-8")  # some new texts contain their anchor, so a second run would double them


def patch(name, pairs):
    path = T / name
    s = path.read_text(encoding="utf-8")
    for old, new, *count in pairs:
        count = count[0] if count else 1
        if s.count(old) == 0 and new in s:  # a second run of the script finds the earlier pairs already in
            print(f"  {name}: already in ({old[:48]!r})")
            continue
        assert s.count(old) == count, (name, s.count(old), count, old[:90])
        s = s.replace(old, new)
    path.write_text(s, encoding="utf-8", newline="\n")
    print("patched", name, len(s.splitlines()), "lines")


# --- r119.py, second round: the facts carry the counted numbers of the repairs and the lab facts; the suite rows count the files right
if "fixes_numbers" not in (T / "r119.py").read_text(encoding="utf-8"):  # this round is already in when the script runs a second time
    patch("r119.py", [
    ('''         "fixes": FIXES}''',
     '''         "fixes": FIXES,
         "fixes_numbers": {"r117_before": N117, "r116_before": N116, "r78_before": N78, "sheet116": T116, "sheet117": T117, "records116": R116},
         "lab": {"rehearsal_migrate_at": (REHDT.strftime("%H:%M") if REHDT else None), "version_after_migrate": LABVER}}'''),
    ("(commit của {len(FILES)} tệp hạng mục)", "(commit của {len(FILES) - 1} tệp hạng mục và bản ghi khóa runtime)", 2),
    ])
else:
    print("r119.py: second round already in")

# --- the message of the records commit
patch("r119_messages.py", [
    ('''if not A.get("code"):
    agents_body += ("The code of part two was written by an agent on a scratch copy whose usage file was not there when the records were written; "
                    "the main session copied the item files from that clone. ")''',
     '''if A.get("code"):
    pass
elif (A.get("failed") or {}).get("code"):
    agents_body += (f"The code of part two was written by an agent on a scratch copy that stopped before its report (usage file: status {A['failed']['code']}; "
                    "no token totals exist for it); the main session reviewed the code file by file, added the registration of migration 003 in "
                    "migrations/apply.py that the design brief had omitted, and ran the SQLite tests and the lab rehearsal on the clone before the lock. ")
else:
    agents_body += ("The code of part two was written by an agent on a scratch copy whose usage file was not there when the records were written; "
                    "the main session copied the item files from that clone. ")'''),
    ('''f"the lab migrated after the append), sheet amended before the code at''',
     '''f"the migrate after the append found the lab already at level 3, first applied in the pre-lock rehearsal), sheet amended before the code at'''),
    ('''The item commit ({F['files_count']} item files plus the lock record the append wrote) "''',
     '''The item commit ({F['files_count'] - 1} item files plus the lock record the append wrote) "'''),
    ('''f"The fingerprint was appended at {FP['appended']} ({FP['count']} in the lock file), then the lab migrated to the billing line at level 3; "''',
     '''f"The fingerprint was appended at {FP['appended']} ({FP['count']} in the lock file) and the migrate ran after it; that migrate found the lab already at the "
        f"billing line level 3 because the pre-lock rehearsal on the scratch clone had applied 003_balance.sql first (said in the ledger). "
        f"Repairs of this run's full read of the ledger, each counted by command: {len(F['fixes'])}; their numbers are in the facts file. "'''),
    ('''F["gap"], F["calls"]["before"], F["calls"]["after"],''',
     '''F["gap"], len(F["fixes"]), F["calls"]["before"], F["calls"]["after"],'''),
])

# --- the title line of the release text
patch("r119_title.py", [
    ('''f"PostgreSQL lab {T['lab'][0]} passed; fingerprint {FP['fp']} no. {FP['count']}, the lab migrated after the append); {suite}; "''',
     '''f"PostgreSQL lab {T['lab'][0]} passed; fingerprint {FP['fp']} no. {FP['count']}, the migrate after the append found the lab already at level 3, "
         f"first applied in the pre-lock rehearsal); {suite}; "'''),
])

# --- the message of the item commit
patch("r119_item_message.py", [
    ('''- migrations/billing_contract.py: the startup gate demands [1, 2, 3]; tests/test_billing.py keeps its gate test true.''',
     '''- migrations/apply.py: the publisher registers 003_balance.sql (the design brief had omitted it; the main session
  added the registration on the clone before the lab rehearsal).
- migrations/billing_contract.py: the startup gate demands [1, 2, 3]; tests/test_billing.py keeps its gate test true.'''),
    ('''  ({ROUTES} routes in the new module); app/main.py includes the new router.''',
     '''  ({ROUTES} routes in the new module); app/main.py includes the new router. Rule added in review: an invoice that
  carries credit is not voided (409 in void_invoice, before any write).
  Known limit: this check sits in the route and locks no row; on PostgreSQL a use and a void of the same invoice at the
  same instant could both pass it. A rule at the database level belongs to part three.'''),
    ('''The fingerprint of the uncommitted tree was recorded BEFORE the migration ran on the lab (no. {NO}, {FP.group(1)[:12]});''',
     '''The fingerprint of the uncommitted tree was recorded before the migrate command of the lock phase (no. {NO}, {FP.group(1)[:12]});
that command found the lab already at version 3: 003_balance.sql had first been applied during the pre-lock rehearsal on a
scratch clone whose own lock record carried the same runtime tree;'''),
])

# --- the evidence tool
patch("r119_evidence.py", [
    ('''len(facts["files"]) == 11''', '''len(facts["files"]) == 12'''),
    ('''    "backup-119.log": "AD-59e-backup.log", "release-119.log": "AD-59e-release.log",
}''',
     '''    "backup-119.log": "AD-59e-backup.log", "release-119.log": "AD-59e-release.log",
    "lab-version-before-lock-119.txt": "AD-59e-labver-before-lock.out", "lab-version-after-migrate-119.txt": "AD-59e-labver-after-migrate.out",
}'''),
    ('''if not REDELTAS:
    copied.append("skip readdelta-119.txt (no r119-readdelta*.txt in tmp)")
''',
     '''if not REDELTAS:
    copied.append("skip readdelta-119.txt (no r119-readdelta*.txt in tmp)")
DESIGN = W / "tmp" / "r119-design.md"  # the design brief with the three sheet texts, read by the sheet tool
if DESIGN.exists():
    copied.append(put("design-brief-119.txt", DESIGN))
REHDIR = W / "tmp" / "r119-w0" / "logs"  # the pre-lock rehearsal of the main session on the code clone: both attempts, both arms, the append, the migrate
REH = sorted(REHDIR.glob("AD-59e-rehearsal-*")) if REHDIR.exists() else []
for path in REH:
    copied.append(put("pre-lock-rehearsal-119-" + path.name.replace("AD-59e-rehearsal-", ""), path))
if not REH:
    copied.append("skip pre-lock rehearsal logs (absent)")
'''),
    ('''(đọc từ `%ci` của commit hạng mục) TRƯỚC khi migrate lab; `auto_runtime_lock.py check` trả APPROVED ở đầu lượt, APPROVABLE trên cây chưa commit, APPROVED sau ghi và sau commit; migrate kết thúc «Migrations and releases are current.» (dòng thanh toán lên mức 3).",''',
     '''(đọc từ giờ sửa của nhật ký append) TRƯỚC khi migrate lab; `auto_runtime_lock.py check` trả APPROVED ở đầu lượt, APPROVABLE trên cây chưa commit, APPROVED sau ghi và sau commit; "
    f"migrate kết thúc «Migrations and releases are current.» và không áp gì thêm: `003_balance.sql` đã áp lên lab ở lượt tập dượt trước khóa trên bản sao ({facts['lab']['rehearsal_migrate_at'] or 'chưa đọc được giờ'} ngày 16/12/2026, nhật ký chép ở bằng chứng), "
    f"lab trả `{facts['lab']['version_after_migrate'] or 'chưa đọc'}` sau lệnh migrate dưới khóa.",'''),
    ('''rủi ro «người xem trước đọc kết quả là số sẽ phải trả» nói rõ trong note của đáp án.",''',
     '''rủi ro «người xem trước đọc kết quả là số sẽ phải trả» nói rõ trong note của đáp án; luật «hóa đơn đã dùng tín dụng không vô hiệu được» thêm khi duyệt thiết kế, "
    "giới hạn ghi ở cột rủi ro (kiểm ở đường, không khóa dòng; luật ở mức cơ sở dữ liệu thuộc phần ba).",'''),
    ('''", ".join(f"{k} {v['totalTokens']}/{v['totalToolUseCount']}" for k, v in usage.items())''',
     '''", ".join((f"{k} {v['totalTokens']}/{v['totalToolUseCount']}" if v["status"] == "completed" else f"{k} {v['status']} (không có tổng token)") for k, v in usage.items())'''),
])

# --- the spot check: twelve files, the repaired sheet sentence, the failed agent, two new checks
patch("r119_spotcheck.py", [
    ('''len(files(ITEM)) == facts["files_count"] == 11)''', '''len(files(ITEM)) == facts["files_count"] == 12)'''),
    ('''and f"trường 8, trường 9, trường 11 ở lượt {facts['sheet']['at']} ngày {facts['sheet']['day']} (phần hai)" in hd)''',
     '''and f"trường 8, trường 9, trường 11 ở lượt {facts['sheet']['at']} ngày {facts['sheet']['day']} (phần hai; commit phiếu `{SHEET}`)" in hd)'''),
    ('''check("the not-made list of field 10 stands once in the ledger (seed 5 doubles it)", led.count(NOTMADE) == 1)''',
     '''check("the not-made list of field 10 stands once in the ledger (seed 5 doubles it)", led.count(NOTMADE) == 1)
FX = facts["fixes_numbers"]
check(f"the three counted repairs of this run's read stay repaired: the r117 and r116 template sentences once in «Việc kế», r78.py once in the checkpoint, the sheet time of run 116 read from Git ({FX['sheet116']})",
      len(facts["fixes"]) == 3 and vk.count("`$W/tmp/r117.py` cho lượt vẽ trang") == 1 and vk.count("`$W/tmp/r116.py` cho lượt viết mã") == 1 and cp.count("r78.py") == 1
      and f"trường 8 ở lượt {FX['sheet116']} ngày 16/12/2026 (hai đường tỷ lệ thuế; commit phiếu `c42ed19`)" in hd and "ba lỗi đếm được đã sửa ở lượt này" in prev_row)
check("the records say the lab ran 003 before the lock: the rehearsal migrate log exists, the lab answered [1, 2, 3] before the lock and after the migrate of the lock phase",
      facts["lab"]["rehearsal_migrate_at"] is not None and facts["lab"]["version_after_migrate"] == "billing_versions [1, 2, 3]"
      and "billing_versions [1, 2, 3]" in log("AD-59e-labver-before-lock.out") and "billing_versions [1, 2, 3]" in log("AD-59e-labver-after-migrate.out")
      and "áp lên lab lần đầu ở lượt tập dượt trước khóa" in prev_row)'''),
    ('''and (agents["code"] is not None or "tệp sử dụng của nó chưa có lúc ghi sổ" in prev_row)''',
     '''and (agents["code"] is not None or "tệp sử dụng của nó chưa có lúc ghi sổ" in prev_row
           or (bool((agents.get("failed") or {}).get("code")) and f"tệp sử dụng ghi `{agents['failed']['code']}`" in prev_row))'''),
])

# --- the rehearsal tools: twelve uncommitted paths, the real usage files of the three agents, the rehearsal logs of the main session
patch("r119_rehearse.sh", [
    ('uncommitted=11 |', 'uncommitted=12 |', 2),
])
patch("r119_rehearse_setup.py", [
    ('uncommitted=11 |', 'uncommitted=12 |'),
    ('''out.append("agent usage: r119-code-agent-meta.json and r119-records-agent-meta.json are ABSENT on purpose (the closing script names them in words)")
''',
     '''for name in ("r119-code-agent-meta.json", "r119-records-agent-meta.json"):  # the REAL files when they exist (a failed one included)
    if (SRC / name).exists():
        shutil.copyfile(SRC / name, WS / "tmp" / name)
        out.append(f"agent usage: {name} (the real file)")
    else:
        out.append(f"agent usage: {name} absent (the closing script names the agent in words)")
# the pre-lock rehearsal of the main session on the code clone (the lab ran 003 there) and the reads of the lab's billing version
REHSRC = SRC / "r119-w0" / "logs"
if REHSRC.exists():
    (WS / "tmp" / "r119-w0" / "logs").mkdir(parents=True, exist_ok=True)
    for path in sorted(REHSRC.glob("AD-59e-rehearsal-*")):
        shutil.copyfile(path, WS / "tmp" / "r119-w0" / "logs" / path.name)
    out.append(f"pre-lock rehearsal logs copied: {len(list(REHSRC.glob('AD-59e-rehearsal-*')))}")
if (LOGS / "AD-59e-labver-before-lock.out").exists():
    for name in ("AD-59e-labver-before-lock.out", "AD-59e-labver-after-migrate.out"):  # the read before the lock stands for both reads of the lock phase
        shutil.copyfile(LOGS / "AD-59e-labver-before-lock.out", WS / "logs" / name)
    out.append("lab version reads: copies of the real read before the lock stand for both reads of the lock phase")
'''),
])
print("tools patched")

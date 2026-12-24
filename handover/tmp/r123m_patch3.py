"""Run 123, main session: patch 3 of the spot check after rehearsals 15 and 16 (both green through the records commit; one check red):
the check ««Sàn test» stays as run 122 wrote it» refused the repair of the full read (the file list of c054c7b gains
`migrations/registry-runtime.lock.json`). The check now expects run 122's row plus exactly that file, and two checks cover the
other repairs («Lab» label; checkpoint and «Hạng mục đang làm»). Original: tmp/r123m-original-1712/r123_spotcheck.py.
Applied once (marker tmp/r123m-patch3.marker). Usage: r123m_patch3.py <W tmp>"""
import sys
from pathlib import Path

T = Path(sys.argv[1])
MARK = T / "r123m-patch3.marker"
assert not MARK.exists(), "patch 3 was already applied"
p = T / "r123_spotcheck.py"
s = p.read_text(encoding="utf-8")


def rep(old, new):
    global s
    assert s.count(old) == 1, (s.count(old), old[:70])
    s = s.replace(old, new)


rep('''if facts["mode"] == "finished":
    check("«Sàn test» stays as run 122 wrote it (the floor keeps 1310/794/516/43; seed 4 touches it)",
          floor == prev_floor and "1310 phép thử thu thập, 794 đạt, 516 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt" in floor)
else:
    check("«Sàn test» stays as run 122 wrote it (the suite was still running)", floor == prev_floor)
''', '''# repair of the full read: run 122's row plus the ONE file its list of c054c7b omitted; nothing else of the row moves
LIST_END = "`tests/test_billing.py`, fingerprint runtime `e7000ae9da77`"
assert prev_floor.count(LIST_END) == 1, "the end of the file list of c054c7b in «Sàn test» of run 122 moved"
repaired_floor = prev_floor.replace(LIST_END, "`tests/test_billing.py`, `migrations/registry-runtime.lock.json`, fingerprint runtime `e7000ae9da77`")
if facts["mode"] == "finished":
    check("«Sàn test» = run 122's row plus `migrations/registry-runtime.lock.json` in the list of c054c7b, nothing else (the floor keeps 1310/794/516/43; seed 4 touches it)",
          floor == repaired_floor and "1310 phép thử thu thập, 794 đạt, 516 bỏ qua, 0 lỗi, 0 xfail, 43 subtest đạt" in floor)
else:
    check("«Sàn test» = run 122's row plus `migrations/registry-runtime.lock.json` in the list of c054c7b, nothing else (the suite was still running)", floor == repaired_floor)
lab = row(led_lines, "| Lab |")
prev_lab = row(prev_led.split("\\n"), "| Lab |")
check("repair of the full read in «Lab»: the measurement label of 15/12 sits with the lines it measured, not in front of the billing line of 17/12; the rest of the row stands",
      lab.startswith("| Lab | Lab dựng lại từ rỗng lúc 13:47 ngày 17/12/2026") and "Đo ở lượt 13:58 ngày 15/12/2026:" not in lab
      and "bản đo đầy đủ này lấy lúc 13:58 ngày 15/12/2026" in lab
      and lab.replace("; bản đo đầy đủ này lấy lúc 13:58 ngày 15/12/2026 bằng lệnh từ các bảng phiên bản của lab (`$W/logs/AD-60t-lab-versions.log`), trước lần lab dựng lại từ rỗng ghi ở đầu dòng này)", ", đọc bằng lệnh từ các bảng phiên bản của lab, `$W/logs/AD-60t-lab-versions.log`)")
          .replace("`amc-auto-pg` đang chạy trên loopback (lược đồ 27", "Đo ở lượt 13:58 ngày 15/12/2026: `amc-auto-pg` đang chạy trên loopback (lược đồ 27") == prev_lab)
''')
rep('''ms = row(led_lines, "| Milestone |")
''', '''check("repairs of the full read in the checkpoint and «Hạng mục đang làm»: ten malformed blocker rows from the second on, no English waiting word, the plan clause names review 16",
      "mười dòng của bảng blocker ở mục 11, kể từ dòng thứ hai, có 4 ô cho 5 cột" in cp and "foreground" not in cp and cp.count("13:47 ngày 17/12/2026") == 1
      and "review quản trị lần thứ 16 và lần rà 32 lần thứ tư mở ở đầu lượt" in hd and hd.count("commit phiếu `") == 6)
ms = row(led_lines, "| Milestone |")
''')
p.write_text(s, encoding="utf-8", newline="\n")
MARK.write_text("patch 3 applied\n", encoding="utf-8")
print("patch 3 applied to r123_spotcheck.py")

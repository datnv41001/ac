# r121m_patch3.py — run 121, main session, patch 3 of the records tools (applied once, marker file), after rehearsal 4.
#   r121_spotcheck.py — the spot check read the pre-lock rehearsal facts at the top level of the facts file; they live under
#                       "agents" (patch 1 put them there).
#   r121.py            — the junction of the sentence about the two repairs of the lab-only tests (wording).
#   r121_evidence.py   — the reason of the new floor named «số bỏ qua tăng 5» (skipped grows by 3, passed by 2); a parked agent
#                       with totals of the system notification was printed «không có tổng token»; the sentence about the rehearsal
#                       claimed four shapes and eight seeds; the pre-lock lab rehearsal logs become evidence copies.
#   r121_messages.py   — the commit message tells the rehearsal and the two repairs before the lock.
#   r121m_post.py      — the seeded spot-check results were written to spotcheck-120-seeded.txt (a name left from run 120).
# Every anchor must occur the stated number of times; nothing else changes.
import pathlib, sys

T = pathlib.Path(__file__).resolve().parent
MARK = T / "r121m-patch3.done"
if MARK.exists():
    print("marker present: nothing done")
    sys.exit(0)


def patch(name, pairs):
    path = T / name
    text = path.read_bytes().decode("utf-8")
    for old, new, n in pairs:
        got = text.count(old)
        assert got == n, (name, got, n, old[:70])
        text = text.replace(old, new)
    path.write_bytes(text.encode("utf-8"))
    print("patched", name, len(pairs))


patch("r121_spotcheck.py", [
    ('facts.get("pre_lock_rehearsal")', 'facts["agents"].get("pre_lock_rehearsal")', 2),
    ("facts['pre_lock_rehearsal']", "facts['agents']['pre_lock_rehearsal']", 2),
])
patch("r121.py", [
    ('REPAIRS_TEXT = (f"trên bản sao trước khóa, lần tập dượt nhánh lab đầu tiên cho {RP} đạt và {RF} lỗi ở hai phép thử chỉ lab; phiên chính sửa hai chỗ "',
     'REPAIRS_TEXT = (f"trước khóa, phiên chính tập dượt nhánh lab trên bản sao: lần đầu {RP} đạt và {RF} lỗi ở hai phép thử chỉ lab; phiên chính sửa hai chỗ "', 1),
])
patch("r121_evidence.py", [
    ("f\"sàn MỚI — số bỏ qua tăng {D['grow']} vì các phép thử mới chỉ chạy trên lab; head của dòng «Sàn test» chuyển sang cây `{TREE}` (sàn cũ `{D['old_head']}`: {D['old_floor'][0]}, {D['old_floor'][1]}, {D['old_floor'][2]}, {D['old_floor'][3]}).\")",
     "f\"sàn MỚI — thêm {D.get('floor_dpass', 0)} đạt và {D.get('floor_dskip', 0)} bỏ qua do các phép thử mới của phần hai trong commit hạng mục; head của dòng «Sàn test» chuyển sang cây `{TREE}` (sàn cũ `{D['old_head']}`: {D['old_floor'][0]}, {D['old_floor'][1]}, {D['old_floor'][2]}, {D['old_floor'][3]}).\")", 1),
    ("    copied.append(put(f\"mutate-sqlite-{suffix}-121.log\", source))\n",
     "    copied.append(put(f\"mutate-sqlite-{suffix}-121.log\", source))\n"
     "for source in sorted(SQLDIR.glob(\"AD-59g-*-rehearsal-*.log\")) if SQLDIR.exists() else []:  # the lab rehearsal before the lock (clone): the red before the repairs, the green after\n"
     "    suffix = source.name.replace(\"AD-59g-\", \"\").replace(\"-rehearsal\", \"\")\n"
     "    copied.append(put(f\"rehearsal-prelock-{suffix}-121.log\", source))\n", 1),
    ("lines = [\n"
     "    f\"Lượt {RUN} ({facts['label']}), hạng mục AD-59: phép thử và đột biến của phần hai",
     "SEEDFILE = E / f\"spotcheck-{RUN}-seeded.txt\"\n"
     "SEEDN = (sum(1 for l in text(SEEDFILE).splitlines() if l.startswith(\"seed \") and l.endswith(\" exit 0\")) if SEEDFILE.exists() else\n"
     "         sum(1 for p in (W / \"logs\").glob(\"AD-59g-spotcheck-seed-*.out\") if \" RED\" in text(p).strip().splitlines()[-1]))  # seeds proven red, never typed\n"
     "assert SEEDN >= 1, \"no seeded spot check was proven red\"\n"
     "WORD = {\"completed\": \"xong\", \"parked\": \"dừng lại theo yêu cầu của phiên chính\"}\n"
     "lines = [\n"
     "    f\"Lượt {RUN} ({facts['label']}), hạng mục AD-59: phép thử và đột biến của phần hai", 1),
    ("    f\"Chạy thử của sổ chốt trước khi lấy khóa: script do một tác tử ghi sổ viết trên bản sao; phiên chính đọc script đó từng dòng theo đúng thứ tự pha khóa (A, COMMIT, MUTATE, LAB, DEFAULT, C), vá và tập dượt trọn bốn hình dạng \"\n"
     "    f\"(«có commit hạng mục» và «không có commit hạng mục»; «bộ mặc định đã xong» và «đang chạy») trên bản sao tạm; kiểm fingerprint và ruff chạy thật trên bản sao; kiểm chéo đúng với tám lỗi gieo ở hình dạng đã diễn tập.\",\n",
     "    f\"Chạy thử của sổ chốt trước khi lấy khóa: script do một tác tử ghi sổ viết trên bản sao\"\n"
     "    + (f\" (dừng lại theo yêu cầu của phiên chính sau {facts['records_rehearsals']} lần tập dượt của nó)\" if facts.get(\"records_rehearsals\") else \"\")\n"
     "    + \"; phiên chính đọc từng script theo đúng thứ tự pha khóa (A, COMMIT, MUTATE, LAB, DEFAULT, C), vá rồi tự tập dượt trên bản sao tạm ở hai hình dạng \"\n"
     "    f\"(«bộ mặc định đã xong» và «đang chạy», cả hai có commit hạng mục — hình dạng của lượt này); kiểm fingerprint và ruff chạy thật trên bản sao; \"\n"
     "    f\"kiểm chéo đúng và bắt được {SEEDN} lỗi gieo (kết quả từng lỗi ở spotcheck-{RUN}-seeded.txt).\",\n", 1),
    ("(f\"{k} {v['totalTokens']}/{v['totalToolUseCount']}\" if v.get(\"status\") == \"completed\" else f\"{k} {v.get('status')} (không có tổng token)\")",
     "(f\"{k} ({WORD.get(v.get('status'), v.get('status'))}) {v['totalTokens']}/{v['totalToolUseCount']}\" if v.get(\"totalTokens\") else f\"{k} ({v.get('status')}; không có tổng token)\")", 1),
])
patch("r121_messages.py", [
    ("The tests and the mutation driver of part two were written by an agent on a scratch copy without a lab; the main session ran the lab arm and the driver under the lock. ",
     "The tests and the mutation driver of part two were written by an agent on a scratch copy without a lab; the main session rehearsed the lab arm on a scratch clone before the lock, repaired two lab-only tests of that agent there, then ran the lab arm and the driver under the lock. ", 1),
])
patch("r121m_post.py", [
    ('"spotcheck-120-seeded.txt"', '"spotcheck-121-seeded.txt"', 1),
    ("its six seeds", "its nine seeds", 1),
])
MARK.write_text("patch 3 applied: spotcheck key, repairs junction, evidence wording + pre-lock rehearsal copies, commit message sentence, post driver file name\n", encoding="utf-8")
print("patch 3 applied")

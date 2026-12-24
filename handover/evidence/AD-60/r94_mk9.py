from pathlib import Path
p = Path(r"C:/Users/PC/Documents/Codex/2026-11-23/o/outputs/AMC-STRATEGY-PROVENANCE-01/tmp/r94.py")
s = p.read_text(encoding="utf-8")
def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:80])
    s = s.replace(old, new)
rep('''else:
    LAB = verdict(f"{PREFIX}-lab-final.log")
''', '''else:
    LAB = verdict(f"{PREFIX}-lab-final.log")
lab_logs = [n for n in range(1, 60) if (W / "logs" / f"{PREFIX}-lab-{n}.log").exists()]
LAB_TRIES = c.fact(lab_tries=len(lab_logs))["lab_tries"]
LAB_FAILED = c.fact(lab_failed=sum(1 for n in lab_logs if " failed" in (W / "logs" / f"{PREFIX}-lab-{n}.log").read_text(encoding="utf-8", errors="replace")))["lab_failed"]
''')
rep('Bốn lần chạy lab sửa phép thử chứ không sửa sản phẩm: đối chứng ghi nhiều câu thô rời nhau trong khi mỗi câu thô bị hoàn nguyên, và đối chứng nêu bản đã có `within_scope`.',
    '{LAB_FAILED} trong {LAB_TRIES} lần chạy lab đỏ vì phép thử, không vì sản phẩm: đối chứng ghi nhiều câu thô rời nhau trong khi mỗi câu thô bị hoàn nguyên; đối chứng nêu bản đã có `within_scope`; trạng thái cần có chưa đặt bằng API.')
rep('Bốn lần chạy lab của lượt {RUN} trả giá cho điều này.', '{LAB_FAILED} lần chạy lab của lượt {RUN} trả giá cho điều này.')
p.write_text(s, encoding="utf-8")
compile(s, "r94.py", "exec")
print("mk9 ok")

"""Run 131 (main session, post-release): second repairs after the first rehearsal of the two tools on a temporary W with the real
facts and logs (tmp/r131m-ev-w-1):
  tmp/r131_evidence.py — (a) seconds printed «26.95 s» (a float of the facts) next to «76,16 s» (a string): one format, two
      decimals and a decimal comma; (b) the stopped agent's sentence lacked its request counts although the application log has
      them (started / completed / failed); (c) «Nhả khóa: nhả khóa lúc …»; (d) three different file counts in one run (labels
      «33 record copies» counted the three kept files as copies; the summary said «31 tệp kể cả tệp này» without counting the
      summary, the tools list and the hashes): one list, counted once, asserted at the end; (e) the main session's own token scan
      (token-scan-131.txt) is named with its result.
  tmp/r131m_usage_evidence.py — the stopped agent's started requests as their own key; the «subagents together» line says which
      agents' request counts are known (the per-request files of the others were rotated away or partial).
Usage: r131m_fix_post2.py <tmp dir>"""
import ast
import sys
from pathlib import Path

T = Path(sys.argv[1])


def patch(name, edits):
    path = T / name
    t = path.read_text(encoding="utf-8")
    for n, (old, new) in enumerate(edits, 1):
        assert t.count(old) == 1, (name, n, t.count(old), old[:80])
        t = t.replace(old, new)
    ast.parse(t)
    path.write_text(t, encoding="utf-8", newline="\n")
    print(f"{name} repaired: {len(edits)} edits; {len(t.splitlines())} lines")


patch("r131_evidence.py", [
    ('''def seconds(hhmmss):
    h, m, s = (int(x) for x in hhmmss.split(":"))
    return h * 3600 + m * 60 + s
''',
     '''def seconds(hhmmss):
    h, m, s = (int(x) for x in hhmmss.split(":"))
    return h * 3600 + m * 60 + s


def sec(value):  # seconds as the ledger writes them: two decimals and a decimal comma, whether the facts hold a float or a string
    return f"{float(str(value).replace(',', '.')):.2f}".replace(".", ",")
'''),
    ("({T_['sqlite_seconds']} s)", "({sec(T_['sqlite_seconds'])} s)"),
    ("({T_['lab_seconds']} s)", "({sec(T_['lab_seconds'])} s)"),
    ("({facts['item']['default_seconds']} s)", "({sec(facts['item']['default_seconds'])} s)"),
    ('''    calls = UKV.get(tag + "_REQUESTS")
    return f"{UKV[tag + '_TOKENS']} token" + (f", {calls} lần gọi mô hình" if calls''',
     '''    if UKV.get(tag + "_STATUS") == "failed":  # a stopped agent: the requests it started are known from the application log
        return (f"{UKV[tag + '_TOKENS']} token (bộ đếm lũy kế của ứng dụng tại yêu cầu hoàn tất cuối), {UKV[tag + '_REQUESTS_STARTED']} yêu cầu mô hình bắt đầu "
                f"({UKV[tag + '_REQUESTS_COMPLETED']} hoàn tất, {UKV[tag + '_REQUESTS_FAILED']} lỗi)")
    calls = UKV.get(tag + "_REQUESTS")
    return f"{UKV[tag + '_TOKENS']} token" + (f", {calls} lần gọi mô hình" if calls'''),
    ('''NOW_HEAD = git("rev-parse", "--short", "HEAD").strip()  # the head at the evidence step = the records commit
''',
     '''N_COPIES = len([x for x in copied if not x.startswith(("skip", "kept"))])  # the files copied into the evidence before the labels
SCAN = E / f"token-scan-{RUN}.txt"  # the main session's own token scan of the whole W (tmp/r52_token_scan.py), run before this tool
SCAN_OK = SCAN.exists() and SCAN.read_text(encoding="utf-8").rstrip().endswith("SCAN clean")
NOW_HEAD = git("rev-parse", "--short", "HEAD").strip()  # the head at the evidence step = the records commit
'''),
    ('''f"SHAPE={facts['shape']}", f"FILES={len(copied) - len([x for x in copied if x.startswith('skip')])} record copies"]''',
     '''f"SHAPE={facts['shape']}", f"COPIES={N_COPIES} (files copied into the evidence before the labels)"]'''),
    ('''    (f"Nhả khóa: {rel.group(0)} (giữ {HOLD} giây)" if rel else "Nhả khóa: chưa chạy ở bản thử (bước sau khi phát hành)"),''',
     '''    (f"{rel.group(0)[0].upper()}{rel.group(0)[1:]} (giữ {HOLD} giây = {HOLD // 60} phút {HOLD % 60} giây)" if rel else "Nhả khóa: chưa chạy ở bản thử (bước sau khi phát hành)"),'''),
    ('''    f"Bằng chứng chép vào evidence/AD-61 với số lượt {RUN}: {len([x for x in copied if not x.startswith(('skip', 'kept'))])} tệp kể cả tệp này "
    f"(tệp chứa token không chép; quét token đọc {scanned} tệp của toàn W, mọi tệp tên chứa run-begin bị bỏ qua và không đọc); kiểm chéo {RUN}: chạy bằng r131_spotcheck.py (kết quả ở spotcheck-131.txt).",
''',
     '''    f"Bằng chứng chép vào evidence/AD-61 với số lượt {RUN}: {N_COPIES} bản chép cùng bốn tệp công cụ này ghi (labels, tệp tóm tắt này, danh bạ công cụ, danh bạ bằng chứng) "
    f"(tệp chứa token không chép; quét token riêng của phiên chính bằng r52_token_scan.py: token-scan-{RUN}.txt «{'SCAN clean' if SCAN_OK else 'CHƯA có kết quả sạch'}»; "
    f"quét riêng trong công cụ này đọc {scanned} tệp của toàn W, mọi tệp tên chứa run-begin bị bỏ qua và không đọc); kiểm chéo {RUN}: chạy bằng r131_spotcheck.py (kết quả ở spotcheck-{RUN}.txt và spotcheck-{RUN}-seeded.txt).",
'''),
    ('''print(f"evidence of run {RUN}: {len([x for x in copied if not x.startswith(('skip', 'kept'))])} files incl.''',
     '''assert len([x for x in copied if not x.startswith(("skip", "kept"))]) == N_COPIES + 4, "the files this tool wrote are not the four it announces besides the copies"
print(f"evidence of run {RUN}: {len([x for x in copied if not x.startswith(('skip', 'kept'))])} files incl.'''),
])
patch("r131m_usage_evidence.py", [
    ('''                   f"{tag}_REQUESTS_COMPLETED={s['requests_completed']}", f"{tag}_REQUESTS_FAILED={s['requests_failed']}"]''',
     '''                   f"{tag}_REQUESTS_STARTED={s['requests']}", f"{tag}_REQUESTS_COMPLETED={s['requests_completed']}", f"{tag}_REQUESTS_FAILED={s['requests_failed']}"]'''),
    ('''words += [f"Subagents together: {SUB} tokens, {REQ} model requests, {TOOLS} tool uses.",''',
     '''KNOWN = [role for role, sessions in out.items() for s in sessions if s["per_request"] or s.get("status") == "failed"]
words += [f"Subagents together: {SUB} tokens, {REQ} model requests (a request count is known only for: {', '.join(KNOWN) or 'no agent'} — the per-request "
          f"files of the others were rotated away or held only part of their requests), {TOOLS} tool uses.",'''),
])

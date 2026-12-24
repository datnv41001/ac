"""Run 131 (main session, post-release): repair of the records agent's tmp/r131_evidence.py — read in full for the first time after
the release (the agent stopped before it could rehearse it). Measured against the real workspace:
  E1  a failed secret scan printed the MATCHED TEXT (a real secret would reach a log through the assertion) -> path and offset only;
  E2  labels: HEAD was filled with facts['head'] = the ITEM commit although HEAD is the records commit -> HEAD from Git, the
      parent chain asserted (HEAD^ = item commit, HEAD^^ = parent of the facts), RECORDS_COMMIT added;
  E3  the previous floor «(798/521/43)», «0 lỗi» and «/3» were typed -> read from the facts (floor.old, collected - passed - skipped,
      mutations.controls_total);
  E4  the agents sentence took a MID-RUN snapshot of the per-request files (tests 3.8M/32 requests; records «55.7M tokens, 140
      requests» without saying the agent STOPPED) -> every number from agents-usage-131.txt (written before by tmp/r131m_usage.sh
      from the application's records), the stopped agent named with its status and time;
  E5  «ba tệp» / «ba dòng ma trận» / «lượt 130» / «139» / «163» typed -> from the facts and RUN; the item commit is asserted to hold
      exactly the three test files; «ruff đạt» read from the ruff log.
  The reader sentence (two end labels of the run-128 measurement, the 1755-minute sentence, the checkpoint sentence) was checked
  by command on the committed ledger and archive (tmp/r131m_probe_e3.py): all three true — kept.
Usage: r131m_fix_evidence.py <tmp dir>"""
import ast
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "r131_evidence.py"
t = path.read_text(encoding="utf-8")
EDITS = [
    ('''        frag = data[max(0, m.start() - 30):m.end() + 10].replace("\\n", " ")
        hits.append(f"{path.relative_to(W)}: …{frag}…")
''',
     '''        hits.append(f"{path.relative_to(W)}: a secret-like pattern hits at char {m.start()} of {path.name}")  # the matched text is never printed
'''),
    ('''labels = [f"RUN={RUN}", f"LABEL={LB}", f"ITEM={ITEM}", f"HEAD={facts['head']}", f"PARENT={facts['prev']}",
''',
     '''NOW_HEAD = git("rev-parse", "--short", "HEAD").strip()  # the head at the evidence step = the records commit
if HI:  # the facts were measured before the records write: facts['head'] is the ITEM commit, facts['prev'] the commit before it
    assert git("rev-parse", "--short", "HEAD^").strip() == facts["head"], "the parent of HEAD is not the item commit of the facts"
    assert git("rev-parse", "--short", "HEAD^^").strip() == facts["prev"], "the grand-parent of HEAD is not the parent of the facts"
    assert sorted(p for p in git("show", "--pretty=format:", "--name-only", facts["head"]).split("\\n") if p.strip()) == sorted(facts["files_item"]), "the item commit does not hold exactly the files of the facts"
else:
    assert git("rev-parse", "--short", "HEAD^").strip() == facts["prev"] == facts["head"], "the records commit does not sit on the parent of the facts"
labels = [f"RUN={RUN}", f"LABEL={LB}", f"ITEM={ITEM}", f"HEAD={NOW_HEAD}", f"PARENT={facts['prev']}",
'''),
    ('''f"CONTROLS={facts['item']['mutations']['controls_green']}/3"]''',
     '''f"CONTROLS={facts['item']['mutations']['controls_green']}/{facts['item']['mutations']['controls_total']}", f"RECORDS_COMMIT={NOW_HEAD}"]'''),
    ('''    D, MU, T_ = facts["item"]["floor"], facts["item"]["mutations"], facts["item"]
    SUITE = (f"Bộ mặc định (SQLite, AMC_TEST_PG bỏ đặt) trên cây sạch `{facts['head']}` (sàn MỚI): {D['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, "
             f"0 lỗi, {D['subtests']} subtest đạt ({facts['item'].get('default_seconds', '-')} s); so với sàn trước (798/521/43): thêm {D['delta_passed']} đạt và {D['delta_skipped']} bỏ qua, "
             f"đều do các phép thử mới của phần một — lý do ở trường 11 của phiếu AD-61 và ở dòng «Sàn test».")
''',
     '''    D, MU, T_, OLD = facts["item"]["floor"], facts["item"]["mutations"], facts["item"], facts["item"]["floor"]["old"]
    SUITE = (f"Bộ mặc định (SQLite, AMC_TEST_PG bỏ đặt) trên cây sạch `{facts['head']}` (sàn MỚI): {D['collected']} thu thập, {D['passed']} đạt, {D['skipped']} bỏ qua, "
             f"{D['collected'] - D['passed'] - D['skipped']} lỗi, {D['subtests']} subtest đạt ({facts['item']['default_seconds']} s); so với sàn trước ({OLD[1]}/{OLD[2]}/{OLD[3]} trên `{D['old_head']}`): "
             f"thêm {D['delta_passed']} đạt và {D['delta_skipped']} bỏ qua, đều do các phép thử mới của phần một — lý do ở trường 11 của phiếu AD-61 và ở dòng «Sàn test».")
'''),
    ('''lines = [
    f"Lượt {RUN} ({LB}), hạng mục AD-61: review quản trị lần thứ 16 và lần rà 32 lần thứ tư ở đầu lượt (hai bộ đếm đặt lại, lần thứ 17 mở ở lượt 139 và lần rà 32 kế ở lượt 163), "
    + ("phần một của AD-61 có phép thử (ba tệp, đúng cây của commit chuẩn ở bản sao mã; không fingerprint mới — phép thử nằm ngoài phạm vi, KHÔNG migrate), ba dòng ma trận kèm lượt và commit. " if HI
''',
     '''# ---- the agents' usage: every number from the usage evidence of this run (written BEFORE this tool by tmp/r131m_usage.sh from the application's records)
USAGE = E / f"agents-usage-{RUN}.txt"
assert USAGE.exists(), f"{USAGE.name} is not written yet: tmp/r131m_usage.sh runs before the evidence tool"
UKV = dict(line.split("=", 1) for line in USAGE.read_text(encoding="utf-8").split("\\n\\n")[0].split("\\n") if "=" in line)
assert {"READER_TOKENS", "READER_TOOL_USES", "TESTS_TOKENS", "REVIEW_TOKENS", "RECORDS_TOKENS", "RECORDS_STATUS"} <= set(UKV), sorted(UKV)[:6]


def used(role):
    tag = role.upper()
    calls = UKV.get(tag + "_REQUESTS")
    return f"{UKV[tag + '_TOKENS']} token" + (f", {calls} lần gọi mô hình" if calls and calls != "None" else ", không còn số lần gọi mô hình (ứng dụng chỉ giữ các tệp theo yêu cầu mới nhất)")


RECORDS = (f"Tác tử công cụ bản ghi DỪNG giữa chừng: trạng thái «{UKV['RECORDS_STATUS']}» lúc {UKV['RECORDS_ENDED_LOCAL']} giờ máy vì «{UKV['RECORDS_ERROR']}» (hết hạn mức dùng của nhà cung cấp mô hình), "
           f"không có báo cáo cuối; phiên chính đọc trọn công cụ nó để lại, vá và tập dượt lại trên bản sao rồi tự chạy phần ghi sổ và kiểm chéo." if UKV["RECORDS_STATUS"] != "completed" else "")
AGENTS_LINE = (f"Agents của lượt ({USAGE.name}, số đo từ bản ghi của ứng dụng bởi tmp/r131m_usage_evidence.py): reader {used('reader')}, {UKV['READER_TOOL_USES']} lần dùng công cụ; "
               + "; ".join(f"{role} {used(role)}" for role in ("tests", "review", "records")) + ". " + RECORDS).strip()
FILES = facts["files_item"]
assert len(FILES) == 3 and all(p.startswith("tests/") for p in FILES), FILES
RUFF = "All checks passed!" in text(W / "logs" / f"{LB}-ruff.log")
lines = [
    f"Lượt {RUN} ({LB}), hạng mục AD-61: review quản trị lần thứ 16 và lần rà 32 lần thứ tư ở đầu lượt (hai bộ đếm đặt lại, lần thứ 17 mở ở lượt {RUN + 8} và lần rà 32 kế ở lượt {RUN + 32}), "
    + (f"phần một của AD-61 có phép thử ({len(FILES)} tệp phép thử, không mã sản phẩm; không fingerprint mới — phép thử nằm ngoài phạm vi, KHÔNG migrate), {facts['item']['matrix_rows']} dòng ma trận kèm lượt và commit. " if HI
'''),
    ('''(ba tệp phép thử; cha là ghi sổ của lượt 130 ở {facts['prev']}). " if HI''',
     '''({len(FILES)} tệp phép thử; cha là ghi sổ của lượt {RUN - 1} ở {facts['prev']}). " if HI'''),
    ('''PostgreSQL lab {T_['lab'][0]} đạt ({T_['lab_seconds']} s); ruff đạt. " if HI''',
     '''PostgreSQL lab {T_['lab'][0]} đạt ({T_['lab_seconds']} s); ruff {'đạt' if RUFF else 'KHÔNG có dòng «All checks passed!»'}. " if HI'''),
    ('''(báo cáo agent-131-read.txt; {facts['reader']['tokens']} token, {facts['reader']['tools']} lần dùng công cụ, không có per_request nên không có số lần gọi mô hình); "''',
     '''(báo cáo agent-131-read.txt; {used('reader')}, {UKV['READER_TOOL_USES']} lần dùng công cụ); "'''),
    ('''    f"Agents của lượt (r131m-usage-agents.json): reader {facts['reader']['tokens']}/{facts['reader']['tools']}; "
    + ", ".join(f"{role} {facts['agents'][role]['tokens']} token, {facts['agents'][role]['requests']} lần gọi mô hình" for role in ("tests", "review", "records")) + ".",
''',
     '''    AGENTS_LINE,
'''),
]
for n, (old, new) in enumerate(EDITS, 1):
    assert t.count(old) == 1, (n, t.count(old), old[:90])
    t = t.replace(old, new)
ast.parse(t)
path.write_text(t, encoding="utf-8", newline="\n")
print(f"r131_evidence.py repaired: {len(EDITS)} edits; {len(t.splitlines())} lines")

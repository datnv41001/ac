"""Run 101: the journey file of the execution panel gets its shared helpers as one module-level function and a second journey
(the drafts of part two). The helpers are MOVED by line number and de-indented, not retyped; every substitution is counted.
Usage: r101_patch_test.py <tests/browser_influence_execution.py> <file with the second journey>"""
import sys
from pathlib import Path

path, extra = Path(sys.argv[1]), Path(sys.argv[2])
text = path.read_bytes().decode("utf-8")
assert chr(13) not in text, "the file is expected to hold LF on disk"
lines = text.split("\n")
FIRST, LAST, AFTER = 58, 140, 142  # 1-based: the first helper, the last helper line, the first step of the journey
assert lines[FIRST - 1] == "            def open_desk(actor):", lines[FIRST - 1]
assert lines[LAST - 1] == '                        form.get_by_label(label).fill(values[field])', lines[LAST - 1]
assert lines[LAST] == "" and lines[AFTER - 1].startswith("            # 1. A staff member opens the execution panel"), (lines[LAST], lines[AFTER - 1][:60])
helpers = lines[FIRST - 1:LAST]


def sub(source, old, new):
    assert source.count(old) == 1, (source.count(old), old)
    return source.replace(old, new)


helpers = [line[8:] if line.strip() else line for line in helpers]
helpers_text = "\n".join(helpers)
helpers_text = sub(helpers_text, "filter(has_text=TITLE)", "filter(has_text=title)")
helpers_text = sub(helpers_text, 'origin + "/?workspace=" + owner["tenant"] + "#/influence"', 'origin + "/?workspace=" + tenant + "#/influence"')
helpers_text = sub(helpers_text, '''selector = '#influence-list .influence-prospect[data-id="' + block.get_attribute("data-id") + '"]\'''',
                   '''selector = '#influence-list article[data-id="' + block.get_attribute("data-id") + '"]\'''')
Q = chr(34)
TOOLS = ('def tools(browser, problems, out, readings, title, tenant):\n'
         f'    {Q}{Q}{Q}What both journeys of the execution panel use: a page signed in as one actor, the card of the brief and its panel, the audit of a\n'
         '    block at three sizes in light and dark, and the small steps done from the keyboard.\n'
         '    ' + Q * 3 + '\n'
         + helpers_text + "\n"
         '    return SimpleNamespace(open_desk=open_desk, card_of=card_of, panel=panel, named=named, open_panel=open_panel, settled=settled, sideways=sideways,\n'
         '                         audit=audit, confirm=confirm, fill=fill)\n')
CALL = ['            journey = tools(browser, problems, out, readings, TITLE, owner["tenant"])',
        '            open_desk, card_of, panel, named, open_panel, settled, sideways, audit, confirm, fill = (',
        '                journey.open_desk, journey.card_of, journey.panel, journey.named, journey.open_panel, journey.settled, journey.sideways, journey.audit,\n'
        '                journey.confirm, journey.fill)']
marker = '@pytest.mark.parametrize("api", ["sqlite"], indirect=True)\ndef test_staff_research_prospects_and_the_client_decides'
# The helpers leave the journey first (line numbers of the untouched file), then the shared function goes in above the journey.
assert lines[FIRST - 1] == "            def open_desk(actor):", lines[FIRST - 1]
assert lines[LAST - 1] == '                        form.get_by_label(label).fill(values[field])', lines[LAST - 1]
lines = lines[:FIRST - 1] + CALL + lines[LAST:]
text = "\n".join(lines)
assert text.count(marker) == 1
text = text.replace(marker, TOOLS + "\n\n" + marker, 1)
text = sub(text, '            expect(card.locator(".influence-run > summary")).to_have_text("Pha thực thi · Ứng viên")\n',
           '            expect(card.locator(".influence-run > summary")).to_have_text("Pha thực thi")\n'
           '            expect(card.locator(".influence-part > h3")).to_have_text(["Ứng viên", "Bản thảo"])\n')
text = sub(text, "import os\nfrom pathlib import Path\n", "import os\nimport re\nfrom pathlib import Path\n")
text = sub(text, "from time import monotonic\n", "from time import monotonic\nfrom types import SimpleNamespace\n")
text = sub(text, 'REASON = "Phí cao hơn ngân sách đã duyệt của khách"\n',
           'REASON = "Phí cao hơn ngân sách đã duyệt của khách"\n'
           'DRAFT_BRIEF = "Autumn serum launch, outreach to creators"\n'
           'DRAFT_TITLE = "Thư ngỏ tới người tạo nội dung"\n'
           '# One draft says a quote and a figure the approved wording does not hold; the other repeats none.\n'
           'OUTSIDE = "Chúng tôi muốn cộng tác vì «sản phẩm bán chạy nhất thị trường» và 37% khách hàng quay lại."\n'
           'WITHIN = "Chúng tôi muốn cộng tác vì người tạo nội dung có thể cho thấy lọ serum trong ba khung hình."\n')
text = sub(text, "the contact no form to add a prospect. A prospect card is checked at 1440 px, 820 px and 390 px, light and dark.\"\"\"\n",
           "the contact no form to add a prospect. A prospect card is checked at 1440 px, 820 px and 390 px, light and dark.\n\n"
           "Second journey, drafts: a staff member adds a draft, the rule-based check names the quote and the figure the approved wording does\n"
           "not hold, a new revision made from the digest read makes the earlier check stop counting, the mark «đã kiểm» is offered only when\n"
           "the current revision is within scope and stops counting when the revision changes, a revision sent from a digest that moved on is\n"
           "refused and the draft read again. The client contact reads the draft and the result of its check and is offered no form.\n"
           "The helpers of both journeys are one function.\"\"\"\n")
text = text.rstrip("\n") + "\n" + extra.read_text(encoding="utf-8").replace("\r\n", "\n")
compile(text, str(path), "exec")
path.write_bytes(text.encode("utf-8"))
print("patched:", len(text.split("\n")), "lines; LF kept")

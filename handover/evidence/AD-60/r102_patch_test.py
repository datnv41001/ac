"""Run 102: the journey file of the execution panel gets a third journey (the agreement lines of part three) and its two assertions
about the blocks of the panel name the third block. Every substitution is counted.
Usage: r102_patch_test.py <tests/browser_influence_execution.py> <file with the third journey>"""
import sys
from pathlib import Path

path, extra = Path(sys.argv[1]), Path(sys.argv[2])
text = path.read_bytes().decode("utf-8")
assert chr(13) not in text


def sub(old, new, count=1):
    global text
    assert text.count(old) == count, (text.count(old), old[:70])
    text = text.replace(old, new)


sub('to_have_text(["Ứng viên", "Bản thảo"])', 'to_have_text(["Ứng viên", "Bản thảo", "Hồ sơ thỏa thuận"])', 2)
sub('WITHIN = "Chúng tôi muốn cộng tác vì người tạo nội dung có thể cho thấy lọ serum trong ba khung hình."\n',
    'WITHIN = "Chúng tôi muốn cộng tác vì người tạo nội dung có thể cho thấy lọ serum trong ba khung hình."\n'
    'LINE_BRIEF = "Autumn serum launch, agreement lines"\n'
    '# An agreement line names the consent form and the digest of the copy the client was shown, and a fee written in digits.\n'
    'FORM = "Consent to use the creator\'s video in paid media"\n'
    'DIGEST = "ab" * 32\n'
    'FEE, FEE2, FEE3 = "20000000", "18000000", "15000000"\n'
    'UNIT = "một bài đăng"\n')
sub("The helpers of both journeys are one function.\"\"\"\n",
    "The helpers of both journeys are one function.\n\n"
    "Third journey, agreement lines: a staff member adds a line on a prospect from the page and makes new revisions from the digest read; the\n"
    "client contact approves by the revision and digest shown next to the line, an approval of a revision that moved on is refused and the line\n"
    "read again; staff send the contract out and record it signed only after the client approved the current revision; a signed line takes no\n"
    "new revision and offers no button.\n\n"
    "The helpers of the journeys are one function.\"\"\"\n")
text = text.rstrip("\n") + "\n" + extra.read_text(encoding="utf-8").replace("\r\n", "\n")
compile(text, str(path), "exec")
path.write_bytes(text.encode("utf-8"))
print("patched:", len(text.split("\n")), "lines; LF kept")

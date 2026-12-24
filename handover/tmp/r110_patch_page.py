"""Run 110: draw the withdraw part on the card of a declared outcome of the influence page (button «Rút lại», reason field, the
version the page shows), show a withdrawn outcome as «Đã rút lại» with its reason, and say so under the form of declaration.
Each replacement must hit exactly once. Usage: r110_patch_page.py <repo>"""
import subprocess
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "app" / "static" / "influence-desk.js"
raw = path.read_bytes()
eol = "\r\n" if b"\r\n" in raw else "\n"
text = raw.decode("utf-8").replace("\r\n", "\n")
EDITS = [
    ("     when they are read. A declared outcome takes no change on this page yet: withdrawing one comes with the next version of the line. */\n",
     "     when they are read. A declared outcome that was recorded wrong is withdrawn by staff with a reason (then declared again);\n"
     "     a reconciled or a withdrawn outcome takes no change. */\n"),
    ("    node(parent,'p','Nguồn số liệu không được cũ hơn ngày đăng. Một kết quả đã ghi chưa rút lại được ở phiên bản này của trang.','influence-draft-meta');\n",
     "    node(parent,'p','Nguồn số liệu không được cũ hơn ngày đăng. Một kết quả đã khai sai thì rút lại rồi ghi kết quả mới; kết quả đã đối soát không rút lại được.','influence-draft-meta');\n"),
    ("    const head=node(block,'h5',about+' · '+(o.status==='reconciled' ? 'Đã đối soát' : 'Đã khai, chưa đối soát'));head.tabIndex=-1;\n",
     "    const head=node(block,'h5',about+' · '+(o.status==='reconciled' ? 'Đã đối soát' : o.status==='withdrawn' ? 'Đã rút lại' : 'Đã khai, chưa đối soát'));head.tabIndex=-1;\n"),
    ("    if(o.status==='reconciled')node(block,'p','Đối soát lúc '+when(o.reconciled_at)+' bởi '+who(o.reconciled_by)+' · Mã biên lai: '+o.receipt_digest,'influence-draft-digest');\n",
     "    if(o.status==='reconciled')node(block,'p','Đối soát lúc '+when(o.reconciled_at)+' bởi '+who(o.reconciled_by)+' · Mã biên lai: '+o.receipt_digest,'influence-draft-digest');\n"
     "    if(o.status==='withdrawn')node(block,'p','Rút lại lúc '+when(o.withdrawn_at)+' bởi '+who(o.withdrawn_by)+' · Lý do: '+o.withdraw_reason,'influence-outcome-withdrawn');\n"),
    ("        await sendRun(brief,o,save,()=>api(place+'/receipt','PUT',{receipt_digest:code.value.trim().toLowerCase(),expected_version:o.version}),'Đã đối soát kết quả đo: '+about);\n"
     "      };\n"
     "    }\n"
     "  }\n",
     "        await sendRun(brief,o,save,()=>api(place+'/receipt','PUT',{receipt_digest:code.value.trim().toLowerCase(),expected_version:o.version}),'Đã đối soát kết quả đo: '+about);\n"
     "      };\n"
     "      /* A declared outcome recorded wrong is never edited: staff withdraw it with a reason, from the version the page read, and\n"
     "         declare the outcome again. A reconciled or a withdrawn outcome offers nothing here. */\n"
     "      const undo=node(actions,'details',null,'influence-outcome-withdraw');\n"
     "      node(undo,'summary','Rút lại kết quả đo');\n"
     "      const take=node(undo,'form',null,'influence-withdraw');\n"
     "      const reason=input(take,'Lý do rút lại','textarea');reason.maxLength=240;\n"
     "      const pull=node(take,'button','Rút lại');pull.type='submit';\n"
     "      take.onsubmit=async event=>{\n"
     "        event.preventDefault();\n"
     "        if(!take.reportValidity())return;\n"
     "        await sendRun(brief,o,pull,()=>api(place+'/withdraw','PUT',{reason:reason.value.trim(),expected_version:o.version}),'Đã rút lại kết quả đo: '+about);\n"
     "      };\n"
     "    }\n"
     "  }\n"),
]
for old, new in EDITS:
    assert text.count(old) == 1, (text.count(old), old[:80])
    text = text.replace(old, new)
path.write_bytes(text.replace("\n", eol).encode("utf-8"))
check = subprocess.run(["node", "--check", str(path)], capture_output=True, text=True)
print("patched", len(EDITS), "places | node --check exit", check.returncode, check.stderr[-300:])

"""Run 56: add the handles the Landing-form test needs and append that test to tests/test_storyboard_distribution.py, keeping the
file's CRLF. Usage: r56_apply.py <test file> <snippet file>"""
import sys
from pathlib import Path

path, snippet = Path(sys.argv[1]), Path(sys.argv[2]).read_text(encoding="utf-8").replace("\r\n", "\n")
raw = path.read_bytes()
assert raw.count(b"\r\n") == raw.count(b"\n"), "the test file is expected to hold CRLF only"
text = raw.decode("utf-8").replace("\r\n", "\n")
OLD_HANDLES = '        handles |= {"base": base, "owner": owner, "qa": qa, "rid": rid, "trace_url": trace_url, "current": current, "dist": dist, "form": form,\n'
NEW_HANDLES = ('        handles |= {"base": base, "owner": owner, "qa": qa, "rid": rid, "trace_url": trace_url, "current": current, "dist": dist, "form": form, "visit": visit,\n'
               '                    "campaign": campaign, "measurement_plan_id": signed_plan["id"], "case": case, "args": args,\n')
assert text.count(OLD_HANDLES) == 1, text.count(OLD_HANDLES)
text = text.replace(OLD_HANDLES, NEW_HANDLES)
NAME = "def test_landing_form_names_only_a_visit_of_this_visitor("
assert NAME in snippet and NAME not in text
assert snippet.startswith("\n\n@PG\n") and text.endswith("\n") and not text.endswith("\n\n")
compile(snippet, "snippet", "exec")
path.write_bytes((text + snippet).replace("\n", "\r\n").encode("utf-8"))
print("applied: handles extended | test appended | lines", (text + snippet).count("\n"))

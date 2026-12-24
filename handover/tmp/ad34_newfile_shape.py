"""Shape of a not-yet-committed doc, with the same rule as doc_shape_check.py. Usage: ad34_newfile_shape.py <file>"""
import re, sys
PLACEHOLDER = re.compile(r"\{[A-Za-z_][A-Za-z_0-9]*(\[[^\]]*\])?(:[^}]*)?\}")
now = open(sys.argv[1], newline="").read()
rows = [line for line in now.split("\n") if line.startswith("|")]
print({"rows": len(rows), "unterminated": sum(line.rstrip("\r").rstrip().endswith("|") is False for line in rows), "cr": now.count("\r"),
       "newlines": now.count("\n"), "placeholders": len(PLACEHOLDER.findall(now)), "ends_with_newline": now.endswith("\n"),
       "trailing_space_lines": sum(1 for line in now.split("\n") if line.rstrip("\r") != line.rstrip("\r").rstrip()), "tabs": now.count("\t")})

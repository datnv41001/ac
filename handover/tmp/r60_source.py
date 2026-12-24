"""Run 60 helper, read only: print the source of one function with visible whitespace, and count the spec's old text.
Usage: r60_source.py <module> <name> <class or -> <spec.json> [line number to show around]"""
import importlib
import inspect
import json
import sys
import textwrap

module = importlib.import_module(sys.argv[1])
target = getattr(module, sys.argv[2]) if sys.argv[3] == "-" else getattr(getattr(module, sys.argv[3]), sys.argv[2])
source = textwrap.dedent(inspect.getsource(target))
spec = json.loads(open(sys.argv[4], encoding="utf-8").read())["target"]
if len(sys.argv) > 5:
    at = int(sys.argv[5])
    for number, line in enumerate(source.split("\n"), start=1):
        if at - 4 <= number <= at + 2:
            print(f"{number:3d} {line}")
else:
    print("source chars", len(source), "| lines", source.count("\n"), "| CR", source.count("\r"))
    for line in source.split("\n"):
        if "self.role" in line:
            print(repr(line))
    print("old count", source.count(spec["old"]))

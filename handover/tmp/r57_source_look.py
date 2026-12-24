"""Read-only: print how the role call looks inside the source FastAPI uses for review_asset. Usage: r57_source_look.py (from the repo)"""
import inspect
import sys

from app import c3_studio_routes

source = inspect.getsource(c3_studio_routes.review_asset)
for number, line in enumerate(source.split("\n")[:6], 1):
    print(number, ascii(line)[:200])

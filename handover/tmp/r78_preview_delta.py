"""Run 78: the sentences of the third dry-run preview that differ from the second (the fixes made after reading the preview),
for reading before the real write.
Usage: r78_preview_delta.py <second review copy> <third review copy> <out>"""
import sys
from pathlib import Path


def sentences(path):
    return [part.strip() for line in Path(path).read_text(encoding="utf-8").split("\n") for part in line.split(". ") if part.strip()]


old, new = sentences(sys.argv[1]), sentences(sys.argv[2])
changed = [part for part in new if part not in old]
gone = [part for part in old if part not in new]
Path(sys.argv[3]).write_text("### CHANGED OR NEW SENTENCES OF THE THIRD PREVIEW\n" + "\n".join(changed) + "\n\n### SENTENCES OF THE SECOND PREVIEW THAT ARE GONE (" + str(len(gone)) + ")\n" + "\n".join(gone) + "\n", encoding="utf-8")
print(f"{len(changed)} changed or new sentences, {len(gone)} gone")

"""Run 131 (main session, post-release): fourth repair of tmp/r131_evidence.py after its FIRST REAL run (17:41 -> 18:46, 65 minutes):
the tool's own secret scan read the whole workspace (718 000 files) and stopped — before any copy — on hits in WEEK-OLD lab logs
of another run: 15 per-test PostgreSQL DSNs of the lab fixtures in logs/AD-05-*.log of 12/12/2026 (tmp/r131m_probe_hits.py: paths,
offsets and categories only; 0 hits in files of run 131). The main session's token scan of the whole W is clean.
The scan of the evidence tool now reads what the tool is responsible for — every file of the logs folder, every file it copies,
every file already in the evidence folder. A secret-like text in a file OF THIS RUN (modified since the lock began) still stops
the tool; in an older file it is written to secret-scan-old-findings-131.txt (path, offset, category) for the owner, and the tool
goes on. The matched text is never printed.
Usage: r131m_fix_evidence2.py <tmp dir>"""
import ast
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "r131_evidence.py"
t = path.read_text(encoding="utf-8")
EDITS = [
    (r'''# ---- the token scan over the whole W (every file whose name does not contain run-begin; skip binaries by try/except)
SECRET_RE = re.compile(r"token[=:\s\"']+([0-9a-f]{16,})|postgres(ql)?://[^\s:`]+:[^\s@`]+@|password\s*=\s*\S+|sk-[A-Za-z0-9]{20,}|HF_[A-Za-z0-9]{20,}")
scanned, hits = 0, []
for path in sorted(W.rglob("*")):
    if not path.is_file() or "run-begin" in path.name:
        continue
    try:
        data = path.read_text(encoding="utf-8", errors="strict")
    except (UnicodeDecodeError, PermissionError, OSError):
        continue
    scanned += 1
    for m in SECRET_RE.finditer(data):
        hits.append(f"{path.relative_to(W)}: a secret-like pattern hits at char {m.start()} of {path.name}")  # the matched text is never printed
KNOWN = ("lock-131.txt", "AD-61b-lock.txt", "lab", "RUN.lock", "r131-rec-w", "r131-item-standin", ".git", "agent", "release-131.log")
hits = [h for h in hits if not any(k in h.split(":")[0] for k in KNOWN)]
assert not hits, f"secret-like text outside the known lock copies: {hits[:4]}"
copied = []
''',
     r'''# ---- the secret scan (run 131, scope set by the main session after the first real run): the original whole-W scan read 718 000
# files for an hour and stopped on week-old lab logs of ANOTHER run (15 per-test PostgreSQL DSNs of the lab fixtures in
# logs/AD-05-*.log of 12/12/2026, not of this run). The whole W is covered by the main session's token scan (token-scan-131.txt,
# r52_token_scan.py, clean). This tool scans what it is responsible for: every file of the logs folder, every file it copies, every
# file already in the evidence folder. A secret-like text in a file OF THIS RUN (modified since the lock of this run began) stops
# the tool; in an older file it is listed for the owner (path, offset and pattern category only) and the tool goes on.
SECRET_RE = re.compile(r"token[=:\s\"']+([0-9a-f]{16,})|postgres(ql)?://[^\s:`]+:[^\s@`]+@|password\s*=\s*\S+|sk-[A-Za-z0-9]{20,}|HF_[A-Za-z0-9]{20,}")
KNOWN = ("lock-131.txt", "AD-61b-lock.txt", "lab", "RUN.lock", "r131-rec-w", "r131-item-standin", ".git", "agent", "release-131.log")
CATS = ("token=<hex>", "a PostgreSQL URL with a password", "password=…", "sk-…", "HF_…")
_lk = re.search(r"started=(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)", text(W / "logs" / f"{LB}-lock.txt"))
assert _lk, "no lock start in the masked lock copy"
LOCKSTART = datetime.fromisoformat(f"{_lk.group(1)}T{_lk.group(2)}").timestamp()
scanned, hits, old_hits = 0, [], []


def scan(path):
    """one file: every secret-like hit is a hit OF THIS RUN when the file was modified since the lock began, else an old finding"""
    global scanned
    if not path.is_file() or "run-begin" in path.name or any(k in path.relative_to(W).as_posix() for k in KNOWN):
        return
    try:
        data = path.read_text(encoding="utf-8", errors="strict")
    except (UnicodeDecodeError, PermissionError, OSError):
        return
    scanned += 1
    for m in SECRET_RE.finditer(data):  # the matched text is never printed
        category = CATS[next(i for i, key in enumerate(("token", "postgres", "password", "sk-", "HF_")) if m.group(0).startswith(key))]
        (hits if path.stat().st_mtime >= LOCKSTART else old_hits).append(f"{path.relative_to(W).as_posix()} (char {m.start()}; {category})")


for _path in sorted((W / "logs").iterdir()):
    scan(_path)
assert not hits, f"secret-like text in a file OF THIS RUN under logs: {hits[:6]}"
copied = []
'''),
    ('''def put(name, source):
    data = text(source)
''',
     '''def put(name, source):
    scan(source)  # a file of this run that the tool is about to copy must hold no secret-like text
    assert not hits, f"secret-like text in a file OF THIS RUN that the evidence tool was about to copy: {hits[:6]}"
    data = text(source)
'''),
    ('''        copied.append(f"kept {name} (written under the lock by its own script)")
# ---- labels-131.txt from the masked lock copy and the release log (never from a run-begin file)
''',
     '''        copied.append(f"kept {name} (written under the lock by its own script)")
for _path in sorted(E.iterdir()):
    scan(_path)  # every file already in the evidence folder
assert not hits, f"secret-like text in a file OF THIS RUN inside the evidence folder: {hits[:6]}"
if old_hits:
    fresh(f"secret-scan-old-findings-{RUN}.txt",
          f"Secret-like text in files OLDER than the lock of run {RUN} (not written by this run; left untouched — the owner decides).\\n"
          f"Pattern categories: {CATS}. The matched text is never printed here: path, character offset and category only.\\n"
          f"The token scan of the whole W by r52_token_scan.py is clean (token-scan-{RUN}.txt); these hits lie outside its pattern set.\\n"
          + "\\n".join(old_hits) + "\\n")
# ---- labels-131.txt from the masked lock copy and the release log (never from a run-begin file)
'''),
    ('''    f"Bằng chứng chép vào evidence/AD-61 với số lượt {RUN}: {N_COPIES} bản chép cùng bốn tệp công cụ này ghi (labels, tệp tóm tắt này, danh bạ công cụ, danh bạ bằng chứng) "''',
     '''    f"Bằng chứng chép vào evidence/AD-61 với số lượt {RUN}: {N_COPIES} bản chép cùng {4 + (1 if old_hits else 0)} tệp công cụ này ghi (labels, tệp tóm tắt này, danh bạ công cụ, danh bạ bằng chứng{', danh sách phát hiện cũ' if old_hits else ''}) "'''),
    ('''    f"quét riêng trong công cụ này đọc {scanned} tệp của toàn W, mọi tệp tên chứa run-begin bị bỏ qua và không đọc); kiểm chéo {RUN}: chạy bằng r131_spotcheck.py (kết quả ở spotcheck-{RUN}.txt và spotcheck-{RUN}-seeded.txt).",''',
     '''    f"quét riêng trong công cụ này đọc {scanned} tệp — mọi tệp của thư mục logs, mọi tệp nó chép và mọi tệp có sẵn trong evidence/AD-61, tệp tên chứa run-begin bị bỏ qua và không đọc; "
    f"{len(old_hits)} chỗ khớp mẫu giống bí mật nằm trong tệp CŨ hơn khóa của lượt này: không phải của lượt này, để nguyên và báo chủ dự án"
    + (f", xem secret-scan-old-findings-{RUN}.txt" if old_hits else "") + f"); kiểm chéo {RUN}: chạy bằng r131_spotcheck.py (kết quả ở spotcheck-{RUN}.txt và spotcheck-{RUN}-seeded.txt).",'''),
    ('''assert len([x for x in copied if not x.startswith(("skip", "kept"))]) == N_COPIES + 4, "the files this tool wrote are not the four it announces besides the copies"''',
     '''if old_hits:
    copied.append(f"secret-scan-old-findings-{RUN}.txt")
assert len([x for x in copied if not x.startswith(("skip", "kept"))]) == N_COPIES + 4 + (1 if old_hits else 0), "the files this tool wrote are not the ones it announces besides the copies"'''),
]
for n, (old, new) in enumerate(EDITS, 1):
    assert t.count(old) == 1, (n, t.count(old), old[:80])
    t = t.replace(old, new)
ast.parse(t)
path.write_text(t, encoding="utf-8", newline="\n")
print(f"r131_evidence.py repaired: scan of logs + copies + evidence folder, old findings listed ({len(EDITS)} edits); {len(t.splitlines())} lines")

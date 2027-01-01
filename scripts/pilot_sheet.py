"""Read a local copy of the fixed 06 template. No Excel, macros, network or formula execution."""
from pathlib import Path
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile, BadZipFile, ZIP_DEFLATED, ZIP_STORED
from zlib import error as ZlibError

from .pilot_basis import MAX_CELL, BasisMismatch, check_codes
from .pilot_budget import _identifier

TEMPLATE = Path(__file__).resolve().parents[1] / "docs/evaluation/mi-sprint01/cost/06-CHI-PHI.xlsx"
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
LIMIT = 2_000_000


def recalculate(cells):
    """Rebuild B7 and B8 from complete inputs. Only the three pilot cost classes are supported."""
    allowed = {"B3", "B4", "B5", "B6", "A35", "B35", "C35", "D35", "G35"}
    allowed.update(f"{column}{i}" for i in range(15, 25) for column in "BCDG")
    allowed.update(f"{column}{i}" for i in range(27, 32) for column in "BEG")
    if set(cells) - allowed:
        raise ValueError("ledger06.unknown")

    def number(key):
        n = cells.get(key)
        if type(n) is not int or not 0 <= n <= MAX_CELL:
            raise ValueError("ledger06.number")
        return n

    def required(key):
        if not _identifier(cells.get(key)):
            raise ValueError("ledger06.basis")
        return cells[key]

    if number("B4") != 90 or not 0 < number("B5") <= 90:
        raise ValueError("ledger06.limit")
    for i in (*range(15, 25), *range(27, 32), 35):
        required(f"G{i}")
    check_codes(cells)
    minutes = labor = 0
    for i in range(15, 25):
        minutes += number(f"C{i}")
        labor += number(f"C{i}") * number(f"D{i}")
    if labor % 60:
        raise ValueError("ledger06.fraction")
    labor //= 60
    for i in range(27, 32):
        if number(f"E{i}") and i != 29:
            raise ValueError("ledger06.extra")
    for key in ("A35", "D35"):
        required(key)
    if number("B35") or number("C35"):
        raise ValueError("ledger06.allocation")
    direct = number("E29")
    return dict(B3=required("B3"), B5=number("B5"), B6=number("B6"), B7=minutes,
                F15_F24=labor, E29=direct, B8=labor + direct)


def _xml(book, name):
    with book.open(name) as stream:
        data = stream.read(LIMIT + 1)
    if len(data) > LIMIT or b"\x00" in data or b"<!" in data:
        raise ValueError("ledger06.xml")
    return ET.fromstring(data.decode("utf-8-sig"))


def _text(node):
    return "".join(part.text or "" for part in node.findall(NS + "t") + node.findall(f"{NS}r/{NS}t"))


def _link(links, kind, targets, rid=None):
    role = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/" + kind
    found = [r for r in links if r.get("Type") == role or (rid and r.get("Id") == rid)]
    if (len(found) != 1 or found[0].get("TargetMode", "Internal") != "Internal" or found[0].get("Type") != role
            or found[0].get("Target") not in targets or (rid and found[0].get("Id") != rid)):
        raise ValueError("ledger06.link")


def _load(path):
    if str(path).replace(chr(92), "/").startswith("//"):
        raise ValueError("ledger06.file")
    if path.suffix.lower() != ".xlsx" or not path.is_file() or path.stat().st_size > LIMIT:
        raise ValueError("ledger06.file")
    with ZipFile(path) as book:
        names = book.namelist()
        if (len(names) > 64 or len(names) != len(set(names))
                or any(z.compress_type not in (ZIP_STORED, ZIP_DEFLATED) for z in book.infolist())):
            raise ValueError("ledger06.package")
        _link(_xml(book, "_rels/.rels"), "officeDocument", ("/xl/workbook.xml", "xl/workbook.xml"))
        sheets = _xml(book, "xl/workbook.xml").findall(f"{NS}sheets/{NS}sheet")
        if len(sheets) != 1 or sheets[0].get("name") != "Chi phí":
            raise ValueError("ledger06.sheet")
        rid = sheets[0].get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
        if not rid:
            raise ValueError("ledger06.sheet")
        links = _xml(book, "xl/_rels/workbook.xml.rels")
        _link(links, "worksheet", ("/xl/worksheets/sheet1.xml", "worksheets/sheet1.xml"), rid)
        strings = []
        if "xl/sharedStrings.xml" in names:
            _link(links, "sharedStrings", ("/xl/sharedStrings.xml", "sharedStrings.xml"))
            strings = [_text(node) for node in _xml(book, "xl/sharedStrings.xml").findall(NS + "si")]
        sheet = _xml(book, "xl/worksheets/sheet1.xml")
    values, formulas, seen = {}, {}, set()
    for cell in sheet.findall(f"{NS}sheetData/{NS}row/{NS}c"):
        key = cell.get("r")
        if not key or key in seen or len(cell.findall(NS + "v")) > 1 or len(cell.findall(NS + "f")) > 1:
            raise ValueError("ledger06.cell")
        seen.add(key)
        fmt = cell.get("t", "n")
        raw = cell.findtext(NS + "v")
        if cell.find(NS + "f") is not None:
            formulas[key] = cell.findtext(NS + "f")
        elif fmt == "inlineStr":
            values[key] = _text(cell.find(NS + "is")) if cell.find(NS + "is") is not None else ""
        elif raw is None or raw == "":
            continue
        elif fmt == "str":
            values[key] = raw
        elif fmt == "s" and re.fullmatch(r"[0-9]{1,7}", raw):
            values[key] = strings[int(raw)]
        elif fmt == "n" and re.fullmatch(r"[0-9]{1,15}(?:\.0+)?", raw):
            values[key] = int(raw.split(".")[0])
        else:
            raise ValueError("ledger06.type")
    return values, formulas


def read_summary(path):
    summary, _ = read_inputs(path)
    return summary


def read_inputs(path):
    """Accept a filled template, ignore cached formula values and never disclose input data."""
    try:
        reference, original = _load(TEMPLATE)
        cells, formulas = _load(Path(path))
        # Some editors remove the duplicated text to the right of a merged heading's anchor.
        merged = {f"{col}{row}" for row in (1, 11, 13, 33, 37, 38, 39) for col in "BCDEFGH"}
        if formulas != original or any(cells.get(k) != v for k, v in reference.items() if k not in merged or k in cells):
            raise ValueError("ledger06.template")
        inputs = {k: v for k, v in cells.items() if k not in reference or k == "B4"}
        return recalculate(inputs), inputs
    except BasisMismatch:
        raise
    except (KeyError, IndexError, BadZipFile, ZlibError, ET.ParseError, ValueError, OSError,
            EOFError, RuntimeError, TypeError, LookupError, OverflowError) as exc:
        raise ValueError("ledger06.workbook") from exc

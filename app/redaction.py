"""No secrets and no personal data in the log or in the answer to an unexpected error (AD-15).

An exception text can quote anything the request carried, and a name or a bare password has no pattern to look for. So the log keeps what
an exception is and where it was raised, never its text. Free text of a log message is masked by pattern."""
import logging
import re
import secrets
import sys
import threading
import traceback
import warnings
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

LOG = logging.getLogger("amc.errors")
HEADER = "X-Error-Reference"
HIDDEN = "[hidden]"
# No vowels, no 0 and no 1: a reference is read out over the phone, and no mask below takes it for a number or a token.
ALPHABET = "BCDFGHJKLMNPQRSTVWXZ23456789"
STATIC = Path(__file__).resolve().parent / "static"

UUID = r"[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}|[0-9a-fA-F]{32}"
ID = re.compile(rf"{UUID}|\d{{1,4}}")
LABEL = r"(?:pass(?:word|wd|phrase|code)?|pwd|secret|token|key|authorization|credential|csrf|session|otp|dsn|mật khẩu|mat khau)"
SEPARATOR = r"(?:[\"']?\s*[:=]\s*|[\"'],\s*)"
VALUE = r"(?:\[hidden\]|b?\"(?:\\.|[^\"\\])*\"|b?'(?:\\.|[^'\\])*'|b?[\"'][^\r\n]*|[^\s&\"']+)"
GAP = r"(?:[ \t.\-()\u00a0\u2000-\u2015\u202f]|%20){0,3}"
# Order matters: an address goes as a whole before its parts can match. Repeats are bounded, so a long text costs linear time.
MASKS = [(re.compile(pattern, re.IGNORECASE), into) for pattern, into in (
    (r"\b(?:postgres(?:ql)?|mysql|mariadb|sqlite|rediss?|mongodb|amqps?)(?:(?:\+|%2B)\w{1,30})?(?::|%3A)(?:/|%2F){2}[^\s\"'<>]*", HIDDEN),
    (r"(://)[^\s/@\"']{1,300}@", rf"\1{HIDDEN}@"),
    (r"(\bhost(?:addr)?\s*=\s*|\bdbname\s*=\s*|\bhost name |\bserver at )(?:\"[^\"]*\"|'[^']*'|[\w.:-]+)", rf"\1{HIDDEN}"),
    (r"(?<=[^\s?])\?(?=[^\s=?&\"']{1,64}=)[^\s\"'<>]*", f"?{HIDDEN}"),
    # Percent signs in a URL encode what a person typed: a name, a title, a search.
    (r"[^\s/?&=\"'<>%]{0,100}%[0-9a-f]{2}[^\s/?&\"'<>]*", HIDDEN),
    (rf"(\b(?:cookie|authorization){SEPARATOR})[^\r\n]+", rf"\1{HIDDEN}"),
    (r"\b(bearer\s+)[^\s\"',]+", rf"\1{HIDDEN}"),
    (r"\b(basic\s+)[a-z0-9+/_-]{16,}=*", rf"\1{HIDDEN}"),
    (rf"(?<![\w-])([\w-]{{0,60}}{LABEL}[\w-]{{0,20}}{SEPARATOR}){VALUE}", rf"\1{HIDDEN}"),
    (r"\beyJ[\w-]+(?:\.[\w-]*){1,4}|\bsk-[\w-]{8,}", HIDDEN),
    (r"(?:\"[^\"\r\n]{1,64}\"|'[^'\r\n]{1,64}'|[^\s@<>\"'(),;:=/&?]{1,64})(?:@|%40)[\w-]{1,63}(?:\.[\w-]{1,63}){1,8}", HIDDEN),
)]
# A long run with a digit, a small and a capital letter, or more hexadecimal digits than an identifier has.
OPAQUE = re.compile(r"(?<![\w-])(?=[\w-]{0,300}\d)(?=[\w-]{0,300}[a-z])(?=[\w-]{0,300}[A-Z])[\w-]{20,}|(?<![\w-])[0-9a-fA-F]{33,}(?![\w-])")
# Vietnamese numbers (0..., 84..., +84...) and other international ones; an identifier that contains such digits is left whole.
PHONE = re.compile(rf"(?P<id>(?<![\w-])(?:{UUID})(?![\w-]))"
                   rf"|(?<!\d)(?<!0\.)(?:(?!0\.)\(?(?:(?:\+|%2B|00)\d{{1,3}}|0)(?:{GAP}\d){{8,11}}|84(?:{GAP}\d){{9,10}})(?!\d)")


def mask(text: str) -> str:
    """The text without what is recognisable as a secret, a database address, an e-mail address or a phone number."""
    for pattern, into in MASKS:
        text = pattern.sub(into, text)
    return PHONE.sub(lambda found: found["id"] or HIDDEN, OPAQUE.sub(HIDDEN, text))


def kind(exc: BaseException) -> str:
    return f"{type(exc).__module__}.{type(exc).__qualname__}"


def facts(exc: BaseException) -> str:
    """The class of a failure and the codes a database or the system gives it; none of them carries a value."""
    found = [f"{name}={value}" for name, pattern in (("sqlstate", r"[0-9A-Z]{5}"), ("sqlite_errorname", r"SQLITE_[A-Z_]{1,60}"), ("errno", r"\d{1,5}"))
             if re.fullmatch(pattern, value := str(getattr(exc, name, "")))]
    return " ".join([kind(exc), *found])


def trace(exc: BaseException | None, depth: int = 0) -> str:
    """The traceback with its causes and code lines, but without the text of any exception."""
    parts, seen = [], set()
    while exc is not None and id(exc) not in seen and len(seen) < 10:
        seen.add(id(exc))
        inner = "".join(trace(item, depth + 1) + "\n" for item in exc.exceptions[:5]) if isinstance(exc, BaseExceptionGroup) and depth < 5 else ""
        parts.append("Traceback (most recent call last):\n" + "".join(traceback.format_tb(exc.__traceback__)) + inner + facts(exc))
        exc = exc.__cause__ or (None if exc.__suppress_context__ else exc.__context__)
    return "\n\nled to\n\n".join(reversed(parts))


class Redaction(logging.Filter):
    def __init__(self, app: FastAPI):
        super().__init__()
        self.app, self.words = app, None

    def path(self, url: str) -> str:
        """The path of an access line: words of the app's own routes and identifiers stay, anything else could be a name or a token."""
        if self.words is None:
            # Read at the first request, when every route is there. A router of FastAPI keeps its own routes one level down.
            words, waiting = {item.name for item in STATIC.rglob("*")}, list(self.app.routes)
            while waiting:
                route = waiting.pop()
                waiting += getattr(getattr(route, "original_router", None), "routes", [])
                words.update(part for part in getattr(route, "path", "").split("/") if "{" not in part)
            self.words = words
        path, asked, _ = url.partition("?")
        kept = "/".join(part if not part or part in self.words or ID.fullmatch(part) else HIDDEN for part in path.split("/"))
        return kept + (f"?{HIDDEN}" if asked else "")

    def filter(self, record: logging.LogRecord) -> bool:
        exc = None
        try:
            if record.exc_info:
                exc, record.exc_info = record.exc_info[1], None  # no formatter can print the text again
                reference = getattr(exc, "amc_reference", None)
                record.exc_text = f"{kind(exc)}, logged above with reference={reference}" if reference and record.name != LOG.name else trace(exc)
            if record.name == "uvicorn.access" and isinstance(record.args, tuple) and len(record.args) == 5:
                client, method, url, *rest = record.args
                record.args = (client, method, self.path(str(url)), *rest)
                return True
            if isinstance(record.args, tuple):
                record.args = tuple(kind(item) if isinstance(item, BaseException) else item for item in record.args)
            if isinstance(record.msg, BaseException):
                record.msg = kind(record.msg)
            plain = told = record.getMessage()
            for text in (repr(exc), str(exc)) if exc is not None else ():  # the event loop writes both the exception and its text
                told = told.replace(text, kind(exc)) if len(text) > 3 else told
            if (masked := mask(told)) != plain:
                record.msg, record.args = masked, ()
        except Exception as failure:  # a log call never breaks the request, and what could not be checked is not written
            record.msg, record.args = f"Log message withheld, {kind(failure)} at {record.module}:{record.lineno}", ()
        return True


async def unexpected(request: Request, exc: Exception) -> JSONResponse:
    """The answer to an exception nobody caught. Starlette raises it again afterwards, so the server and the tests still see it."""
    code = "".join(secrets.choice(ALPHABET) for _ in range(8))
    reference = f"{code[:4]}-{code[4:]}"
    endpoint = request.scope.get("endpoint")
    place = f"{getattr(endpoint, '__module__', '')}.{getattr(endpoint, '__qualname__', '')}" if endpoint else "none"
    LOG.error("unexpected_error reference=%s endpoint=%s", reference, place, exc_info=exc)
    try:
        exc.amc_reference = reference
    except (AttributeError, TypeError):
        pass  # the server then logs the same trace once more
    # The body is the same for everybody; the reference travels beside it.
    return JSONResponse({"detail": "Something went wrong on our side. Give support the reference of this answer."}, status_code=500,
                        headers={HEADER: reference, "Cache-Control": "no-store"})


def install(app: FastAPI) -> None:
    """Every log record of the process passes the filter, whichever logger or handler it uses: a filter on a logger misses its children."""
    app.add_exception_handler(Exception, unexpected)
    watch(Redaction(app))


def warned(message, category, filename, lineno, file=None, line=None) -> None:
    """Python prints a warning past every logger, and Pydantic quotes the value it warns about."""
    LOG.warning("%s at %s:%s", category.__name__, filename, lineno)


def watch(rules: Redaction) -> None:
    make = logging.getLogRecordFactory()
    warnings.showwarning = warned

    def factory(*args, **kwargs):
        record = make(*args, **kwargs)
        rules.filter(record)
        return record

    logging.setLogRecordFactory(factory)


def watch_process() -> None:
    """The same for a process without the web app, such as a worker. What nobody caught ends it, and Python would print the text of that
    exception: a failed INSERT quotes the instruction for the model, with the customer in it."""
    watch(Redaction(None))

    def ended(kind_, exc, tb):
        if isinstance(exc, KeyboardInterrupt):
            return sys.__excepthook__(kind_, exc, tb)
        print(trace(exc), file=sys.stderr, flush=True)

    sys.excepthook = ended
    threading.excepthook = lambda args: args.exc_type is SystemExit or ended(args.exc_type, args.exc_value, args.exc_traceback)

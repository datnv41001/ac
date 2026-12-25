"""What any request may carry, in one place: `gate` runs before every route, and the shared types say what a time, a day and an offset are.

Python reads JSON that the database, a digest or a JSON answer cannot take: half a surrogate pair, a NUL character, NaN, a number beyond
64 bits, runaway nesting. The gate refuses them with a 422 that names the field and never repeats the value. It holds for a new route
without any work. Pydantic also reads a bare number as seconds since 1970, so 20260503 would become a day in August 1970: an input model
uses `Moment`, `Time` or `Day` instead of the plain types."""

import re
from datetime import date, datetime, timezone
from typing import Annotated

from fastapi import Query, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import AfterValidator, AwareDatetime, WrapValidator

UNSTORABLE = re.compile("[\x00\ud800-\udfff]")
LARGEST, DEEPEST = 2**63, 100
INTEGER = 2**31 - 1  # the largest value of an integer column


def problem(value, *at):
    """The first thing in a value that cannot be stored, as one validation error, or None. It walks without recursion."""
    waiting = [(at, value)]
    while waiting:
        at, value = waiting.pop()
        found = None
        if isinstance(value, str):
            if UNSTORABLE.search(value):
                found = "text_not_storable", "The text holds a NUL character or half of a character pair"
        elif isinstance(value, (int, float)):
            if not -LARGEST <= value < LARGEST:  # NaN is in no range either
                found = "number_not_storable", "The number is not finite or is too large"
        elif isinstance(value, (dict, list)):
            if len(at) > DEEPEST:
                found = "nested_too_deep", f"The data is nested more than {DEEPEST} levels deep"
            elif isinstance(value, list):
                waiting += [((*at, n), value[n]) for n in reversed(range(len(value)))]
            elif any(UNSTORABLE.search(name) for name in value):
                found = "text_not_storable", "The name of a field holds a NUL character or half of a character pair"
            else:
                waiting += [((*at, name), value[name]) for name in reversed(value)]
        if found:
            return {"type": found[0], "loc": at, "msg": found[1]}
    return None


async def gate(request: Request):
    """A dependency of the whole app. FastAPI has parsed a JSON body before any dependency runs and keeps it on the request; a route that
    reads raw bytes, such as the webhook receiver, asks `problem` itself."""
    sent = [("path", *item) for item in request.path_params.items()] + [("query", *item) for item in request.query_params.multi_items()]
    sent += [("cookie", *item) for item in request.cookies.items()]
    for place, name, value in sent:
        if error := problem({name: value}, place):
            raise RequestValidationError([error])
    if error := problem(getattr(request, "_json", None), "body"):
        raise RequestValidationError([error])


def refusal(exc: RequestValidationError):
    """The usual 422 with the refused input, or without it when the input cannot be written as JSON."""
    try:
        return JSONResponse({"detail": jsonable_encoder(exc.errors())}, 422)
    except (ValueError, RecursionError):  # UnicodeError is a ValueError
        def plain(text):
            return text.encode("utf-8", "replace").decode() if isinstance(text, str) else text

        return JSONResponse({"detail": [{"type": error["type"], "loc": [plain(part) for part in error["loc"]], "msg": plain(error["msg"])}
                                        for error in exc.errors()]}, 422)


def storable(value: str):
    if UNSTORABLE.search(value):
        raise ValueError("The text holds a NUL character or half of a character pair")
    return value


def _written(value, read):
    if not (isinstance(value, date) or isinstance(value, str) and re.match(r"\s*\d{4}-\d\d-\d\d", value)):
        raise ValueError("Write the date as 2026-05-03, and a time with its offset as 2026-05-03T09:00:00+07:00")
    found = read(value)
    if isinstance(found, datetime) and found.tzinfo:
        try:
            found.astimezone(timezone.utc)
        except OverflowError:
            raise ValueError("The time has no UTC form") from None
    return found


Stored = AfterValidator(storable)
Moment = Annotated[AwareDatetime, WrapValidator(_written)]
Time = Annotated[datetime, WrapValidator(_written)]  # the model that uses it refuses a time without a zone in its own words
Day = Annotated[date, WrapValidator(_written)]
Offset = Annotated[int, Query(ge=0, le=100_000)]

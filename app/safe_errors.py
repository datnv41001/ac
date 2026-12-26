"""What a refusal may say (AD-15): the field and the rule, never what was sent.

A refused value can be a password in the wrong field or the phone number of a customer, and an answer ends up in the logs of a browser,
a proxy and a support ticket. The sender still has the value, so nothing is lost. The answer to an unexpected error is in app/redaction.py;
`Answered` makes sure that it arrives."""
import re

import anyio
from fastapi import FastAPI, HTTPException
from fastapi.exception_handlers import http_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from starlette.datastructures import Headers, MutableHeaders
from starlette.exceptions import HTTPException as AnyHTTPException

from .http_limits import MAX_BODY
from .redaction import HEADER, HIDDEN, mask

# Every field the product declares looks like this. The sender chooses the keys of an object too: one with a digit, a space or a letter
# with an accent is no field name but perhaps a phone number, a token or a person.
NAME = re.compile(r"[A-Za-z_-]{1,40}")
UNNAMED = "?"
UNSTORABLE = re.compile("[\x00\ud800-\udfff]")
WAIT = 5  # seconds; a sender that stops halfway through its body does not hold the answer back
ADDRESS = "value is not a valid email address"
UNREADABLE = "The data does not fit the rules of this step"


def named(part):
    return part if isinstance(part, int) or NAME.fullmatch(part) else UNNAMED


def rule(error) -> str:
    """The words of the rule. Some kinds of Pydantic errors can quote the value in them, all others are fixed."""
    kind, words, value = error["type"], error["msg"], error.get("input")
    if kind == "uuid_parsing":
        return "Input should be a valid UUID"
    if kind == "union_tag_invalid":
        return f"{error['ctx']['discriminator']} should be one of {error['ctx']['expected_tags']}"
    if words.startswith(ADDRESS):  # what follows lists the letters that do not belong there: a part of a password typed in this field
        return ADDRESS.capitalize()
    if kind in ("value_error", "assertion_error"):
        return mask(words.replace(value, HIDDEN) if isinstance(value, str) and len(value) > 3 else words)
    return words


def fields(errors) -> list[dict]:
    """The errors of Pydantic as an answer may carry them. An empty text hides nothing, and it tells a cleared field from a missing one."""
    return [{"type": error["type"], "loc": [named(part) for part in error["loc"]], "msg": UNSTORABLE.sub("?", rule(error)),
             **({"input": ""} if error.get("input") == "" else {})} for error in errors]


def refusal(exc: RequestValidationError) -> JSONResponse:
    return JSONResponse({"detail": fields(exc.errors())}, 422)


def told(exc: ValidationError, most: int | None = None) -> str:
    return "; ".join(": ".join(filter(None, (".".join(map(str, error["loc"])), error["msg"]))) for error in fields(exc.errors()[:most]))


def strange(sent) -> set[str]:
    """The keys of a body that are no field names. One of three letters or fewer could be a part of any word."""
    found, waiting = set(), [sent]
    while waiting:
        value = waiting.pop()
        if isinstance(value, dict):
            found.update(key for key in value if len(key) > 3 and not NAME.fullmatch(key))
        waiting += value.values() if isinstance(value, dict) else value if isinstance(value, list) else ()
    return found


async def refused(request, exc: AnyHTTPException):
    """A route writes its own words. This is the net below them: the text of a validation error quotes its input, and a route can quote a value."""
    words = exc.detail
    if isinstance(words, str):
        cause = exc.__cause__ or exc.__context__
        if isinstance(cause, ValidationError):
            words = words.replace(str(cause), told(cause))
        for key in sorted(strange(getattr(request, "_json", None)), key=len, reverse=True):  # kept there by FastAPI, see input_rules.gate
            words = words.replace(key, UNNAMED)
        words = mask(UNREADABLE if "input_value=" in words else words)
    return await http_exception_handler(request, HTTPException(exc.status_code, words, exc.headers))


class Answered:
    """uvicorn closes the connection after an exception, also when it has been answered. A client that is not told sends its next request
    into the closed connection. And when a part of the body is still unread, Windows drops the answer with it."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        unread = True

        async def reading():
            nonlocal unread
            message = await receive()
            unread = message.get("more_body", False)
            return message

        async def answering(message):
            if message["type"] == "http.response.start" and HEADER in Headers(raw=message.get("headers", [])):
                size = 0
                with anyio.move_on_after(WAIT):
                    while unread and size <= MAX_BODY:
                        size += len((await reading()).get("body", b""))
                MutableHeaders(scope=message)["Connection"] = "close"
            await send(message)

        await self.app(scope, reading, answering)


def install(app: FastAPI) -> None:
    app.add_exception_handler(AnyHTTPException, refused)
    build = app.build_middleware_stack
    app.build_middleware_stack = lambda: Answered(build())

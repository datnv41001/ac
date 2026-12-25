"""How large a request may be, and how a browser keeps the screen files.

The limit is per request: many small requests at once are the business of the rate limits and of the proxy."""
from fastapi import HTTPException, Request
from fastapi.staticfiles import StaticFiles
from starlette.middleware.body_limit import MAX_BODY_SIZE_SCOPE_KEY

# The largest body an input model with a bound accepts is a page check: 600,000 characters, 3,600,012 bytes when a client writes every
# letter as \uXXXX and at most 2.4 MB in UTF-8, which the screens send. The next largest is an evaluation set, 2.2 MB. Only characters
# beyond \uFFFF, such as emoji, take twelve bytes when escaped: a full page with over 99,000 of them has to be sent in UTF-8.
MAX_BODY = 4 * 1024 * 1024
# The largest delivery the webhook contract accepts has three texts, about 5 KB with every letter escaped.
MAX_WEBHOOK = 64 * 1024


async def declared_size(request: Request):
    """The first dependency of the whole app. FastAPI counts a body while it is read; a route that takes no body never reads one, so
    it would do its work and only then have its answer replaced by a 413. Async, so a refusal waits for no worker thread."""
    limit, length = request.scope.get(MAX_BODY_SIZE_SCOPE_KEY), request.headers.get("content-length", "")
    if limit is not None and length.isdecimal() and int(length) > limit:
        raise HTTPException(413, "Content Too Large")


class FreshFiles(StaticFiles):
    """File names never change between releases, so a browser asks again before it uses a kept file: one 304 when nothing changed."""

    def file_response(self, *args, **kwargs):
        response = super().file_response(*args, **kwargs)
        response.headers["Cache-Control"] = "no-cache"
        return response

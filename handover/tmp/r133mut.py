"""pytest plugin of run 133 (the weakened-copy proofs of part three of AD-61): the app answers an UNHANDLED exception with the
exception's own text (R133_MUT=echo), with its traceback (R133_MUT=trace) or with the SQL statement and its bound values
(R133_MUT=params) — changed in memory only, never in a file of the repo. Active only when R133_MUT names a mutant.
Loaded with «pytest -p r133mut» and the folder of this file on PYTHONPATH."""
import os
import traceback


def pytest_configure(config):
    which = os.environ.get("R133_MUT")
    if not which:
        return
    from fastapi.responses import JSONResponse

    import app.main as main

    async def echo(request, exc):
        return JSONResponse(status_code=500, content={"detail": f"{type(exc).__name__}: {exc}"})

    async def trace(request, exc):
        return JSONResponse(status_code=500, content={"detail": "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))})

    async def params(request, exc):
        return JSONResponse(status_code=500, content={"detail": {"sql": getattr(exc, "statement", None), "params": repr(getattr(exc, "params", None))}})

    main.app.add_exception_handler(Exception, {"echo": echo, "trace": trace, "params": params}[which])
    main.app.middleware_stack = None  # the middleware stack reads the 500 handler when it is built: the next request builds it again

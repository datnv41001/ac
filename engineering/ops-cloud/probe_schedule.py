"""Per-batch renderer entry signals. Multiple renders of one tenant share its first entry."""
from contextvars import ContextVar
from threading import Event

from contract import require


request_ctx = ContextVar("lab_http_request", default=None)


async def trace_scope(request, call_next):
    token = request_ctx.set(request)
    try:
        return await call_next(request)
    finally:
        request_ctx.reset(token)


class RenderStarts:
    def __init__(self, tenants):
        self.by_tenant = {tenant: Event() for tenant in tenants}

    def entered(self, expected_tenant, route_tenant):
        require(route_tenant == expected_tenant and route_tenant in self.by_tenant, "scope_or_pin")
        self.by_tenant[route_tenant].set()

    def during_foreign_render(self, probe_tenant, operation, *args, timeout=10):
        foreign = [event for tenant, event in self.by_tenant.items() if tenant != probe_tenant]
        require(len(foreign) == 1, "scope_or_pin")
        require(foreign[0].wait(timeout), "probe_event_timeout")
        return operation(*args)

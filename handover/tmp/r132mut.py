"""pytest plugin of run 132 (mutation 3 of part two of AD-61): the listing route of the audit trail WITHOUT its filter on the
tenant — changed in memory only, never in a file of the repo. Active only when the environment says R132_MUT=route.
Loaded with «pytest -p r132mut» and the folder of this file on PYTHONPATH."""
import inspect
import os
import textwrap


def pytest_configure(config):
    if os.environ.get("R132_MUT") != "route":
        return
    import app.main as main

    source = textwrap.dedent(inspect.getsource(main.audit_events))
    first = next(i for i, line in enumerate(source.splitlines()) if line.startswith("def audit_events("))
    source = "\n".join(source.splitlines()[first:])  # without the decorator: no second route is registered
    anchor = "query = select(AuditEvent).where(AuditEvent.tenant_id == tenant_id)"
    assert source.count(anchor) == 1, "the filter of the listing route is not where the mutation expects it"
    space = dict(main.__dict__)
    exec(compile(source.replace(anchor, "query = select(AuditEvent)"), "<run 132: the listing route without its filter on the tenant>", "exec"), space)
    main.audit_events.__code__ = space["audit_events"].__code__

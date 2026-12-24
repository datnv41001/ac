"""Run the commercial tests once with the audit write silenced IN MEMORY (nothing is changed on disk): the audit test must
fail, which shows that it detects a missing audit event. The result goes to the log named by the caller.
Usage: r66_mutate_audit.py"""
import sys

sys.path.insert(0, "tests")
import pytest  # noqa: E402

import app.commercial as commercial  # noqa: E402

commercial.audit = lambda *args, **kwargs: None
print("MUTATION: app.commercial.audit replaced by a no-op in memory")
raise SystemExit(pytest.main(["-q", "-p", "no:cacheprovider", "--tb=short", "-k", "audit_event", "tests/test_commercial.py"]))

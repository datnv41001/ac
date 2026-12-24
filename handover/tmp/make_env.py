"""Write throwaway local development secrets for the disposable PostgreSQL container.

Usage: python make_env.py <output env file> [--port <host port>]
Nothing is printed. Values exist only for a loopback-only disposable database.
Calling again with --port keeps the earlier secrets and only (re)writes the address lines.
"""

import hmac
import secrets
import sys
from pathlib import Path

ADDRESS_KEYS = ("PG_PORT", "AMC_MIGRATION_DSN", "DATABASE_URL")
DATABASE = "amc_test_provenance"


def main(target, port=None):
    lines = [line for line in target.read_text(encoding="utf-8").splitlines() if "=" in line] if target.exists() else []
    values = dict(line.split("=", 1) for line in lines if not line.startswith(tuple(key + "=" for key in ADDRESS_KEYS)))
    if not values:
        jwt = secrets.token_hex(48)
        values = {
            "POSTGRES_PASSWORD": secrets.token_hex(32),
            "AMC_RUNTIME_PASSWORD": secrets.token_hex(32),
            "JWT_SECRET": jwt,
            "AMC_DB_PROOF_KEY": secrets.token_hex(32),
            "AMC_SESSION_GENERATION": secrets.token_hex(32),
            # Same derivation as scripts/init_env.py and the CI workflow.
            "AMC_QUOTA_KEY": hmac.digest(jwt.encode(), b"amc/identity-quota/v1", "sha256").hex(),
        }
    out = [f"{key}={value}" for key, value in values.items()]
    if port:
        out += [
            f"PG_PORT={port}",
            f"AMC_MIGRATION_DSN=postgresql://postgres:{values['POSTGRES_PASSWORD']}@127.0.0.1:{port}/{DATABASE}",
            f"DATABASE_URL=postgresql+psycopg://amc_runtime:{values['AMC_RUNTIME_PASSWORD']}@127.0.0.1:{port}/{DATABASE}",
        ]
    target.write_text("\n".join(out) + "\n", encoding="utf-8")
    print("wrote", target.name, "with", len(out), "lines")


if __name__ == "__main__":
    port = int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[2] == "--port" else None
    main(Path(sys.argv[1]), port)

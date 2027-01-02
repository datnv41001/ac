# shellcheck shell=bash
# Source this in a CI step: an empty PostgreSQL of this job with the newest schema, and the environment the tests need.
# The keys are made here, live as long as the step and are never printed.
export POSTGRES_PASSWORD AMC_RUNTIME_PASSWORD JWT_SECRET AMC_DB_PROOF_KEY AMC_SESSION_GENERATION AMC_QUOTA_KEY
POSTGRES_PASSWORD="$(openssl rand -hex 32)"
AMC_RUNTIME_PASSWORD="$(openssl rand -hex 32)"
JWT_SECRET="$(openssl rand -hex 48)"
AMC_DB_PROOF_KEY="$(openssl rand -hex 32)"
AMC_SESSION_GENERATION="$(openssl rand -hex 32)"
AMC_QUOTA_KEY="$(python -c 'import hmac,os;print(hmac.digest(os.environ["JWT_SECRET"].encode(),b"amc/identity-quota/v1","sha256").hex())')"
docker run --detach --rm --name amc-test-pg -e POSTGRES_PASSWORD -e POSTGRES_DB=amc_test_ci -p 127.0.0.1::5432 postgres:16-alpine
trap 'docker stop amc-test-pg >/dev/null' EXIT
for _ in {1..60}; do
  if docker exec amc-test-pg pg_isready -h 127.0.0.1 -U postgres; then break; fi
  sleep 1
done
port="$(docker port amc-test-pg 5432/tcp | cut -d: -f2)"
export AMC_MIGRATION_DSN="postgresql://postgres:$POSTGRES_PASSWORD@127.0.0.1:$port/amc_test_ci"
export DATABASE_URL="postgresql+psycopg://amc_runtime:$AMC_RUNTIME_PASSWORD@127.0.0.1:$port/amc_test_ci"
export AMC_TEST_PG=1 PYTHONPATH=.
python migrations/apply.py

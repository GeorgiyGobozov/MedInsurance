#!/bin/sh
# Wait for PostgreSQL, apply migrations, then start the API.
set -e

python - <<'PY'
"""Block until the database accepts connections (Docker start-up ordering helper)."""
import time

from sqlalchemy import create_engine, text

from app.core.config import settings

for attempt in range(1, 31):
    try:
        with create_engine(settings.database_url).connect() as connection:
            connection.execute(text("SELECT 1"))
        print("Database is ready.")
        break
    except Exception as exc:  # noqa: BLE001 - the retry loop needs to see any driver error
        print(f"Waiting for database ({attempt}/30): {exc}")
        time.sleep(2)
else:
    raise SystemExit("PostgreSQL is not reachable, aborting.")
PY

alembic upgrade head

exec "$@"

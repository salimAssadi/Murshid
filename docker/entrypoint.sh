#!/bin/sh
set -e

echo "[murshid] waiting for database..."
python - <<'PY'
import os
import time

import psycopg

url = os.environ["DATABASE_URL"].replace("postgresql+psycopg://", "postgresql://", 1)
for attempt in range(1, 31):
    try:
        with psycopg.connect(url) as conn:
            conn.execute("SELECT 1")
        print(f"[murshid] database ready (attempt {attempt})")
        break
    except Exception as exc:
        if attempt == 30:
            raise SystemExit(f"[murshid] database not ready: {exc}") from exc
        time.sleep(1)
PY

echo "[murshid] running migrations..."
alembic upgrade head

echo "[murshid] starting API..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

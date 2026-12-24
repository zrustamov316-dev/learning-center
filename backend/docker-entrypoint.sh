#!/bin/sh
set -e

if [ -n "$RUN_MIGRATIONS" ] && [ "$RUN_MIGRATIONS" = "1" ]; then
  alembic upgrade head
fi

exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"

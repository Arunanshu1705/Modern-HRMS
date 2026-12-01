#!/bin/sh
set -e
# Schema migrations run when the server (or the seed script) starts.
if [ "$SEED_DEMO_DATA" = "true" ]; then
  python seed_data.py
fi
exec uvicorn app.main:app --host 0.0.0.0 --port 8000

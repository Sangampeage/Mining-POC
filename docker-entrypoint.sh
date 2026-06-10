#!/bin/sh
set -e

echo "Starting FastAPI backend on http://0.0.0.0:8000 ..."
uvicorn backend.main:app --host 0.0.0.0 --port 8000 &

echo "Starting Vite frontend on http://0.0.0.0:5173 ..."
cd /app/frontend
exec npm run dev -- --host 0.0.0.0 --port 5173

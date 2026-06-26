#!/usr/bin/env bash
# One-command local launcher: sets up a venv, installs deps, runs the portal.
set -euo pipefail
cd "$(dirname "$0")"

PY=${PYTHON:-python3}
if [ ! -d .venv ]; then
  echo "→ creating virtualenv (.venv)"
  "$PY" -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
echo "→ installing dependencies"
pip install -q --upgrade pip
pip install -q -r requirements.txt

PORT=${PORT:-8000}
echo "→ starting JEE Recommender at http://127.0.0.1:${PORT}"
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT}"

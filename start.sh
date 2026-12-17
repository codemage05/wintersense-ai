#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -x .venv/bin/python ]]; then
  python3.12 -m venv .venv
fi
source .venv/bin/activate
unset FORECAST_TABLE DYNAMODB_LOCAL VITE_API_BASE
export EXPLANATION_PROVIDER=deterministic
python -m pip install --disable-pip-version-check -r requirements-dev.txt
python -m pytest -q
npm --prefix frontend ci --no-audit --no-fund
npm --prefix frontend run build
exec python -m backend.local

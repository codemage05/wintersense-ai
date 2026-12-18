#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
[[ -x .venv/bin/python ]] || { echo 'Missing project virtual environment. See docs/SAM.md.' >&2; exit 1; }
source .venv/bin/activate
exec python -m infrastructure.sam_local "$@"

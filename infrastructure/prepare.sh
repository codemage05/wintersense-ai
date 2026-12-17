#!/usr/bin/env bash
# Local only. Installs the signed client's Python dependency, runs tests and builds.
set -euo pipefail
cd "$(dirname "$0")/.."
source .venv/bin/activate
export EXPLANATION_PROVIDER=deterministic
python -m pip install --disable-pip-version-check -r infrastructure/cloud-requirements.txt
python -m pytest -q
bash infrastructure/package.sh

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
out=".aws-sam/package"
if [[ -e "$out" ]]; then
  echo "Move the previous $out aside before rebuilding." >&2
  exit 1
fi
mkdir -p "$out/backend"
python -m pip install --disable-pip-version-check --no-compile --only-binary=:all: \
  --python-version 3.12 --platform manylinux2014_x86_64 --implementation cp \
  --target "$out" -r backend/requirements.txt
cp backend/*.py backend/locations.json "$out/backend/"
cp -r backend/snapshots "$out/backend/"
echo 'Local package ready. No upload performed.'

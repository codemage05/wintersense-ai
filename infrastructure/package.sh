#!/usr/bin/env bash
# Build and smoke-test in a temporary directory. This command has no AWS calls.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .aws-sam
work=$(mktemp -d .aws-sam/build.XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
out="$work/package"
mkdir -p "$out/backend"
python -m pip install --disable-pip-version-check --no-compile --only-binary=:all: \
  --python-version 3.12 --platform manylinux2014_x86_64 --implementation cp \
  --target "$out" -r backend/requirements.txt
cp backend/{__init__,api,cache,engine,explain,forecast}.py backend/locations.json "$out/backend/"
mkdir "$out/backend/snapshots"
cp backend/snapshots/*.json "$out/backend/snapshots/"
echo 'from backend.api import handler' > "$out/index.py"
(
 cd "$out"
 EXPLANATION_PROVIDER=deterministic python -B -S - <<'PY'
import json,sys,zipfile
from pathlib import Path
assert sys.version_info[:2]==(3,12), 'Activate the project Python 3.12 environment'
from index import handler
body=dict(location_id=1269843,mode='replay',date='2026-12-18',earliest='06:00',latest='18:00',duration=90)
event=dict(requestContext={"stage":"demo","http":{"method":"POST"}},rawPath="/demo/recommendations",body=json.dumps(body))
result=handler(event,None)
assert result['statusCode']==200 and json.loads(result['body'])['best']['proxy']==51.9
print('Packaged Lambda replay passed | Hyderabad 51.90')
dest=Path('../planner.zip')
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED) as z:
    for item in sorted(Path('.').rglob('*')):
        if item.is_file() and 'bin' not in item.parts:
            z.write(item)
with zipfile.ZipFile(dest) as z:
    assert z.testzip() is None
    assert sum(f.file_size for f in z.infolist())<250_000_000 and dest.stat().st_size<50_000_000
print(f'Package verified | {dest.stat().st_size/1e6:.2f} MB')
PY
)
mv "$work/planner.zip" .aws-sam/planner.zip
echo 'Ready locally | .aws-sam/planner.zip | nothing uploaded'

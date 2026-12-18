"""Run with -I -S -B. Import exclusively from the SAM build and Python stdlib."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from index import handler  # noqa: E402

for event in json.load(sys.stdin):
    response = handler(event, None)
    if response["statusCode"] != 200:
        raise SystemExit("SAM artifact failed the isolated planner replay.")
    print(response["body"])

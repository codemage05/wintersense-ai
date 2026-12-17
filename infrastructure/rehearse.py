"""Serve the verified Linux ZIP locally with HTTP API payload v2 events."""

import argparse
import io
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory


def serve(handler, local, port):
    from http.server import ThreadingHTTPServer

    class Preview(local):
        def dispatch(self, method, path, body):
            host = f"127.0.0.1:{self.server.server_port}"
            if (
                self.headers.get("Host") != host
                or self.headers.get("Origin", "http://" + host) != "http://" + host
                or self.headers.get("Sec-Fetch-Site", "none")
                not in {"none", "same-origin"}
            ):
                return 403, {"error": "Use the local preview."}
            try:
                event = {
                    "rawPath": "/demo" + path,
                    "requestContext": {"stage": "demo", "http": {"method": method}},
                    "body": body.decode(),
                    "isBase64Encoded": False,
                }
            except UnicodeError:
                return 422, {"error": "Use UTF-8 JSON."}
            response = handler(event, None)
            data = json.loads(response["body"])
            if path == "/locations" and response["statusCode"] == 200:
                data["execution"] = "Local Lambda package"
            return response["statusCode"], data

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", port), Preview) as server:
        print(
            f"Local Lambda package | http://127.0.0.1:{server.server_port}", flush=True
        )
        server.serve_forever()


def start():
    from .release import Stop, package

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dynamodb-local",
        action="store_true",
        help="Use an existing WinterSenseLocal table at 127.0.0.1:8000.",
    )
    args = parser.parse_args()
    if sys.platform != "linux" or sys.version_info[:2] != (3, 12):
        raise SystemExit("Use Linux x86_64 with Python 3.12 for this ZIP.")
    root = Path(__file__).resolve().parents[1]
    if not (root / "frontend/dist/index.html").is_file():
        raise SystemExit("Build the frontend with npm --prefix frontend run build.")
    try:
        data = package()
    except (Stop, OSError, KeyError, zipfile.BadZipFile):
        raise SystemExit(
            "Rebuild the local Lambda package with bash infrastructure/prepare.sh."
        ) from None
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("AWS_")
        and key not in {"FORECAST_TABLE", "DYNAMODB_LOCAL"}
    }
    env.update(
        EXPLANATION_PROVIDER="deterministic",
        AWS_EC2_METADATA_DISABLED="true",
        AWS_CONFIG_FILE=os.devnull,
        AWS_SHARED_CREDENTIALS_FILE=os.devnull,
    )
    if args.dynamodb_local:
        env.update(DYNAMODB_LOCAL="1", FORECAST_TABLE="WinterSenseLocal")
    with TemporaryDirectory() as directory:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            z.extractall(directory)
        # Load the real index and backend from the ZIP before loading the HTTP adapter.
        # The service never imports site-packages from the laptop's virtual environment.
        worker = """
import sys,runpy
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from index import handler
import backend.api
assert Path(backend.api.__file__).resolve().is_relative_to(Path.cwd())
local=runpy.run_path(sys.argv[1],run_name="backend.local")['Local']
serve=runpy.run_path(sys.argv[2])['serve']
try: serve(handler,local,8789)
except KeyboardInterrupt: pass
"""
        status = subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                "-S",
                "-c",
                worker,
                str(root / "backend/local.py"),
                str(Path(__file__).resolve()),
            ],
            env=env,
            cwd=directory,
        )
        raise SystemExit(status.returncode)


if __name__ == "__main__":
    try:
        start()
    except KeyboardInterrupt:
        pass

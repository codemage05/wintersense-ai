"""Loopback development server. Never expose this to the internet."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from .api import dispatch

ROOT = Path(__file__).resolve().parents[1] / "frontend" / "dist"


class Local(BaseHTTPRequestHandler):
    dispatch = staticmethod(dispatch)

    def reply(self, code, payload, mime):
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        path = urlsplit(self.path).path
        if self.command == "GET" and (path == "/" or path.startswith("/assets/")):
            file = (ROOT / ("index.html" if path == "/" else path[1:])).resolve()
            types = {
                ".html": "text/html",
                ".js": "text/javascript",
                ".css": "text/css",
                ".woff2": "font/woff2",
            }
            if file.is_relative_to(ROOT) and file.is_file() and file.suffix in types:
                return self.reply(200, file.read_bytes(), types[file.suffix])
            return self.reply(
                404, b"Run npm --prefix frontend run build first.", "text/plain"
            )
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            size = -1
        body = self.rfile.read(size) if 0 <= size <= 4096 else b"X" * 4097
        code, data = self.dispatch(self.command, path, body)
        self.reply(
            code,
            json.dumps(data, default=str, allow_nan=False).encode(),
            "application/json",
        )

    do_POST = do_GET


if __name__ == "__main__":
    print("WinterSense AI at http://127.0.0.1:8787", flush=True)
    ThreadingHTTPServer(("127.0.0.1", 8787), Local).serve_forever()

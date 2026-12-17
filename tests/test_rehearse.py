import json
from types import SimpleNamespace

import pytest

from backend.api import handler
from backend.local import Local
from infrastructure import rehearse


@pytest.fixture
def preview(monkeypatch):
    import http.server

    seen = []

    def mock_server(address, cls):
        assert address[0] == "127.0.0.1"
        seen.append(cls)
        return SimpleServer()

    class SimpleServer:
        server_port = 8789

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def serve_forever(self):
            pass

    monkeypatch.setattr(http.server, "ThreadingHTTPServer", mock_server)
    rehearse.serve(handler, Local, 8789)
    adapter = object.__new__(seen[0])
    adapter.headers = {"Host": "127.0.0.1:8789"}
    adapter.server = SimpleNamespace(server_port=8789)
    return adapter


def test_label_and_payload(preview, monkeypatch):
    monkeypatch.setenv("EXPLANATION_PROVIDER", "deterministic")
    assert (
        preview.dispatch("GET", "/locations", b"")[1]["execution"]
        == "Local Lambda package"
    )
    body = {
        "location_id": 1269843,
        "date": "2026-12-18",
        "duration": 90,
        "mode": "replay",
        "earliest": "06:00",
        "latest": "18:00",
    }
    code, res = preview.dispatch("POST", "/recommendations", json.dumps(body).encode())
    assert code == 200 and res["best"]["proxy"] == 51.9
    assert preview.dispatch("POST", "/recommendations", b"\xff")[0] == 422


@pytest.mark.parametrize(
    "header",
    [
        {"Host": "foreign.test"},
        {"Origin": "https://foreign.test"},
        {"Sec-Fetch-Site": "cross-site"},
    ],
)
def test_no_cross_origin(preview, header):
    preview.headers.update(header)
    assert preview.dispatch("GET", "/locations", b"")[0] == 403

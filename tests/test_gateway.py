import json

import httpx
import pytest
from botocore.credentials import Credentials

from backend.api import handler
from infrastructure.cloud import HOST, Gateway, permitted


def test_signed_replay(monkeypatch):
    monkeypatch.setenv("EXPLANATION_PROVIDER", "deterministic")

    def handle(req):
        assert req.url.host == "0123456789.execute-api.us-east-1.amazonaws.com"
        assert req.url.path == "/demo/recommendations"
        assert "/us-east-1/execute-api/aws4_request" in req.headers["authorization"]
        assert req.headers["x-amz-security-token"] == "test-session"
        event = {
            "rawPath": req.url.path,
            "requestContext": {"stage": "demo", "http": {"method": req.method}},
            "body": req.read().decode(),
        }
        res = handler(event, None)
        return httpx.Response(res["statusCode"], content=res["body"])

    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        gw = Gateway(
            "0123456789", Credentials("TEST", "test-only", "test-session"), client
        )
        plan = dict(
            location_id=1269843,
            date="2026-12-18",
            mode="replay",
            duration=90,
            earliest="06:00",
            latest="18:00",
        )
        code, out = gw.dispatch("POST", "/recommendations", json.dumps(plan).encode())
        assert code == 200 and out["best"]["proxy"] == 51.90


def test_no_foreign_hosts():
    with pytest.raises(ValueError):
        Gateway("example.org/", None, None)


def test_no_arbitrary_routes():
    gw = Gateway("0123456789", None, None)
    assert gw.dispatch("POST", "/health", b"")[0] == 404
    assert gw.dispatch("GET", "//example.org", b"")[0] == 404
    assert gw.dispatch("POST", "/recommendations", b"x" * 4097)[0] == 413


@pytest.mark.parametrize(
    "bad",
    [
        {"Origin": "https://example.org"},
        {"Host": "example.org"},
        {"Content-Type": "text/plain"},
        {"Sec-Fetch-Site": "cross-site"},
    ],
)
def test_local_origin(bad):
    headers = {
        "Origin": "http://" + HOST,
        "Host": HOST,
        "Content-Type": "application/json",
    }
    assert permitted(headers, "POST")
    assert not permitted(headers | bad, "POST")


@pytest.mark.parametrize(
    "response,expected", [(403, 403), (429, 429), (307, 502), (500, 502)]
)
def test_gateway_failure(response, expected):
    with httpx.Client(
        transport=httpx.MockTransport(
            lambda req: httpx.Response(response, text="sensitive diagnostic")
        )
    ) as client:
        gw = Gateway("0123456789", Credentials("TEST", "test-only"), client)
        code, body = gw.dispatch("GET", "/health", b"")
        assert code == expected and "sensitive" not in str(body)


def test_signed_planner_loopback(monkeypatch):
    """A real frontend request crosses the signer's HTTP boundary. AWS is simulated."""
    from http.server import ThreadingHTTPServer
    from threading import Thread

    from infrastructure import cloud

    monkeypatch.setenv("EXPLANATION_PROVIDER", "deterministic")

    def forward(req):
        assert "AWS4-HMAC-SHA256" in req.headers["authorization"]
        event = {
            "rawPath": req.url.path,
            "requestContext": {"stage": "demo", "http": {"method": req.method}},
            "body": req.read().decode(),
        }
        res = handler(event, None)
        return httpx.Response(res["statusCode"], content=res["body"])

    with (
        ThreadingHTTPServer(("127.0.0.1", 0), cloud.SignedPlanner) as server,
        httpx.Client(transport=httpx.MockTransport(forward)) as upstream,
    ):
        server.gateway = Gateway(
            "0123456789",
            Credentials("TEST", "test-only", "dummy-session-value"),
            upstream,
        )
        monkeypatch.setattr(cloud, "HOST", f"127.0.0.1:{server.server_port}")
        origin = "http://" + cloud.HOST
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with httpx.Client(base_url=origin, trust_env=False) as local:
                assert local.get("/health").json()["status"] == "ok"
                assert len(local.get("/locations").json()["locations"]) == 8
                body = dict(
                    location_id=1269843,
                    date="2026-12-18",
                    mode="replay",
                    duration=90,
                    earliest="06:00",
                    latest="18:00",
                )
                assert (
                    local.post(
                        "/recommendations",
                        json=body,
                        headers={"Origin": "https://example.org"},
                    ).status_code
                    == 403
                )
                actual = local.post(
                    "/recommendations", json=body, headers={"Origin": origin}
                )
                assert actual.json()["best"]["proxy"] == 51.90
                assert (
                    "dummy-session-value" not in actual.text
                    and "authorization" not in actual.headers
                )
        finally:
            server.shutdown()
            thread.join()


def test_discovery(monkeypatch, tmp_path):
    from types import SimpleNamespace

    from infrastructure import deploy
    from infrastructure.cloud import discover

    account = "123456789012"
    responses = {
        "sts": SimpleNamespace(
            get_caller_identity=lambda: dict(
                Account=account,
                UserId="DEV",
                Arn=f"arn:aws:iam::{account}:user/hackathon-dev",
            )
        ),
        "cloudformation": SimpleNamespace(
            describe_stacks=lambda StackName: {
                "Stacks": [
                    {
                        "StackStatus": "CREATE_COMPLETE",
                        "Outputs": [
                            dict(OutputKey="ApiId", OutputValue="0123456789"),
                            dict(
                                OutputKey="FunctionArn",
                                OutputValue=f"arn:aws:lambda:us-east-1:{account}:function:wintersense-planner",
                            ),
                        ],
                    }
                ]
            }
        ),
    }
    monkeypatch.setattr(deploy, "ROOT", tmp_path)
    responses["freetier"] = SimpleNamespace(
        get_account_plan_state=lambda: dict(
            accountId=account, accountPlanType="FREE", accountPlanStatus="ACTIVE"
        )
    )
    calls = []
    monkeypatch.setattr(
        deploy, "check_plan", lambda p, a: calls.append((p["accountPlanType"], a))
    )
    anchor = tmp_path / "wintersense-iam" / "target.json"
    anchor.parent.mkdir()
    session = SimpleNamespace(client=responses.get)
    with pytest.raises(ValueError, match="mismatch"):
        discover(session)
    target = deploy.fingerprint(responses["sts"].get_caller_identity())
    anchor.write_text(json.dumps(dict(user=target, api="0123456789")))
    assert discover(session) == "0123456789"
    assert calls == [("FREE", account)]
    monkeypatch.setattr(
        responses["sts"],
        "get_caller_identity",
        lambda: dict(Account=account, Arn=f"arn:aws:iam::{account}:root"),
    )
    with pytest.raises(ValueError):
        discover(session)

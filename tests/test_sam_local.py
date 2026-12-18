"""Local contracts. Docker acceptance is run separately by sam.sh start and smoke."""

import io
import json
import os
import runpy
import sys
from types import SimpleNamespace
from zipfile import ZipFile

import httpx
import pytest

from backend import api
from infrastructure import sam_local as local


@pytest.fixture
def adapter(monkeypatch):
    monkeypatch.setenv("AWS_SAM_LOCAL", "true")
    monkeypatch.setenv("EXPLANATION_PROVIDER", "deterministic")
    monkeypatch.setitem(sys.modules, "index", api)
    return runpy.run_path(str(local.TEMPLATE.with_name("sam_entry.py")))["handler"]


@pytest.mark.parametrize("name,plan", list(local.cases()))
def test_sam_contract_replays(adapter, name, plan, monkeypatch):
    monkeypatch.setattr(api, "cached", lambda *_: pytest.fail("live data requested"))
    event = local.event_for(plan)
    assert event["routeKey"] == "POST /recommendations"
    response = adapter(event, SimpleNamespace(aws_request_id="test-invocation"))
    assert response["statusCode"] == 200
    local.verify_transport(response["headers"])
    assert response["headers"]["x-wintersense-invocation"] == "test-invocation"
    data = json.loads(response["body"])
    local.verify_case(name, plan, data)
    data["provider"] = "Bedrock"
    with pytest.raises(local.Failure):
        local.verify_case(name, plan, data)


def test_no_runtime_claim_outside_sam(adapter, monkeypatch):
    event = local.event_for({})
    with pytest.raises(ValueError):
        adapter(event | {"version": "1.0"}, None)
    monkeypatch.delenv("AWS_SAM_LOCAL")
    with pytest.raises(RuntimeError):
        adapter(event, None)
    plain = api.handler(event, None)
    assert plain["statusCode"] == 422
    with pytest.raises(local.Failure):
        local.verify_transport(plain["headers"])


def test_invokes_use_real_events_and_built_template(tmp_path, monkeypatch, adapter):
    monkeypatch.setattr(local, "EVENTS", tmp_path)
    monkeypatch.setattr(local, "checked_package", lambda: b"checked")
    local.stage()
    seen = []

    def cli(*args, capture):
        assert args[:5] == (
            "local",
            "invoke",
            "Planner",
            "--template",
            str(local.BUILD / "template.yaml"),
        )
        assert args[5] == "--event" and capture
        event = json.loads(local.Path(args[6]).read_text())
        seen.append(json.loads(event["body"]))
        return json.dumps(adapter(event, SimpleNamespace(aws_request_id="sample")))

    monkeypatch.setattr(local, "sam", cli)
    local.invoke()
    assert len(seen) == 3 and seen == [p for _, p in local.cases()]


def test_missing_native_dependency_stops_before_docker(tmp_path, monkeypatch):
    monkeypatch.setattr(local, "BUILD", tmp_path)
    (tmp_path / "template.yaml").touch()
    package = io.BytesIO()
    with ZipFile(package, "w") as z:
        z.writestr("pydantic_core/test.so", b"library")
    monkeypatch.setattr(local.release, "package", package.getvalue)
    with pytest.raises(local.Failure, match="test.so"):
        local.verify_build()


def test_bad_artifact_path(monkeypatch):
    package = io.BytesIO()
    with ZipFile(package, "w") as z:
        z.writestr("../secret", b"blocked")
    monkeypatch.setattr(local.release, "package", package.getvalue)
    with pytest.raises(local.Failure, match="Unsafe"):
        local.checked_package()


def test_environment_is_private(monkeypatch):
    monkeypatch.setattr(os, "environ", dict(os.environ))
    for key in (
        "AWS_PROFILE",
        "AWS_ACCESS_KEY_ID",
        "AWS_SECRET_ACCESS_KEY",
        "AWS_SESSION_TOKEN",
        "AWS_CONTAINER_CREDENTIALS_RELATIVE_URI",
        "AWS_WEB_IDENTITY_TOKEN_FILE",
        "AWS_CONFIG_FILE",
        "AWS_SHARED_CREDENTIALS_FILE",
        "VITE_API_BASE",
        "EXPLANATION_PROVIDER",
        "FORECAST_TABLE",
        "DYNAMODB_LOCAL",
    ):
        os.environ[key] = "sentinel"
    os.environ["DOCKER_HOST"] = "local-docker"
    local.isolate()
    assert "sentinel" not in os.environ.values()
    assert os.environ["AWS_EC2_METADATA_DISABLED"] == "true"
    assert (
        os.environ["AWS_SHARED_CREDENTIALS_FILE"]
        == os.environ["AWS_CONFIG_FILE"]
        == os.devnull
    )
    assert os.environ["SAM_CLI_TELEMETRY"] == "0"
    assert os.environ["DOCKER_HOST"] == "local-docker"
    assert os.environ["EXPLANATION_PROVIDER"] == "deterministic"


@pytest.mark.parametrize("correct", [True, False])
def test_http_acceptance(monkeypatch, adapter, correct):
    Client = httpx.Client
    paths = []

    def handle(req):
        paths.append(req.url.path)
        assert req.url.host == "127.0.0.1" and req.url.port == 3000
        assert "authorization" not in req.headers
        event = {
            "version": "2.0",
            "rawPath": req.url.path,
            "body": req.content.decode(),
            "requestContext": {"http": {"method": req.method}},
        }
        response = (
            adapter(event, SimpleNamespace(aws_request_id=str(len(paths))))
            if correct
            else api.handler(event, None)
        )
        return httpx.Response(
            response["statusCode"], headers=response["headers"], text=response["body"]
        )

    def client(**kwargs):
        assert not kwargs["trust_env"]
        return Client(transport=httpx.MockTransport(handle), **kwargs)

    monkeypatch.setattr(httpx, "Client", client)
    if correct:
        local.smoke()
        assert paths == ["/health", "/locations"] + ["/recommendations"] * 4
    else:
        with pytest.raises(local.Failure, match="invocation"):
            local.smoke()
        assert paths == ["/health"]


def test_start_sequence_stops_on_failed_invoke(monkeypatch):
    calls = []
    monkeypatch.setattr(sys, "argv", ["sam_local", "start"])
    monkeypatch.setattr(local, "isolate", lambda: None)
    monkeypatch.setattr(local, "build", lambda: calls.append("build"))

    def fail():
        calls.append("invoke")
        raise local.Failure("no Docker")

    monkeypatch.setattr(local, "invoke", fail)
    monkeypatch.setattr(
        os,
        "execvp",
        lambda *args: pytest.fail("API started despite an invocation failure"),
    )
    with pytest.raises(local.Failure, match="Docker"):
        local.main()
    assert calls == ["build", "invoke"]


def test_api_loopback_and_no_deploy(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["sam_local", "api"])
    monkeypatch.setattr(local, "isolate", lambda: None)
    monkeypatch.setattr(local, "verify_build", lambda: None)
    calls = []
    monkeypatch.setattr(os, "execvp", lambda _, args: calls.append(args))
    local.main()
    (args,) = calls
    assert args[:3] == ["sam", "local", "start-api"]
    assert args[args.index("--host") + 1] == "127.0.0.1"
    assert args[args.index("--port") + 1] == "3000"
    assert args[args.index("--warm-containers") + 1] == "EAGER"
    assert "--profile" not in args

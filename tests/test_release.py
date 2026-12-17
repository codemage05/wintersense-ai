import base64
import hashlib
import json
from unittest.mock import MagicMock

import pytest

from backend.api import dispatch
from infrastructure import release as r

DATA = b"test package"
CFG = dict(
    Handler="index.handler",
    Runtime="python3.12",
    Role="test:role/WinterSenseRuntime",
    State="Active",
    RevisionId="test-version",
    LastUpdateStatus="Successful",
    Environment={
        "Variables": {
            "FORECAST_TABLE": "WinterSenseForecast",
            "EXPLANATION_PROVIDER": "deterministic",
        }
    },
)
AFTER = CFG | dict(CodeSha256=base64.b64encode(hashlib.sha256(DATA).digest()).decode())


def test_safe_default(monkeypatch):
    monkeypatch.setattr(r, "package", lambda: DATA)
    monkeypatch.setattr("sys.argv", ["release"])
    session = MagicMock()
    monkeypatch.setattr(r.boto3, "Session", session)
    r.main()
    session.assert_not_called()


def test_version_and_hash():
    c = MagicMock()
    c.get_function_configuration.side_effect = [CFG, AFTER]
    r.publish(c, DATA)
    c.update_function_code.assert_called_once_with(
        FunctionName="wintersense-planner",
        ZipFile=DATA,
        RevisionId="test-version",
        Publish=False,
    )
    c.get_waiter.assert_called_once_with("function_updated")


def test_skip_if_unchanged():
    c = MagicMock()
    c.get_function_configuration.return_value = AFTER
    r.publish(c, DATA)
    c.update_function_code.assert_not_called()


def test_unverified():
    c = MagicMock()
    c.get_function_configuration.return_value = CFG
    with pytest.raises(r.Stop, match="not verified"):
        r.publish(c, DATA)


def test_configuration_mismatch():
    c = MagicMock()
    c.get_function_configuration.return_value = CFG | {"Role": "other"}
    with pytest.raises(r.Stop):
        r.publish(c, DATA)
    c.update_function_code.assert_not_called()


@pytest.mark.parametrize("second", ["DynamoDB hit", "Memory hit"])
def test_cloud_checks(monkeypatch, second):
    monkeypatch.setattr(r.time, "sleep", lambda _: None)
    monkeypatch.setenv("EXPLANATION_PROVIDER", "deterministic")
    labels = iter(["DynamoDB write", second])

    def f(method, path, body):
        if body and json.loads(body)["mode"] == "live":
            return 200, {"provenance": {"cache": next(labels)}}
        return dispatch(method, path, body)

    gw = MagicMock()
    gw.dispatch.side_effect = f
    if second == "DynamoDB hit":
        r.smoke(gw)
    else:
        with pytest.raises(r.Stop, match="reuse"):
            r.smoke(gw)
    assert gw.dispatch.call_count == 6

import json
from types import SimpleNamespace

from infrastructure import preflight

ARN = "arn:aws:iam::123456789012:user/hackathon-dev"


def fake_cli(monkeypatch, identity=ARN, deny=False):
    called = []

    def run(cmd, **options):
        pair = tuple(cmd[1:3])
        called.append(pair)
        assert cmd[cmd.index("--profile") + 1] == "hackathon"
        assert cmd[cmd.index("--region") + 1] == "us-east-1"
        assert options["capture_output"]

        def response(obj):
            return SimpleNamespace(returncode=0, stdout=json.dumps(obj), stderr="")

        if pair == ("sts", "get-caller-identity"):
            return response(identity)
        if deny:
            return SimpleNamespace(returncode=1, stderr="AccessDenied " + ARN)
        if pair == ("iam", "simulate-principal-policy"):
            return response({"EvaluationResults": [{"EvalDecision": "implicitDeny"}]})
        if pair == ("logs", "describe-log-groups"):
            return response([])
        return SimpleNamespace(returncode=1, stderr="ResourceNotFoundException " + ARN)

    monkeypatch.setattr(preflight.subprocess, "run", run)
    return called


def test_wrong_identity_stops(monkeypatch, capsys):
    calls = fake_cli(monkeypatch, identity=ARN.replace("user/hackathon-dev", "root"))
    assert preflight.main() == 1 and len(calls) == 1
    assert "123456789012" not in capsys.readouterr().out


def test_read_only_and_sanitised(monkeypatch, capsys):
    calls = fake_cli(monkeypatch)
    assert preflight.main() == 0
    output = capsys.readouterr().out
    assert "implicitDeny" in output and "Table | absent" in output
    assert "123456789012" not in output
    assert set(calls) == {
        ("sts", "get-caller-identity"),
        ("iam", "get-role"),
        ("cloudformation", "describe-stacks"),
        ("lambda", "get-function-configuration"),
        ("dynamodb", "describe-table"),
        ("logs", "describe-log-groups"),
        ("iam", "simulate-principal-policy"),
    }


def test_access_denied_is_not_absence(monkeypatch, capsys):
    fake_cli(monkeypatch, deny=True)
    preflight.main()
    output = capsys.readouterr().out
    assert "Table | access denied" in output and "absent" not in output
    assert "123456789012" not in output and "unavailable" in output

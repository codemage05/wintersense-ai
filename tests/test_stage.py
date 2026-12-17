import json
import runpy
import subprocess
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from infrastructure import admin, stage

ACCOUNT = "123456789012"
DEV = {"Arn": f"arn:aws:iam::{ACCOUNT}:user/dev/hackathon-dev", "UserId": "AIDAEXAMPLE"}
PLAN = {
    "accountId": ACCOUNT,
    "accountPlanType": "FREE",
    "accountPlanStatus": "ACTIVE",
    "accountPlanRemainingCredits": {"unit": "USD", "amount": 64.0},
    "accountPlanExpirationDate": "2027-02-01T00:00:00Z",
}
OP = {"Account": ACCOUNT, "UserId": "admin-session"}
TEMPLATE = (stage.ROOT / "infrastructure/template.yaml").read_text()
STACK = "arn:aws:cloudformation:us-east-1:123456789012:stack/wintersense/ex"
NOW = datetime(2026, 12, 17, tzinfo=UTC)


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    class Clock(datetime):
        @classmethod
        def now(cls, *args):
            return NOW

    monkeypatch.setattr(admin, "datetime", Clock)


def responses(monkeypatch, **overrides):
    replies = {
        "get-caller-identity": OP,
        "get-user": {"User": DEV},
        "get-account-plan-state": PLAN,
        "validate-template": {},
        "create-stack": {"StackId": STACK},
        "wait": None,
        "describe-stacks": {
            "Stacks": [{"StackId": STACK, "StackStatus": "CREATE_COMPLETE"}]
        },
    }
    replies.update(overrides)
    calls = []

    def cli(command, **kwargs):
        assert command[0] == "aws" and "--profile" not in command
        assert command[command.index("--region") + 1] == "us-east-1"
        assert kwargs["check"] and kwargs["capture_output"]
        calls.append(command)
        reply = replies[command[2]]
        if isinstance(reply, str):
            raise subprocess.CalledProcessError(1, command, stderr=reply + ACCOUNT)
        return SimpleNamespace(stdout=json.dumps(reply) if reply is not None else "")

    monkeypatch.setattr(subprocess, "run", cli)
    monkeypatch.setattr("sys.argv", ["wintersense-stack.py", "--create"])
    return calls


def test_generated_script(tmp_path, monkeypatch, capsys):
    dest = tmp_path / "wintersense-stack.py"
    monkeypatch.setattr(stage, "DEST", dest)
    monkeypatch.setattr(stage, "package", lambda: b"ok")
    monkeypatch.setattr(stage, "aws", lambda *args: DEV)
    stage.main()
    source = dest.read_text()
    assert ACCOUNT not in source and DEV["UserId"] not in source
    assert TEMPLATE in source
    calls = responses(monkeypatch)
    monkeypatch.setattr("datetime.datetime", admin.datetime)
    runpy.run_path(str(dest), run_name="__main__")
    assert [cmd[2] for cmd in calls] == [
        "get-caller-identity",
        "get-user",
        "get-account-plan-state",
        "validate-template",
        "create-stack",
        "wait",
        "describe-stacks",
    ]
    create = calls[4]
    assert create[create.index("--template-body") + 1] == TEMPLATE
    assert create[create.index("--stack-name") + 1] == "wintersense"
    assert "CAPABILITY_NAMED_IAM" in create and "ROLLBACK" in create
    assert STACK in calls[5] and STACK in calls[6]
    out = capsys.readouterr().out
    assert ACCOUNT not in out and "Stack | CREATE_COMPLETE" in out


def test_read_only_default(monkeypatch):
    calls = responses(monkeypatch)
    monkeypatch.setattr("sys.argv", ["wintersense-stack.py"])
    admin.main(admin.fingerprint(DEV), TEMPLATE)
    assert len(calls) == 4 and calls[-1][2] == "validate-template"


@pytest.mark.parametrize(
    "change",
    [
        {"accountId": "other"},
        {"accountPlanType": "PAID"},
        {"accountPlanStatus": "EXPIRED"},
        {"accountPlanStatus": "NOT_STARTED"},
        {"accountPlanExpirationDate": "2026-12-16T00:00:00Z"},
        {"accountPlanExpirationDate": "bad"},
        {"accountPlanRemainingCredits": {"unit": "USD", "amount": 0}},
    ],
)
def test_plan_blocks_before_write(monkeypatch, change):
    calls = responses(monkeypatch, **{"get-account-plan-state": PLAN | change})
    with pytest.raises(SystemExit):
        admin.main(admin.fingerprint(DEV), TEMPLATE)
    assert len(calls) == 3


@pytest.mark.parametrize(
    "changes",
    [
        {"get-caller-identity": OP | {"Account": "wrong"}},
        {"get-caller-identity": OP | {"UserId": DEV["UserId"]}},
        {"get-user": {"User": DEV | {"UserId": "replaced"}}},
        {"get-account-plan-state": "AccessDenied"},
        {"validate-template": "ValidationError"},
    ],
)
def test_account_and_cli_errors(monkeypatch, changes):
    calls = responses(monkeypatch, **changes)
    with pytest.raises(SystemExit) as reason:
        admin.main(admin.fingerprint(DEV), TEMPLATE)
    assert ACCOUNT not in str(reason.value) and len(calls) <= 4


def test_unreviewed_template(monkeypatch):
    calls = responses(monkeypatch)
    with pytest.raises(SystemExit, match="Template differs"):
        admin.main(admin.fingerprint(DEV), TEMPLATE + "extra")
    assert not calls


@pytest.mark.parametrize(
    "change",
    [
        {"create-stack": "AlreadyExistsException"},
        {"wait": "ROLLBACK_COMPLETE"},
        {
            "describe-stacks": {
                "Stacks": [{"StackId": STACK, "StackStatus": "ROLLBACK_COMPLETE"}]
            }
        },
    ],
)
def test_no_false_success_or_retry(monkeypatch, capsys, change):
    calls = responses(monkeypatch, **change)
    with pytest.raises(SystemExit) as reason:
        admin.main(admin.fingerprint(DEV), TEMPLATE)
    assert ACCOUNT not in str(reason.value)
    assert "CREATE_COMPLETE" not in capsys.readouterr().out
    assert [cmd[2] for cmd in calls].count("create-stack") == 1

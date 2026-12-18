"""Exercise the actual generated launcher. No subprocess reaches AWS."""

import json
import re
import runpy
import shutil
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from infrastructure import deploy, policies, stage

ACCOUNT = "123456789012"
DEV = {
    "Account": ACCOUNT,
    "Arn": f"arn:aws:iam::{ACCOUNT}:user/dev/hackathon-dev",
    "UserId": "AIDATEST",
}
PLAN = {
    "accountId": ACCOUNT,
    "accountPlanType": "FREE",
    "accountPlanStatus": "ACTIVE",
    "accountPlanRemainingCredits": {"unit": "USD", "amount": 64.0},
    "accountPlanExpirationDate": "2027-02-01T00:00:00Z",
}
API = {
    "ApiId": "0123456789",
    "Name": "wintersense-signed",
    "ProtocolType": "HTTP",
    "Tags": {"Project": "WinterSense"},
}
SID = f"arn:aws:cloudformation:us-east-1:{ACCOUNT}:stack/wintersense/example"
FN = f"arn:aws:lambda:us-east-1:{ACCOUNT}:function:wintersense-planner"
ROLE = f"arn:aws:iam::{ACCOUNT}:role/WinterSenseRuntime"
TEMPLATE = deploy.template()


@pytest.fixture
def box(monkeypatch, tmp_path):
    class Clock(datetime):
        @classmethod
        def now(cls, *args):
            return datetime(2026, 12, 17, tzinfo=UTC)

    monkeypatch.setattr(deploy, "datetime", Clock)
    folder = tmp_path / "infrastructure"
    folder.mkdir()
    for name in ["template.yaml", "runtime-trust.json", "runtime-policy.json"]:
        shutil.copy(stage.ROOT / "infrastructure" / name, folder / name)
    monkeypatch.setattr(stage, "ROOT", tmp_path)
    monkeypatch.setattr(deploy, "ROOT", tmp_path)
    monkeypatch.setattr(stage, "DEST", tmp_path / "wintersense-stack.py")
    monkeypatch.setattr(stage, "package", lambda: b"ok")
    monkeypatch.setattr(stage, "aws", lambda *args: DEV)
    stage.main()
    replies = {
        "get-caller-identity": DEV,
        "get-account-plan-state": PLAN,
        "get-apis": {"Items": []},
        "create-api": API,
        "get-api": API,
        "get-routes": {"Items": []},
        "get-integrations": {"Items": []},
        "get-stages": {"Items": []},
        "get-role": {"Role": {"Arn": ROLE}},
        "validate-template": {},
        "create-stack": {"StackId": SID},
        "wait": None,
        "describe-stacks": {
            "Stacks": [
                {
                    "StackId": SID,
                    "StackStatus": "CREATE_COMPLETE",
                    "Outputs": [
                        {"OutputKey": "ApiId", "OutputValue": API["ApiId"]},
                        {"OutputKey": "FunctionArn", "OutputValue": FN},
                    ],
                }
            ]
        },
        "describe-stack-events": {"StackEvents": []},
    }
    calls = []

    def cli(command, **kwargs):
        assert command[0] == "aws"
        assert command[command.index("--profile") + 1] == "hackathon"
        assert command[command.index("--region") + 1] == "us-east-1"
        assert kwargs["capture_output"] and kwargs["env"]["AWS_MAX_ATTEMPTS"] == "1"
        calls.append(command)
        reply = replies[command[2]]
        if isinstance(reply, str):
            return SimpleNamespace(returncode=1, stderr=reply + ACCOUNT)
        return SimpleNamespace(
            returncode=0, stdout=json.dumps(reply) if reply is not None else ""
        )

    monkeypatch.setattr(deploy.subprocess, "run", cli)

    def run(*flags):
        monkeypatch.setattr("sys.argv", ["wintersense-stack.py", *flags])
        runpy.run_path(str(stage.DEST), run_name="__main__")

    return SimpleNamespace(
        run=run, calls=calls, replies=replies, folder=tmp_path / "wintersense-iam"
    )


def test_handoff(box, capsys):
    source = stage.DEST.read_text()
    assert ACCOUNT not in source and DEV["UserId"] not in source
    assert ACCOUNT in (box.folder / "runtime-policy.json").read_text()
    assert json.loads((box.folder / "01-start.json").read_text()) == policies.first()
    box.run()
    assert [cmd[2] for cmd in box.calls] == [
        "get-caller-identity",
        "get-account-plan-state",
        "get-apis",
    ]
    box.run("--create-api")
    assert box.calls[-1][2] == "create-api" and "--target" not in box.calls[-1]
    assert json.loads((box.folder / "02-deploy.json").read_text()) == policies.deploy(
        ACCOUNT, API["ApiId"]
    )
    box.run("--create")
    create = box.calls[-3]
    assert create[2] == "create-stack" and "--capabilities" not in create
    assert create[create.index("--template-body") + 1] == TEMPLATE
    assert "ParameterKey=Gateway,ParameterValue=0123456789" in create
    assert "ROLLBACK" in create and "--resource-types" in create
    assert SID in box.calls[-1] and SID in box.calls[-2]
    out = capsys.readouterr().out
    assert ACCOUNT not in out and "Stack | CREATE_COMPLETE" in out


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
def test_plan_blocks(box, change):
    box.replies["get-account-plan-state"] = PLAN | change
    with pytest.raises(SystemExit):
        box.run("--create-api")
    assert len(box.calls) == 2


@pytest.mark.parametrize(
    "problem",
    [
        "AccessDenied",
        "Account verification is in progress",
        "PendingVerification",
        "unknown",
    ],
)
def test_fail_closed(box, problem, capsys):
    box.replies["create-api"] = problem
    with pytest.raises(SystemExit) as reason:
        box.run("--create-api")
    assert ACCOUNT not in str(reason.value) + capsys.readouterr().out
    assert [c[2] for c in box.calls].count("create-api") == 1
    assert not (box.folder / "02-deploy.json").exists()
    if "verification" in problem.lower():
        assert "Stay local" in str(reason.value)


def test_user_changed(box):
    box.replies["get-caller-identity"] = DEV | {"UserId": "other"}
    with pytest.raises(SystemExit, match="identity changed"):
        box.run("--create-api")
    assert len(box.calls) == 1


def test_unreviewed_template(box):
    (deploy.ROOT / "infrastructure/template.yaml").write_text(TEMPLATE + "extra")
    with pytest.raises(SystemExit, match="Template differs"):
        box.run("--create")
    assert not box.calls


def test_no_name_only_adoption(box):
    box.replies["get-apis"] = {"Items": [API]}
    with pytest.raises(SystemExit, match="collision"):
        box.run("--create-api")
    assert box.calls[-1][2] == "get-apis"


def test_reissue_files_without_writing(box):
    box.run("--create-api")
    box.replies["get-apis"] = {"Items": [API]}
    box.run("--create-api")
    assert [c[2] for c in box.calls].count("create-api") == 1


@pytest.mark.parametrize(
    "issue",
    [
        {"get-routes": {"Items": [{"AuthorizationType": "NONE"}]}},
        {"get-api": API | {"Tags": {}}},
        {"get-role": {"Role": {"Arn": "wrong"}}},
        {"validate-template": {"Capabilities": ["CAPABILITY_IAM"]}},
        {"get-api": API | {"ApiId": "abcdefghij"}},
    ],
)
def test_unexpected_resource(box, issue):
    box.run("--create-api")
    box.replies.update(issue)
    with pytest.raises(SystemExit):
        box.run("--create")
    assert "create-stack" not in [c[2] for c in box.calls]


@pytest.mark.parametrize(
    "failure",
    [
        {"create-stack": "AlreadyExistsException"},
        {"wait": "ROLLBACK_COMPLETE"},
        {
            "describe-stacks": {
                "Stacks": [{"StackId": SID, "StackStatus": "ROLLBACK_COMPLETE"}]
            }
        },
    ],
)
def test_no_false_success(box, capsys, failure):
    box.run("--create-api")
    box.replies.update(failure)
    box.replies["describe-stack-events"] = {
        "StackEvents": [
            {
                "ResourceType": "AWS::Lambda::Function",
                "ResourceStatus": "CREATE_FAILED",
                "ResourceStatusReason": "Account verification " + ACCOUNT,
            }
        ]
    }
    with pytest.raises(SystemExit) as reason:
        box.run("--create")
    out = capsys.readouterr().out
    assert ACCOUNT not in str(reason.value) + out and "CREATE_COMPLETE" not in out
    assert [c[2] for c in box.calls].count("create-stack") == 1
    if "wait" in failure:
        assert "Stay local" in out


def test_scope_and_quota():
    assert set(re.findall(r"Type: (AWS::[\w:]+)", TEMPLATE)) == set(policies.TYPES)
    assert (
        "AWS::IAM::" not in TEMPLATE
        and TEMPLATE.count("AuthorizationType: AWS_IAM") == 3
    )
    doc = policies.deploy(ACCOUNT, API["ApiId"])
    assert len(json.dumps(doc, separators=(",", ":"))) < 6144
    for s in doc["Statement"]:
        for a in s["Action"]:
            assert "*" not in a
            if a.startswith("iam:"):
                assert a in ["iam:PassRole", "iam:GetRole"] and s["Resource"] == ROLE
            if a == "iam:PassRole":
                assert (
                    s["Condition"]["StringEquals"]["iam:PassedToService"]
                    == "lambda.amazonaws.com"
                )
            if a.startswith("apigateway:"):
                assert "/apis/0123456789" in str(s["Resource"])
            if a == "execute-api:Invoke":
                assert len(s["Resource"]) == 3 and "*" not in str(s["Resource"])
            if a == "cloudformation:CreateStack":
                assert s["Condition"]["Null"]["cloudformation:ResourceTypes"] == "false"
    assert "apigateway:POST" in str(policies.first()) and "iam:" not in str(
        policies.first()
    )


def test_demo_grant_has_no_writes(box):
    box.run("--create-api")
    doc = json.loads((box.folder / "03-demo.json").read_text())
    assert {a for s in doc["Statement"] for a in s["Action"]} == {
        "freetier:GetAccountPlanState",
        "cloudformation:DescribeStacks",
        "execute-api:Invoke",
    }


def test_invalid_api_rejected():
    with pytest.raises(ValueError):
        policies.deploy(ACCOUNT, "*")


PAID = dict(
    PLAN,
    accountPlanType="PAID",
    accountPlanExpirationDate=None,
    accountPlanRemainingCredits={"amount": 48.0, "unit": "USD"},
)


def test_paid_read_only(box, capsys):
    box.replies["get-account-plan-state"] = PAID
    box.run()
    output = capsys.readouterr().out
    assert ACCOUNT not in output and "PAID ACTIVE" in output and "USD 48.00" in output
    assert [c[2] for c in box.calls] == [
        "get-caller-identity",
        "get-account-plan-state",
        "get-apis",
    ]
    assert not (box.folder / "target.json").exists()


@pytest.mark.parametrize("flag", ["--create-api", "--create"])
def test_ordinary_writes_stay_blocked_for_paid_plans(box, flag):
    box.replies["get-account-plan-state"] = PAID
    with pytest.raises(SystemExit, match="Deployment blocked"):
        box.run(flag)
    assert len(box.calls) == 2
    with pytest.raises(SystemExit, match="Deployment blocked"):
        deploy.check_plan(PAID, ACCOUNT)


def test_explicit_disabled_check_never_deploys(box, capsys):
    disabled = API | {"DisableExecuteApiEndpoint": True}
    box.replies.update({"get-account-plan-state": PAID, "create-api": disabled})
    box.run("--create-disabled-api")
    create = box.calls[-1]
    assert create[2] == "create-api" and "--disable-execute-api-endpoint" in create
    assert not {"--target", "--route-key", "--credentials-arn"}.intersection(create)
    assert "default endpoint disabled" in capsys.readouterr().out
    box.replies["get-apis"] = {"Items": [disabled]}
    box.run()
    with pytest.raises(SystemExit, match="already recorded"):
        box.run("--create-disabled-api")
    assert [c[2] for c in box.calls].count("create-api") == 1
    assert not (box.folder / "02-deploy.json").exists()
    assert not (box.folder / "03-demo.json").exists()


@pytest.mark.parametrize(
    "balance",
    [
        None,
        {},
        {"unit": "USD", "amount": 0},
        {"unit": "USD", "amount": True},
        {"unit": "USD", "amount": float("nan")},
        {"unit": "USD", "amount": "48.0"},
    ],
)
def test_no_disabled_check_for_invalid_balance(box, balance):
    box.replies["get-account-plan-state"] = PAID | {
        "accountPlanRemainingCredits": balance
    }
    with pytest.raises(SystemExit, match="positive USD"):
        box.run("--create-disabled-api")
    assert len(box.calls) == 2


def test_disabled_check_uncertain_result(box):
    box.replies["get-account-plan-state"] = PAID
    with pytest.raises(SystemExit, match="unconfirmed"):
        box.run("--create-disabled-api")
    assert (box.folder / "target.json").exists()
    assert not (box.folder / "02-deploy.json").exists()


def test_paid_verification_refusal_is_not_retried(box):
    box.replies.update(
        {
            "get-account-plan-state": PAID,
            "create-api": "Account verification is in progress",
        }
    )
    with pytest.raises(SystemExit, match="Stay local") as stop:
        box.run("--create-disabled-api")
    assert ACCOUNT not in str(stop.value)
    assert [cmd[2] for cmd in box.calls].count("create-api") == 1
    assert not (box.folder / "target.json").exists()

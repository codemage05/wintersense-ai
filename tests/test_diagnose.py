import json
from types import SimpleNamespace
from urllib.parse import quote

import pytest

from infrastructure import diagnose as d
from infrastructure import policies

ACCOUNT = "123456789012"
ARN = f"arn:aws:iam::{ACCOUNT}:user/dev/hackathon-dev"
POLICY = f"arn:aws:iam::{ACCOUNT}:policy/WinterSenseTerminal"


def test_expected_policy_matches_launcher():
    assert d.canonical(policies.first()) == d.canonical(d.expected())
    assert d.canonical(policies.first()) != d.canonical(
        policies.deploy(ACCOUNT, "0123456789")
    )


def test_no_writes(monkeypatch):
    monkeypatch.setattr(
        d.subprocess, "run", lambda *args, **kwargs: pytest.fail("CLI write attempted")
    )
    with pytest.raises(d.Unavailable):
        d.read("apigatewayv2", "create-api")


@pytest.mark.parametrize(
    "message,summary",
    [
        (
            "Not authorized to perform apigateway:POST because no identity-based policy allows",
            "no identity-based allow",
        ),
        (
            "explicit deny in a service control policy",
            "explicit deny / organization policy",
        ),
        ("Account is currently being verified", "account verification"),
        ("iam:CreateServiceLinkedRole not allowed", "iam:CreateServiceLinkedRole"),
        ("unknown reason", "no specific cause disclosed"),
    ],
)
def test_full_check(monkeypatch, capsys, message, summary):
    event = dict(
        userIdentity={"arn": ARN},
        eventSource="apigateway.amazonaws.com",
        eventName="CreateApi",
        awsRegion="us-east-1",
        requestParameters={"name": d.NAME},
        errorCode="AccessDenied",
        errorMessage=message + " " + ARN + " secret",
    )
    events = [
        event | {"requestParameters": {"name": "other"}, "errorMessage": "other"},
        event | {"userIdentity": {"arn": "other"}, "errorMessage": "other"},
        event,
    ]
    data = {
        "get-caller-identity": {"Account": ACCOUNT, "Arn": ARN},
        "get-apis": {"Items": []},
        "get-role": "absent",
        "list-attached-user-policies": {
            "AttachedPolicies": [{"PolicyName": d.POLICY, "PolicyArn": POLICY}]
        },
        "get-policy": {"Policy": {"DefaultVersionId": "v1"}},
        "get-policy-version": {
            "PolicyVersion": {"Document": quote(json.dumps(policies.first()))}
        },
        "lookup-events": {
            "Events": [{"CloudTrailEvent": json.dumps(e)} for e in events]
        },
    }

    def fake(cmd, **kwargs):
        assert cmd[cmd.index("--profile") + 1] == "hackathon"
        assert cmd[cmd.index("--region") + 1] == "us-east-1"
        assert kwargs["capture_output"] and cmd[2] in data
        if cmd[2] == "get-role":
            return SimpleNamespace(returncode=1, stderr=b"NoSuchEntity secret")
        return SimpleNamespace(returncode=0, stdout=json.dumps(data[cmd[2]]).encode())

    monkeypatch.setattr(d.subprocess, "run", fake)
    assert d.main() == 0
    out = capsys.readouterr().out
    assert ACCOUNT not in out and "secret" not in out and "arn:" not in out
    assert "matches 01-start" in out and "role | absent" in out
    assert "project match" in out and summary in out


def test_partial_failure(monkeypatch, capsys):
    def reader(service, operation, *args):
        if service == "sts":
            return {"Arn": ARN, "Account": ACCOUNT}
        if operation == "list-attached-user-policies":
            return {"AttachedPolicies": []}
        if service == "cloudtrail":
            return {"Events": []}
        raise d.Unavailable("read denied")

    monkeypatch.setattr(d, "read", reader)
    d.main()
    result = capsys.readouterr().out
    assert (
        "no direct attachment" in result
        and "no matching event" in result
        and "read denied" in result
    )


def test_review_boundary_and_tag_without_leaking_values(monkeypatch):
    def fake(service, operation, *args):
        if operation == "get-user":
            return {
                "User": {
                    "UserName": d.USER,
                    "PermissionsBoundary": {"PermissionsBoundaryArn": "sensitive"},
                }
            }
        assert operation == "lookup-events"
        event = {
            "eventSource": "apigateway.amazonaws.com",
            "eventName": "CreateApi",
            "eventTime": "2026-12-18T12:00:00Z",
            "awsRegion": d.REGION,
            "userIdentity": {"arn": ARN},
            "errorCode": "AccessDenied",
            "requestParameters": {"name": d.NAME, "tags": {"Project": "sensitive"}},
        }
        return {"Events": [{"CloudTrailEvent": json.dumps(event)}]}

    monkeypatch.setattr(d, "read", fake)
    project = {}
    assert d.boundary() == "present, inspect privately"
    summary = d.history(ARN, project)
    assert "project tag differs" in summary and "sensitive" not in summary
    assert project == {"time": "2026-12-18T12:00:00Z"}
    assert "matches" in d.request_detail({"tags": {"Project": "WinterSense"}})
    assert "unavailable" in d.request_detail({})


@pytest.mark.parametrize("match", [False, True])
def test_role_correlation_is_limited_to_gateway_and_caller(monkeypatch, match):
    event = {
        "eventName": "CreateServiceLinkedRole",
        "eventSource": "iam.amazonaws.com",
        "userIdentity": {"arn": ARN},
        "requestParameters": {"aWSServiceName": "ops.apigateway.amazonaws.com"},
        "errorCode": "AccessDenied",
        "errorMessage": "iam:CreateServiceLinkedRole sensitive",
    }
    unrelated = [
        event | {"userIdentity": {"arn": "other"}},
        event | {"requestParameters": {"aWSServiceName": "unrelated"}},
    ]

    def fake(service, operation, *args):
        assert (service, operation) == ("cloudtrail", "lookup-events")
        assert "AttributeKey=EventName,AttributeValue=CreateServiceLinkedRole" in args
        assert (
            int(args[args.index("--end-time") + 1])
            - int(args[args.index("--start-time") + 1])
            == 240
        )
        return {
            "Events": [
                {"CloudTrailEvent": json.dumps(e)}
                for e in unrelated + ([event] if match else [])
            ]
        }

    monkeypatch.setattr(d, "read", fake)
    assert "inconclusive" in d.related_role(ARN, None)
    output = d.related_role(ARN, "2026-12-18T12:00:00Z")
    assert "sensitive" not in output and ARN not in output
    assert ("iam:CreateServiceLinkedRole" in output) == match
    assert ("inconclusive" in output) != match

"""WinterSense CreateApi diagnosis. Run locally with python3 -I. No dependencies beyond AWS CLI v2.

No writes, policy simulation, credential display, inference or API invocations.
Only fixed labels and status categories are printed. Do not share raw CloudTrail data.
"""

import argparse
import json
import os
import re
import subprocess
from datetime import UTC, datetime, timedelta
from urllib.parse import unquote

USER = "hackathon-dev"
REGION = "us-east-1"
NAME = "wintersense-signed"
POLICY = "WinterSenseTerminal"
BASE = "arn:aws:apigateway:us-east-1::/apis"
# Deliberately closed list, including only read operations.
READS = {
    ("sts", "get-caller-identity"),
    ("apigatewayv2", "get-apis"),
    ("iam", "list-attached-user-policies"),
    ("iam", "get-policy"),
    ("iam", "get-policy-version"),
    ("iam", "get-role"),
    ("iam", "get-user"),
    ("cloudtrail", "lookup-events"),
}


class Unavailable(Exception):
    pass


def read(service, operation, *args):
    if (service, operation) not in READS:
        raise Unavailable("unsupported check")
    try:
        res = subprocess.run(
            [
                "aws",
                service,
                operation,
                *args,
                "--profile",
                "hackathon",
                "--region",
                REGION,
                "--no-cli-pager",
                "--no-cli-auto-prompt",
                "--output",
                "json",
                "--cli-connect-timeout",
                "5",
                "--cli-read-timeout",
                "12",
            ],
            capture_output=True,
            check=False,
            timeout=32,
            env={
                **os.environ,
                "AWS_IGNORE_CONFIGURED_ENDPOINT_URLS": "true",
                "AWS_MAX_ATTEMPTS": "1",
            },
        )
        if res.returncode:
            detail = res.stderr.lower()
            if b"nosuchentity" in detail:
                raise Unavailable("absent")
            if b"accessdenied" in detail or b"not authorized" in detail:
                raise Unavailable("read denied")
            if b"expired" in detail:
                raise Unavailable("session expired")
            raise Unavailable("CLI request unavailable")
        return json.loads(res.stdout)
    except (subprocess.TimeoutExpired, OSError, ValueError):
        raise Unavailable("read unavailable") from None


def expected():
    return {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Action": "freetier:GetAccountPlanState",
                "Resource": "*",
            },
            {"Effect": "Allow", "Action": "apigateway:GET", "Resource": BASE},
            {
                "Effect": "Allow",
                "Action": "apigateway:POST",
                "Resource": BASE,
                "Condition": {
                    "StringEquals": {
                        "apigateway:Request/ApiName": NAME,
                        "aws:RequestTag/Project": "WinterSense",
                    }
                },
            },
        ],
    }


def canonical(doc):
    # Tolerate the IAM editor's formatting, statement IDs and one-element lists.
    if isinstance(doc, str):
        doc = json.loads(doc if doc.lstrip().startswith("{") else unquote(doc))

    def normalize(v):
        if isinstance(v, dict):
            return {k: normalize(x) for k, x in v.items() if k != "Sid"}
        if isinstance(v, list):
            items = [normalize(x) for x in v]
            return (
                items[0]
                if len(items) == 1
                else sorted(items, key=lambda x: json.dumps(x, sort_keys=True))
            )
        return v

    return normalize(doc)


def policy(account):
    attached = read("iam", "list-attached-user-policies", "--user-name", USER)[
        "AttachedPolicies"
    ]
    arn = next((p["PolicyArn"] for p in attached if p["PolicyName"] == POLICY), None)
    if arn is None:
        return "no direct attachment found"
    if not arn.startswith("arn:aws:iam::" + account + ":policy/"):
        return "unexpected policy owner"
    meta = read("iam", "get-policy", "--policy-arn", arn)["Policy"]
    live = read(
        "iam",
        "get-policy-version",
        "--policy-arn",
        arn,
        "--version-id",
        meta["DefaultVersionId"],
    )["PolicyVersion"]["Document"]
    if canonical(live) == canonical(expected()):
        return "attached, default version matches 01-start"
    return "attached, default version differs from 01-start"


def inventory():
    apis = [x for x in read("apigatewayv2", "get-apis")["Items"] if x["Name"] == NAME]
    if not apis:
        return "none found"
    if len(apis) == 1 and apis[0].get("DisableExecuteApiEndpoint") is True:
        return "found with default endpoint disabled, do not retry"
    return "name in use, do not retry"


def service_role():
    read(
        "iam",
        "get-role",
        "--role-name",
        "AWSServiceRoleForAPIGateway",
        "--query",
        "Role.RoleName",
    )
    return "present"


def classify(event):
    # Never echo remote fields. A generic denial should remain inconclusive.
    code = str(event.get("errorCode") or "").lower()
    message = str(event.get("errorMessage") or "").lower()
    if not code and not message:
        return "no recorded error, inspect the API inventory"
    text = code + " " + message
    hints = []
    for term, label in (
        ("iam:createservicelinkedrole", "iam:CreateServiceLinkedRole"),
        ("iam:passrole", "iam:PassRole"),
        ("apigateway:post", "apigateway:POST"),
        ("apigateway:put", "apigateway:PUT"),
        ("apigateway:tagresource", "tag permission"),
        ("explicit deny", "explicit deny"),
        ("no identity-based policy", "no identity-based allow"),
        ("permissions boundary", "permissions boundary"),
        ("service control policy", "organization policy"),
        ("session policy", "session policy"),
        ("awsserviceroleforapigateway", "API Gateway service role"),
        ("pendingverification", "verification pending"),
        ("account verification", "account verification"),
        ("being verified", "account verification"),
        ("verification is in progress", "verification pending"),
        ("account is restricted", "account restriction"),
        ("account is blocked", "account restriction"),
        ("operation not allowed", "operation not allowed"),
        ("not subscribed", "subscription restriction"),
    ):
        if term in text and label not in hints:
            hints.append(label)
    if hints:
        return "record mentions " + " / ".join(hints)
    if any(
        x in text
        for x in (
            "unauthorized",
            "accessdenied",
            "forbidden",
            "not authorized",
            "access denied",
        )
    ):
        return "access denied, no specific cause disclosed"
    return "other error, inspect privately"


def boundary():
    user = read("iam", "get-user", "--user-name", USER)["User"]
    if not isinstance(user, dict) or user.get("UserName") != USER:
        return "unexpected response, inconclusive"
    return (
        "present, inspect privately"
        if user.get("PermissionsBoundary")
        else "none on user"
    )


def related_role(arn, time):
    # Correlation only. A service-side decision may have no visible IAM event.
    if not time:
        return "no project event time, inconclusive"
    when = datetime.fromisoformat(time)
    if when.tzinfo is None:
        return "no time zone, inconclusive"
    center = int(when.timestamp())
    rows = read(
        "cloudtrail",
        "lookup-events",
        "--lookup-attributes",
        "AttributeKey=EventName,AttributeValue=CreateServiceLinkedRole",
        "--start-time",
        str(center - 120),
        "--end-time",
        str(center + 120),
        "--max-items",
        "50",
    )["Events"]
    for row in rows:
        event = json.loads(row["CloudTrailEvent"])
        if (
            event.get("eventSource") != "iam.amazonaws.com"
            or event.get("eventName") != "CreateServiceLinkedRole"
        ):
            continue
        identity = event.get("userIdentity") or {}
        if identity.get("arn") != arn and identity.get("invokedBy") not in (
            "apigateway.amazonaws.com",
            "ops.apigateway.amazonaws.com",
        ):
            continue
        params = event.get("requestParameters") or {}
        if not any(
            k.lower() == "awsservicename" and v == "ops.apigateway.amazonaws.com"
            for k, v in params.items()
        ):
            continue
        if event.get("errorCode") or event.get("errorMessage"):
            return "nearby API Gateway role event, " + classify(event)
        return "nearby API Gateway role event, no recorded error"
    return "no matching role event visible within two minutes, inconclusive"


def request_detail(params):
    tags = params.get("tags")
    if not isinstance(tags, dict):
        return "project tag unavailable"
    if "Project" not in tags:
        return "Project tag not visible"
    return (
        "project tag matches"
        if tags["Project"] == "WinterSense"
        else "project tag differs"
    )


def history(arn, project=None):
    since = int((datetime.now(UTC) - timedelta(hours=48)).timestamp())
    rows = read(
        "cloudtrail",
        "lookup-events",
        "--lookup-attributes",
        "AttributeKey=EventName,AttributeValue=CreateApi",
        "--start-time",
        str(since),
        "--max-items",
        "50",
    )["Events"]
    candidate = None
    for row in rows:
        event = json.loads(row["CloudTrailEvent"])
        if (
            event.get("eventSource") != "apigateway.amazonaws.com"
            or event.get("eventName") != "CreateApi"
        ):
            continue
        if (
            event.get("awsRegion") != REGION
            or (event.get("userIdentity") or {}).get("arn") != arn
        ):
            continue
        params = event.get("requestParameters") or {}
        if params.get("name") == NAME:
            if project is not None:
                project["time"] = event.get("eventTime")
                return (
                    "project match, " + request_detail(params) + ", " + classify(event)
                )
            return "project match, " + classify(event)
        if not params.get("name") and candidate is None:
            candidate = classify(event)
    if candidate:
        return "same caller, project name missing, " + candidate
    return "no matching event visible in the past 48 hours"


def main(related=False):
    print("WinterSense | read-only | us-east-1")
    try:
        who = read("sts", "get-caller-identity")
        account = who["Account"]
        arn = who["Arn"]
        if not re.fullmatch(r"[0-9]{12}", account) or not re.fullmatch(
            rf"arn:aws:iam::{account}:user/(?:[\w+=,.@-]+/)*hackathon-dev", arn
        ):
            print("Unexpected caller. Stopped.")
            return 1
    except (Unavailable, KeyError, TypeError, AttributeError, ValueError):
        print("Identity read unavailable. Stopped.")
        return 1
    project = {} if related else None
    checks = [
        ("Project API", inventory),
        ("Starter policy", lambda: policy(account)),
        ("API Gateway service role", service_role),
        ("CloudTrail CreateApi", lambda: history(arn, project)),
    ]
    if related:
        checks.extend(
            [
                ("User permissions boundary", boundary),
                (
                    "CloudTrail service role",
                    lambda: related_role(arn, project.get("time")),
                ),
            ]
        )
    for label, check in checks:
        try:
            message = check()
        except Unavailable as err:
            message = str(err)
        except (ValueError, KeyError, TypeError, AttributeError, IndexError):
            message = "unexpected response, inconclusive"
        print(label, "|", message)
    print("Read-only check complete. No creation attempt.")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--related",
        action="store_true",
        help="Inspect the request tag, user boundary and nearby service role events",
    )
    raise SystemExit(main(parser.parse_args().related))

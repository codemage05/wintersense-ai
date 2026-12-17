"""Read-only deployment checks. No uploads, provisioning, or inference."""

import json
import re
import shutil
import subprocess
from pathlib import Path

PROFILE = "hackathon"
REGION = "us-east-1"
ROOT = Path(__file__).resolve().parents[1]


class CheckError(Exception):
    """Only fixed, shareable descriptions may be printed."""


def aws(service, operation, *args):
    command = [
        "aws",
        service,
        operation,
        *args,
        "--profile",
        PROFILE,
        "--region",
        REGION,
        "--output",
        "json",
        "--no-cli-pager",
        "--no-cli-auto-prompt",
        "--cli-connect-timeout",
        "5",
        "--cli-read-timeout",
        "10",
    ]
    try:
        res = subprocess.run(
            command, capture_output=True, text=True, timeout=24, check=False
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise CheckError("CLI unavailable or timed out") from exc
    # AWS errors can include ARNs, account IDs or URLs. Never echo raw output.
    if res.returncode:
        error = res.stderr.lower()
        if any(
            x in error
            for x in ("expired", "aws login", "login required", "invalidclienttokenid")
        ):
            raise CheckError("session expired or invalid")
        if "accessdenied" in error or "not authorized" in error:
            raise CheckError("access denied")
        if (
            "nosuchentity" in error
            or "resourcenotfoundexception" in error
            or (
                operation == "describe-stacks"
                and "validationerror" in error
                and "does not exist" in error
            )
        ):
            raise CheckError("absent")
        raise CheckError("CLI request failed")
    try:
        return json.loads(res.stdout)
    except ValueError as exc:
        raise CheckError("invalid CLI reply") from exc


def simulate(arn, action, resource, *context):
    args = [
        "--policy-source-arn",
        arn,
        "--action-names",
        action,
        "--resource-arns",
        resource,
    ]
    if context:
        args.extend(["--context-entries", *context])
    try:
        items = aws("iam", "simulate-principal-policy", *args).get(
            "EvaluationResults", []
        )
        if len(items) != 1 or items[0].get("MissingContextValues"):
            return "inconclusive"
        outcome = items[0].get("EvalDecision")
        return (
            outcome
            if outcome in ("allowed", "implicitDeny", "explicitDeny")
            else "inconclusive"
        )
    except CheckError as exc:
        return "unavailable (" + str(exc) + ")"


def main():
    print("WinterSense AWS review | hackathon | us-east-1 | read-only")
    print("SAM CLI", "found" if shutil.which("sam") else "optional, not found")
    print(
        "Local Lambda package",
        "present"
        if (ROOT / ".aws-sam/package/backend/api.py").is_file()
        else "not built",
    )
    try:
        arn = aws("sts", "get-caller-identity", "--query", "Arn")
    except CheckError as exc:
        print("Identity check stopped:", exc)
        return 1
    match = re.fullmatch(
        r"arn:aws:iam::([0-9]{12}):user/(?:[\w+=,.@-]+/)*hackathon-dev", arn or ""
    )
    if not match:
        print("Unexpected identity. Stopped before resource checks.")
        return 1
    account = match.group(1)
    print("Identity verified | hackathon-dev")
    # Only request attributes needed to identify collisions. Never fetch Lambda code.
    checks = [
        (
            "Runtime role",
            "iam",
            "get-role",
            "--role-name",
            "WinterSenseRuntime",
            "--query",
            "Role.RoleName",
        ),
        (
            "Provisioning role",
            "iam",
            "get-role",
            "--role-name",
            "WinterSenseProvisioner",
            "--query",
            "Role.RoleName",
        ),
        (
            "Stack",
            "cloudformation",
            "describe-stacks",
            "--stack-name",
            "wintersense",
            "--query",
            "Stacks[0].StackStatus",
        ),
        (
            "Lambda",
            "lambda",
            "get-function-configuration",
            "--function-name",
            "wintersense-planner",
            "--query",
            "FunctionName",
        ),
        (
            "Table",
            "dynamodb",
            "describe-table",
            "--table-name",
            "WinterSenseForecast",
            "--query",
            "Table.TableStatus",
        ),
        (
            "Log group",
            "logs",
            "describe-log-groups",
            "--log-group-name-prefix",
            "/aws/lambda/wintersense-planner",
            "--query",
            "logGroups[?logGroupName=='/aws/lambda/wintersense-planner'].logGroupName",
        ),
    ]
    for label, service, operation, *args in checks:
        try:
            found = aws(service, operation, *args)
            outcome = (
                "exists, review before reuse"
                if found
                else "absent"
                if found == []
                else "unknown"
            )
        except CheckError as exc:
            outcome = str(exc)
            if outcome == "session expired or invalid":
                print("Stopped:", outcome)
                return 1
        print(label + " | " + outcome)
    role = f"arn:aws:iam::{account}:role/WinterSenseProvisioner"
    stack = f"arn:aws:cloudformation:{REGION}:{account}:stack/wintersense/00000000-0000-0000-0000-000000000000"
    print(
        "Simulation CreateChangeSet |",
        simulate(
            arn,
            "cloudformation:CreateChangeSet",
            stack,
            f"ContextKeyName=cloudformation:RoleArn,ContextKeyValues={role},ContextKeyType=string",
        ),
    )
    print(
        "Simulation PassRole |",
        simulate(
            arn,
            "iam:PassRole",
            role,
            "ContextKeyName=iam:PassedToService,ContextKeyValues=cloudformation.amazonaws.com,ContextKeyType=string",
        ),
    )
    print("Simulation is advisory. No stack, role or policy was changed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

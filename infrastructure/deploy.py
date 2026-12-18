"""Pop!_OS deployment through the existing hackathon CLI profile. Default is read-only."""

import argparse
import hashlib
import json
import math
import os
import re
import subprocess
from datetime import datetime, timezone

from . import policies
from .preflight import PROFILE, REGION, ROOT

STACK = "wintersense"

REVIEWED = "c3fca0876168611fb09d3b3e37b1de884ebe566b82fef32c7f4fa416be3c8459"


def template():
    template = (ROOT / "infrastructure/template.yaml").read_text()
    if hashlib.sha256(template.encode()).hexdigest() != REVIEWED:
        raise SystemExit("Template differs from the reviewed version. Stopped.")
    return template


def fingerprint(identity):
    arn, uid = identity.get("Arn", ""), identity.get("UserId", "")
    if (
        not uid
        or arn.split(":")[4:5] != [identity.get("Account")]
        or not re.fullmatch(
            r"arn:aws:iam::[0-9]{12}:user/(?:[\w+=,.@-]+/)*hackathon-dev", arn
        )
    ):
        raise SystemExit("Expected the hackathon-dev IAM user. Stopped.")
    return hashlib.sha256((arn + "|" + uid).encode()).hexdigest()


def plan_type(plan, account):
    if plan.get("accountId") != account:
        raise SystemExit("Plan account mismatch. Stopped.")
    kind = plan.get("accountPlanType")
    if kind not in ("FREE", "PAID") or plan.get("accountPlanStatus") != "ACTIVE":
        raise SystemExit("Unknown or inactive account plan. Stopped.")
    return kind


def usd_balance(plan):
    balance = plan.get("accountPlanRemainingCredits")
    if isinstance(balance, dict) and balance.get("unit") == "USD":
        value = balance.get("amount")
        if (
            type(value) in (float, int)
            and 0 <= value <= 1_000_000
            and math.isfinite(value)
        ):
            return value
    return None


def check_plan(plan, account):
    """Guard the deployable gateway, stack creation, release and signed demo."""
    if plan_type(plan, account) != "FREE":
        raise SystemExit(
            "Plan | PAID ACTIVE. Deployment blocked by the project spending policy. "
            "Credits do not cap charges. Use the read-only check or local rehearsal."
        )
    now = datetime.now(timezone.utc)
    # Publication copy uses the earlier event close for the deployment review cutoff.
    if now >= datetime(2026, 12, 20, 18, 30, tzinfo=timezone.utc):
        raise SystemExit("Review current credit eligibility before deploying.")
    if plan.get("accountPlanExpirationDate") is not None:
        try:
            value = plan["accountPlanExpirationDate"]
            end = (
                value
                if isinstance(value, datetime)
                else datetime.fromisoformat(value.replace("Z", "+00:00"))
            )
            if end <= now:
                raise SystemExit("Free plan expired. Stopped.")
        except (ValueError, AttributeError, TypeError):
            raise SystemExit("Unexpected Free plan expiry. Stopped.") from None
        print("Plan ends (UTC) |", end.astimezone(timezone.utc).isoformat())
    if plan.get("accountPlanRemainingCredits") is not None:
        if not usd_balance(plan):
            raise SystemExit("Could not confirm a positive plan balance. Stopped.")
    print("Plan | FREE ACTIVE")


VERIFY = (
    "pendingverification",
    "account verification",
    "account is currently being verified",
    "account is being verified",
    "accountverification",
    "verification is in progress",
    "pending verification",
    "account needs to be verified",
    "optinrequired",
    "subscriptionrequired",
)


def failure(raw):
    text = raw.casefold()
    if any(token in text for token in VERIFY):
        return "AWS account or service verification pending. Stay local. Do not retry in a loop."
    if (
        "accessdenied" in text
        or "not authorized" in text
        or "unauthorizedoperation" in text
    ):
        return "Access denied. Review the scoped policy or account restrictions."
    if "alreadyexists" in text:
        return "Resource exists. Review the existing stack and API."
    return "AWS did not confirm success. Inspect the resource before retrying."


def aws(service, operation, *args):
    cmd = [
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
        "8",
        "--cli-read-timeout",
        "30",
    ]
    try:
        reply = subprocess.run(
            cmd,
            check=False,
            capture_output=True,
            text=True,
            env={
                **os.environ,
                "AWS_MAX_ATTEMPTS": "1",
                "AWS_IGNORE_CONFIGURED_ENDPOINT_URLS": "true",
            },
            timeout=3800 if operation == "wait" else 90,
        )
        if reply.returncode:
            raise SystemExit(f"Stopped at {operation}. " + failure(reply.stderr))
        return json.loads(reply.stdout) if reply.stdout.strip() else {}
    except (OSError, ValueError, subprocess.TimeoutExpired):
        raise SystemExit(
            f"No confirmed result for {operation}. Inspect AWS before retrying."
        ) from None


def matches(api):
    return (
        api.get("Name") == policies.NAME
        and api.get("ProtocolType") == "HTTP"
        and (api.get("Tags") or {}).get("Project") == "WinterSense"
        and re.fullmatch(policies.API_PATTERN, api.get("ApiId", ""))
    )


def first_step(account, target, create, *, disabled=False):
    existing = [
        api
        for api in aws("apigatewayv2", "get-apis")["Items"]
        if api["Name"] == policies.NAME
    ]
    stamp = ROOT / "wintersense-iam" / "target.json"
    if existing:
        if len(existing) != 1 or not matches(existing[0]) or not stamp.is_file():
            raise SystemExit(
                "Name collision. Inspect the existing gateway. No new API requested."
            )
        api = existing[0]
        if json.loads(stamp.read_text()) != {"user": target, "api": api["ApiId"]}:
            raise SystemExit("Saved API does not match. Stopped.")
        if not create:
            print("Recorded project API found. Read-only check passed. No changes.")
            return
        if disabled or api.get("DisableExecuteApiEndpoint"):
            raise SystemExit(
                "An API is already recorded. No new request or endpoint change."
            )
    elif not create:
        print(
            "No existing WinterSense API. Read-only check passed. Create permission remains untested."
        )
        return
    else:
        if stamp.exists():
            raise SystemExit(
                "A previous target is recorded. Check its state before creating a new API."
            )
        api = aws(
            "apigatewayv2",
            "create-api",
            "--name",
            policies.NAME,
            "--protocol-type",
            "HTTP",
            "--tags",
            json.dumps(policies.TAG),
            *(["--disable-execute-api-endpoint"] if disabled else []),
        )
        if not matches(api):
            raise SystemExit(
                "API creation unconfirmed. Check API Gateway before retrying."
            )
        policies.save(stamp.parent, stamp.name, {"user": target, "api": api["ApiId"]})
        if disabled:
            if api.get("DisableExecuteApiEndpoint") is not True:
                raise SystemExit(
                    "API recorded. Endpoint setting unconfirmed. Inspect API Gateway before any further action."
                )
            print(
                "HTTP API created | default endpoint disabled | no stage, routes or integrations requested."
            )
            print("Creation check complete. Keep the stack and release on hold.")
            return
    policies.save(
        stamp.parent, "02-deploy.json", policies.deploy(account, api["ApiId"])
    )
    policies.save(stamp.parent, "03-demo.json", policies.demo(account, api["ApiId"]))
    print(
        "Project HTTP API identified. Review runtime role and replace the start policy with 02-deploy.json."
    )


def check_gateway(target):
    stamp = ROOT / "wintersense-iam" / "target.json"
    if not stamp.exists():
        raise SystemExit("No project API recorded. Complete the API step first.")
    saved = json.loads(stamp.read_text())
    api = saved["api"]
    if saved["user"] != target or not re.fullmatch(policies.API_PATTERN, api):
        raise SystemExit("Unexpected target. Stopped.")
    found = aws("apigatewayv2", "get-api", "--api-id", api)
    if (
        not matches(found)
        or found.get("ApiId") != api
        or found.get("DisableExecuteApiEndpoint")
    ):
        raise SystemExit("Unexpected API. Stopped.")
    for resource in ["routes", "integrations", "stages"]:
        if aws("apigatewayv2", "get-" + resource, "--api-id", api)["Items"]:
            raise SystemExit("API already in use. Check the stack and skip creation.")
    return api


def show_failure(stack_id):
    try:
        events = aws(
            "cloudformation", "describe-stack-events", "--stack-name", stack_id
        )["StackEvents"]
    except SystemExit:
        return
    for event in reversed(events):
        if event.get("ResourceStatus") == "CREATE_FAILED":
            reason = event.get("ResourceStatusReason", "")
            if "cancel" in reason.lower():
                continue
            kind = event.get("ResourceType")
            print(
                "Failed resource |",
                kind if kind in policies.TYPES else "stack",
                "|",
                failure(reason),
            )
            break


def create_stack(account, target, body):
    api = check_gateway(target)
    role = aws("iam", "get-role", "--role-name", "WinterSenseRuntime")["Role"]
    if role.get("Arn") != f"arn:aws:iam::{account}:role/WinterSenseRuntime":
        raise SystemExit("Unexpected Lambda role. Stopped.")
    result = aws("cloudformation", "validate-template", "--template-body", body)
    if result.get("Capabilities"):
        raise SystemExit("Template requested an unexpected capability.")
    sid = aws(
        "cloudformation",
        "create-stack",
        "--stack-name",
        STACK,
        "--template-body",
        body,
        "--parameters",
        "ParameterKey=Gateway,ParameterValue=" + api,
        "--resource-types",
        *policies.TYPES,
        "--on-failure",
        "ROLLBACK",
    )["StackId"]
    print("Creation requested. Waiting for CloudFormation...", flush=True)
    try:
        aws("cloudformation", "wait", "stack-create-complete", "--stack-name", sid)
        stack = aws("cloudformation", "describe-stacks", "--stack-name", sid)["Stacks"][
            0
        ]
        outputs = {o["OutputKey"]: o["OutputValue"] for o in stack.get("Outputs", [])}
        if (
            stack.get("StackId") != sid
            or stack.get("StackStatus") != "CREATE_COMPLETE"
            or outputs.get("ApiId") != api
            or outputs.get("FunctionArn")
            != f"arn:aws:lambda:us-east-1:{account}:function:wintersense-planner"
        ):
            raise SystemExit(
                "Stack or outputs unconfirmed. Inspect CloudFormation before uploading."
            )
    except SystemExit:
        show_failure(sid)
        raise
    print("Stack | CREATE_COMPLETE")


def main(target):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--create-disabled-api",
        action="store_true",
        help="Explicit creation test only. Empty HTTP API, default endpoint disabled, no deployment.",
    )
    group.add_argument(
        "--create-api", action="store_true", help="Create one empty project HTTP API."
    )
    group.add_argument(
        "--create",
        action="store_true",
        help="Create the IAM-free backend stack after policy replacement.",
    )
    args = parser.parse_args()
    try:
        body = template()
        caller = aws("sts", "get-caller-identity")
        if fingerprint(caller) != target:
            raise SystemExit("The developer identity changed. Stopped.")
        account = caller["Account"]
        plan = aws("freetier", "get-account-plan-state")
        kind = plan_type(plan, account)
        if not args.create and not args.create_api:
            balance = usd_balance(plan)
            amount = f"USD {balance:.2f}" if balance is not None else "unavailable"
            print(f"Plan | {kind} ACTIVE | plan credits {amount}")
            if kind == "PAID":
                print(
                    "Paid plan. Credits do not cap charges. Stack, release and signed demo remain blocked."
                )
            if args.create_disabled_api:
                if kind != "PAID" or not balance:
                    raise SystemExit(
                        "Disabled API check requires the reviewed active paid plan with positive USD plan credits."
                    )
                first_step(account, target, True, disabled=True)
            else:
                first_step(account, target, False)
            return
        check_plan(plan, account)
        if args.create:
            create_stack(account, target, body)
        else:
            first_step(account, target, args.create_api)
    except (OSError, KeyError, IndexError, ValueError, TypeError, AttributeError):
        raise SystemExit(
            "Incomplete AWS reply or local state. Inspect resources before retrying."
        ) from None

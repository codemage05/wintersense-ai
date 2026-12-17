"""CloudShell side of the WinterSense handoff. Uses the console AWS CLI session."""

import argparse
import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone

STACK = "wintersense"
REGION = "us-east-1"
REVIEWED = "3f905f37205599af9597b548ed1b6eaf2f7a543da305cca2e76a01989f7d16a2"


def check_template(template):
    if hashlib.sha256(template.encode()).hexdigest() != REVIEWED:
        raise SystemExit("Template differs from the reviewed version. Stopped.")


def fingerprint(identity):
    arn, uid = identity.get("Arn", ""), identity.get("UserId", "")
    if not uid or not re.fullmatch(
        r"arn:aws:iam::[0-9]{12}:user/(?:[\w+=,.@-]+/)*hackathon-dev", arn
    ):
        raise SystemExit("Expected the hackathon-dev IAM user. Stopped.")
    return hashlib.sha256((arn + "|" + uid).encode()).hexdigest()


def aws(service, operation, *args):
    # Discard raw errors, which can contain identifiers or signed URLs.
    command = [
        "aws",
        service,
        operation,
        *args,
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
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=True,
            timeout=3800 if operation == "wait" else 100,
        )
        return json.loads(result.stdout) if result.stdout.strip() else {}
    except (subprocess.SubprocessError, OSError, ValueError) as exc:
        hint = "Check the console session and permissions."
        detail = getattr(exc, "stderr", "") or ""
        if isinstance(detail, str) and "AlreadyExistsException" in detail:
            hint = "Stack already exists. Inspect its status."
        elif operation in ("wait", "create-stack", "describe-stacks"):
            hint = "Check CloudFormation > wintersense > Events before retrying."
        elif service == "freetier":
            hint = "Could not verify the Free plan. Keep your plan unchanged."
        raise SystemExit(f"Stopped at {service} {operation}. {hint}") from None


def check_plan(plan, account):
    if plan.get("accountId") != account:
        raise SystemExit("Plan account mismatch. Stopped.")
    if (
        plan.get("accountPlanType") != "FREE"
        or plan.get("accountPlanStatus") != "ACTIVE"
    ):
        raise SystemExit("Active Free plan required for this deployment. Stopped.")
    now = datetime.now(timezone.utc)
    # Publication copy uses the earlier event close for the deployment review cutoff.
    if now >= datetime(2026, 12, 20, 18, 30, tzinfo=timezone.utc):
        raise SystemExit("Review current credit eligibility before deploying.")
    if plan.get("accountPlanExpirationDate") is not None:
        try:
            end = datetime.fromisoformat(
                plan["accountPlanExpirationDate"].replace("Z", "+00:00")
            )
            if end <= now:
                raise SystemExit("Free plan expired. Stopped.")
        except (ValueError, AttributeError, TypeError):
            raise SystemExit("Unexpected Free plan expiry. Stopped.") from None
        print("Plan ends (UTC) |", end.astimezone(timezone.utc).isoformat())
    if plan.get("accountPlanRemainingCredits") is not None:
        balance = plan["accountPlanRemainingCredits"]
        if balance.get("unit") != "USD" or not (balance.get("amount", 0) > 0):
            raise SystemExit("Could not confirm a positive plan balance. Stopped.")
    print("Plan | FREE ACTIVE")


def main(target, template):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--create",
        action="store_true",
        help="Create the reviewed us-east-1 stack, with named IAM resources.",
    )
    args = parser.parse_args()
    check_template(template)
    operator = aws("sts", "get-caller-identity")
    user = aws("iam", "get-user", "--user-name", "hackathon-dev")["User"]
    if fingerprint(user) != target or user["Arn"].split(":")[4] != operator["Account"]:
        raise SystemExit("CloudShell and laptop accounts or users differ. Stopped.")
    if user["UserId"] == operator["UserId"]:
        raise SystemExit(
            "Use your authorised administrative console session for this step."
        )
    check_plan(aws("freetier", "get-account-plan-state"), operator["Account"])
    aws("cloudformation", "validate-template", "--template-body", template)
    print(
        "Account, developer and template verified | wintersense | us-east-1", flush=True
    )
    if not args.create:
        print("Read-only check complete. No stack created.")
        return
    # Create only. CloudFormation rejects an existing stack of the same name.
    result = aws(
        "cloudformation",
        "create-stack",
        "--stack-name",
        STACK,
        "--template-body",
        template,
        "--capabilities",
        "CAPABILITY_NAMED_IAM",
        "--on-failure",
        "ROLLBACK",
    )
    stack_id = result["StackId"]
    print("Creation requested. Waiting for CloudFormation...", flush=True)
    aws("cloudformation", "wait", "stack-create-complete", "--stack-name", stack_id)
    stack = aws("cloudformation", "describe-stacks", "--stack-name", stack_id)[
        "Stacks"
    ][0]
    if (
        stack.get("StackId") != stack_id
        or stack.get("StackStatus") != "CREATE_COMPLETE"
    ):
        raise SystemExit("Stack unconfirmed. Inspect CloudFormation before uploading.")
    print("Stack | CREATE_COMPLETE")

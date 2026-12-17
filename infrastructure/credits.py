"""Report only the account plan and WinterSense credit details. No writes or inference."""

import re
from datetime import UTC, datetime, timedelta
from decimal import Decimal, InvalidOperation

from .preflight import CheckError, aws

# Match complete names only. Absence is a reason for manual review, never proof of cover.
LABELS = {
    "Lambda": {"aws lambda", "awslambda"},
    "API Gateway": {"amazon api gateway", "amazonapigateway", "aws api gateway"},
    "DynamoDB": {"amazon dynamodb", "amazondynamodb"},
    "CloudWatch": {"amazon cloudwatch", "amazoncloudwatch", "aws cloudwatch"},
    "CloudWatch Logs": {
        "amazon cloudwatch logs",
        "amazoncloudwatchlogs",
        "aws cloudwatch logs",
    },
    "Data Transfer": {"aws data transfer", "awsdatatransfer", "amazon data transfer"},
    "Bedrock": {"amazon bedrock", "amazonbedrock"},
}


def time_value(raw):
    if raw is None:
        return None
    try:
        if isinstance(raw, (int, float)) or str(raw).isdigit():
            return datetime.fromtimestamp(int(raw), UTC)
        t = datetime.fromisoformat(raw)
        return t.astimezone(UTC) if t.tzinfo else None
    except (ValueError, OverflowError, TypeError, OSError):
        return None


def display_time(t):
    return t.strftime("%Y-%m-%d %H:%M UTC") if t else "unknown"


def dollars(raw):
    if not raw or raw.get("currencyCode") != "USD":
        return "unknown"
    try:
        value = Decimal(str(raw.get("currencyAmount")))
    except InvalidOperation:
        return "unknown"
    if not value.is_finite() or abs(value) > 1000000:
        return "unknown"
    return f"USD {value:.2f}"


def allowed(value, options):
    return value if value in options else "unknown"


def describe_credit(row, now):
    status = allowed(row.get("creditStatus"), ("ENABLED", "DISABLED"))
    start, end = map(time_value, (row.get("startDate"), row.get("endDate")))
    valid = "unknown"
    if (
        row.get("exhaustDate")
        or (end and end <= now)
        or (start and now < start)
        or status == "DISABLED"
    ):
        valid = "inactive or exhausted"
    elif start and end and status == "ENABLED":
        valid = "within dates"
    names = {
        s.strip().casefold()
        for s in row.get("applicableProductNames") or []
        if isinstance(s, str)
    }
    found = [label for label, aliases in LABELS.items() if aliases & names]
    return [
        f"{status} | {valid} | expires {display_time(end)}",
        f"Estimate {dollars(row.get('estimatedAmount'))} | last cycle {dollars(row.get('remainingAmount'))}",
        "Listed matches | " + (", ".join(found) or "none recognised, check console"),
        "Purchase restrictions | "
        + (
            "review in console"
            if row.get("purchaseTypeApplications") is not None
            else "none reported"
        ),
    ]


def main():
    print("WinterSense billing review | read only | no account or credit identifiers")
    try:
        arn = aws("sts", "get-caller-identity", "--query", "Arn")
        match = re.fullmatch(
            r"arn:aws:iam::([0-9]{12}):user/(?:[\w+=,.@-]+/)*hackathon-dev", arn or ""
        )
        if not match:
            print("Unexpected identity. Stopped.")
            return 1
        account = match.group(1)
    except CheckError as error:
        print("Identity unavailable |", error)
        return 1
    try:
        plan = aws("freetier", "get-account-plan-state")
        if plan.get("accountId", account) != account:
            raise CheckError("account mismatch")
        print(
            "Plan |",
            allowed(plan.get("accountPlanType"), ("PAID", "FREE")),
            allowed(
                plan.get("accountPlanStatus"), ("ACTIVE", "EXPIRED", "NOT_STARTED")
            ),
        )
        if plan.get("accountPlanExpirationDate"):
            print(
                "Plan expiry |",
                display_time(time_value(plan.get("accountPlanExpirationDate"))),
            )
    except CheckError as error:
        print("Plan unavailable |", error)
    now = datetime.now(UTC)
    try:
        rows = aws(
            "billing",
            "get-credits",
            "--account-id",
            account,
            "--start-date",
            str(int((now - timedelta(days=364)).timestamp())),
            "--no-payer-account-flag",
        ).get("credits", [])
        if not rows:
            raise CheckError("no records returned")
        for i, row in enumerate(rows, 1):
            if row.get("accountId") != account:
                raise CheckError("account mismatch")
            print("Credit", i)
            for line in describe_credit(row, now):
                print(" ", line)
    except CheckError as error:
        print("Credits unavailable |", error)
        print(
            "Use Billing > Credits with your existing billing access. Do not add IAM permissions for this check."
        )
        return 1
    print(
        "Matches indicate listed products only. Review missing names, restrictions, taxes and plan before deploying."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

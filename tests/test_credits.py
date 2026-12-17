from datetime import UTC, datetime

import pytest

from infrastructure import credits as c

ACCOUNT = "123456789012"
NOW = datetime(2026, 12, 17, tzinfo=UTC)
CREDIT = dict(
    creditId="private-code",
    accountId=ACCOUNT,
    description="secret",
    creditStatus="ENABLED",
    startDate="2026-12-01T00:00:00Z",
    endDate="2027-01-01T00:00:00Z",
    applicableProductNames=[
        "AWS Lambda",
        "Amazon DynamoDB",
        "Amazon API Gateway",
        "Amazon CloudWatch",
        "Amazon Bedrock Marketplace",
    ],
    estimatedAmount={"currencyCode": "USD", "currencyAmount": "210.45"},
)


def test_redacted_review(monkeypatch, capsys):
    calls = []

    def fake(service, operation, *args):
        calls.append((service, operation))
        if service == "sts":
            return f"arn:aws:iam::{ACCOUNT}:user/hackathon-dev"
        if service == "freetier":
            return {
                "accountPlanType": "FREE",
                "accountPlanStatus": "ACTIVE",
                "accountId": ACCOUNT,
            }
        assert "--no-payer-account-flag" in args
        return {"credits": [CREDIT]}

    monkeypatch.setattr(c, "aws", fake)
    assert c.main() == 0
    result = capsys.readouterr().out
    assert all(s not in result for s in (ACCOUNT, "secret", "private-code", "Bedrock"))
    assert (
        "USD 210.45" in result and "Lambda, API Gateway, DynamoDB, CloudWatch" in result
    )
    assert calls == [
        ("sts", "get-caller-identity"),
        ("freetier", "get-account-plan-state"),
        ("billing", "get-credits"),
    ]


@pytest.mark.parametrize(
    "override",
    [
        dict(creditStatus="DISABLED"),
        dict(endDate="2026-12-16T00:00:00Z"),
        dict(startDate="2026-12-19T00:00:00+00:00"),
        dict(exhaustDate=1),
    ],
)
def test_no_false_active(override):
    assert "inactive or exhausted" in c.describe_credit(CREDIT | override, NOW)[0]


def test_unknown_expiry_and_restricted():
    lines = c.describe_credit(
        CREDIT | dict(endDate=None, purchaseTypeApplications=["PRIVATE"]), NOW
    )
    assert "unknown" in lines[0] and "review in console" in lines[-1]


def test_denied(monkeypatch, capsys):
    def fake(service, *args):
        if service == "sts":
            return f"arn:aws:iam::{ACCOUNT}:user/hackathon-dev"
        raise c.CheckError("access denied")

    monkeypatch.setattr(c, "aws", fake)
    assert c.main() == 1 and "Use Billing" in capsys.readouterr().out


def test_epoch():
    assert c.time_value(0).year == 1970
    assert c.time_value("not a date") is None

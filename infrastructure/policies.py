"""Render the two successive versions of one administrator-managed user policy."""

import json
import re
from pathlib import Path

TYPES = [
    "AWS::DynamoDB::Table",
    "AWS::Logs::LogGroup",
    "AWS::Lambda::Function",
    "AWS::Lambda::Permission",
    "AWS::ApiGatewayV2::Integration",
    "AWS::ApiGatewayV2::Route",
    "AWS::ApiGatewayV2::Stage",
]
NAME = "wintersense-signed"
TAG = {"Project": "WinterSense"}
BASE = "arn:aws:apigateway:us-east-1::/apis"
CF = {"ForAnyValue:StringEquals": {"aws:CalledVia": "cloudformation.amazonaws.com"}}
API_PATTERN = r"[a-z0-9]{10}"


def allow(actions, resources, condition=None):
    stmt = dict(Effect="Allow", Action=actions.split(), Resource=resources)
    if condition:
        stmt["Condition"] = condition
    return stmt


def policy(*statements):
    return {"Version": "2012-10-17", "Statement": list(statements)}


def plan():
    return allow("freetier:GetAccountPlanState", "*")


def first():
    return policy(
        plan(),
        allow("apigateway:GET", BASE),
        allow(
            "apigateway:POST",
            BASE,
            {
                "StringEquals": {
                    "apigateway:Request/ApiName": NAME,
                    "aws:RequestTag/Project": TAG["Project"],
                }
            },
        ),
    )


def deploy(account, api):
    if not re.fullmatch(r"[0-9]{12}", account) or not re.fullmatch(API_PATTERN, api):
        raise ValueError("Invalid target")
    stack = f"arn:aws:cloudformation:us-east-1:{account}:stack/wintersense/*"
    fn = f"arn:aws:lambda:us-east-1:{account}:function:wintersense-planner"
    role = f"arn:aws:iam::{account}:role/WinterSenseRuntime"
    table = f"arn:aws:dynamodb:us-east-1:{account}:table/WinterSenseForecast"
    log = f"arn:aws:logs:us-east-1:{account}:log-group:/aws/lambda/wintersense-planner"
    api_path = BASE + "/" + api
    stage = api_path + "/stages/demo"
    invoke = f"arn:aws:execute-api:us-east-1:{account}:{api}/demo/"
    children = [api_path + "/integrations/*", api_path + "/routes/*", stage]
    return policy(
        plan(),
        allow(
            "cloudformation:ValidateTemplate",
            "*",
            {"StringEquals": {"aws:RequestedRegion": "us-east-1"}},
        ),
        allow(
            "cloudformation:CreateStack",
            stack,
            {
                "ForAllValues:StringEquals": {"cloudformation:ResourceTypes": TYPES},
                "Null": {
                    "cloudformation:ResourceTypes": "false",
                    "cloudformation:RoleArn": "true",
                },
            },
        ),
        allow(
            "cloudformation:DescribeStacks cloudformation:DescribeStackEvents cloudformation:DeleteStack",
            stack,
        ),
        allow("iam:GetRole", role),
        allow(
            "iam:PassRole",
            role,
            {"StringEquals": {"iam:PassedToService": "lambda.amazonaws.com"}},
        ),
        allow("lambda:GetFunctionConfiguration lambda:UpdateFunctionCode", fn),
        allow(
            "lambda:CreateFunction lambda:GetFunction lambda:GetPolicy lambda:DeleteFunction "
            "lambda:GetFunctionCodeSigningConfig lambda:GetRuntimeManagementConfig "
            "lambda:GetFunctionRecursionConfig lambda:TagResource lambda:RemovePermission",
            fn,
            CF,
        ),
        allow(
            "lambda:AddPermission",
            fn,
            CF | {"StringEquals": {"lambda:Principal": "apigateway.amazonaws.com"}},
        ),
        allow(
            "dynamodb:CreateTable dynamodb:DeleteTable dynamodb:DescribeTable dynamodb:TagResource "
            "dynamodb:ListTagsOfResource dynamodb:UpdateTimeToLive dynamodb:DescribeTimeToLive "
            "dynamodb:DescribeContinuousBackups dynamodb:DescribeContributorInsights "
            "dynamodb:DescribeKinesisStreamingDestination dynamodb:GetResourcePolicy",
            table,
            CF,
        ),
        allow(
            "logs:DescribeLogGroups logs:DescribeResourcePolicies",
            "*",
            CF | {"StringEquals": {"aws:RequestedRegion": "us-east-1"}},
        ),
        allow(
            "logs:CreateLogGroup logs:DeleteLogGroup logs:PutRetentionPolicy logs:ListTagsForResource "
            "logs:TagResource logs:GetDataProtectionPolicy logs:DescribeIndexPolicies",
            [log, log + ":*"],
            CF,
        ),
        allow(
            "apigateway:GET",
            [
                api_path,
                api_path + "/routes",
                api_path + "/integrations",
                api_path + "/stages",
                *children,
            ],
        ),
        allow(
            "apigateway:POST", [api_path + "/integrations", api_path + "/stages"], CF
        ),
        allow(
            "apigateway:POST",
            api_path + "/routes",
            CF
            | {
                "ForAllValues:StringEquals": {
                    "apigateway:Request/RouteAuthorizationType": ["AWS_IAM"]
                },
                "Null": {"apigateway:Request/RouteAuthorizationType": "false"},
            },
        ),
        allow("apigateway:DELETE", children, CF),
        allow(
            "apigateway:DELETE",
            api_path,
            {"StringEquals": {"aws:ResourceTag/Project": TAG["Project"]}},
        ),
        allow(
            "execute-api:Invoke",
            [
                invoke + "GET/health",
                invoke + "GET/locations",
                invoke + "POST/recommendations",
            ],
        ),
    )


def save(folder: Path, name, doc):
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = folder / name
    path.write_text(json.dumps(doc, indent=2) + "\n")
    path.chmod(0o600)


def demo(account, api):
    """Minimal client access after release. Restore 02 only for release/teardown."""
    full = deploy(account, api)
    statements = [s for s in full["Statement"] if s["Action"] == ["execute-api:Invoke"]]
    return policy(
        plan(),
        allow(
            "cloudformation:DescribeStacks",
            f"arn:aws:cloudformation:us-east-1:{account}:stack/wintersense/*",
        ),
        *statements,
    )


if __name__ == "__main__":
    # Deliberately invalid example identifiers, for offline review only.
    print("OFFLINE PREVIEW. Use the actual generated files in wintersense-iam for IAM.")
    for name, doc in [
        ("01-start", first()),
        ("02-deploy", deploy("000000000000", "example000")),
        ("03-demo", demo("000000000000", "example000")),
    ]:
        print(name)
        print(
            json.dumps(doc, indent=2)
            .replace("000000000000", "ACCOUNT_ID")
            .replace("example000", "API_ID")
        )

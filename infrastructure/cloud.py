"""Opt-in, loopback-only WinterSense client for the signed AWS demo stage."""

import json
import re
from http.server import ThreadingHTTPServer

import boto3
import httpx
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest
from botocore.exceptions import BotoCoreError, ClientError

from backend.local import ROOT, Local

from . import deploy
from .preflight import PROFILE, REGION

ADDRESS = ("127.0.0.1", 8788)
HOST = "127.0.0.1:8788"
ROUTES = {("GET", "/health"), ("GET", "/locations"), ("POST", "/recommendations")}


def discover(session):
    caller = session.client("sts").get_caller_identity()
    account = caller["Account"]
    if not re.fullmatch(
        "arn:aws:iam::" + re.escape(account) + r":user/(?:[\w+=,.@-]+/)*hackathon-dev",
        caller["Arn"],
    ):
        raise ValueError("Unexpected identity")
    stack = session.client("cloudformation").describe_stacks(StackName="wintersense")[
        "Stacks"
    ][0]
    if stack["StackStatus"] not in {"CREATE_COMPLETE", "UPDATE_COMPLETE"}:
        raise ValueError("Stack incomplete")
    outputs = {o["OutputKey"]: o["OutputValue"] for o in stack["Outputs"]}
    if (
        outputs["FunctionArn"]
        != f"arn:aws:lambda:{REGION}:{account}:function:wintersense-planner"
    ):
        raise ValueError("Unexpected function")
    anchor = deploy.ROOT / "wintersense-iam/target.json"
    if not anchor.is_file() or json.loads(anchor.read_text()) != {
        "user": deploy.fingerprint(caller),
        "api": outputs["ApiId"],
    }:
        raise ValueError("API or developer mismatch")
    deploy.check_plan(session.client("freetier").get_account_plan_state(), account)
    return outputs["ApiId"]


def permitted(headers, method):
    if (
        headers.get("Host") != HOST
        or headers.get("Origin", "http://" + HOST) != "http://" + HOST
    ):
        return False
    if headers.get("Sec-Fetch-Site", "same-origin") not in {"same-origin", "none"}:
        return False
    return (
        method != "POST"
        or headers.get("Content-Type", "").split(";")[0].strip().lower()
        == "application/json"
    )


class Gateway:
    def __init__(self, api_id, credentials, client):
        if not re.fullmatch(r"[a-z0-9]{10}", api_id):
            raise ValueError("Unexpected gateway ID")
        self.url = f"https://{api_id}.execute-api.{REGION}.amazonaws.com/demo"
        self.credentials = credentials
        self.client = client

    def dispatch(self, method, path, body):
        if (method, path) not in ROUTES:
            return 404, {"error": "Unknown route."}
        if len(body) > 4096:
            return 413, {"error": "Request too large."}
        if method == "GET" and body:
            return 400, {"error": "Unexpected body."}
        try:
            request = AWSRequest(
                method=method,
                url=self.url + path,
                data=body,
                headers={"Content-Type": "application/json"},
            )
            SigV4Auth(
                self.credentials.get_frozen_credentials(), "execute-api", REGION
            ).add_auth(request)
            response = self.client.request(
                method,
                request.url,
                headers=dict(request.headers),
                content=body,
                follow_redirects=False,
            )
            if response.status_code == 429:
                return 429, {
                    "error": "Request limit reached. Wait a few seconds and retry."
                }
            if response.status_code in (401, 403):
                return 403, {
                    "error": "AWS rejected the signed call. Check the session and permissions."
                }
            if response.status_code not in (200, 413, 422):
                return 502, {"error": "Check the AWS stage and Lambda package."}
            data = response.json()
            if not isinstance(data, dict):
                raise ValueError
            return response.status_code, data
        except (BotoCoreError, ClientError, httpx.HTTPError, ValueError):
            return 502, {
                "error": "Signed request failed. Check AWS login and connectivity."
            }


class SignedPlanner(Local):
    def dispatch(self, method, path, body):
        if not permitted(self.headers, method):
            return 403, {"error": "Use the local planner at http://" + HOST}
        return self.server.gateway.dispatch(method, path, body)


def main():
    if not (ROOT / "index.html").is_file():
        raise SystemExit("Build the frontend first.")
    try:
        session = boto3.Session(profile_name=PROFILE, region_name=REGION)
        api_id = discover(session)
        credentials = session.get_credentials()
        if not credentials:
            raise ValueError
        with (
            httpx.Client(timeout=26, trust_env=False) as client,
            ThreadingHTTPServer(ADDRESS, SignedPlanner) as server,
        ):
            server.gateway = Gateway(api_id, credentials, client)
            status, data = server.gateway.dispatch("GET", "/health", b"")
            if status != 200 or data.get("service") != "WinterSense AI":
                raise SystemExit(
                    f"AWS health check failed ({status}). Verify the stack, permissions and code upload."
                )
            print("Signed AWS health check passed. Open http://" + HOST, flush=True)
            server.serve_forever()
    except (
        BotoCoreError,
        ClientError,
        ValueError,
        KeyError,
        IndexError,
        OSError,
    ) as exc:
        raise SystemExit(
            f"Cannot start AWS demo ({type(exc).__name__}). Check profile, stack, dependencies and port."
        ) from None


if __name__ == "__main__":
    main()

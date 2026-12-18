"""Local-only transport metadata. The production ZIP owns the entire request."""

import os

from index import handler as planner


def handler(event, context):
    if os.getenv("AWS_SAM_LOCAL") != "true":
        raise RuntimeError("Local template requires SAM CLI.")
    if event.get("version") != "2.0":
        raise ValueError("Expected an HTTP API payload v2 event.")
    response = planner(event, context)
    response.setdefault("headers", {}).update(
        {
            "x-wintersense-runtime": "sam-local",
            "x-wintersense-invocation": context.aws_request_id,
        }
    )
    return response

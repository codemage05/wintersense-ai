"""Cache full provider snapshots by city, never user schedules."""

import logging
import os
from datetime import timedelta
from functools import lru_cache
from threading import Lock

from .forecast import PLACES, Forecast, Unavailable, fetch

MEMORY = {}
LOCKS = {city: Lock() for city in PLACES}


@lru_cache
def dynamo():
    import boto3
    from botocore.config import Config

    options = {}
    if os.environ.get("DYNAMODB_LOCAL") == "1":
        options = dict(
            endpoint_url="http://127.0.0.1:8000",
            aws_access_key_id="local",
            aws_secret_access_key="local",
        )
    return boto3.client(
        "dynamodb",
        region_name="us-east-1",
        config=Config(
            connect_timeout=1, read_timeout=2, retries={"total_max_attempts": 1}
        ),
        **options,
    )


def cached(city, now):
    with LOCKS[city]:
        table = os.getenv("FORECAST_TABLE")
        key = {"city": {"S": f"v1-{city}"}}
        store = (
            "DynamoDB Local" if os.environ.get("DYNAMODB_LOCAL") == "1" else "DynamoDB"
        )
        old = MEMORY.get(city)
        hit_store = "Memory"
        if table:
            try:
                row = (
                    dynamo()
                    .get_item(TableName=table, Key=key, ConsistentRead=True)
                    .get("Item")
                )
                if row:
                    old = Forecast.model_validate_json(row["payload"]["S"])
                    hit_store = store
            except Exception:
                logging.warning("Forecast cache read failed")
                table = None
        if old and (
            old.location_id != city or old.fetched > now + timedelta(minutes=1)
        ):
            old = None
        if old and now - old.fetched < timedelta(minutes=15):
            return old, hit_store + " hit"
        try:
            f = fetch(city)
        except Unavailable:
            if old and now - old.fetched <= timedelta(minutes=60):
                return old, "Refresh failed · cached"
            if old:
                raise Unavailable("stale")
            raise
        MEMORY[city] = f
        if table:
            try:
                dynamo().put_item(
                    TableName=table,
                    Item={
                        **key,
                        "payload": {"S": f.model_dump_json()},
                        "expires": {"N": str(int(f.fetched.timestamp()) + 3600)},
                    },
                )
                return f, store + " write"
            except Exception:
                logging.warning("Forecast cache write failed")
        return f, "Memory write"

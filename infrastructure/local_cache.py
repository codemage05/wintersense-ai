"""Setup for Amazon's downloadable DynamoDB Local, loopback only."""

import os

os.environ["DYNAMODB_LOCAL"] = "1"
from backend.cache import dynamo

if __name__ == "__main__":
    db = dynamo()
    assert db.meta.endpoint_url == "http://127.0.0.1:8000"
    try:
        db.create_table(
            TableName="WinterSenseLocal",
            KeySchema=[{"AttributeName": "city", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "city", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
    except db.exceptions.ResourceInUseException:
        pass
    print(db.describe_table(TableName="WinterSenseLocal")["Table"]["TableStatus"])

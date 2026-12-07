import json
import os
import boto3
from boto3.dynamodb.conditions import Key

table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def authenticated_user_id(event):
    claims = event.get("requestContext", {}).get("authorizer", {}).get("claims", {})
    user_id = claims.get("sub")
    if not user_id:
        raise ValueError("Missing authenticated Cognito subject")
    return user_id


def handler(event, context):
    try:
        user_id = authenticated_user_id(event)
    except ValueError:
        return {"statusCode": 401, "body": json.dumps({"error": "Unauthorized"})}

    total_cents = 0
    exclusive_start_key = None

    while True:
        query_args = {
            "KeyConditionExpression": Key("userId").eq(user_id),
            "ProjectionExpression": "amountCents",
        }
        if exclusive_start_key:
            query_args["ExclusiveStartKey"] = exclusive_start_key

        result = table.query(**query_args)
        total_cents += sum(int(item["amountCents"])
                           for item in result.get("Items", []))
        exclusive_start_key = result.get("LastEvaluatedKey")
        if not exclusive_start_key:
            break

    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps({"totalCents": total_cents}),
    }

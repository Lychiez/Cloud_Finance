import json
import os
import boto3
from boto3.dynamodb.conditions import Key


table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
FRONTEND_ORIGIN = os.environ.get("FRONTEND_ORIGIN", "null")


def handler(event, context):
    claims = event.get("requestContext", {}).get("authorizer", {}).get("claims", {})
    user_id = claims.get("sub")
    if not user_id:
        return {
            "statusCode": 401,
            "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": FRONTEND_ORIGIN},
            "body": json.dumps({"error": "Unauthorized"}),
        }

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
        total_cents += sum(int(item["amountCents"]) for item in result.get("Items", []))
        exclusive_start_key = result.get("LastEvaluatedKey")
        if not exclusive_start_key:
            break

    return {
        "statusCode": 200,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": FRONTEND_ORIGIN,
            "Vary": "Origin",
        },
        "body": json.dumps({"totalCents": total_cents}),
    }

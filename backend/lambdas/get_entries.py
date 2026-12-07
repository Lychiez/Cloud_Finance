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

    entries = []
    exclusive_start_key = None
    while True:
        query_args = {
            "KeyConditionExpression": Key("userId").eq(user_id),
            "ScanIndexForward": False,
        }
        if exclusive_start_key:
            query_args["ExclusiveStartKey"] = exclusive_start_key
        result = table.query(**query_args)
        for item in result.get("Items", []):
            date_value, _, transaction_id = item["sk"].partition("#")
            entries.append({
                "date": date_value,
                "transactionId": transaction_id,
                "amountCents": int(item["amountCents"]),
                "description": item.get("description", ""),
                "category": item.get("category", "Other"),
            })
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
        "body": json.dumps({"entries": entries}),
    }

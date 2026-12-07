import json
import os
import boto3
from boto3.dynamodb.conditions import Key
from decimal import Decimal

table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def authenticated_user_id(event):
    claims = event.get("requestContext", {}).get("authorizer", {}).get("claims", {})
    user_id = claims.get("sub")
    if not user_id:
        raise ValueError("Missing authenticated Cognito subject")
    return user_id


def decimal_as_json(value):
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    return value


def handler(event, context):
    try:
        user_id = authenticated_user_id(event)
    except ValueError:
        return {"statusCode": 401, "body": json.dumps({"error": "Unauthorized"})}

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
            sk = item["sk"]
            date, _, transaction_id = sk.partition("#")
            entries.append({
                "date": date,
                "transactionId": transaction_id,
                "amountCents": decimal_as_json(item["amountCents"]),
                "description": item.get("description", ""),
                "category": item.get("category", "Other"),
            })

        exclusive_start_key = result.get("LastEvaluatedKey")
        if not exclusive_start_key:
            break

    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps({"entries": entries}),
    }

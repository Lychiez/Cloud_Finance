import json
import os
import boto3
from boto3.dynamodb.conditions import Key

table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])

def handler(event, context):
    # For a prototype only. In production, get this from authenticated identity.
    params = event.get("queryStringParameters") or {}
    user_id = params.get("userId")

    if not user_id:
        return {
            "statusCode": 400,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({"error": "Missing userId"}),
        }

    total_cents = 0
    last_key = None

    while True:
        query_args = {
            "KeyConditionExpression": Key("userId").eq(user_id),
            "ProjectionExpression": "amountCents",
        }
        if last_key:
            query_args["ExclusiveStartKey"] = last_key

        result = table.query(**query_args)
        total_cents += sum(int(item["amountCents"]) for item in result["Items"])

        last_key = result.get("LastEvaluatedKey")
        if not last_key:
            break

    return {
        "statusCode": 200,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps({"totalCents": total_cents}),
    }
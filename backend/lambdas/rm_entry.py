import json
import os
import boto3

table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])

def handler(event, context):
    path_params = event.get("pathParameters") or {}
    body = json.loads(event.get("body") or "{}")

    user_id = body["userId"]      # Use authenticated user's identity once API authentication is added.
    date = path_params.get("date")
    transaction_id = path_params.get("transactionId")

    if not date or not transaction_id:
        return {"statusCode": 400, "body": "Missing date or transactionId."}

    table.delete_item(Key={
        "userId": user_id,
        "sk": f"{date}#{transaction_id}",
    })

    return {
        "statusCode": 200,
        "headers": {"Access-Control-Allow-Origin": "*"},
        "body": json.dumps({"message": "Entry removed."}),
    }
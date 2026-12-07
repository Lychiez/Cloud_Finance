import json
import os
import boto3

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
        path_params = event.get("pathParameters") or {}
        date = path_params["date"]
        transaction_id = path_params["transactionId"]
    except (KeyError, ValueError):
        return {"statusCode": 400, "body": json.dumps({"error": "Missing route parameters"})}

    table.delete_item(Key={
        "userId": user_id,
        "sk": f"{date}#{transaction_id}",
    })

    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps({"message": "Entry removed."}),
    }

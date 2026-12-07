import json
import os
import boto3
from decimal import Decimal, InvalidOperation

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
        body = json.loads(event.get("body") or "{}", parse_float=Decimal)

        date = body["date"]
        transaction_id = body["transactionId"]
        amount = Decimal(str(body["amount"]))
        cents = amount * 100

        if not cents.is_finite() or cents != cents.to_integral_value():
            raise ValueError
    except (KeyError, InvalidOperation, ValueError, json.JSONDecodeError):
        return {
            "statusCode": 400,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({"error": "Invalid entry payload"}),
        }

    table.put_item(Item={
        "userId": user_id,
        "sk": f"{date}#{transaction_id}",
        "amountCents": int(cents),
        "description": str(body.get("description", ""))[:500],
        "category": str(body.get("category", "Other"))[:100],
    })

    return {
        "statusCode": 201,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps({"message": "Entry added."}),
    }

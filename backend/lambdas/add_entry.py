import json
import os
import boto3
from decimal import Decimal, InvalidOperation
from datetime import date


table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
FRONTEND_ORIGIN = os.environ.get("FRONTEND_ORIGIN", "null")


def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": FRONTEND_ORIGIN,
            "Vary": "Origin",
        },
        "body": json.dumps(body),
    }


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
        date_value = body["date"]
        date.fromisoformat(date_value)
        transaction_id = str(body["transactionId"])
        if not transaction_id or len(transaction_id) > 100 or "#" in transaction_id:
            raise ValueError
        amount = Decimal(str(body["amount"]))
        cents = amount * 100
        if not cents.is_finite() or cents != cents.to_integral_value():
            raise ValueError
    except (KeyError, TypeError, InvalidOperation, ValueError, json.JSONDecodeError):
        return response(400, {"error": "Invalid entry payload"})

    table.put_item(Item={
        "userId": user_id,
        "sk": f"{date_value}#{transaction_id}",
        "amountCents": int(cents),
        "description": str(body.get("description", ""))[:500],
        "category": str(body.get("category", "Other"))[:100],
    })
    return response(201, {"message": "Entry added."})

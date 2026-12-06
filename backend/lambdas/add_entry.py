import json
import os
import boto3
from decimal import Decimal, InvalidOperation

table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])

def handler(event, context):
    body = json.loads(event.get("body") or "{}", parse_float=Decimal)

    user_id = body["userId"]
    date = body["date"]  # YYYY-MM-DD
    transaction_id = body["transactionId"]

    try:
        amount = Decimal(str(body["amount"]))
        cents = amount * 100
        if not cents.is_finite() or cents != cents.to_integral_value():
            raise ValueError
    except (KeyError, InvalidOperation, ValueError):
        return {"statusCode": 400, "body": "amount must be a valid value with at most 2 decimal places"}

    table.put_item(Item={
        "userId": user_id,
        "sk": f"{date}#{transaction_id}",
        "amountCents": int(cents),
        "description": body.get("description", ""),
    })

    return {
        "statusCode": 201,
        "headers": {"Access-Control-Allow-Origin": "*"},
        "body": json.dumps({"message": "Entry added."}),
    }
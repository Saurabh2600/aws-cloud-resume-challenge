"""Visitor counter API for the Cloud Resume Challenge.

Invoked through a Lambda Function URL. Each call reads the current view
count from DynamoDB, adds one, writes it back and returns it as JSON.
"""
import json
import os

import boto3

TABLE_NAME = os.environ.get("TABLE_NAME", "resume-challenges")
ALLOWED_ORIGIN = os.environ.get("ALLOWED_ORIGIN", "*")
COUNTER_ID = "1"

dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(TABLE_NAME)


def _response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": ALLOWED_ORIGIN,
        },
        "body": json.dumps(body),
    }


def lambda_handler(event, context):
    try:
        # Get current view count
        response = table.get_item(Key={"id": COUNTER_ID})

        # Handle case where item doesn't exist
        if "Item" in response:
            views = int(response["Item"]["views"]) + 1
        else:
            views = 1

        # Update the view count
        table.put_item(Item={"id": COUNTER_ID, "views": views})

        return _response(200, {"views": views})
    except Exception as error:  # surface a clean 500 instead of a stack trace
        print(f"Visitor counter failed: {error}")
        return _response(500, {"error": "Could not update the visitor count"})

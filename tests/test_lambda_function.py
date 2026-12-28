"""Unit tests for the visitor counter. DynamoDB is mocked, so no AWS calls are made.

Run from the repository root:  pytest
"""
import json
import os
import sys
import unittest
from decimal import Decimal
from unittest.mock import MagicMock, patch

os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lambda"))

import lambda_function  # noqa: E402


class TestLambdaHandler(unittest.TestCase):
    @patch("lambda_function.table")
    def test_existing_item_is_incremented(self, mock_table):
        mock_table.get_item.return_value = {"Item": {"id": "1", "views": Decimal(5)}}

        response = lambda_function.lambda_handler({}, {})

        self.assertEqual(response["statusCode"], 200)
        self.assertEqual(json.loads(response["body"])["views"], 6)
        mock_table.put_item.assert_called_with(Item={"id": "1", "views": 6})

    @patch("lambda_function.table")
    def test_new_item_starts_at_one(self, mock_table):
        mock_table.get_item.return_value = {}

        response = lambda_function.lambda_handler({}, {})

        self.assertEqual(response["statusCode"], 200)
        self.assertEqual(json.loads(response["body"])["views"], 1)
        mock_table.put_item.assert_called_with(Item={"id": "1", "views": 1})

    @patch("lambda_function.table")
    def test_dynamodb_error_returns_500(self, mock_table):
        mock_table.get_item.side_effect = Exception("DynamoDB error")

        response = lambda_function.lambda_handler({}, {})

        self.assertEqual(response["statusCode"], 500)
        self.assertIn("error", json.loads(response["body"]))
        mock_table.put_item.assert_not_called()

    @patch("lambda_function.table")
    def test_cors_header_is_present(self, mock_table):
        mock_table.get_item.return_value = {}

        response = lambda_function.lambda_handler({}, {})

        self.assertIn("Access-Control-Allow-Origin", response["headers"])


if __name__ == "__main__":
    unittest.main()

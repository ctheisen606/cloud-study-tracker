
import unittest
from unittest.mock import patch
from botocore.exceptions import ClientError
from app import app


class TestTaskValidation(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()

    @patch("app.table")
    def test_valid_task(self, mock_table):
        response = self.client.post("/add", data={
            "task": "Complete AWS Assignment",
            "course": "Cloud Computing",
            "due_date": "2026-12-10"
        })

        self.assertEqual(response.status_code, 302)
        mock_table.put_item.assert_called_once()

        saved_task = mock_table.put_item.call_args.kwargs["Item"]
        self.assertEqual(saved_task["name"], "Complete AWS Assignment")
        self.assertEqual(saved_task["completed"], False)

    @patch("app.table")
    def test_missing_task_name(self, mock_table):
        response = self.client.post("/add", data={
            "task": "",
            "course": "Cloud Computing",
            "due_date": "2026-12-10"
        })

        self.assertEqual(response.status_code, 302)
        mock_table.put_item.assert_not_called()

    @patch("app.table")
    def test_task_name_too_long(self, mock_table):
        response = self.client.post("/add", data={
            "task": "A" * 101,
            "course": "Cloud Computing",
            "due_date": "2026-12-10"
        })

        self.assertEqual(response.status_code, 302)
        mock_table.put_item.assert_not_called()

    @patch("app.table")
    def test_invalid_date(self, mock_table):
        response = self.client.post("/add", data={
            "task": "Complete AWS Assignment",
            "course": "Cloud Computing",
            "due_date": "2026-02-30"
        })

        self.assertEqual(response.status_code, 302)
        mock_table.put_item.assert_not_called()

    
    @patch("app.table")
    def test_dynamodb_failure(self, mock_table):
        # Simulate DynamoDB rejecting a write request.
        mock_table.put_item.side_effect = ClientError(
            {
                "Error": {
                    "Code": "ServiceUnavailable",
                    "Message": "Simulated DynamoDB failure"
                }
            },
            "PutItem"
        )

        response = self.client.post("/add", data={
            "task": "Complete AWS Assignment",
            "course": "Cloud Computing",
            "due_date": "2026-12-10"
        })

        self.assertEqual(response.status_code, 503)
        self.assertIn(
            b"Unable to save task",
            response.data
        )
        mock_table.put_item.assert_called_once()


    @patch("app.table")
    def test_homepage_displays_tasks(self, mock_table):
        # Simulate DynamoDB returning one saved task.
        mock_table.scan.return_value = {
            "Items": [
                {
                    "task_id": "test-123",
                    "name": "Finish Cloud Project",
                    "course": "Cloud Computing",
                    "due_date": "2026-12-10",
                    "completed": False
                }
            ]
        }

        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Finish Cloud Project", response.data)
        self.assertIn(b"Cloud Computing", response.data)
        mock_table.scan.assert_called_once()


    @patch("app.table")
    def test_complete_task(self, mock_table):
        response = self.client.post("/complete/test-123")

        self.assertEqual(response.status_code, 302)
        mock_table.update_item.assert_called_once_with(
            Key={"task_id": "test-123"},
            UpdateExpression="SET completed = :completed",
            ConditionExpression="attribute_exists(task_id)",
            ExpressionAttributeValues={
                ":completed": True
            }
        )

    @patch("app.table")
    def test_delete_task(self, mock_table):
        response = self.client.post("/delete/test-123")

        self.assertEqual(response.status_code, 302)
        mock_table.delete_item.assert_called_once_with(
            Key={"task_id": "test-123"}
        )


    @patch("app.table")
    def test_homepage_dynamodb_failure(self, mock_table):
        # Simulate DynamoDB being unavailable.
        mock_table.scan.side_effect = ClientError(
            {
                "Error": {
                    "Code": "ServiceUnavailable",
                    "Message": "Simulated DynamoDB failure"
                }
            },
            "Scan"
        )

        response = self.client.get("/")

        self.assertEqual(response.status_code, 503)
        self.assertIn(
            b"Unable to load tasks",
            response.data
        )
        mock_table.scan.assert_called_once()


    @patch("app.table")
    def test_complete_missing_task(self, mock_table):
        # Simulate DynamoDB reporting that the task does not exist.
        mock_table.update_item.side_effect = ClientError(
            {
                "Error": {
                    "Code": "ConditionalCheckFailedException",
                    "Message": "Task does not exist"
                }
            },
            "UpdateItem"
        )

        response = self.client.post("/complete/nonexistent-task")

        self.assertEqual(response.status_code, 404)
        self.assertIn(b"Task not found", response.data)
        mock_table.update_item.assert_called_once()


    @patch("app.table")
    def test_complete_dynamodb_failure(self, mock_table):
        # Simulate DynamoDB being unavailable during completion.
        mock_table.update_item.side_effect = ClientError(
            {
                "Error": {
                    "Code": "ServiceUnavailable",
                    "Message": "Simulated DynamoDB failure"
                }
            },
            "UpdateItem"
        )

        response = self.client.post("/complete/test-123")

        self.assertEqual(response.status_code, 503)
        self.assertIn(
            b"Unable to complete task",
            response.data
        )
        mock_table.update_item.assert_called_once()


    @patch("app.table")
    def test_delete_dynamodb_failure(self, mock_table):
        # Simulate DynamoDB being unavailable during deletion.
        mock_table.delete_item.side_effect = ClientError(
            {
                "Error": {
                    "Code": "ServiceUnavailable",
                    "Message": "Simulated DynamoDB failure"
                }
            },
            "DeleteItem"
        )

        response = self.client.post("/delete/test-123")

        self.assertEqual(response.status_code, 503)
        self.assertIn(
            b"Unable to delete task",
            response.data
        )
        mock_table.delete_item.assert_called_once()

if __name__ == "__main__":
    unittest.main()

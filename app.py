from flask import Flask, render_template, request, redirect, url_for
from uuid import uuid4
from datetime import date
import logging
from botocore.exceptions import BotoCoreError, ClientError
import boto3

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)

# Connect to the DynamoDB table in AWS.
# Boto3 uses its default credential provider chain.
# On EC2, credentials are provided by the attached IAM role.
# During local development, credentials may come from AWS CLI configuration.
dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
table = dynamodb.Table("CloudStudyTasks")


@app.route("/")
def home():
    try:
        # Retrieve saved tasks from DynamoDB.
        response = table.scan()
        tasks = response.get("Items", [])

        # Handle additional pages if DynamoDB returns them.
        while "LastEvaluatedKey" in response:
            response = table.scan(
                ExclusiveStartKey=response["LastEvaluatedKey"]
            )
            tasks.extend(response.get("Items", []))

    except (BotoCoreError, ClientError):
        app.logger.exception("Failed to retrieve tasks from DynamoDB")
        return "Unable to load tasks. Please try again later.", 503

    # Keep tasks in a predictable order.
    tasks.sort(key=lambda task: (
        task.get("due_date", ""),
        task.get("name", "")
    ))

    return render_template("index.html", tasks=tasks)



@app.route("/add", methods=["POST"])
def add_task():
    name = request.form.get("task", "").strip()
    course = request.form.get("course", "").strip()
    due_date = request.form.get("due_date", "").strip()

    # Validate required fields and maximum lengths.
    if not name or not course or not due_date:
        return redirect(url_for("home"))

    if len(name) > 100 or len(course) > 100:
        return redirect(url_for("home"))

    # Validate the due date format and calendar date.
    try:
        date.fromisoformat(due_date)
    except ValueError:
        return redirect(url_for("home"))

    new_task = {
        "task_id": str(uuid4()),
        "name": name,
        "course": course,
        "due_date": due_date,
        "completed": False
    }

    try:
        table.put_item(Item=new_task)
    except (BotoCoreError, ClientError):
        app.logger.exception("Failed to save task to DynamoDB")
        return "Unable to save task. Please try again later.", 503

    return redirect(url_for("home"))



@app.route("/complete/<task_id>", methods=["POST"])
def complete_task(task_id):
    try:
        table.update_item(
            Key={"task_id": task_id},
            UpdateExpression="SET completed = :completed",
            ConditionExpression="attribute_exists(task_id)",
            ExpressionAttributeValues={
                ":completed": True
            }
        )
    except ClientError as error:
        if error.response.get("Error", {}).get("Code") == "ConditionalCheckFailedException":
            return "Task not found.", 404

        app.logger.exception("Failed to complete task in DynamoDB")
        return "Unable to complete task. Please try again later.", 503
    except BotoCoreError:
        app.logger.exception("Failed to complete task in DynamoDB")
        return "Unable to complete task. Please try again later.", 503

    return redirect(url_for("home"))


@app.route("/delete/<task_id>", methods=["POST"])
def delete_task(task_id):
    try:
        table.delete_item(
            Key={"task_id": task_id}
        )
    except (BotoCoreError, ClientError):
        app.logger.exception("Failed to delete task from DynamoDB")
        return "Unable to delete task. Please try again later.", 503

    return redirect(url_for("home"))



if __name__ == "__main__":
    app.run(debug=False)

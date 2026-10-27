from flask import Flask, render_template, request, redirect, url_for
from uuid import uuid4
import boto3

app = Flask(__name__)

# Connect to our DynamoDB table in AWS.
# Boto3 uses your existing AWS CLI login credentials.
dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
table = dynamodb.Table("CloudStudyTasks")


@app.route("/")
def home():
    # Retrieve saved tasks from DynamoDB.
    response = table.scan()
    tasks = response.get("Items", [])

    # Handle additional pages if DynamoDB returns them.
    while "LastEvaluatedKey" in response:
        response = table.scan(
            ExclusiveStartKey=response["LastEvaluatedKey"]
        )
        tasks.extend(response.get("Items", []))

    # Keep tasks in a predictable order.
    tasks.sort(key=lambda task: (task.get("due_date", ""), task.get("name", "")))

    return render_template("index.html", tasks=tasks)


@app.route("/add", methods=["POST"])
def add_task():
    name = request.form.get("task", "").strip()
    course = request.form.get("course", "").strip()
    due_date = request.form.get("due_date", "").strip()

    if name and course and due_date:
        new_task = {
            "task_id": str(uuid4()),
            "name": name,
            "course": course,
            "due_date": due_date,
            "completed": False
        }

        table.put_item(Item=new_task)

    return redirect(url_for("home"))


@app.route("/complete/<task_id>", methods=["POST"])
def complete_task(task_id):
    table.update_item(
        Key={"task_id": task_id},
        UpdateExpression="SET completed = :completed",
        ConditionExpression="attribute_exists(task_id)",
        ExpressionAttributeValues={
            ":completed": True
        }
    )

    return redirect(url_for("home"))


@app.route("/delete/<task_id>", methods=["POST"])
def delete_task(task_id):
    table.delete_item(
        Key={"task_id": task_id}
    )

    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(debug=True)

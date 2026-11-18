# Cloud Study Tracker

A cloud-hosted study task management application developed for the Fall 2026 Introduction to Cloud Computing (AWS) course at the University of Nebraska Omaha.

## Project Overview

Cloud Study Tracker helps students organize coursework, assignments, and deadlines through a simple web interface.

Users can:
- Create study tasks with a name, course, and due date.
- View saved tasks ordered by due date.
- Mark tasks as completed.
- Delete tasks that are no longer needed.
- Retrieve task data from persistent cloud storage.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python / Flask | Web application and backend routes |
| HTML / CSS | User interface |
| Amazon EC2 | Hosts the application |
| Amazon DynamoDB | Stores study task records |
| AWS IAM | Provides permissions to access DynamoDB |
| Boto3 | Connects the Python application to AWS |
| Gunicorn | Runs the Flask application on EC2 |
| Nginx | Reverse proxy for incoming HTTP requests |
| GitHub | Source-code version control |

## AWS Architecture

The application follows this request flow:

1. A user accesses the application through a web browser.
2. Nginx receives the HTTP request on the EC2 instance.
3. Nginx forwards the request to Gunicorn.
4. Gunicorn runs the Flask application.
5. Flask uses Boto3 to communicate with DynamoDB.
6. DynamoDB stores or retrieves the task data.
7. Flask generates the response displayed in the browser.

The application uses an IAM role attached to EC2 to obtain AWS credentials without storing access keys in the source code.

## DynamoDB Configuration

**Table name:** `CloudStudyTasks`

**AWS Region:** `us-east-1`

**Partition key:** `task_id` (String)

Each task contains the following attributes:

| Attribute | Description |
|---|---|
| `task_id` | Unique task identifier |
| `name` | Task description |
| `course` | Associated course |
| `due_date` | Due date |
| `completed` | Boolean completion status |

Task identifiers are generated using Python's UUID library.

## Application Routes

| Route | Method | Function |
|---|---|---|
| `/` | GET | Display saved tasks |
| `/add` | POST | Create a task |
| `/complete/<task_id>` | POST | Mark a task completed |
| `/delete/<task_id>` | POST | Delete a task |

## Dependencies

Python dependencies are listed in `requirements.txt`.

Install them with:

```bash
python3 -m pip install -r requirements.txt
```

## Deployment Overview

The application was deployed on an Ubuntu-based Amazon EC2 instance in `us-east-1`.

The deployment uses:

- An EC2 instance with Python and a virtual environment.
- A DynamoDB table named `CloudStudyTasks`.
- An IAM role permitting the application to access its DynamoDB table.
- Gunicorn to serve the Flask application.
- Nginx to forward HTTP requests to Gunicorn.
- A systemd service to start the application automatically.

### Deployment Steps

1. Create the DynamoDB table with the specified partition key.
2. Create an IAM role for EC2 with the necessary DynamoDB permissions.
3. Launch an Ubuntu EC2 instance and attach the IAM role.
4. Install Python, Git, Nginx, and the required dependencies.
5. Clone the repository to the EC2 instance.
6. Create and activate a Python virtual environment.
7. Install packages from `requirements.txt`.
8. Configure Gunicorn to serve `app:app` on `127.0.0.1:8000`.
9. Configure Nginx as a reverse proxy to Gunicorn.
10. Configure a systemd service to run Gunicorn automatically.
11. Start the services and verify that the application loads.
12. Test adding, viewing, completing, and deleting tasks.

The application should be accessed only from authorized networks during demonstration. The current deployment uses HTTP without user authentication and is intended for educational purposes, not production use.

## Testing

The application has been tested for:

- Creating new study tasks.
- Retrieving tasks from DynamoDB.
- Updating completion status.
- Deleting tasks.
- Retaining task data after an application service restart.
- Restarting EC2 and accessing the application again.

## Future Improvements

Potential enhancements include:

- User authentication.
- HTTPS support.
- Additional input validation and error handling.
- Improved monitoring and logging.
- Automated deployment.

## Project Status

Working AWS-hosted prototype. Final documentation, verification, and presentation are being prepared for December 10, 2026.

## Author

Christian Theisen

University of Nebraska Omaha

Master of Science in Computer Science

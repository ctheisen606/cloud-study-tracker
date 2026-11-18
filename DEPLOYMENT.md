# Cloud Study Tracker — AWS Deployment Guide

## 1. Overview

This guide explains how to deploy Cloud Study Tracker, a Python Flask web application that uses Amazon EC2 for hosting and Amazon DynamoDB for persistent task storage.

The deployment uses:

- Amazon EC2 — Ubuntu server hosting the application
- Amazon DynamoDB — NoSQL database
- AWS IAM — Permissions for accessing DynamoDB
- AWS Systems Manager Session Manager — Remote server administration
- Python, Flask, and Boto3 — Application backend
- Gunicorn — Python application server
- Nginx — Reverse proxy
- systemd — Automatic service management

**AWS Region:** `us-east-1` (US East, N. Virginia)

**EC2 instance type used during development:** `t3.micro`

**Local development environment:** Ubuntu 22.04 LTS through WSL2

**EC2 operating system:** Ubuntu (exact release to be verified).

This is an educational deployment using HTTP and restricted network access. It is not intended for production use.

## 2. Prerequisites

Before beginning, you need:

- An AWS account with permission to manage EC2, IAM, DynamoDB, and Systems Manager.
- A GitHub account with access to the Cloud Study Tracker repository.
- Basic familiarity with Linux commands.
- An AWS region selected consistently across the services.

Repository:

https://github.com/ctheisen606/cloud-study-tracker

The repository is private. An authorized GitHub account or a properly configured read-only deploy key is required to clone it.

## 3. Create the DynamoDB table

Open the AWS Console and navigate to **DynamoDB → Tables → Create table**.

Use these settings:

| Setting | Value |
|---|---|
| Table name | `CloudStudyTasks` |
| Partition key | `task_id` |
| Partition key type | String |
| Sort key | None |
| Region | `us-east-1` |
| Capacity mode | On-demand (recommended for this demonstration) |

Create the table and wait until its status is **Active**.

Each task will contain the following attributes:

- `task_id`: Unique UUID string
- `name`: Task name
- `course`: Course name
- `due_date`: Due date in `YYYY-MM-DD` format
- `completed`: Boolean indicating whether the task is finished

Only the partition key needs to be declared when creating the DynamoDB table. The remaining attributes are added when the application saves a task.

## 4. Create an IAM role for EC2

The application needs permission to read and modify records in the DynamoDB table.

Navigate to **IAM → Roles → Create role**.

Choose:

- Trusted entity: AWS service
- Use case: EC2

Create a customer-managed IAM policy with the following permissions, replacing `YOUR_AWS_ACCOUNT_ID` with your AWS account ID:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "CloudStudyTasksAccess",
      "Effect": "Allow",
      "Action": [
        "dynamodb:Scan",
        "dynamodb:PutItem",
        "dynamodb:UpdateItem",
        "dynamodb:DeleteItem"
      ],
      "Resource": "arn:aws:dynamodb:us-east-1:YOUR_AWS_ACCOUNT_ID:table/CloudStudyTasks"
    }
  ]
}
```

Attach the policy to the EC2 IAM role.

For Systems Manager access, attach the AWS-managed policy:

`AmazonSSMManagedInstanceCore`

The application uses Boto3's default credential provider chain. On EC2, credentials are supplied automatically through the attached IAM role.

Do not place AWS access keys in the source code.

## 5. Launch the EC2 instance

Navigate to **EC2 → Instances → Launch instances**.

Suggested configuration:

| Setting | Value |
|---|---|
| Name | `cloud-study-tracker` |
| AMI | Ubuntu Server 24.04 LTS |
| Instance type | `t3.micro` |
| IAM instance profile | Role created in Step 4 |
| Storage | Default EBS volume |
| Region | `us-east-1` |

Ubuntu 24.04 is a recommended target for a fresh deployment, not a claim about the original instance's operating system.

### Security group

Configure inbound traffic as follows:

| Protocol | Port | Source |
|---|---|---|
| HTTP | 80 | Your trusted public IP address `/32` |
| SSH (optional) | 22 | Your trusted public IP address `/32` |

If using Systems Manager Session Manager, SSH access is not required.

Do not expose Gunicorn's port 8000 publicly.

Allow the instance to reach the required AWS services over HTTPS. Systems Manager also requires its appropriate service connectivity and IAM permissions.

Launch the instance and wait until its status checks pass.

## 6. Connect using Systems Manager

Open **EC2 → Instances**.

Select the instance, choose **Connect**, then open the **Session Manager** tab.

Start a session.

Verify the operating system and Python version:

```bash
cat /etc/os-release
python3 --version
```

If Session Manager cannot connect, verify the IAM instance profile, SSM Agent availability, and network connectivity to the Systems Manager service endpoints.

## 7. Install system dependencies

Update the package index and install the required tools:

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip git nginx
```

Check the installations:

```bash
python3 --version
git --version
nginx -v
```

## 8. Clone the GitHub repository

Clone the repository using an authorized GitHub account or a read-only SSH deploy key.

For a GitHub account with appropriate SSH access:

```bash
git clone git@github.com:ctheisen606/cloud-study-tracker.git
cd cloud-study-tracker
```

If the repository uses a dedicated deploy-key host alias, substitute the configured alias in the clone URL.

Never commit SSH private keys or authentication tokens to the repository.

For the remaining commands, this guide assumes the application is located at:

`/home/ssm-user/cloud-study-tracker`

If your actual directory differs, update the paths in the service configuration accordingly.

## 9. Create a Python virtual environment

From the application directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the Python dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

The requirements file includes:

- Flask
- Boto3
- Gunicorn

Verify that the packages are available:

```bash
python -m pip show flask boto3 gunicorn
```

## 10. Verify DynamoDB connectivity

The application is configured to use:

```python
dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
table = dynamodb.Table("CloudStudyTasks")
```

Run the following command from the activated virtual environment:

```bash
python -c "import boto3; t=boto3.resource('dynamodb',region_name='us-east-1').Table('CloudStudyTasks'); print(t.table_status)"
```

Expected result:

```text
ACTIVE
```

This test requires `dynamodb:DescribeTable` permission in addition to the application's normal CRUD permissions. Grant that permission if you want to use this verification command.

The application itself does not require `DescribeTable` for its existing routes.

## 11. Test Gunicorn locally

From the application directory with the virtual environment activated:

```bash
gunicorn --workers 2 --bind 127.0.0.1:8000 app:app
```

Gunicorn should start without an import error.

Press `Ctrl+C` to stop the manual test before configuring the permanent service.

## 12. Configure the systemd service

Create the service file:

```bash
sudo nano /etc/systemd/system/cloud-study-tracker.service
```

Add:

```ini
[Unit]
Description=Cloud Study Tracker Gunicorn Service
After=network.target

[Service]
User=ssm-user
Group=ssm-user
WorkingDirectory=/home/ssm-user/cloud-study-tracker
Environment="PATH=/home/ssm-user/cloud-study-tracker/.venv/bin"
ExecStart=/home/ssm-user/cloud-study-tracker/.venv/bin/gunicorn --workers 2 --bind 127.0.0.1:8000 app:app
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

Save the file.

The paths and user must match the actual instance configuration. Ensure the `ssm-user` account owns or can read the application directory.

Enable and start the service:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now cloud-study-tracker
```

Verify:

```bash
sudo systemctl status cloud-study-tracker --no-pager
```

Expected status:

`active (running)`

If it fails, inspect the logs:

```bash
sudo journalctl -u cloud-study-tracker -n 50 --no-pager
```

## 13. Configure Nginx

Create a dedicated Nginx site:

```bash
sudo nano /etc/nginx/sites-available/cloud-study-tracker
```

Add:

```nginx
server {
    listen 80;
    server_name _;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Enable the site and disable the default site:

```bash
sudo ln -s /etc/nginx/sites-available/cloud-study-tracker /etc/nginx/sites-enabled/cloud-study-tracker
sudo rm -f /etc/nginx/sites-enabled/default
```

Validate the configuration:

```bash
sudo nginx -t
```

If the configuration is valid:

```bash
sudo systemctl enable nginx
sudo systemctl restart nginx
```

Verify the local HTTP response:

```bash
curl -I http://127.0.0.1/
```

A successful response should include an HTTP status such as `200 OK`.

## 14. Access the application

In the EC2 Console, find the instance's current **Public IPv4 address**.

From an authorized network, open:

`http://YOUR_EC2_PUBLIC_IP`

The application should display:

- Cloud Study Tracker heading
- Add a Study Task form
- My Study Tasks section

The public IPv4 address may change after stopping and restarting the EC2 instance unless a persistent address has been configured

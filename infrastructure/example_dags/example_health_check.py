"""
Example MWAA DAG: Health Check and Service Validation
This DAG demonstrates basic connectivity to AWS services
"""
import json
from datetime import datetime, timedelta

import boto3
from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator

default_args = {
    "owner": "research-rag",
    "depends_on_past": False,
    "start_date": datetime(2024, 1, 1),
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
}

dag = DAG(
    "example_health_check",
    default_args=default_args,
    description="Health check DAG for Research RAG services",
    schedule_interval="@daily",
    catchup=False,
    tags=["example", "health-check"],
)


def check_secrets_manager(**context):
    """Check connectivity to Secrets Manager"""
    sm_client = boto3.client("secretsmanager")

    # List secrets with our prefix
    response = sm_client.list_secrets(
        Filters=[{"Key": "name", "Values": ["research-rag-*"]}], MaxResults=10
    )

    secrets = response.get("SecretList", [])
    print(f"Found {len(secrets)} secrets")

    for secret in secrets:
        print(f"  - {secret['Name']}")

    return len(secrets)


def check_bedrock(**context):
    """Check Bedrock model access"""
    bedrock_client = boto3.client("bedrock-runtime")

    try:
        # Simple test prompt
        response = bedrock_client.invoke_model(
            modelId="anthropic.claude-3-haiku-20240307-v1:0",
            body=json.dumps(
                {
                    "anthropic_version": "bedrock-2023-05-31",
                    "max_tokens": 100,
                    "messages": [
                        {"role": "user", "content": "Say 'Hello from MWAA!' in one sentence."}
                    ],
                }
            ),
        )

        result = json.loads(response["body"].read())
        print(f"Bedrock response: {result.get('content', [{}])[0].get('text', '')}")
        return "success"

    except Exception as e:
        print(f"Bedrock error: {e}")
        return "error"


def check_s3_dags_bucket(**context):
    """Check S3 DAGs bucket"""
    s3_client = boto3.client("s3")

    # Get bucket name from environment or use default
    # In production, get this from Airflow variables
    bucket_name = "research-rag-dev-mwaa-dags"

    try:
        response = s3_client.list_objects_v2(Bucket=bucket_name, Prefix="dags/", MaxKeys=10)

        objects = response.get("Contents", [])
        print(f"Found {len(objects)} objects in DAGs bucket")

        for obj in objects:
            print(f"  - {obj['Key']}")

        return len(objects)

    except Exception as e:
        print(f"S3 error: {e}")
        return 0


# Task 1: Print environment info
print_env = BashOperator(
    task_id="print_environment",
    bash_command='echo "MWAA Environment: $AIRFLOW__CORE__ENVIRONMENT" && python --version',
    dag=dag,
)

# Task 2: Check Secrets Manager
check_secrets = PythonOperator(
    task_id="check_secrets_manager",
    python_callable=check_secrets_manager,
    dag=dag,
)

# Task 3: Check Bedrock access
check_bedrock_task = PythonOperator(
    task_id="check_bedrock_access",
    python_callable=check_bedrock,
    dag=dag,
)

# Task 4: Check S3 DAGs bucket
check_s3 = PythonOperator(
    task_id="check_s3_dags_bucket",
    python_callable=check_s3_dags_bucket,
    dag=dag,
)

# Define dependencies
print_env >> [check_secrets, check_bedrock_task, check_s3]

#!/usr/bin/env python3
"""
Infrastructure Validation Script
Tests connectivity to all deployed AWS services
"""
import json
import sys
from typing import Any, Dict

import boto3
import psycopg2


class InfrastructureValidator:
    """Validate deployed AWS infrastructure"""

    def __init__(self, region: str = "us-east-1"):
        self.region = region
        self.results: Dict[str, Dict[str, Any]] = {}

    def validate_rds(self, secret_arn: str, endpoint: str, database: str) -> bool:
        """Validate RDS connectivity"""
        print("\n🔍 Testing RDS PostgreSQL...")

        try:
            # Get credentials from Secrets Manager
            sm_client = boto3.client("secretsmanager", region_name=self.region)
            secret_response = sm_client.get_secret_value(SecretArn=secret_arn)
            secret = json.loads(secret_response["SecretString"])

            # Connect to database
            conn = psycopg2.connect(
                host=endpoint,
                port=5432,
                database=database,
                user=secret["username"],
                password=secret["password"],
                connect_timeout=10,
                sslmode="require",
            )

            cursor = conn.cursor()
            cursor.execute("SELECT version();")
            version = cursor.fetchone()[0]

            cursor.close()
            conn.close()

            print(f"  ✓ RDS connected successfully")
            print(f"  ✓ PostgreSQL version: {version.split(',')[0]}")

            self.results["rds"] = {"status": "success", "version": version}
            return True

        except Exception as e:
            print(f"  ✗ RDS connection failed: {e}")
            self.results["rds"] = {"status": "failed", "error": str(e)}
            return False

    def validate_opensearch(self, endpoint: str) -> bool:
        """Validate OpenSearch connectivity"""
        print("\n🔍 Testing OpenSearch...")

        try:
            import requests
            from requests.auth import HTTPBasicAuth

            # Note: You'll need to get the master password from console or update this
            response = requests.get(f"https://{endpoint}", timeout=10, verify=True)

            if response.status_code in [200, 401, 403]:
                print(f"  ✓ OpenSearch endpoint is accessible")
                print(f"  ✓ Endpoint: https://{endpoint}")
                print(f"  ✓ Dashboards: https://{endpoint}/_dashboards")

                self.results["opensearch"] = {"status": "success", "endpoint": endpoint}
                return True
            else:
                print(f"  ⚠ OpenSearch returned status: {response.status_code}")
                self.results["opensearch"] = {"status": "warning", "code": response.status_code}
                return False

        except Exception as e:
            print(f"  ✗ OpenSearch check failed: {e}")
            self.results["opensearch"] = {"status": "failed", "error": str(e)}
            return False

    def validate_mwaa(self, environment_name: str) -> bool:
        """Validate MWAA environment"""
        print("\n🔍 Testing MWAA...")

        try:
            mwaa_client = boto3.client("mwaa", region_name=self.region)

            response = mwaa_client.get_environment(Name=environment_name)
            environment = response["Environment"]

            status = environment["Status"]
            webserver_url = environment.get("WebserverUrl", "N/A")

            print(f"  ✓ MWAA environment found")
            print(f"  ✓ Status: {status}")
            print(f"  ✓ Webserver: https://{webserver_url}")

            self.results["mwaa"] = {
                "status": "success",
                "environment_status": status,
                "url": webserver_url,
            }
            return status in ["AVAILABLE", "CREATING"]

        except Exception as e:
            print(f"  ✗ MWAA check failed: {e}")
            self.results["mwaa"] = {"status": "failed", "error": str(e)}
            return False

    def validate_bedrock(self) -> bool:
        """Validate Bedrock model access"""
        print("\n🔍 Testing Bedrock...")

        try:
            bedrock_client = boto3.client("bedrock-runtime", region_name=self.region)

            # Test with a simple prompt
            response = bedrock_client.invoke_model(
                modelId="anthropic.claude-3-haiku-20240307-v1:0",
                body=json.dumps(
                    {
                        "anthropic_version": "bedrock-2023-05-31",
                        "max_tokens": 50,
                        "messages": [{"role": "user", "content": "Say 'Hello' in one word."}],
                    }
                ),
            )

            result = json.loads(response["body"].read())
            text = result["content"][0]["text"]

            print(f"  ✓ Bedrock is accessible")
            print(f"  ✓ Model response: {text.strip()}")

            self.results["bedrock"] = {"status": "success", "response": text}
            return True

        except Exception as e:
            print(f"  ✗ Bedrock check failed: {e}")
            self.results["bedrock"] = {"status": "failed", "error": str(e)}
            return False

    def print_summary(self):
        """Print validation summary"""
        print("\n" + "=" * 60)
        print("VALIDATION SUMMARY")
        print("=" * 60)

        total = len(self.results)
        passed = sum(1 for r in self.results.values() if r["status"] == "success")

        for service, result in self.results.items():
            status_icon = "✓" if result["status"] == "success" else "✗"
            print(f"{status_icon} {service.upper()}: {result['status']}")

        print(f"\nTotal: {passed}/{total} services validated successfully")

        if passed == total:
            print("\n✅ All services are operational!")
            return 0
        else:
            print("\n⚠️  Some services failed validation. Check outputs above.")
            return 1


def main():
    """Main validation script"""
    print("=" * 60)
    print("Research RAG Infrastructure Validation")
    print("=" * 60)

    # Get stack outputs
    cf_client = boto3.client("cloudformation")

    try:
        # Get outputs from data stack
        data_stack = cf_client.describe_stacks(StackName="research-rag-dev-data")
        data_outputs = {
            o["OutputKey"]: o["OutputValue"] for o in data_stack["Stacks"][0]["Outputs"]
        }

        # Get outputs from search stack
        search_stack = cf_client.describe_stacks(StackName="research-rag-dev-search")
        search_outputs = {
            o["OutputKey"]: o["OutputValue"] for o in search_stack["Stacks"][0]["Outputs"]
        }

        # Get outputs from workflow stack
        workflow_stack = cf_client.describe_stacks(StackName="research-rag-dev-workflow")
        workflow_outputs = {
            o["OutputKey"]: o["OutputValue"] for o in workflow_stack["Stacks"][0]["Outputs"]
        }

    except Exception as e:
        print(f"✗ Failed to get stack outputs: {e}")
        print("Make sure all stacks are deployed successfully.")
        return 1

    # Run validation
    validator = InfrastructureValidator()

    validator.validate_rds(
        secret_arn=data_outputs.get("DBSecretArn"),
        endpoint=data_outputs.get("DBEndpoint"),
        database=data_outputs.get("DBName"),
    )

    validator.validate_opensearch(endpoint=search_outputs.get("OpenSearchDomainEndpoint"))

    validator.validate_mwaa(environment_name=workflow_outputs.get("MWAAEnvironmentName"))

    validator.validate_bedrock()

    # Print summary
    return validator.print_summary()


if __name__ == "__main__":
    sys.exit(main())

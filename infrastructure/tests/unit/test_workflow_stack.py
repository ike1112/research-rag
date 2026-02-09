"""
Unit tests for Workflow Stack (MWAA)
"""

import pytest
from aws_cdk import App, assertions

from config import InfraConfig
from stacks import NetworkStack, WorkflowStack


@pytest.fixture
def app():
    """CDK app fixture"""
    return App()


@pytest.fixture
def config():
    """Test configuration"""
    return InfraConfig(
        project_name="test-rag",
        environment="test",
        aws_region="us-east-1",
    )


@pytest.fixture
def network_stack(app, config):
    """Network stack fixture"""
    return NetworkStack(app, "TestNetworkStack", config=config)


@pytest.fixture
def workflow_stack(app, config, network_stack):
    """Workflow stack fixture"""
    return WorkflowStack(
        app,
        "TestWorkflowStack",
        config=config,
        vpc=network_stack.vpc,
        security_group=network_stack.mwaa_security_group,
    )


class TestWorkflowStack:
    """Test Workflow Stack"""

    def test_mwaa_environment_created(self, workflow_stack):
        """Test MWAA environment is created"""
        template = assertions.Template.from_stack(workflow_stack)
        template.resource_count_is("AWS::MWAA::Environment", 1)

    def test_mwaa_airflow_version(self, workflow_stack, config):
        """Test MWAA has correct Airflow version"""
        template = assertions.Template.from_stack(workflow_stack)
        template.has_resource_properties(
            "AWS::MWAA::Environment", {"AirflowVersion": config.mwaa_airflow_version}
        )

    def test_mwaa_environment_class(self, workflow_stack, config):
        """Test MWAA has correct environment class"""
        template = assertions.Template.from_stack(workflow_stack)
        template.has_resource_properties(
            "AWS::MWAA::Environment",
            {"EnvironmentClass": config.mwaa_environment_class},
        )

    def test_mwaa_worker_config(self, workflow_stack, config):
        """Test MWAA worker configuration"""
        template = assertions.Template.from_stack(workflow_stack)
        template.has_resource_properties(
            "AWS::MWAA::Environment",
            {
                "MaxWorkers": config.mwaa_max_workers,
                "MinWorkers": config.mwaa_min_workers,
            },
        )

    def test_mwaa_webserver_access(self, workflow_stack):
        """Test MWAA webserver is publicly accessible"""
        template = assertions.Template.from_stack(workflow_stack)
        template.has_resource_properties(
            "AWS::MWAA::Environment", {"WebserverAccessMode": "PUBLIC_ONLY"}
        )

    def test_s3_dags_bucket_created(self, workflow_stack):
        """Test S3 bucket for DAGs is created"""
        template = assertions.Template.from_stack(workflow_stack)
        template.resource_count_is("AWS::S3::Bucket", 1)

    def test_s3_bucket_versioning(self, workflow_stack):
        """Test S3 bucket has versioning enabled"""
        template = assertions.Template.from_stack(workflow_stack)
        template.has_resource_properties(
            "AWS::S3::Bucket", {"VersioningConfiguration": {"Status": "Enabled"}}
        )

    def test_s3_bucket_encryption(self, workflow_stack):
        """Test S3 bucket has encryption enabled"""
        template = assertions.Template.from_stack(workflow_stack)
        template.has_resource_properties(
            "AWS::S3::Bucket",
            {
                "BucketEncryption": assertions.Match.object_like(
                    {"ServerSideEncryptionConfiguration": assertions.Match.any_value()}
                )
            },
        )

    def test_s3_bucket_block_public_access(self, workflow_stack):
        """Test S3 bucket blocks public access"""
        template = assertions.Template.from_stack(workflow_stack)
        template.has_resource_properties(
            "AWS::S3::Bucket",
            {
                "PublicAccessBlockConfiguration": {
                    "BlockPublicAcls": True,
                    "BlockPublicPolicy": True,
                    "IgnorePublicAcls": True,
                    "RestrictPublicBuckets": True,
                }
            },
        )

    def test_iam_execution_role_created(self, workflow_stack):
        """Test IAM execution role is created for MWAA"""
        template = assertions.Template.from_stack(workflow_stack)

        # Check role exists
        template.has_resource_properties(
            "AWS::IAM::Role",
            {
                "AssumeRolePolicyDocument": assertions.Match.object_like(
                    {
                        "Statement": assertions.Match.array_with(
                            [
                                assertions.Match.object_like(
                                    {
                                        "Principal": assertions.Match.object_like(
                                            {"Service": assertions.Match.any_value()}
                                        )
                                    }
                                )
                            ]
                        )
                    }
                )
            },
        )

    def test_iam_role_has_bedrock_permissions(self, workflow_stack):
        """Test IAM role has Bedrock permissions"""
        template = assertions.Template.from_stack(workflow_stack)

        # Check for Bedrock permissions in policy
        template.has_resource_properties(
            "AWS::IAM::Policy",
            {
                "PolicyDocument": assertions.Match.object_like(
                    {
                        "Statement": assertions.Match.array_with(
                            [
                                assertions.Match.object_like(
                                    {"Action": assertions.Match.array_with(["bedrock:InvokeModel"])}
                                )
                            ]
                        )
                    }
                )
            },
        )

    def test_iam_role_has_secrets_manager_permissions(self, workflow_stack):
        """Test IAM role has Secrets Manager permissions"""
        template = assertions.Template.from_stack(workflow_stack)

        # Check for Secrets Manager permissions
        template.has_resource_properties(
            "AWS::IAM::Policy",
            {
                "PolicyDocument": assertions.Match.object_like(
                    {
                        "Statement": assertions.Match.array_with(
                            [
                                assertions.Match.object_like(
                                    {
                                        "Action": assertions.Match.array_with(
                                            ["secretsmanager:GetSecretValue"]
                                        )
                                    }
                                )
                            ]
                        )
                    }
                )
            },
        )

    def test_mwaa_logging_enabled(self, workflow_stack):
        """Test MWAA logging is enabled for all components"""
        template = assertions.Template.from_stack(workflow_stack)
        template.has_resource_properties(
            "AWS::MWAA::Environment",
            {
                "LoggingConfiguration": {
                    "DagProcessingLogs": {"Enabled": True, "LogLevel": "INFO"},
                    "SchedulerLogs": {"Enabled": True, "LogLevel": "INFO"},
                    "TaskLogs": {"Enabled": True, "LogLevel": "INFO"},
                    "WebserverLogs": {"Enabled": True, "LogLevel": "INFO"},
                    "WorkerLogs": {"Enabled": True, "LogLevel": "INFO"},
                }
            },
        )

    def test_mwaa_network_configuration(self, workflow_stack):
        """Test MWAA network configuration"""
        template = assertions.Template.from_stack(workflow_stack)
        template.has_resource_properties(
            "AWS::MWAA::Environment",
            {
                "NetworkConfiguration": assertions.Match.object_like(
                    {
                        "SecurityGroupIds": assertions.Match.any_value(),
                        "SubnetIds": assertions.Match.any_value(),
                    }
                )
            },
        )

    def test_stack_outputs(self, workflow_stack):
        """Test stack has required outputs"""
        template = assertions.Template.from_stack(workflow_stack)

        # Should have outputs for environment name, bucket, and webserver URL
        outputs = template.find_outputs("*")
        assert len(outputs) >= 3

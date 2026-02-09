"""
Unit tests for Data Stack (RDS PostgreSQL)
"""

import pytest
from aws_cdk import App, assertions

from config import InfraConfig
from stacks import DataStack, NetworkStack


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
def data_stack(app, config, network_stack):
    """Data stack fixture"""
    return DataStack(
        app,
        "TestDataStack",
        config=config,
        vpc=network_stack.vpc,
        security_group=network_stack.rds_security_group,
    )


class TestDataStack:
    """Test Data Stack"""

    def test_rds_instance_created(self, data_stack):
        """Test RDS instance is created"""
        template = assertions.Template.from_stack(data_stack)
        template.resource_count_is("AWS::RDS::DBInstance", 1)

    def test_rds_instance_type(self, data_stack, config):
        """Test RDS instance has correct type"""
        template = assertions.Template.from_stack(data_stack)
        template.has_resource_properties(
            "AWS::RDS::DBInstance",
            {"DBInstanceClass": f"db.{config.rds_instance_type}"},
        )

    def test_rds_engine(self, data_stack):
        """Test RDS uses PostgreSQL engine"""
        template = assertions.Template.from_stack(data_stack)
        template.has_resource_properties("AWS::RDS::DBInstance", {"Engine": "postgres"})

    def test_rds_encryption(self, data_stack):
        """Test RDS has encryption enabled"""
        template = assertions.Template.from_stack(data_stack)
        template.has_resource_properties("AWS::RDS::DBInstance", {"StorageEncrypted": True})

    def test_rds_database_name(self, data_stack, config):
        """Test RDS has correct database name"""
        template = assertions.Template.from_stack(data_stack)
        template.has_resource_properties(
            "AWS::RDS::DBInstance", {"DBName": config.rds_database_name}
        )

    def test_rds_not_publicly_accessible(self, data_stack):
        """Test RDS is not publicly accessible"""
        template = assertions.Template.from_stack(data_stack)
        template.has_resource_properties("AWS::RDS::DBInstance", {"PubliclyAccessible": False})

    def test_rds_multi_az(self, data_stack, config):
        """Test RDS multi-AZ matches config"""
        template = assertions.Template.from_stack(data_stack)
        template.has_resource_properties(
            "AWS::RDS::DBInstance", {"MultiAZ": config.enable_multi_az}
        )

    def test_secrets_manager_secret_created(self, data_stack):
        """Test Secrets Manager secret is created for credentials"""
        template = assertions.Template.from_stack(data_stack)
        template.resource_count_is("AWS::SecretsManager::Secret", 1)

    def test_rds_backup_retention(self, data_stack, config):
        """Test RDS backup retention period"""
        template = assertions.Template.from_stack(data_stack)
        template.has_resource_properties(
            "AWS::RDS::DBInstance",
            {"BackupRetentionPeriod": config.rds_backup_retention_days},
        )

    def test_stack_outputs(self, data_stack):
        """Test stack has required outputs"""
        template = assertions.Template.from_stack(data_stack)

        # Should have outputs for endpoint, port, database name, and secret ARN
        outputs = template.find_outputs("*")
        assert len(outputs) >= 4

    def test_cloudwatch_logs_exports(self, data_stack):
        """Test CloudWatch logs are configured"""
        template = assertions.Template.from_stack(data_stack)
        template.has_resource_properties(
            "AWS::RDS::DBInstance", {"EnableCloudwatchLogsExports": ["postgresql"]}
        )

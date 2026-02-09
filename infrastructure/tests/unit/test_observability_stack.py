"""
Unit tests for Observability Stack (CloudWatch)
"""

import pytest
from aws_cdk import App, assertions

from config import InfraConfig
from stacks import ObservabilityStack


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
        log_retention_days=7,  # Valid value that maps to ONE_WEEK
    )


@pytest.fixture
def observability_stack(app, config):
    """Observability stack fixture"""
    return ObservabilityStack(
        app,
        "TestObservabilityStack",
        config=config,
    )


class TestObservabilityStack:
    """Test Observability Stack"""

    def test_sns_alarm_topic_created(self, observability_stack):
        """Test SNS topic for alarms is created"""
        template = assertions.Template.from_stack(observability_stack)
        template.resource_count_is("AWS::SNS::Topic", 1)

    def test_sns_topic_display_name(self, observability_stack):
        """Test SNS topic has display name"""
        template = assertions.Template.from_stack(observability_stack)
        template.has_resource_properties(
            "AWS::SNS::Topic", {"DisplayName": "Research RAG Infrastructure Alarms"}
        )

    def test_log_groups_created(self, observability_stack):
        """Test CloudWatch log groups are created"""
        template = assertions.Template.from_stack(observability_stack)

        # Should have at least 2 log groups (application and infrastructure)
        template.resource_count_is("AWS::Logs::LogGroup", 2)

    def test_log_retention_configured(self, observability_stack, config):
        """Test log retention is configured"""
        template = assertions.Template.from_stack(observability_stack)
        template.has_resource_properties(
            "AWS::Logs::LogGroup", {"RetentionInDays": config.log_retention_days}
        )

    def test_cloudwatch_dashboard_created(self, observability_stack):
        """Test CloudWatch dashboard is created"""
        template = assertions.Template.from_stack(observability_stack)
        template.resource_count_is("AWS::CloudWatch::Dashboard", 1)

    def test_dashboard_name(self, observability_stack, config):
        """Test dashboard has correct name"""
        template = assertions.Template.from_stack(observability_stack)
        template.has_resource_properties(
            "AWS::CloudWatch::Dashboard",
            {"DashboardName": config.get_resource_name("dashboard")},
        )

    def test_stack_outputs(self, observability_stack):
        """Test stack has required outputs"""
        template = assertions.Template.from_stack(observability_stack)

        # Should have outputs for alarm topic ARN and dashboard URL
        outputs = template.find_outputs("*")
        assert len(outputs) >= 2

    def test_rds_alarms_creation(self, observability_stack):
        """Test RDS alarms can be created"""
        # Create alarms
        observability_stack.create_rds_alarms("test-db-instance")

        template = assertions.Template.from_stack(observability_stack)

        # Should have alarms for CPU and storage
        template.resource_count_is("AWS::CloudWatch::Alarm", 2)

    def test_rds_cpu_alarm_configuration(self, observability_stack):
        """Test RDS CPU alarm configuration"""
        observability_stack.create_rds_alarms("test-db-instance")

        template = assertions.Template.from_stack(observability_stack)
        template.has_resource_properties(
            "AWS::CloudWatch::Alarm",
            {
                "Namespace": "AWS/RDS",
                "MetricName": "CPUUtilization",
                "Threshold": 80,
                "ComparisonOperator": "GreaterThanThreshold",
            },
        )

    def test_rds_storage_alarm_configuration(self, observability_stack):
        """Test RDS storage alarm configuration"""
        observability_stack.create_rds_alarms("test-db-instance")

        template = assertions.Template.from_stack(observability_stack)
        template.has_resource_properties(
            "AWS::CloudWatch::Alarm",
            {
                "Namespace": "AWS/RDS",
                "MetricName": "FreeStorageSpace",
                "ComparisonOperator": "LessThanThreshold",
            },
        )

    def test_opensearch_alarms_creation(self, observability_stack):
        """Test OpenSearch alarms can be created"""
        observability_stack.create_opensearch_alarms("test-opensearch-domain")

        template = assertions.Template.from_stack(observability_stack)

        # Should have alarm for cluster status
        template.has_resource_properties(
            "AWS::CloudWatch::Alarm",
            {
                "Namespace": "AWS/ES",
                "MetricName": "ClusterStatus.red",
            },
        )

    def test_alarm_actions_configured(self, observability_stack):
        """Test alarms have SNS actions configured"""
        observability_stack.create_rds_alarms("test-db-instance")

        template = assertions.Template.from_stack(observability_stack)
        template.has_resource_properties(
            "AWS::CloudWatch::Alarm", {"AlarmActions": assertions.Match.any_value()}
        )

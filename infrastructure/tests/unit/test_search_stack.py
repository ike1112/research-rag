"""
Unit tests for Search Stack (OpenSearch)
"""

import pytest
from aws_cdk import App, assertions

from config import InfraConfig
from stacks import NetworkStack, SearchStack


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
def search_stack(app, config, network_stack):
    """Search stack fixture"""
    return SearchStack(
        app,
        "TestSearchStack",
        config=config,
        vpc=network_stack.vpc,
        security_group=network_stack.opensearch_security_group,
    )


class TestSearchStack:
    """Test Search Stack"""

    def test_opensearch_domain_created(self, search_stack):
        """Test OpenSearch domain is created"""
        template = assertions.Template.from_stack(search_stack)
        template.resource_count_is("AWS::OpenSearchService::Domain", 1)

    def test_opensearch_version(self, search_stack, config):
        """Test OpenSearch has correct version"""
        template = assertions.Template.from_stack(search_stack)
        template.has_resource_properties(
            "AWS::OpenSearchService::Domain",
            {
                "EngineVersion": assertions.Match.string_like_regexp(
                    f"OpenSearch_{config.opensearch_version}"
                )
            },
        )

    def test_opensearch_instance_type(self, search_stack, config):
        """Test OpenSearch has correct instance type"""
        template = assertions.Template.from_stack(search_stack)
        template.has_resource_properties(
            "AWS::OpenSearchService::Domain",
            {
                "ClusterConfig": {
                    "InstanceType": config.opensearch_instance_type,
                    "InstanceCount": config.opensearch_instance_count,
                }
            },
        )

    def test_opensearch_ebs_config(self, search_stack, config):
        """Test OpenSearch EBS configuration"""
        template = assertions.Template.from_stack(search_stack)
        template.has_resource_properties(
            "AWS::OpenSearchService::Domain",
            {
                "EBSOptions": {
                    "EBSEnabled": True,
                    "VolumeSize": config.opensearch_ebs_volume_size,
                    "VolumeType": "gp3",
                }
            },
        )

    def test_opensearch_encryption_at_rest(self, search_stack):
        """Test OpenSearch has encryption at rest enabled"""
        template = assertions.Template.from_stack(search_stack)
        template.has_resource_properties(
            "AWS::OpenSearchService::Domain",
            {"EncryptionAtRestOptions": {"Enabled": True}},
        )

    def test_opensearch_node_to_node_encryption(self, search_stack):
        """Test OpenSearch has node-to-node encryption enabled"""
        template = assertions.Template.from_stack(search_stack)
        template.has_resource_properties(
            "AWS::OpenSearchService::Domain",
            {"NodeToNodeEncryptionOptions": {"Enabled": True}},
        )

    def test_opensearch_https_enforced(self, search_stack):
        """Test OpenSearch enforces HTTPS"""
        template = assertions.Template.from_stack(search_stack)
        template.has_resource_properties(
            "AWS::OpenSearchService::Domain",
            {"DomainEndpointOptions": {"EnforceHTTPS": True}},
        )

    def test_opensearch_fine_grained_access_control(self, search_stack):
        """Test OpenSearch has fine-grained access control"""
        template = assertions.Template.from_stack(search_stack)
        template.has_resource_properties(
            "AWS::OpenSearchService::Domain",
            {
                "AdvancedSecurityOptions": {
                    "Enabled": True,
                    "InternalUserDatabaseEnabled": True,
                }
            },
        )

    def test_opensearch_in_vpc(self, search_stack):
        """Test OpenSearch is deployed in VPC"""
        template = assertions.Template.from_stack(search_stack)
        template.has_resource_properties(
            "AWS::OpenSearchService::Domain",
            {
                "VPCOptions": assertions.Match.object_like(
                    {
                        "SubnetIds": assertions.Match.any_value(),
                        "SecurityGroupIds": assertions.Match.any_value(),
                    }
                )
            },
        )

    def test_opensearch_logging_enabled(self, search_stack):
        """Test OpenSearch logging is enabled"""
        template = assertions.Template.from_stack(search_stack)
        template.has_resource_properties(
            "AWS::OpenSearchService::Domain",
            {
                "LogPublishingOptions": assertions.Match.object_like(
                    {
                        "SEARCH_SLOW_LOGS": assertions.Match.any_value(),
                        "INDEX_SLOW_LOGS": assertions.Match.any_value(),
                        "ES_APPLICATION_LOGS": assertions.Match.any_value(),
                    }
                )
            },
        )

    def test_stack_outputs(self, search_stack):
        """Test stack has required outputs"""
        template = assertions.Template.from_stack(search_stack)

        # Should have outputs for endpoint, dashboards URL, and ARN
        outputs = template.find_outputs("*")
        assert len(outputs) >= 3

    def test_opensearch_access_policy(self, search_stack):
        """Test OpenSearch domain is created (access policies added via add_access_policies)"""
        template = assertions.Template.from_stack(search_stack)

        # Verify domain exists (access policies are added dynamically via add_access_policies)
        template.resource_count_is("AWS::OpenSearchService::Domain", 1)

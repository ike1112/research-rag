"""
Unit tests for Search Stack (OpenSearch Serverless)
"""

import pytest
from aws_cdk import App, assertions

from config import InfraConfig
from stacks import NetworkStack, SearchStack, WorkflowStack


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


@pytest.fixture
def search_stack(app, config, workflow_stack):
    """Search stack fixture"""
    return SearchStack(
        app,
        "TestSearchStack",
        config=config,
        mwaa_execution_role=workflow_stack.execution_role,
    )


class TestSearchStack:
    """Test Search Stack (OpenSearch Serverless)"""

    def test_opensearch_collection_created(self, search_stack):
        """Test OpenSearch Serverless collection is created"""
        template = assertions.Template.from_stack(search_stack)
        template.resource_count_is("AWS::OpenSearchServerless::Collection", 1)

    def test_collection_type_vectorsearch(self, search_stack):
        """Test collection is configured for vector search"""
        template = assertions.Template.from_stack(search_stack)
        template.has_resource_properties(
            "AWS::OpenSearchServerless::Collection",
            {
                "Type": "VECTORSEARCH",
            },
        )

    def test_encryption_policy_created(self, search_stack):
        """Test encryption security policy is created"""
        template = assertions.Template.from_stack(search_stack)
        template.resource_count_is("AWS::OpenSearchServerless::SecurityPolicy", 2)

        # Check for encryption policy
        template.has_resource_properties(
            "AWS::OpenSearchServerless::SecurityPolicy",
            {
                "Type": "encryption",
            },
        )

    def test_network_policy_created(self, search_stack):
        """Test network security policy is created"""
        template = assertions.Template.from_stack(search_stack)

        # Check for network policy
        template.has_resource_properties(
            "AWS::OpenSearchServerless::SecurityPolicy",
            {
                "Type": "network",
            },
        )

    def test_data_access_policy_created(self, search_stack):
        """Test data access policy is created"""
        template = assertions.Template.from_stack(search_stack)
        template.resource_count_is("AWS::OpenSearchServerless::AccessPolicy", 1)

        template.has_resource_properties(
            "AWS::OpenSearchServerless::AccessPolicy",
            {
                "Type": "data",
            },
        )

    def test_mwaa_role_has_aoss_permissions(self, workflow_stack):
        """Test MWAA execution role has OpenSearch Serverless permissions"""
        template = assertions.Template.from_stack(workflow_stack)

        # Check that the role has a policy with aoss permissions
        template.has_resource_properties(
            "AWS::IAM::Policy",
            {
                "PolicyDocument": {
                    "Statement": assertions.Match.array_with(
                        [
                            assertions.Match.object_like(
                                {
                                    "Action": assertions.Match.array_with(
                                        [
                                            assertions.Match.string_like_regexp("aoss:.*"),
                                        ]
                                    ),
                                    "Effect": "Allow",
                                }
                            ),
                        ]
                    ),
                }
            },
        )

    def test_stack_outputs(self, search_stack):
        """Test stack has required outputs"""
        template = assertions.Template.from_stack(search_stack)

        # Should have outputs for endpoint, dashboards URL, ARN, and ID
        outputs = template.find_outputs("*")
        assert len(outputs) >= 4

    def test_collection_name_format(self, search_stack, config):
        """Test collection name follows naming convention"""
        template = assertions.Template.from_stack(search_stack)

        expected_name = f"{config.project_name}-vector-search-{config.environment}"
        template.has_resource_properties(
            "AWS::OpenSearchServerless::Collection",
            {
                "Name": expected_name,
            },
        )

    def test_encryption_uses_aws_owned_key(self, search_stack):
        """Test encryption policy uses AWS owned key"""
        template = assertions.Template.from_stack(search_stack)

        # Check encryption policy uses AWS owned key
        template.has_resource_properties(
            "AWS::OpenSearchServerless::SecurityPolicy",
            {
                "Type": "encryption",
                "Policy": assertions.Match.serialized_json(
                    assertions.Match.object_like(
                        {
                            "AWSOwnedKey": True,
                        }
                    )
                ),
            },
        )

    def test_network_policy_allows_public_access(self, search_stack):
        """Test network policy allows public access (for dev environment)"""
        template = assertions.Template.from_stack(search_stack)

        # Check network policy allows public access
        template.has_resource_properties(
            "AWS::OpenSearchServerless::SecurityPolicy",
            {
                "Type": "network",
                "Policy": assertions.Match.serialized_json(
                    assertions.Match.array_with(
                        [
                            assertions.Match.object_like(
                                {
                                    "AllowFromPublic": True,
                                }
                            )
                        ]
                    )
                ),
            },
        )

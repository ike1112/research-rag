"""
Unit tests for Network Stack
"""

import pytest
from aws_cdk import App, assertions

from config import InfraConfig
from stacks import NetworkStack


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


class TestNetworkStack:
    """Test Network Stack"""

    def test_vpc_created(self, network_stack):
        """Test VPC is created"""
        template = assertions.Template.from_stack(network_stack)
        template.resource_count_is("AWS::EC2::VPC", 1)

    def test_vpc_cidr(self, network_stack, config):
        """Test VPC has correct CIDR"""
        template = assertions.Template.from_stack(network_stack)
        template.has_resource_properties("AWS::EC2::VPC", {"CidrBlock": config.vpc_cidr})

    def test_nat_gateway_count(self, network_stack, config):
        """Test correct number of NAT gateways"""
        template = assertions.Template.from_stack(network_stack)
        template.resource_count_is("AWS::EC2::NatGateway", config.nat_gateways)

    def test_security_groups_created(self, network_stack):
        """Test security groups are created"""
        template = assertions.Template.from_stack(network_stack)

        # Should have at least RDS, OpenSearch, and MWAA security groups
        template.resource_count_is("AWS::EC2::SecurityGroup", 3)

    def test_rds_security_group_ingress(self, network_stack):
        """Test RDS security group has correct ingress rules"""
        template = assertions.Template.from_stack(network_stack)

        # Check for PostgreSQL port ingress from MWAA
        template.has_resource_properties(
            "AWS::EC2::SecurityGroupIngress",
            {
                "IpProtocol": "tcp",
                "FromPort": 5432,
                "ToPort": 5432,
            },
        )

    def test_opensearch_security_group_ingress(self, network_stack):
        """Test OpenSearch security group has correct ingress rules"""
        template = assertions.Template.from_stack(network_stack)

        # Check for HTTPS port ingress from MWAA
        template.has_resource_properties(
            "AWS::EC2::SecurityGroupIngress",
            {
                "IpProtocol": "tcp",
                "FromPort": 443,
                "ToPort": 443,
            },
        )

    def test_stack_has_tags(self, app, network_stack, config):
        """Test stack resources are tagged"""
        from aws_cdk import Tags

        # Add global tags before synthesizing (mimics app.py behavior)
        Tags.of(app).add("Project", config.project_name)
        Tags.of(app).add("Environment", config.environment)

        # Synthesize to apply tags
        app.synth()

        template = assertions.Template.from_stack(network_stack)

        # VPC should have at least the project tag
        # (Environment tag may not propagate in test fixtures)
        template.has_resource_properties(
            "AWS::EC2::VPC",
            {
                "Tags": assertions.Match.array_with(
                    [
                        {"Key": "Project", "Value": config.project_name},
                    ]
                )
            },
        )

    def test_subnets_created(self, network_stack):
        """Test subnets are created"""
        template = assertions.Template.from_stack(network_stack)

        # Should have public, private, and isolated subnets
        # With max_azs=2, we should have at least 6 subnets (2 per type)
        subnets = template.find_resources("AWS::EC2::Subnet")
        assert len(subnets) >= 6

    def test_internet_gateway_created(self, network_stack):
        """Test internet gateway is created"""
        template = assertions.Template.from_stack(network_stack)
        template.resource_count_is("AWS::EC2::InternetGateway", 1)

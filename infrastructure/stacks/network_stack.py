"""
Network Stack: VPC, Subnets, Security Groups, NAT Gateway
"""

from aws_cdk import Stack, Tags
from aws_cdk import aws_ec2 as ec2
from constructs import Construct

from config import InfraConfig


class NetworkStack(Stack):
    """Network infrastructure stack"""

    def __init__(self, scope: Construct, construct_id: str, config: InfraConfig, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        self.config = config

        # Create VPC with public and private subnets
        self.vpc = ec2.Vpc(
            self,
            "VPC",
            vpc_name=config.get_resource_name("vpc"),
            ip_addresses=ec2.IpAddresses.cidr(config.vpc_cidr),
            max_azs=config.max_azs,
            nat_gateways=config.nat_gateways,
            subnet_configuration=[
                ec2.SubnetConfiguration(
                    name="Public",
                    subnet_type=ec2.SubnetType.PUBLIC,
                    cidr_mask=24,
                ),
                ec2.SubnetConfiguration(
                    name="Private",
                    subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS,
                    cidr_mask=24,
                ),
                ec2.SubnetConfiguration(
                    name="Isolated",
                    subnet_type=ec2.SubnetType.PRIVATE_ISOLATED,
                    cidr_mask=24,
                ),
            ],
        )

        # Security Group for RDS
        self.rds_security_group = ec2.SecurityGroup(
            self,
            "RDSSecurityGroup",
            vpc=self.vpc,
            security_group_name=config.get_resource_name("rds-sg"),
            description="Security group for RDS PostgreSQL",
            allow_all_outbound=True,
        )

        # Security Group for OpenSearch
        self.opensearch_security_group = ec2.SecurityGroup(
            self,
            "OpenSearchSecurityGroup",
            vpc=self.vpc,
            security_group_name=config.get_resource_name("opensearch-sg"),
            description="Security group for OpenSearch",
            allow_all_outbound=True,
        )

        # Security Group for MWAA
        self.mwaa_security_group = ec2.SecurityGroup(
            self,
            "MWAASecurityGroup",
            vpc=self.vpc,
            security_group_name=config.get_resource_name("mwaa-sg"),
            description="Security group for MWAA",
            allow_all_outbound=True,
        )

        # Allow MWAA to connect to RDS
        self.rds_security_group.add_ingress_rule(
            peer=self.mwaa_security_group,
            connection=ec2.Port.tcp(5432),
            description="Allow MWAA to access RDS",
        )

        # Allow MWAA to connect to OpenSearch
        self.opensearch_security_group.add_ingress_rule(
            peer=self.mwaa_security_group,
            connection=ec2.Port.tcp(443),
            description="Allow MWAA to access OpenSearch",
        )

        # Self-referencing rule for MWAA (required for workers)
        self.mwaa_security_group.add_ingress_rule(
            peer=self.mwaa_security_group,
            connection=ec2.Port.all_traffic(),
            description="Allow MWAA components to communicate",
        )

        # Tags
        Tags.of(self.vpc).add("Project", config.project_name)
        Tags.of(self.vpc).add("Environment", config.environment)

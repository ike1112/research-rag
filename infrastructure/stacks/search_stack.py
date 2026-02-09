"""
Search Stack: Amazon OpenSearch Service Domain
"""

from aws_cdk import CfnOutput, RemovalPolicy, Stack
from aws_cdk import aws_ec2 as ec2
from aws_cdk import aws_iam as iam
from aws_cdk import aws_opensearchservice as opensearch
from constructs import Construct

from config import InfraConfig


class SearchStack(Stack):
    """OpenSearch service domain stack"""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        config: InfraConfig,
        vpc: ec2.Vpc,
        security_group: ec2.SecurityGroup,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        self.config = config

        # Create OpenSearch domain
        self.domain = opensearch.Domain(
            self,
            "OpenSearchDomain",
            domain_name=config.get_resource_name("opensearch"),
            version=opensearch.EngineVersion.open_search(config.opensearch_version),
            capacity=opensearch.CapacityConfig(
                data_node_instance_type=config.opensearch_instance_type,
                data_nodes=config.opensearch_instance_count,
                multi_az_with_standby_enabled=False,  # Cost optimization
            ),
            ebs=opensearch.EbsOptions(
                volume_size=config.opensearch_ebs_volume_size,
                volume_type=ec2.EbsDeviceVolumeType.GP3,
            ),
            vpc=vpc,
            vpc_subnets=[
                ec2.SubnetSelection(
                    subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS,
                    one_per_az=True,
                )
            ],
            security_groups=[security_group],
            zone_awareness=opensearch.ZoneAwarenessConfig(
                enabled=False,  # Single AZ for cost savings
            ),
            enforce_https=True,
            node_to_node_encryption=True,
            encryption_at_rest=opensearch.EncryptionAtRestOptions(
                enabled=True,
            ),
            fine_grained_access_control=opensearch.AdvancedSecurityOptions(
                master_user_name="admin",
            ),
            use_unsigned_basic_auth=True,
            logging=opensearch.LoggingOptions(
                slow_search_log_enabled=True,
                app_log_enabled=True,
                slow_index_log_enabled=True,
            ),
            removal_policy=RemovalPolicy.DESTROY,  # Change to RETAIN for production
        )

        # Add access policy for MWAA
        self.domain.add_access_policies(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                principals=[iam.AnyPrincipal()],
                actions=[
                    "es:ESHttp*",
                ],
                resources=[
                    f"{self.domain.domain_arn}/*",
                ],
            )
        )

        # Outputs
        CfnOutput(
            self,
            "OpenSearchDomainEndpoint",
            value=self.domain.domain_endpoint,
            description="OpenSearch domain endpoint",
            export_name=f"{config.get_stack_name('search')}-endpoint",
        )

        CfnOutput(
            self,
            "OpenSearchDashboardsURL",
            value=f"https://{self.domain.domain_endpoint}/_dashboards",
            description="OpenSearch Dashboards URL",
            export_name=f"{config.get_stack_name('search')}-dashboards-url",
        )

        CfnOutput(
            self,
            "OpenSearchDomainArn",
            value=self.domain.domain_arn,
            description="OpenSearch domain ARN",
            export_name=f"{config.get_stack_name('search')}-arn",
        )

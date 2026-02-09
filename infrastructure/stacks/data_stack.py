"""
Data Stack: RDS PostgreSQL Database
"""

from aws_cdk import CfnOutput, Duration, RemovalPolicy, Stack
from aws_cdk import aws_ec2 as ec2
from aws_cdk import aws_rds as rds
from aws_cdk import aws_secretsmanager as secretsmanager
from constructs import Construct

from config import InfraConfig


class DataStack(Stack):
    """RDS PostgreSQL database stack"""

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

        # Create database credentials secret
        self.db_credentials = secretsmanager.Secret(
            self,
            "DBCredentials",
            secret_name=config.get_resource_name("rds-credentials"),
            description="RDS PostgreSQL credentials",
            generate_secret_string=secretsmanager.SecretStringGenerator(
                secret_string_template='{"username": "' + config.rds_username + '"}',
                generate_string_key="password",
                exclude_punctuation=True,
                password_length=32,
            ),
        )

        # Create RDS PostgreSQL instance
        self.db_instance = rds.DatabaseInstance(
            self,
            "PostgreSQLInstance",
            instance_identifier=config.get_resource_name("postgresql"),
            engine=rds.DatabaseInstanceEngine.postgres(version=rds.PostgresEngineVersion.VER_16_1),
            instance_type=ec2.InstanceType(config.rds_instance_type),
            vpc=vpc,
            vpc_subnets=ec2.SubnetSelection(subnet_type=ec2.SubnetType.PRIVATE_ISOLATED),
            security_groups=[security_group],
            database_name=config.rds_database_name,
            credentials=rds.Credentials.from_secret(self.db_credentials),
            allocated_storage=config.rds_allocated_storage,
            max_allocated_storage=config.rds_max_allocated_storage,
            storage_encrypted=True,
            multi_az=config.enable_multi_az,
            backup_retention=Duration.days(config.rds_backup_retention_days),
            deletion_protection=config.enable_deletion_protection,
            removal_policy=(
                RemovalPolicy.SNAPSHOT
                if config.enable_deletion_protection
                else RemovalPolicy.DESTROY
            ),
            publicly_accessible=False,
            auto_minor_version_upgrade=True,
            enable_performance_insights=False,  # Enable for production
            cloudwatch_logs_exports=["postgresql"],
        )

        # Outputs
        CfnOutput(
            self,
            "DBEndpoint",
            value=self.db_instance.db_instance_endpoint_address,
            description="RDS PostgreSQL endpoint",
            export_name=f"{config.get_stack_name('data')}-endpoint",
        )

        CfnOutput(
            self,
            "DBPort",
            value=str(self.db_instance.db_instance_endpoint_port),
            description="RDS PostgreSQL port",
            export_name=f"{config.get_stack_name('data')}-port",
        )

        CfnOutput(
            self,
            "DBName",
            value=config.rds_database_name,
            description="RDS database name",
            export_name=f"{config.get_stack_name('data')}-dbname",
        )

        CfnOutput(
            self,
            "DBSecretArn",
            value=self.db_credentials.secret_arn,
            description="RDS credentials secret ARN",
            export_name=f"{config.get_stack_name('data')}-secret-arn",
        )

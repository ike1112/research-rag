"""
Workflow Stack: Amazon MWAA (Managed Workflows for Apache Airflow)
"""

from aws_cdk import CfnOutput, RemovalPolicy, Stack
from aws_cdk import aws_ec2 as ec2
from aws_cdk import aws_iam as iam
from aws_cdk import aws_mwaa as mwaa
from aws_cdk import aws_s3 as s3
from aws_cdk import aws_s3_deployment as s3deploy
from constructs import Construct

from config import InfraConfig


class WorkflowStack(Stack):
    """MWAA (Airflow) workflow orchestration stack"""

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

        # Create S3 bucket for DAGs
        self.dags_bucket = s3.Bucket(
            self,
            "DAGsBucket",
            bucket_name=config.get_resource_name("mwaa-dags"),
            versioned=True,
            encryption=s3.BucketEncryption.S3_MANAGED,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True,
        )

        # Add bucket policy to allow MWAA service access
        self.dags_bucket.add_to_resource_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                principals=[iam.ServicePrincipal("airflow.amazonaws.com")],
                actions=[
                    "s3:GetObject*",
                    "s3:GetBucket*",
                    "s3:List*",
                ],
                resources=[
                    self.dags_bucket.bucket_arn,
                    f"{self.dags_bucket.bucket_arn}/*",
                ],
                conditions={
                    "StringEquals": {
                        "aws:SourceAccount": self.account,
                    }
                },
            )
        )

        # Deploy initial DAG files
        dags_deployment = s3deploy.BucketDeployment(
            self,
            "DeployDAGs",
            sources=[s3deploy.Source.asset("./example_dags")],
            destination_bucket=self.dags_bucket,
            destination_key_prefix="dags",
        )

        # Create execution role for MWAA
        self.execution_role = iam.Role(
            self,
            "MWAAExecutionRole",
            role_name=config.get_resource_name("mwaa-execution-role"),
            assumed_by=iam.CompositePrincipal(
                iam.ServicePrincipal("airflow.amazonaws.com"),
                iam.ServicePrincipal("airflow-env.amazonaws.com"),
            ),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name("CloudWatchLogsFullAccess"),
            ],
        )

        # Add S3 permissions for DAGs bucket (explicit for MWAA requirements)
        self.execution_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "s3:GetObject*",
                    "s3:GetBucket*",
                    "s3:List*",
                    "s3:PutObject*",
                ],
                resources=[
                    self.dags_bucket.bucket_arn,
                    f"{self.dags_bucket.bucket_arn}/*",
                ],
            )
        )

        # Add permissions for Bedrock
        self.execution_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "bedrock:InvokeModel",
                    "bedrock:InvokeModelWithResponseStream",
                ],
                resources=["*"],
            )
        )

        # Add permissions for Secrets Manager (for RDS credentials)
        self.execution_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "secretsmanager:GetSecretValue",
                    "secretsmanager:DescribeSecret",
                ],
                resources=[
                    (
                        f"arn:aws:secretsmanager:{self.region}:{self.account}:"
                        f"secret:{config.project_name}-*"
                    )
                ],
            )
        )

        # Add permissions for OpenSearch Serverless (for vector search)
        self.execution_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "aoss:APIAccessAll",
                    "aoss:List*",
                    "aoss:Get*",
                    "aoss:BatchGet*",
                ],
                resources=[f"arn:aws:aoss:{self.region}:{self.account}:collection/*"],
            )
        )

        # Get private subnets
        private_subnets = vpc.select_subnets(subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS)

        # Create MWAA environment
        self.mwaa_environment = mwaa.CfnEnvironment(
            self,
            "MWAAEnvironment",
            name=config.get_resource_name("airflow"),
            airflow_version=config.mwaa_airflow_version,
            source_bucket_arn=self.dags_bucket.bucket_arn,
            dag_s3_path="dags",
            requirements_s3_path="dags/requirements.txt",
            execution_role_arn=self.execution_role.role_arn,
            network_configuration=mwaa.CfnEnvironment.NetworkConfigurationProperty(
                security_group_ids=[security_group.security_group_id],
                subnet_ids=private_subnets.subnet_ids,
            ),
            environment_class=config.mwaa_environment_class,
            max_workers=config.mwaa_max_workers,
            min_workers=config.mwaa_min_workers,
            webserver_access_mode="PUBLIC_ONLY",
            logging_configuration=mwaa.CfnEnvironment.LoggingConfigurationProperty(
                dag_processing_logs=mwaa.CfnEnvironment.ModuleLoggingConfigurationProperty(
                    enabled=True,
                    log_level="INFO",
                ),
                scheduler_logs=mwaa.CfnEnvironment.ModuleLoggingConfigurationProperty(
                    enabled=True,
                    log_level="INFO",
                ),
                task_logs=mwaa.CfnEnvironment.ModuleLoggingConfigurationProperty(
                    enabled=True,
                    log_level="INFO",
                ),
                webserver_logs=mwaa.CfnEnvironment.ModuleLoggingConfigurationProperty(
                    enabled=True,
                    log_level="INFO",
                ),
                worker_logs=mwaa.CfnEnvironment.ModuleLoggingConfigurationProperty(
                    enabled=True,
                    log_level="INFO",
                ),
            ),
        )

        # Ensure DAGs are deployed and IAM role is ready before MWAA environment starts
        self.mwaa_environment.node.add_dependency(dags_deployment)
        self.mwaa_environment.node.add_dependency(self.execution_role)

        # Outputs
        CfnOutput(
            self,
            "MWAAEnvironmentName",
            value=self.mwaa_environment.name,
            description="MWAA environment name",
            export_name=f"{config.get_stack_name('workflow')}-name",
        )

        CfnOutput(
            self,
            "DAGsBucketName",
            value=self.dags_bucket.bucket_name,
            description="S3 bucket for Airflow DAGs",
            export_name=f"{config.get_stack_name('workflow')}-dags-bucket",
        )

        CfnOutput(
            self,
            "MWAAWebserverURL",
            value=f"https://{self.mwaa_environment.attr_webserver_url}",
            description="MWAA webserver URL",
            export_name=f"{config.get_stack_name('workflow')}-webserver-url",
        )

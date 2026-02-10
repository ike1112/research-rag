#!/usr/bin/env python3
"""
AWS CDK Application Entry Point for Research RAG Infrastructure
"""

import os

from aws_cdk import App, Environment, Tags

from config import config
from stacks import DataStack, NetworkStack, ObservabilityStack, SearchStack, WorkflowStack


def main():
    """Main CDK application"""
    app = App()

    # Get AWS environment from context or environment variables
    env = Environment(
        account=os.environ.get("CDK_DEFAULT_ACCOUNT", config.aws_account),
        region=os.environ.get("CDK_DEFAULT_REGION", config.aws_region),
    )

    # Create Network Stack (VPC, Subnets, Security Groups)
    network_stack = NetworkStack(
        app,
        config.get_stack_name("network"),
        config=config,
        env=env,
        description="Network infrastructure (VPC, subnets, security groups)",
    )

    # Create Data Stack (RDS PostgreSQL)
    data_stack = DataStack(
        app,
        config.get_stack_name("data"),
        config=config,
        vpc=network_stack.vpc,
        security_group=network_stack.rds_security_group,
        env=env,
        description="Data storage (RDS PostgreSQL)",
    )
    data_stack.add_dependency(network_stack)

    # Create Workflow Stack (MWAA) - before search stack as it provides the execution role
    workflow_stack = WorkflowStack(
        app,
        config.get_stack_name("workflow"),
        config=config,
        vpc=network_stack.vpc,
        security_group=network_stack.mwaa_security_group,
        env=env,
        description="Workflow orchestration (Amazon MWAA)",
    )
    workflow_stack.add_dependency(network_stack)

    # Create Search Stack (OpenSearch Serverless)
    search_stack = SearchStack(
        app,
        config.get_stack_name("search"),
        config=config,
        mwaa_execution_role=workflow_stack.execution_role,
        env=env,
        description="Vector search (Amazon OpenSearch Serverless)",
    )
    search_stack.add_dependency(workflow_stack)

    # Create Observability Stack (CloudWatch)
    # Note: Stack variables are unused but needed for CDK app registration
    ObservabilityStack(
        app,
        config.get_stack_name("observability"),
        config=config,
        env=env,
        description="Monitoring and logging (CloudWatch)",
    )

    # Add global tags
    Tags.of(app).add("Project", config.project_name)
    Tags.of(app).add("Environment", config.environment)
    Tags.of(app).add("ManagedBy", "CDK")

    # Synthesize CloudFormation templates
    app.synth()


if __name__ == "__main__":
    main()

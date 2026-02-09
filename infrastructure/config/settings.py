"""
Configuration settings for AWS infrastructure
"""

import os
from dataclasses import dataclass
from typing import Optional

from aws_cdk import aws_logs as logs


@dataclass
class InfraConfig:
    """Infrastructure configuration settings"""

    # Project
    project_name: str = "research-rag"
    environment: str = "dev"

    # AWS
    aws_region: str = "us-east-1"
    aws_account: Optional[str] = None

    # Network
    vpc_cidr: str = "10.0.0.0/16"
    max_azs: int = 2
    nat_gateways: int = 1  # Single NAT for cost savings

    # RDS PostgreSQL
    rds_instance_type: str = "t4g.micro"
    rds_database_name: str = "rag_db"
    rds_username: str = "rag_admin"
    rds_allocated_storage: int = 20
    rds_max_allocated_storage: int = 100
    rds_backup_retention_days: int = 7

    # OpenSearch
    opensearch_instance_type: str = "t3.small.search"
    opensearch_instance_count: int = 1
    opensearch_ebs_volume_size: int = 20
    opensearch_version: str = "2.11"

    # MWAA (Airflow)
    mwaa_environment_class: str = "mw1.small"
    mwaa_max_workers: int = 2
    mwaa_min_workers: int = 1
    mwaa_airflow_version: str = "2.8.1"

    # Bedrock
    bedrock_model_id: str = "anthropic.claude-3-sonnet-20240229-v1:0"

    # Cost Controls
    enable_deletion_protection: bool = False  # Set to True for production
    enable_multi_az: bool = False  # Set to True for production

    # Observability
    log_retention_days: int = 7  # Will be mapped to logs.RetentionDays.ONE_WEEK

    @property
    def log_retention(self) -> logs.RetentionDays:
        """Get CloudWatch Logs retention period as enum"""
        # Map days to valid RetentionDays enum values
        retention_map = {
            1: logs.RetentionDays.ONE_DAY,
            3: logs.RetentionDays.THREE_DAYS,
            5: logs.RetentionDays.FIVE_DAYS,
            7: logs.RetentionDays.ONE_WEEK,
            14: logs.RetentionDays.TWO_WEEKS,
            30: logs.RetentionDays.ONE_MONTH,
            60: logs.RetentionDays.TWO_MONTHS,
            90: logs.RetentionDays.THREE_MONTHS,
            120: logs.RetentionDays.FOUR_MONTHS,
            150: logs.RetentionDays.FIVE_MONTHS,
            180: logs.RetentionDays.SIX_MONTHS,
            365: logs.RetentionDays.ONE_YEAR,
        }
        return retention_map.get(self.log_retention_days, logs.RetentionDays.ONE_WEEK)

    @classmethod
    def from_env(cls) -> "InfraConfig":
        """Load configuration from environment variables"""
        return cls(
            environment=os.getenv("ENVIRONMENT", "dev"),
            aws_region=os.getenv("AWS_REGION", "us-east-1"),
            aws_account=os.getenv("AWS_ACCOUNT"),
        )

    def get_stack_name(self, stack_type: str) -> str:
        """Generate stack name"""
        return f"{self.project_name}-{self.environment}-{stack_type}"

    def get_resource_name(self, resource_type: str) -> str:
        """Generate resource name"""
        return f"{self.project_name}-{self.environment}-{resource_type}"


# Default configuration instance
config = InfraConfig.from_env()

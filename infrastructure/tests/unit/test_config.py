"""
Unit tests for Infrastructure Configuration
"""

from config import InfraConfig


class TestInfraConfig:
    """Test Infrastructure Configuration"""

    def test_default_config_values(self):
        """Test default configuration values"""
        config = InfraConfig()

        assert config.project_name == "research-rag"
        assert config.environment == "dev"
        assert config.aws_region == "us-east-1"
        assert config.vpc_cidr == "10.0.0.0/16"
        assert config.max_azs == 2
        assert config.nat_gateways == 1

    def test_custom_config_values(self):
        """Test custom configuration values"""
        config = InfraConfig(
            project_name="custom-project",
            environment="production",
            aws_region="us-west-2",
            vpc_cidr="172.16.0.0/16",
        )

        assert config.project_name == "custom-project"
        assert config.environment == "production"
        assert config.aws_region == "us-west-2"
        assert config.vpc_cidr == "172.16.0.0/16"

    def test_rds_configuration(self):
        """Test RDS configuration"""
        config = InfraConfig()

        assert config.rds_instance_type == "t4g.micro"
        assert config.rds_database_name == "rag_db"
        assert config.rds_username == "rag_admin"
        assert config.rds_allocated_storage == 20
        assert config.rds_max_allocated_storage == 100
        assert config.rds_backup_retention_days == 7

    def test_opensearch_configuration(self):
        """Test OpenSearch configuration"""
        config = InfraConfig()

        assert config.opensearch_instance_type == "t3.small.search"
        assert config.opensearch_instance_count == 1
        assert config.opensearch_ebs_volume_size == 20
        assert config.opensearch_version == "2.11"

    def test_mwaa_configuration(self):
        """Test MWAA configuration"""
        config = InfraConfig()

        assert config.mwaa_environment_class == "mw1.small"
        assert config.mwaa_max_workers == 2
        assert config.mwaa_min_workers == 1
        assert config.mwaa_airflow_version == "2.8.1"

    def test_bedrock_configuration(self):
        """Test Bedrock configuration"""
        config = InfraConfig()

        assert config.bedrock_model_id == "anthropic.claude-3-sonnet-20240229-v1:0"

    def test_cost_controls(self):
        """Test cost control settings"""
        config = InfraConfig()

        assert config.enable_deletion_protection is False
        assert config.enable_multi_az is False
        assert config.nat_gateways == 1

    def test_observability_configuration(self):
        """Test observability configuration"""
        config = InfraConfig()

        assert config.log_retention_days == 7

    def test_stack_name_generation(self):
        """Test stack name generation"""
        config = InfraConfig(project_name="test-project", environment="dev")

        stack_name = config.get_stack_name("network")
        assert stack_name == "test-project-dev-network"

    def test_resource_name_generation(self):
        """Test resource name generation"""
        config = InfraConfig(project_name="test-project", environment="dev")

        resource_name = config.get_resource_name("vpc")
        assert resource_name == "test-project-dev-vpc"

    def test_from_env_method(self, monkeypatch):
        """Test configuration from environment variables"""
        monkeypatch.setenv("ENVIRONMENT", "production")
        monkeypatch.setenv("AWS_REGION", "eu-west-1")
        monkeypatch.setenv("AWS_ACCOUNT", "123456789012")

        config = InfraConfig.from_env()

        assert config.environment == "production"
        assert config.aws_region == "eu-west-1"
        assert config.aws_account == "123456789012"

    def test_production_settings(self):
        """Test production-specific settings can be configured"""
        config = InfraConfig(
            environment="production",
            enable_deletion_protection=True,
            enable_multi_az=True,
            nat_gateways=2,
        )

        assert config.environment == "production"
        assert config.enable_deletion_protection is True
        assert config.enable_multi_az is True
        assert config.nat_gateways == 2

"""
Shared pytest fixtures and configuration
"""

import os

import pytest
from aws_cdk import App


@pytest.fixture(scope="session", autouse=True)
def setup_test_environment():
    """Set up test environment variables"""
    os.environ["AWS_REGION"] = "us-east-1"
    os.environ["AWS_ACCOUNT"] = "123456789012"
    os.environ["ENVIRONMENT"] = "test"


@pytest.fixture(scope="function")
def cdk_app():
    """Create a fresh CDK app for each test"""
    return App()


@pytest.fixture(scope="session")
def aws_credentials():
    """Mock AWS credentials for testing"""
    os.environ["AWS_ACCESS_KEY_ID"] = "testing"
    os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
    os.environ["AWS_SECURITY_TOKEN"] = "testing"
    os.environ["AWS_SESSION_TOKEN"] = "testing"

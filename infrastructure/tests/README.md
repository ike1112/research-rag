# Infrastructure Tests

Comprehensive test suite for AWS CDK infrastructure.

## Test Structure

```
tests/
├── unit/                           # Unit tests for CDK stacks
│   ├── test_config.py             # Configuration tests
│   ├── test_network_stack.py      # VPC, subnets, security groups
│   ├── test_data_stack.py         # RDS PostgreSQL
│   ├── test_search_stack.py       # OpenSearch
│   ├── test_workflow_stack.py     # MWAA (Airflow)
│   └── test_observability_stack.py # CloudWatch
└── conftest.py                     # Shared fixtures
```

## Running Tests

### Quick Start

```bash
# Run all tests
make test

# Run with coverage
make test-coverage

# Run specific test file
pytest tests/unit/test_network_stack.py -v

# Run specific test class
pytest tests/unit/test_network_stack.py::TestNetworkStack -v

# Run specific test
pytest tests/unit/test_network_stack.py::TestNetworkStack::test_vpc_created -v
```

### Using pytest directly

```bash
# Install dependencies
pip install -r requirements-dev.txt

# Run all unit tests
pytest tests/unit -v

# Run with coverage report
pytest tests/unit --cov=stacks --cov=config --cov-report=term-missing

# Generate HTML coverage report
pytest tests/unit --cov=stacks --cov=config --cov-report=html
# Open htmlcov/index.html in browser

# Run tests matching a pattern
pytest tests/unit -k "test_rds" -v

# Run with verbose output
pytest tests/unit -vv

# Stop on first failure
pytest tests/unit -x

# Show test durations
pytest tests/unit --durations=10
```

## Test Categories

Tests are marked with pytest markers:

```bash
# Run only unit tests
pytest -m unit

# Run only integration tests (when available)
pytest -m integration

# Skip slow tests
pytest -m "not slow"
```

## What is Tested

### Network Stack
- ✓ VPC creation with correct CIDR
- ✓ Public, private, and isolated subnets
- ✓ NAT gateway configuration
- ✓ Security groups for RDS, OpenSearch, MWAA
- ✓ Security group rules and ingress/egress
- ✓ Internet Gateway
- ✓ Route tables
- ✓ Resource tagging

### Data Stack (RDS)
- ✓ RDS PostgreSQL instance creation
- ✓ Instance type and sizing
- ✓ PostgreSQL engine version
- ✓ Encryption at rest
- ✓ Database name configuration
- ✓ Not publicly accessible
- ✓ Multi-AZ configuration
- ✓ Secrets Manager credential storage
- ✓ Backup retention
- ✓ CloudWatch logs export

### Search Stack (OpenSearch)
- ✓ OpenSearch domain creation
- ✓ OpenSearch version
- ✓ Instance type and count
- ✓ EBS volume configuration
- ✓ Encryption at rest
- ✓ Node-to-node encryption
- ✓ HTTPS enforcement
- ✓ Fine-grained access control
- ✓ VPC deployment
- ✓ CloudWatch logging
- ✓ Access policies

### Workflow Stack (MWAA)
- ✓ MWAA environment creation
- ✓ Airflow version
- ✓ Environment class configuration
- ✓ Worker min/max settings
- ✓ Webserver access mode
- ✓ S3 DAGs bucket creation
- ✓ S3 bucket versioning
- ✓ S3 bucket encryption
- ✓ S3 bucket public access block
- ✓ IAM execution role
- ✓ Bedrock permissions
- ✓ Secrets Manager permissions
- ✓ CloudWatch logging for all components
- ✓ Network configuration

### Observability Stack (CloudWatch)
- ✓ SNS alarm topic creation
- ✓ CloudWatch log groups
- ✓ Log retention configuration
- ✓ CloudWatch dashboard
- ✓ RDS CPU alarms
- ✓ RDS storage alarms
- ✓ OpenSearch cluster health alarms
- ✓ Alarm actions with SNS

### Configuration
- ✓ Default values
- ✓ Custom configuration
- ✓ RDS settings
- ✓ OpenSearch settings
- ✓ MWAA settings
- ✓ Bedrock settings
- ✓ Cost controls
- ✓ Stack name generation
- ✓ Resource name generation
- ✓ Environment variable loading

## Coverage Goals

- **Target**: 80%+ code coverage
- **Current focus**: Unit tests for all CDK stacks
- **Future**: Integration tests for deployed infrastructure

## Continuous Integration

Tests run automatically on:
- Every push to `main` or `develop` branches
- Every pull request
- Changes to `infrastructure/**` files

See `.github/workflows/infrastructure.yml` for CI configuration.

## Writing New Tests

### Test Structure

```python
"""
Description of what is being tested
"""
import pytest
from aws_cdk import App, assertions
from config import InfraConfig
from stacks import YourStack

@pytest.fixture
def app():
    """CDK app fixture"""
    return App()

@pytest.fixture
def config():
    """Test configuration"""
    return InfraConfig(project_name="test", environment="test")

@pytest.fixture
def your_stack(app, config):
    """Your stack fixture"""
    return YourStack(app, "TestStack", config=config)

class TestYourStack:
    """Test Your Stack"""

    def test_resource_created(self, your_stack):
        """Test that resource is created"""
        template = assertions.Template.from_stack(your_stack)
        template.resource_count_is("AWS::Service::Resource", 1)

    def test_resource_properties(self, your_stack):
        """Test resource has correct properties"""
        template = assertions.Template.from_stack(your_stack)
        template.has_resource_properties(
            "AWS::Service::Resource",
            {"Property": "ExpectedValue"}
        )
```

### Best Practices

1. **Arrange-Act-Assert**: Structure tests clearly
2. **One assertion per test**: Keep tests focused
3. **Descriptive names**: Use `test_what_when_expected` format
4. **Use fixtures**: Share common setup across tests
5. **Mock external calls**: Don't make real AWS API calls in unit tests
6. **Test edge cases**: Not just happy paths

## Troubleshooting

### Common Issues

**Import errors**:
```bash
# Make sure you're in the infrastructure directory
cd infrastructure

# Install dependencies
pip install -r requirements-dev.txt
```

**Module not found**:
```bash
# Add project root to PYTHONPATH
export PYTHONPATH=$PWD:$PYTHONPATH
```

**CDK synthesis fails in tests**:
```bash
# Set required environment variables
export AWS_REGION=us-east-1
export AWS_ACCOUNT=123456789012
```

## Resources

- [AWS CDK Testing](https://docs.aws.amazon.com/cdk/v2/guide/testing.html)
- [pytest documentation](https://docs.pytest.org/)
- [pytest-cov documentation](https://pytest-cov.readthedocs.io/)

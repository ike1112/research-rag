# Research RAG AWS Infrastructure (CDK)

AWS CDK infrastructure for the production-grade RAG system.

## Architecture Overview

This infrastructure deploys:
- **VPC** with public and private subnets across 2 AZs
- **RDS PostgreSQL** (db.t4g.micro) for metadata storage
- **Amazon OpenSearch Serverless** (vector search) for RAG embeddings
- **MWAA** (mw1.small) for workflow orchestration
- **CloudWatch** for logging and monitoring
- **Bedrock** integration for LLM inference

### Key Features

- **Serverless Vector Search**: OpenSearch Serverless with auto-scaling for cost-effective RAG
- **Pay-per-use**: No fixed costs - scales to zero when idle
- **Optimized for Embeddings**: Native vector search with k-NN algorithms
- **Fully Managed**: No instance management, patching, or capacity planning

## Prerequisites

1. **AWS CLI** configured with credentials
2. **Python 3.12+**
3. **Node.js 18+** (for CDK CLI)
4. **AWS CDK CLI**: `npm install -g aws-cdk`

## Setup

### 1. Install Dependencies

```bash
cd infrastructure
pip install -r requirements.txt
```

### 2. Configure Environment

Set your AWS account and region:

```bash
export AWS_REGION=us-east-1
export AWS_ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
```

Or create a `.env` file:

```bash
ENVIRONMENT=dev
AWS_REGION=us-east-1
AWS_ACCOUNT=123456789012
```

### 3. Bootstrap CDK (First Time Only)

```bash
cdk bootstrap aws://$AWS_ACCOUNT/$AWS_REGION
```

## Deployment

### Deploy All Stacks

```bash
cdk deploy --all
```

### Deploy Individual Stacks

```bash
# Network only
cdk deploy research-rag-network-dev

# Data (RDS)
cdk deploy research-rag-data-dev

# Search (OpenSearch)
cdk deploy research-rag-search-dev

# Workflow (MWAA)
cdk deploy research-rag-workflow-dev

# Observability (CloudWatch)
cdk deploy research-rag-observability-dev
```

## Stack Dependencies

```
network_stack (VPC, Security Groups)
    ├── data_stack (RDS PostgreSQL)
    ├── search_stack (OpenSearch)
    └── workflow_stack (MWAA)

observability_stack (CloudWatch - independent)
```

## Outputs

After deployment, CDK will output:
- **RDS Endpoint**: PostgreSQL connection string
- **OpenSearch Endpoint**: Search API endpoint
- **OpenSearch Dashboards URL**: Web UI for OpenSearch
- **MWAA Webserver URL**: Airflow web interface
- **CloudWatch Dashboard URL**: Monitoring dashboard

## Configuration

Edit `config/settings.py` to customize:
- Instance types and sizes
- Backup retention policies
- Multi-AZ settings
- Cost optimization settings

### Cost Optimization Settings

Current defaults (monthly estimate ~$150-200):
- Single NAT Gateway (~$32/month)
- RDS db.t4g.micro (~$15/month)
- OpenSearch t3.small.search (~$40/month)
- MWAA mw1.small (~$60/month)
- Data transfer and storage (~$20-40/month)

## Management Commands

### View Stack Resources

```bash
cdk ls
```

### Show Stack Differences

```bash
cdk diff research-rag-data-dev
```

### Destroy Infrastructure

**Warning**: This will delete all resources!

```bash
# Destroy all stacks
cdk destroy --all

# Destroy specific stack
cdk destroy research-rag-workflow-dev
```

## Security

- All databases and services run in private subnets
- Credentials stored in AWS Secrets Manager
- Encryption at rest enabled for all data stores
- Security groups restrict access between services

## Monitoring

CloudWatch logs and metrics are configured for:
- RDS CPU, storage, and connections
- OpenSearch cluster health
- MWAA DAG executions
- Bedrock API usage (manual setup required)

Set up SNS email subscription:

```bash
aws sns subscribe \
  --topic-arn <ALARM_TOPIC_ARN> \
  --protocol email \
  --notification-endpoint your-email@example.com
```

## Troubleshooting

### CDK Bootstrap Error

```bash
cdk bootstrap aws://$AWS_ACCOUNT/$AWS_REGION --force
```

### Stack Stuck in UPDATE_ROLLBACK_FAILED

```bash
aws cloudformation continue-update-rollback --stack-name research-rag-network-dev
```

### Check Stack Events

```bash
aws cloudformation describe-stack-events \
  --stack-name research-rag-data-dev \
  --max-items 20
```

## Next Steps

After deployment:
1. Connect to RDS using credentials from Secrets Manager
2. Access OpenSearch Dashboards to configure index templates
3. Upload DAGs to the MWAA S3 bucket
4. Run the Week 1 notebook to validate all services
5. Configure Bedrock model access in IAM

## Development

To add new resources:
1. Update the appropriate stack in `stacks/`
2. Update configuration in `config/settings.py`
3. Run `cdk diff` to preview changes
4. Run `cdk deploy` to apply changes

## Support

For issues or questions:
- Check AWS CloudFormation console for detailed error messages
- Review CloudWatch logs for service-specific issues
- Consult AWS documentation for service limits and quotas

# Quick Start Guide

## One-Command Deployment

```bash
cd infrastructure
./deploy.sh
```

This script will:
1. Check prerequisites (AWS CLI, CDK, Python)
2. Install Python dependencies
3. Bootstrap CDK (if needed)
4. Deploy all infrastructure stacks
5. Display service endpoints

## What Gets Deployed

- **VPC** with public/private subnets
- **RDS PostgreSQL** (db.t4g.micro)
- **Amazon OpenSearch Serverless** (vector search collection)
- **MWAA** (mw1.small Airflow)
- **CloudWatch** logs and alarms

**Estimated Cost**: ~$80-120/month (varies with usage, OpenSearch Serverless scales to near-zero when idle)

## Post-Deployment

### 1. Get RDS Credentials

```bash
aws secretsmanager get-secret-value \
  --secret-id research-rag-rds-credentials-dev \
  --query SecretString \
  --output text | jq
```

### 2. Access OpenSearch Serverless Dashboards

Get the URL from stack outputs:

```bash
aws cloudformation describe-stacks \
  --stack-name research-rag-search-dev \
  --query 'Stacks[0].Outputs[?OutputKey==`OpenSearchDashboardsURL`].OutputValue' \
  --output text
```

**Note**: OpenSearch Serverless uses IAM authentication. Access via:
- AWS Console → OpenSearch Service → Collections
- Or use IAM credentials with the OpenSearch API client

### 3. Access MWAA Webserver

Get the URL from stack outputs:

```bash
aws cloudformation describe-stacks \
  --stack-name research-rag-workflow-dev \
  --query 'Stacks[0].Outputs[?OutputKey==`MWAAWebserverURL`].OutputValue' \
  --output text
```

### 4. Upload Sample DAG

```bash
# Get bucket name
BUCKET=$(aws cloudformation describe-stacks \
  --stack-name research-rag-workflow-dev \
  --query 'Stacks[0].Outputs[?OutputKey==`DAGsBucketName`].OutputValue' \
  --output text)

# Upload example DAG
aws s3 cp example_dags/example_health_check.py s3://$BUCKET/dags/
```

### 5. Validate Infrastructure

```bash
python3 validate.py
```

## Connect from Notebook

Update the Week 1 notebook with these endpoints:

```python
# RDS
import boto3
import json

sm = boto3.client('secretsmanager')
secret = sm.get_secret_value(SecretId='research-rag-rds-credentials-dev')
creds = json.loads(secret['SecretString'])

rds_endpoint = "YOUR_RDS_ENDPOINT"  # From stack outputs
rds_database = "rag_db"

# OpenSearch
opensearch_endpoint = "YOUR_OPENSEARCH_ENDPOINT"  # From stack outputs

# Bedrock
bedrock_client = boto3.client('bedrock-runtime', region_name='us-east-1')
```

## Cleanup

To destroy all infrastructure:

```bash
./destroy.sh
```

**Warning**: This deletes everything! RDS will create a final snapshot.

## Troubleshooting

### Stack deployment fails

Check CloudFormation console for detailed errors:

```bash
aws cloudformation describe-stack-events \
  --stack-name research-rag-STACKNAME-dev \
  --max-items 20
```

### OpenSearch not accessible

OpenSearch takes 15-30 minutes to provision. Check status:

```bash
aws opensearch describe-domain \
  --domain-name research-rag-opensearch-dev \
  --query 'DomainStatus.Processing'
```

### MWAA environment stuck

MWAA can take 20-30 minutes to create. Check status:

```bash
aws mwaa get-environment \
  --name research-rag-airflow-dev \
  --query 'Environment.Status'
```

## Cost Optimization

Edit `config/settings.py` to:
- Use smaller instance types
- Reduce backup retention
- Disable multi-AZ (already disabled)
- Reduce log retention days

## Next Steps

1. ✅ Deploy infrastructure
2. ✅ Validate all services
3. ✅ Upload DAGs to MWAA
4. 📝 Update Week 1 notebook with AWS endpoints
5. 📝 Test Bedrock integration
6. 📝 Load sample data into RDS and OpenSearch

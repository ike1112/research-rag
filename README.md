# Research RAG

A RAG (Retrieval Augmented Generation) system for research document processing on AWS infrastructure.

## Overview

This system implements question-answering over research documents using:
- Semantic search with vector embeddings
- Hybrid search (BM25 + vector) via Amazon OpenSearch
- LLM integration through AWS Bedrock
- Workflow orchestration with Apache Airflow (MWAA)
- Metadata storage in PostgreSQL

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│   Airflow   │────▶│  PostgreSQL  │     │   Bedrock   │
│   (MWAA)    │     │    (RDS)     │     │    (LLM)    │
└─────────────┘     └──────────────┘     └─────────────┘
       │                                          ▲
       │            ┌──────────────┐              │
       └───────────▶│  OpenSearch  │──────────────┘
                    │  (Vectors +  │
                    │   BM25)      │
                    └──────────────┘
```

Key components:
- VPC with multi-AZ network (public/private/isolated subnets)
- RDS PostgreSQL for document metadata and system state
- Amazon OpenSearch for hybrid search with vector support
- MWAA (Apache Airflow) for ETL and inference workflows
- CloudWatch for monitoring, logging, and alerting
- AWS Bedrock for Claude/Titan model access

## Quick Start

Deploy the infrastructure:

```bash
cd infrastructure
./deploy.sh
```

Deployment takes approximately 30 minutes. See [infrastructure/README.md](infrastructure/README.md) for detailed instructions.

Validate the deployment:

```bash
cd infrastructure
python3 validate.py
```

## Project Structure

```
research-rag/
├── infrastructure/          # AWS CDK infrastructure code
│   ├── stacks/             # Modular CDK stacks
│   ├── config/             # Configuration management
│   ├── tests/              # Infrastructure tests
│   ├── example_dags/       # Sample Airflow DAGs
│   ├── deploy.sh           # One-command deployment
│   └── README.md           # Full infrastructure docs
└── README.md               # This file
```

## Cost Estimate

Development environment runs approximately $170-180/month:
- RDS PostgreSQL (db.t4g.micro): $15/mo
- OpenSearch (t3.small.search): $40/mo
- MWAA (mw1.small): $60/mo
- NAT Gateway: $32/mo
- CloudWatch & Data Transfer: $20/mo

See [infrastructure/README.md](infrastructure/README.md#cost-optimization) for scaling options.

## Security

- All services deployed in private subnets
- Encryption at rest and in transit
- Secrets managed via AWS Secrets Manager
- Fine-grained access control
- Security group isolation
- IAM roles with least privilege

## Documentation

- [Infrastructure README](infrastructure/README.md) - Complete AWS CDK documentation
- [Quickstart Guide](infrastructure/QUICKSTART.md) - Fast deployment path
- [Dev Tooling](infrastructure/DEV_TOOLING_SUMMARY.md) - Testing and development
- [Example DAGs](infrastructure/example_dags/) - Airflow workflow samples

## Development

### Prerequisites

- AWS CLI configured
- Python 3.12+
- Node.js 20+ (for CDK)
- Docker (for local testing)

### Local Setup

```bash
cd infrastructure
pip install -r requirements-dev.txt
pre-commit install
```

### Run Tests

```bash
cd infrastructure
make test
```

### CI/CD

GitHub Actions automatically:
- Runs linting, type checking, and tests
- Validates CDK synthesis
- Performs security scanning
- Deploys to AWS on merge to main

See [.github/workflows/infrastructure.yml](.github/workflows/infrastructure.yml)

## Workflow

1. Document Ingestion - Upload PDFs/docs to S3
2. Processing - Airflow DAG extracts text and chunks documents
3. Embedding - Generate vectors using Bedrock embeddings
4. Indexing - Store in OpenSearch (vectors + metadata)
5. Query - Hybrid search retrieves relevant chunks
6. Generation - Bedrock LLM generates contextual answers

## Monitoring

CloudWatch dashboard tracks:
- RDS metrics (CPU, storage, connections)
- OpenSearch health (cluster status, query latency)
- MWAA metrics (DAG runs, task failures)
- Custom alarms for critical thresholds

## Pre-commit hooks enforce:
- Code formatting (black, isort)
- Linting (flake8, pylint)
- Type checking (mypy)
- Security scanning (checkov)

#!/bin/bash
# Destroy script for Research RAG AWS Infrastructure

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${RED}Research RAG Infrastructure Destruction${NC}"
echo "========================================"
echo -e "${RED}WARNING: This will DELETE all resources!${NC}"

# Get AWS account and region
export AWS_ACCOUNT=$(aws sts get-caller-identity --query Account --output text 2>/dev/null || echo "")
export AWS_REGION=$(aws configure get region 2>/dev/null || echo "us-east-1")

echo -e "\n${YELLOW}AWS Configuration:${NC}"
echo "  Account: $AWS_ACCOUNT"
echo "  Region: $AWS_REGION"

echo -e "\n${YELLOW}Stacks to be destroyed:${NC}"
echo "  1. research-rag-workflow-dev (MWAA)"
echo "  2. research-rag-search-dev (OpenSearch)"
echo "  3. research-rag-data-dev (RDS PostgreSQL - with final snapshot)"
echo "  4. research-rag-observability-dev (CloudWatch)"
echo "  5. research-rag-network-dev (VPC)"

# Double confirmation
read -p "$(echo -e ${RED}Are you absolutely sure you want to destroy ALL infrastructure? [yes/NO]: ${NC})" -r
echo
if [[ ! $REPLY == "yes" ]]; then
    echo -e "${YELLOW}Destruction cancelled.${NC}"
    exit 0
fi

read -p "$(echo -e ${RED}Type 'DELETE' to confirm: ${NC})" -r
echo
if [[ ! $REPLY == "DELETE" ]]; then
    echo -e "${YELLOW}Destruction cancelled.${NC}"
    exit 0
fi

# Destroy stacks
echo -e "\n${YELLOW}Destroying infrastructure...${NC}"
cdk destroy --all --force

echo -e "\n${GREEN}✓ All stacks destroyed${NC}"
echo -e "${YELLOW}Note: RDS may have created a final snapshot. Check the RDS console to delete it if needed.${NC}"

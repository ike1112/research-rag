#!/bin/bash
# Deployment script for Research RAG AWS Infrastructure

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}Research RAG Infrastructure Deployment${NC}"
echo "========================================"

# Check prerequisites
echo -e "\n${YELLOW}Checking prerequisites...${NC}"

if ! command -v aws &> /dev/null; then
    echo -e "${RED}AWS CLI not found. Please install it first.${NC}"
    exit 1
fi

if ! command -v cdk &> /dev/null; then
    echo -e "${RED}AWS CDK CLI not found. Please install it: npm install -g aws-cdk${NC}"
    exit 1
fi

if ! command -v python3 &> /dev/null; then
    echo -e "${RED}Python 3 not found. Please install Python 3.12+${NC}"
    exit 1
fi

echo -e "${GREEN}✓ All prerequisites met${NC}"

# Get AWS account and region
export AWS_ACCOUNT=$(aws sts get-caller-identity --query Account --output text 2>/dev/null || echo "")
export AWS_REGION=$(aws configure get region 2>/dev/null || echo "us-east-1")

if [ -z "$AWS_ACCOUNT" ]; then
    echo -e "${RED}Unable to get AWS account. Please configure AWS CLI.${NC}"
    exit 1
fi

echo -e "\n${YELLOW}AWS Configuration:${NC}"
echo "  Account: $AWS_ACCOUNT"
echo "  Region: $AWS_REGION"

# Install Python dependencies
echo -e "\n${YELLOW}Installing Python dependencies...${NC}"
pip install -q -r requirements.txt
echo -e "${GREEN}✓ Dependencies installed${NC}"

# Check if CDK is bootstrapped
echo -e "\n${YELLOW}Checking CDK bootstrap status...${NC}"
if ! aws cloudformation describe-stacks --stack-name CDKToolkit --region $AWS_REGION &> /dev/null; then
    echo -e "${YELLOW}CDK not bootstrapped. Bootstrapping now...${NC}"
    cdk bootstrap aws://$AWS_ACCOUNT/$AWS_REGION
    echo -e "${GREEN}✓ CDK bootstrapped${NC}"
else
    echo -e "${GREEN}✓ CDK already bootstrapped${NC}"
fi

# Synthesize templates
echo -e "\n${YELLOW}Synthesizing CloudFormation templates...${NC}"
cdk synth --quiet
echo -e "${GREEN}✓ Templates synthesized${NC}"

# Show deployment plan
echo -e "\n${YELLOW}Deployment Plan:${NC}"
echo "  The following stacks will be deployed:"
echo "    1. research-rag-dev-network (VPC, Security Groups)"
echo "    2. research-rag-dev-data (RDS PostgreSQL)"
echo "    3. research-rag-dev-search (OpenSearch)"
echo "    4. research-rag-dev-workflow (MWAA)"
echo "    5. research-rag-dev-observability (CloudWatch)"

# Prompt for confirmation
read -p "$(echo -e ${YELLOW}Do you want to proceed with deployment? [y/N]: ${NC})" -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo -e "${YELLOW}Deployment cancelled.${NC}"
    exit 0
fi

# Deploy stacks
echo -e "\n${YELLOW}Deploying infrastructure...${NC}"
cdk deploy --all --require-approval never

echo -e "\n${GREEN}✓ Deployment complete!${NC}"

# Show outputs
echo -e "\n${YELLOW}Retrieving stack outputs...${NC}"

echo -e "\n${GREEN}RDS PostgreSQL:${NC}"
aws cloudformation describe-stacks \
  --stack-name research-rag-dev-data \
  --query 'Stacks[0].Outputs' \
  --output table 2>/dev/null || echo "  Stack not found or no outputs"

echo -e "\n${GREEN}OpenSearch:${NC}"
aws cloudformation describe-stacks \
  --stack-name research-rag-dev-search \
  --query 'Stacks[0].Outputs' \
  --output table 2>/dev/null || echo "  Stack not found or no outputs"

echo -e "\n${GREEN}MWAA:${NC}"
aws cloudformation describe-stacks \
  --stack-name research-rag-dev-workflow \
  --query 'Stacks[0].Outputs' \
  --output table 2>/dev/null || echo "  Stack not found or no outputs"

echo -e "\n${YELLOW}Next Steps:${NC}"
echo "  1. Check the outputs above for service endpoints"
echo "  2. Get RDS credentials: aws secretsmanager get-secret-value --secret-id research-rag-dev-rds-credentials"
echo "  3. Access MWAA webserver using the URL above"
echo "  4. Run the Week 1 notebook to validate all services"

echo -e "\n${GREEN}Deployment successful!${NC}"

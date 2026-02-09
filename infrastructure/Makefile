.PHONY: help install install-dev test test-unit test-coverage lint format type-check pre-commit synth deploy destroy clean

help: ## Show this help message
	@echo 'Usage: make [target]'
	@echo ''
	@echo 'Available targets:'
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

install: ## Install production dependencies
	pip install -r requirements.txt

install-dev: install ## Install development dependencies
	pip install -r requirements-dev.txt
	pre-commit install

test: test-unit ## Run all tests

test-unit: ## Run unit tests
	pytest tests/unit -v

test-coverage: ## Run tests with coverage report
	pytest tests/unit --cov=stacks --cov=config --cov-report=term-missing --cov-report=html

lint: ## Run linting (flake8)
	flake8 stacks/ config/ tests/

format: ## Format code with black
	black stacks/ config/ tests/ app.py
	isort stacks/ config/ tests/ app.py

format-check: ## Check code formatting without making changes
	black --check stacks/ config/ tests/ app.py
	isort --check-only stacks/ config/ tests/ app.py

type-check: ## Run type checking with mypy
	mypy stacks/ config/ app.py

pre-commit: ## Run pre-commit hooks on all files
	pre-commit run --all-files

synth: ## Synthesize CloudFormation templates
	cdk synth

diff: ## Show difference between deployed and local stacks
	cdk diff --all

deploy: ## Deploy all stacks
	./deploy.sh

deploy-stack: ## Deploy specific stack (usage: make deploy-stack STACK=network)
	cdk deploy $(STACK)

destroy: ## Destroy all stacks
	./destroy.sh

validate: ## Validate deployed infrastructure
	python3 validate.py

clean: ## Clean build artifacts
	rm -rf cdk.out/
	rm -rf .pytest_cache/
	rm -rf htmlcov/
	rm -rf .coverage
	rm -rf .mypy_cache/
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name '*.pyc' -delete

bootstrap: ## Bootstrap CDK in AWS account
	cdk bootstrap

list: ## List all stacks
	cdk ls

watch: ## Watch for changes and auto-deploy
	cdk watch

doctor: ## Check prerequisites and configuration
	@echo "Checking prerequisites..."
	@command -v python3 >/dev/null 2>&1 || { echo "Python 3 is not installed"; exit 1; }
	@command -v aws >/dev/null 2>&1 || { echo "AWS CLI is not installed"; exit 1; }
	@command -v cdk >/dev/null 2>&1 || { echo "AWS CDK CLI is not installed"; exit 1; }
	@echo "✓ Python 3: $$(python3 --version)"
	@echo "✓ AWS CLI: $$(aws --version)"
	@echo "✓ CDK CLI: $$(cdk --version)"
	@echo "✓ AWS Account: $$(aws sts get-caller-identity --query Account --output text 2>/dev/null || echo 'Not configured')"
	@echo "✓ AWS Region: $$(aws configure get region 2>/dev/null || echo 'Not configured')"
	@echo "\nAll prerequisites met!"

ci: format-check lint type-check test-coverage ## Run all CI checks

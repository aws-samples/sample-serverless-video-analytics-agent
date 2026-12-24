#!/bin/bash
# Step 2: Create ECR Repository
# This script creates an Amazon ECR repository to store Docker images

set -e

echo "=========================================="
echo "Step 2: Create ECR Repository"
echo "=========================================="
echo ""

# Configuration
REPOSITORY_NAME="${REPOSITORY_NAME:-facetohealth-api}"
REGION="${AWS_REGION:-us-east-1}"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo "Configuration:"
echo "  Repository: $REPOSITORY_NAME"
echo "  Region: $REGION"
echo ""

# Get AWS Account ID
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo "AWS Account: $ACCOUNT_ID"
echo ""

# Check if repository already exists
echo "Checking if ECR repository exists..."
if aws ecr describe-repositories --repository-names $REPOSITORY_NAME --region $REGION &> /dev/null; then
    echo -e "${YELLOW}Repository already exists${NC}"
    REPOSITORY_URI=$(aws ecr describe-repositories \
        --repository-names $REPOSITORY_NAME \
        --region $REGION \
        --query 'repositories[0].repositoryUri' \
        --output text)
else
    echo "Creating ECR repository..."
    REPOSITORY_URI=$(aws ecr create-repository \
        --repository-name $REPOSITORY_NAME \
        --region $REGION \
        --query 'repository.repositoryUri' \
        --output text)
    echo -e "${GREEN}✓ Repository created${NC}"
fi

echo ""
echo "=========================================="
echo -e "${GREEN}Step 2 Complete${NC}"
echo "=========================================="
echo ""
echo "Repository URI: $REPOSITORY_URI"
echo ""
echo "Save this for next steps:"
echo "  export ECR_URI=$REPOSITORY_URI"
echo ""
echo "Next step: Run step3_build_docker_image.sh"

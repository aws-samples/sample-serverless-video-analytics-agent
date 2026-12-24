#!/bin/bash
# Step 1: Verify Prerequisites
# This script checks that all required tools and AWS credentials are configured

set -e

echo "=========================================="
echo "Step 1: Verify Prerequisites"
echo "=========================================="
echo ""

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

ERRORS=0

# Check Docker
echo "Checking Docker..."
if command -v docker &> /dev/null; then
    DOCKER_VERSION=$(docker --version)
    echo -e "${GREEN}✓ Docker installed: $DOCKER_VERSION${NC}"
    
    # Check if Docker is running
    if docker ps &> /dev/null; then
        echo -e "${GREEN}✓ Docker is running${NC}"
    else
        echo -e "${RED}✗ Docker is not running. Please start Docker Desktop.${NC}"
        ERRORS=$((ERRORS + 1))
    fi
else
    echo -e "${RED}✗ Docker not installed${NC}"
    echo "  Install: brew install --cask docker"
    ERRORS=$((ERRORS + 1))
fi
echo ""

# Check AWS CLI
echo "Checking AWS CLI..."
if command -v aws &> /dev/null; then
    AWS_VERSION=$(aws --version)
    echo -e "${GREEN}✓ AWS CLI installed: $AWS_VERSION${NC}"
else
    echo -e "${RED}✗ AWS CLI not installed${NC}"
    echo "  Install: brew install awscli"
    ERRORS=$((ERRORS + 1))
fi
echo ""

# Check AWS Credentials
echo "Checking AWS Credentials..."
if aws sts get-caller-identity &> /dev/null; then
    ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
    USER_ARN=$(aws sts get-caller-identity --query Arn --output text)
    echo -e "${GREEN}✓ AWS credentials configured${NC}"
    echo "  Account ID: $ACCOUNT_ID"
    echo "  User ARN: $USER_ARN"
else
    echo -e "${RED}✗ AWS credentials not configured${NC}"
    echo "  Run: aws configure"
    ERRORS=$((ERRORS + 1))
fi
echo ""

# Check Python
echo "Checking Python..."
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version)
    echo -e "${GREEN}✓ Python installed: $PYTHON_VERSION${NC}"
else
    echo -e "${RED}✗ Python not installed${NC}"
    ERRORS=$((ERRORS + 1))
fi
echo ""

# Summary
echo "=========================================="
if [ $ERRORS -eq 0 ]; then
    echo -e "${GREEN}✓ All prerequisites verified${NC}"
    echo "=========================================="
    echo ""
    echo "Next step: Run step2_create_ecr_repository.sh"
    exit 0
else
    echo -e "${RED}✗ $ERRORS prerequisite(s) failed${NC}"
    echo "=========================================="
    echo ""
    echo "Please fix the issues above before proceeding."
    exit 1
fi

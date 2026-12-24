#!/bin/bash
# Step 4: Push Docker Image to ECR

set -e

echo "=========================================="
echo "Step 4: Push Docker Image to ECR"
echo "=========================================="
echo ""

REPOSITORY_NAME="${REPOSITORY_NAME:-facetohealth-api}"
IMAGE_NAME="${IMAGE_NAME:-facetohealth-api}"
REGION="${AWS_REGION:-us-east-1}"

GREEN='\033[0;32m'
NC='\033[0m'

ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
ECR_URI="$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/$REPOSITORY_NAME"

echo "Configuration:"
echo "  Image: $IMAGE_NAME:latest"
echo "  ECR URI: $ECR_URI:latest"
echo ""

echo "Step 1: Login to ECR..."
aws ecr get-login-password --region $REGION | \
  docker login --username AWS --password-stdin $ECR_URI
echo -e "${GREEN}✓ Logged in${NC}"
echo ""

echo "Step 2: Tag image..."
docker tag $IMAGE_NAME:latest $ECR_URI:latest
echo -e "${GREEN}✓ Image tagged${NC}"
echo ""

echo "Step 3: Push image to ECR..."
docker push $ECR_URI:latest
echo -e "${GREEN}✓ Image pushed${NC}"
echo ""

echo "=========================================="
echo -e "${GREEN}Step 4 Complete${NC}"
echo "=========================================="
echo ""
echo "Image URI: $ECR_URI:latest"
echo ""
echo "Next step: Run step5_create_s3_bucket.sh"

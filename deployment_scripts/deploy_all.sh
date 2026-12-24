#!/bin/bash
# Main Deployment Script - FaceToHealth API
# This script orchestrates all deployment steps

set -e

echo "=========================================="
echo "FaceToHealth API - Complete Deployment"
echo "=========================================="
echo ""

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Configuration
export FUNCTION_NAME="${FUNCTION_NAME:-facetohealth-api}"
export REPOSITORY_NAME="${REPOSITORY_NAME:-facetohealth-api}"
export IMAGE_NAME="${IMAGE_NAME:-facetohealth-api}"
export S3_BUCKET="${S3_BUCKET:-facetohealth-storage-$(whoami)}"
export AWS_REGION="${AWS_REGION:-us-east-1}"
export ROLE_NAME="${ROLE_NAME:-${FUNCTION_NAME}-role}"
export API_NAME="${API_NAME:-${FUNCTION_NAME}-api}"

echo "Deployment Configuration:"
echo "  Function Name: $FUNCTION_NAME"
echo "  Repository: $REPOSITORY_NAME"
echo "  S3 Bucket: $S3_BUCKET"
echo "  Region: $AWS_REGION"
echo ""

read -p "Continue with deployment? (y/n) " -n 1 -r
echo ""
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Deployment cancelled"
    exit 1
fi

echo ""
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
START_TIME=$(date +%s)

# Step 1: Verify Prerequisites
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Step 1/10: Verify Prerequisites${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
bash "$SCRIPT_DIR/step1_verify_prerequisites.sh"
echo ""

# Step 2: Create ECR Repository
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Step 2/10: Create ECR Repository${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
bash "$SCRIPT_DIR/step2_create_ecr_repository.sh"
echo ""

# Step 3: Build Docker Image
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Step 3/10: Build Docker Image${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
bash "$SCRIPT_DIR/step3_build_docker_image.sh"
echo ""

# Step 4: Push to ECR
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Step 4/10: Push Docker Image to ECR${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
bash "$SCRIPT_DIR/step4_push_to_ecr.sh"
echo ""

# Step 5: Create S3 Bucket
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Step 5/10: Create S3 Bucket${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
bash "$SCRIPT_DIR/step5_create_s3_bucket.sh"
echo ""

# Step 6: Create IAM Role
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Step 6/10: Create IAM Role${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
bash "$SCRIPT_DIR/step6_create_iam_role.sh"
echo ""

# Step 7: Create Lambda Function
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Step 7/10: Create Lambda Function${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
bash "$SCRIPT_DIR/step7_create_lambda_function.sh"
echo ""

# Step 8: Create API Gateway
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Step 8/10: Create API Gateway${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
bash "$SCRIPT_DIR/step8_create_api_gateway.sh"
echo ""

# Step 9: Test Deployment
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Step 9/10: Test Deployment${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
bash "$SCRIPT_DIR/step9_test_deployment.sh"
echo ""

# Step 10: Create CloudTrail
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Step 10/10: Create CloudTrail${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
bash "$SCRIPT_DIR/step10_create_cloudtrail.sh"
echo ""

# Optional: expose the same function to AI agents through AgentCore Gateway
if [[ "${ENABLE_AGENTCORE:-n}" =~ ^[Yy]$ ]]; then
    echo -e "${BLUE}Step 11: Create AgentCore Gateway (optional)${NC}"
    bash "$SCRIPT_DIR/step11_create_agentcore_gateway.sh"
    echo ""
fi
END_TIME=$(date +%s)
DURATION=$((END_TIME - START_TIME))
MINUTES=$((DURATION / 60))
SECONDS=$((DURATION % 60))

# Get final API endpoint
API_ID=$(aws apigatewayv2 get-apis --query "Items[?Name=='$API_NAME'].ApiId" --output text)
API_ENDPOINT=$(aws apigatewayv2 get-api --api-id $API_ID --region $AWS_REGION --query 'ApiEndpoint' --output text)

echo ""
echo "=========================================="
echo -e "${GREEN}🎉 Deployment Complete! 🎉${NC}"
echo "=========================================="
echo ""
echo "Deployment Time: ${MINUTES}m ${SECONDS}s"
echo ""
echo "API Endpoint:"
echo "  ${API_ENDPOINT}/api/v1"
echo ""
echo "Quick Test:"
echo "  curl ${API_ENDPOINT}/api/v1/health"
echo ""
echo "Resources Created:"
echo "  ✓ ECR Repository: $REPOSITORY_NAME"
echo "  ✓ Lambda Function: $FUNCTION_NAME"
echo "  ✓ S3 Bucket: $S3_BUCKET"
echo "  ✓ IAM Role: $ROLE_NAME"
echo "  ✓ API Gateway: $API_ID"
echo "  ✓ CloudTrail: ${FUNCTION_NAME}-trail"
echo ""
echo "Monitoring:"
echo "  ✓ CloudWatch Logs: /aws/lambda/$FUNCTION_NAME"
echo "  ✓ CloudTrail Logs: /aws/cloudtrail/${FUNCTION_NAME}-trail"
echo ""
echo "Next Steps:"
echo "  1. Update UI configuration with API endpoint"
echo "  2. Test video upload: ../deployment/test_upload_video.sh"
echo "  3. View Lambda logs: aws logs tail /aws/lambda/$FUNCTION_NAME --follow"
echo "  4. View CloudTrail: AWS Console > CloudTrail"
echo ""
echo "Documentation:"
echo "  - API Integration Guide: ../deployment/API_INTEGRATION_GUIDE.md"
echo "  - Deployment Steps: ../deployment/COMPLETE_DEPLOYMENT_STEPS.md"
echo ""

#!/bin/bash
# Step 7: Create Lambda Function

set -e

echo "=========================================="
echo "Step 7: Create Lambda Function"
echo "=========================================="
echo ""

FUNCTION_NAME="${FUNCTION_NAME:-facetohealth-api}"
ROLE_NAME="${ROLE_NAME:-${FUNCTION_NAME}-role}"
REPOSITORY_NAME="${REPOSITORY_NAME:-facetohealth-api}"
S3_BUCKET="${S3_BUCKET:-facetohealth-storage-$(whoami)}"
REGION="${AWS_REGION:-us-east-1}"
MEMORY_SIZE=3072
TIMEOUT=300

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
ECR_URI="$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/$REPOSITORY_NAME:latest"
ROLE_ARN="arn:aws:iam::$ACCOUNT_ID:role/$ROLE_NAME"

echo "Configuration:"
echo "  Function: $FUNCTION_NAME"
echo "  Image: $ECR_URI"
echo "  Memory: ${MEMORY_SIZE}MB"
echo "  Timeout: ${TIMEOUT}s"
echo ""

if aws lambda get-function --function-name $FUNCTION_NAME --region $REGION &>/dev/null; then
    echo -e "${YELLOW}Function exists, updating...${NC}"
    
    aws lambda update-function-code \
        --function-name $FUNCTION_NAME \
        --image-uri $ECR_URI \
        --region $REGION \
        --no-cli-pager > /dev/null
    
    sleep 5
    
    aws lambda update-function-configuration \
        --function-name $FUNCTION_NAME \
        --memory-size $MEMORY_SIZE \
        --timeout $TIMEOUT \
        --environment "Variables={S3_BUCKET=$S3_BUCKET}" \
        --region $REGION \
        --no-cli-pager > /dev/null
    
    echo -e "${GREEN}✓ Function updated${NC}"
else
    echo "Creating Lambda function..."
    aws lambda create-function \
        --function-name $FUNCTION_NAME \
        --package-type Image \
        --architectures arm64 \
        --code ImageUri=$ECR_URI \
        --role $ROLE_ARN \
        --memory-size $MEMORY_SIZE \
        --timeout $TIMEOUT \
        --ephemeral-storage Size=2048 \
        --environment "Variables={S3_BUCKET=$S3_BUCKET}" \
        --region $REGION \
        --no-cli-pager > /dev/null
    
    echo -e "${GREEN}✓ Function created${NC}"
fi

echo ""
echo "Waiting for function to be ready..."
aws lambda wait function-active --function-name $FUNCTION_NAME --region $REGION
echo -e "${GREEN}✓ Function is active${NC}"

echo ""
echo "=========================================="
echo -e "${GREEN}Step 7 Complete${NC}"
echo "=========================================="
echo ""
echo "Lambda Function: $FUNCTION_NAME"
echo "ARN: arn:aws:lambda:$REGION:$ACCOUNT_ID:function:$FUNCTION_NAME"
echo ""
echo "Next step: Run step8_create_api_gateway.sh"

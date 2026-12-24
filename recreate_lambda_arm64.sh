#!/bin/bash
# Recreate Lambda Function with ARM64 Architecture

set -e

echo "=========================================="
echo "🔄 Recreate Lambda with ARM64"
echo "=========================================="
echo ""

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Configuration
FUNCTION_NAME="facetohealth-api"
REGION="us-east-1"
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
ECR_URI="$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/facetohealth-api:latest"

echo "Configuration:"
echo "  Function: $FUNCTION_NAME"
echo "  Region: $REGION"
echo "  Image: $ECR_URI"
echo ""

# Get existing configuration
echo "Getting existing Lambda configuration..."
EXISTING_CONFIG=$(aws lambda get-function-configuration --function-name $FUNCTION_NAME --region $REGION)

ROLE_ARN=$(echo $EXISTING_CONFIG | grep -o '"Role": "[^"]*"' | cut -d'"' -f4)
TIMEOUT=$(echo $EXISTING_CONFIG | grep -o '"Timeout": [0-9]*' | grep -o '[0-9]*')
MEMORY=$(echo $EXISTING_CONFIG | grep -o '"MemorySize": [0-9]*' | grep -o '[0-9]*')
S3_BUCKET=$(echo $EXISTING_CONFIG | grep -o '"S3_BUCKET": "[^"]*"' | cut -d'"' -f4 || echo "facetohealth-storage-{YOUR_USERNAME}")
ALLOWED_ORIGIN=$(echo $EXISTING_CONFIG | grep -o '"ALLOWED_ORIGIN": "[^"]*"' | cut -d'"' -f4 || echo "*")

echo "Existing configuration:"
echo "  Role: $ROLE_ARN"
echo "  Timeout: ${TIMEOUT}s"
echo "  Memory: ${MEMORY}MB"
echo "  S3 Bucket: $S3_BUCKET"
echo "  Allowed Origin: $ALLOWED_ORIGIN"
echo ""

# Get API Gateway integration
echo "Checking API Gateway integration..."
API_ID=$(aws apigatewayv2 get-apis --region $REGION --query "Items[?Name=='facetohealth-api'].ApiId" --output text || echo "")

if [ -n "$API_ID" ]; then
    echo "  API Gateway ID: $API_ID"
    
    # Get integration ID
    INTEGRATION_ID=$(aws apigatewayv2 get-integrations --api-id $API_ID --region $REGION --query "Items[?IntegrationUri contains '$FUNCTION_NAME'].IntegrationId" --output text || echo "")
    echo "  Integration ID: $INTEGRATION_ID"
fi
echo ""

# Confirm deletion
echo -e "${YELLOW}⚠️  This will DELETE and RECREATE the Lambda function${NC}"
echo "The function will be recreated with ARM64 architecture"
echo ""
read -p "Continue? (y/n) " -n 1 -r
echo ""
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Aborted"
    exit 1
fi

# Delete existing function
echo "Deleting existing Lambda function..."
aws lambda delete-function --function-name $FUNCTION_NAME --region $REGION
echo -e "${GREEN}✓ Function deleted${NC}"
echo ""

# Wait a bit for deletion to propagate
echo "Waiting for deletion to propagate..."
sleep 5
echo ""

# Create new function with ARM64
echo "Creating new Lambda function with ARM64..."
aws lambda create-function \
  --function-name $FUNCTION_NAME \
  --package-type Image \
  --code ImageUri=$ECR_URI \
  --role $ROLE_ARN \
  --architectures arm64 \
  --timeout $TIMEOUT \
  --memory-size $MEMORY \
  --environment "Variables={S3_BUCKET=$S3_BUCKET,ALLOWED_ORIGIN=$ALLOWED_ORIGIN}" \
  --region $REGION \
  --output text > /dev/null

echo -e "${GREEN}✓ Function created with ARM64${NC}"
echo ""

# Wait for function to be active
echo "Waiting for function to be active..."
aws lambda wait function-active --function-name $FUNCTION_NAME --region $REGION
echo -e "${GREEN}✓ Function is active${NC}"
echo ""

# Re-add API Gateway permission if it existed
if [ -n "$API_ID" ]; then
    echo "Re-adding API Gateway permission..."
    aws lambda add-permission \
      --function-name $FUNCTION_NAME \
      --statement-id apigateway-invoke \
      --action lambda:InvokeFunction \
      --principal apigateway.amazonaws.com \
      --source-arn "arn:aws:execute-api:$REGION:$ACCOUNT_ID:$API_ID/*" \
      --region $REGION \
      --output text > /dev/null || echo "Permission may already exist"
    
    echo -e "${GREEN}✓ API Gateway permission added${NC}"
    echo ""
fi

# Test the function
echo "Testing Lambda function..."
aws lambda invoke \
  --function-name $FUNCTION_NAME \
  --region $REGION \
  --payload '{}' \
  response.json > /dev/null

if grep -q '"status": "healthy"' response.json 2>/dev/null; then
    echo -e "${GREEN}✓ Function test passed${NC}"
    cat response.json | python3 -m json.tool 2>/dev/null || cat response.json
else
    echo -e "${YELLOW}⚠ Function responded but may have issues${NC}"
    cat response.json
fi
rm -f response.json
echo ""

# Verify architecture
echo "Verifying architecture..."
NEW_ARCH=$(aws lambda get-function-configuration --function-name $FUNCTION_NAME --region $REGION --query 'Architectures[0]' --output text)
echo "  Architecture: $NEW_ARCH"

if [ "$NEW_ARCH" == "arm64" ]; then
    echo -e "${GREEN}✓ Architecture is ARM64${NC}"
else
    echo -e "${RED}✗ Architecture is $NEW_ARCH (expected arm64)${NC}"
fi
echo ""

# Summary
echo "=========================================="
echo -e "${GREEN}✓ Lambda Function Recreated${NC}"
echo "=========================================="
echo ""
echo "Function Details:"
echo "  Name: $FUNCTION_NAME"
echo "  Architecture: $NEW_ARCH"
echo "  Image: $ECR_URI"
echo "  Memory: ${MEMORY}MB"
echo "  Timeout: ${TIMEOUT}s"
echo ""

if [ -n "$API_ID" ]; then
    API_ENDPOINT=$(aws apigatewayv2 get-api --api-id $API_ID --region $REGION --query 'ApiEndpoint' --output text)
    echo "API Endpoint: $API_ENDPOINT/api/v1"
    echo ""
    echo "Test command:"
    echo "  curl $API_ENDPOINT/api/v1/health"
fi
echo ""

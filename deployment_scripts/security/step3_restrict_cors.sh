#!/bin/bash
# STEP 3: Restrict CORS Origins (5 minutes)
# Updates Lambda to restrict CORS to specific domain

set -e

echo "=========================================="
echo "🌐 STEP 3: Restrict CORS Origins"
echo "=========================================="
echo ""

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Configuration
FUNCTION_NAME="${FUNCTION_NAME:-facetohealth-api}"
REPOSITORY_NAME="${REPOSITORY_NAME:-facetohealth-api}"
REGION="${AWS_REGION:-us-east-1}"

echo "Configuration:"
echo "  Function: $FUNCTION_NAME"
echo "  Repository: $REPOSITORY_NAME"
echo "  Region: $REGION"
echo ""

# Get account ID and ECR URI
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
ECR_URI="$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/$REPOSITORY_NAME"

echo "ECR URI: $ECR_URI"
echo ""

# Ask for allowed origin
echo "Enter the allowed origin for CORS:"
echo "  Examples:"
echo "    - https://yourdomain.com"
echo "    - https://app.yourdomain.com"
echo "    - http://localhost:3000 (for local development)"
echo "    - * (allow all - NOT RECOMMENDED)"
echo ""
read -p "Allowed Origin (or press Enter for '*'): " ALLOWED_ORIGIN

if [ -z "$ALLOWED_ORIGIN" ]; then
    ALLOWED_ORIGIN="*"
    echo -e "${YELLOW}⚠ Using '*' - API will accept requests from any origin${NC}"
else
    echo -e "${GREEN}✓ Will restrict to: $ALLOWED_ORIGIN${NC}"
fi
echo ""

read -p "Continue with deployment? (y/n) " -n 1 -r
echo ""
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    exit 1
fi

# ============================================
# 1. Login to ECR
# ============================================
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}1/4: Logging into ECR${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

aws ecr get-login-password --region $REGION | docker login --username AWS --password-stdin $ECR_URI

echo -e "${GREEN}✓ Logged into ECR${NC}"
echo ""

# ============================================
# 2. Build Docker Image
# ============================================
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}2/4: Building Docker Image${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

docker build \
  --platform linux/arm64 \
  --provenance=false \
  --sbom=false \
  -t $REPOSITORY_NAME:latest \
  -f deployment/Dockerfile \
  .

echo -e "${GREEN}✓ Docker image built${NC}"
echo ""

# ============================================
# 3. Push to ECR
# ============================================
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}3/4: Pushing to ECR${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

docker tag $REPOSITORY_NAME:latest $ECR_URI:latest
docker push $ECR_URI:latest

echo -e "${GREEN}✓ Image pushed to ECR${NC}"
echo ""

# ============================================
# 4. Update Lambda Function
# ============================================
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}4/4: Updating Lambda Function${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

# Update function code
aws lambda update-function-code \
  --function-name $FUNCTION_NAME \
  --image-uri $ECR_URI:latest \
  --region $REGION > /dev/null

echo "Waiting for function to update..."
aws lambda wait function-updated --function-name $FUNCTION_NAME --region $REGION

# Update environment variable for CORS (keep the existing S3_BUCKET value)
CURRENT_BUCKET=$(aws lambda get-function-configuration --function-name $FUNCTION_NAME \
  --region $REGION --query 'Environment.Variables.S3_BUCKET' --output text)
aws lambda update-function-configuration \
  --function-name $FUNCTION_NAME \
  --environment "Variables={S3_BUCKET=$CURRENT_BUCKET,ALLOWED_ORIGIN=$ALLOWED_ORIGIN}" \
  --region $REGION > /dev/null

echo "Waiting for configuration to update..."
aws lambda wait function-updated --function-name $FUNCTION_NAME --region $REGION

echo -e "${GREEN}✓ Lambda function updated${NC}"
echo ""

# ============================================
# 5. Test CORS
# ============================================
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Testing CORS Configuration${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

API_NAME="${API_NAME:-${FUNCTION_NAME}-api}"
API_ID=$(aws apigatewayv2 get-apis --region $REGION --query "Items[?Name=='$API_NAME'].ApiId" --output text)
API_ENDPOINT=$(aws apigatewayv2 get-api --api-id "$API_ID" --region $REGION --query 'ApiEndpoint' --output text)
API_KEY=$(cat ../API_KEY.txt 2>/dev/null || echo "")

if [ -z "$API_KEY" ]; then
    echo -e "${YELLOW}⚠ API key not found in API_KEY.txt${NC}"
    read -p "Enter API key: " API_KEY
fi

echo "Testing API with CORS headers..."
RESPONSE=$(curl -s -i -H "x-api-key: $API_KEY" "$API_ENDPOINT/api/v1/health")

echo "$RESPONSE" | grep -i "access-control-allow-origin" || echo -e "${YELLOW}⚠ CORS header not found${NC}"

if echo "$RESPONSE" | grep -q "\"status\": \"healthy\""; then
    echo -e "${GREEN}✓ API is working${NC}"
else
    echo -e "${RED}✗ API test failed${NC}"
fi
echo ""

# ============================================
# SUMMARY
# ============================================
echo ""
echo "=========================================="
echo -e "${GREEN}✓ STEP 3 COMPLETE - CORS RESTRICTED${NC}"
echo "=========================================="
echo ""
echo "CORS Configuration:"
echo "  Allowed Origin: $ALLOWED_ORIGIN"
echo ""
if [ "$ALLOWED_ORIGIN" == "*" ]; then
    echo -e "${YELLOW}⚠️  WARNING: CORS is still open to all origins${NC}"
    echo "   To restrict, run this script again with a specific domain"
else
    echo -e "${GREEN}✓ CORS is restricted to: $ALLOWED_ORIGIN${NC}"
    echo "   Only requests from this origin will be allowed in browsers"
fi
echo ""
echo "Lambda function updated with:"
echo "  ✓ New Docker image with CORS fix"
echo "  ✓ ALLOWED_ORIGIN environment variable"
echo "  ✓ x-api-key header allowed in CORS"
echo ""
echo "API Endpoint: $API_ENDPOINT"
echo ""


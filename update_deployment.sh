#!/bin/bash
# Single-Click Deployment Update Script
# Updates Lambda function with latest code changes and tests

set -e

echo "=========================================="
echo "🚀 FaceToHealth API - Update Deployment"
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
API_ID="${API_ID:?Set API_ID to your HTTP API ID}"

# Get account ID and ECR URI
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
ECR_URI="$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/$REPOSITORY_NAME"
API_ENDPOINT="https://$API_ID.execute-api.$REGION.amazonaws.com"

echo "Configuration:"
echo "  Function: $FUNCTION_NAME"
echo "  Repository: $REPOSITORY_NAME"
echo "  ECR URI: $ECR_URI"
echo "  API Endpoint: $API_ENDPOINT"
echo "  Region: $REGION"
echo ""

START_TIME=$(date +%s)

# ============================================
# Step 1: Verify Prerequisites
# ============================================
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Step 1/6: Verify Prerequisites${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

# Check Docker
if ! docker ps > /dev/null 2>&1; then
    echo -e "${RED}✗ Docker is not running${NC}"
    echo "Please start Docker Desktop and try again"
    exit 1
fi
echo -e "${GREEN}✓ Docker is running${NC}"

# Check AWS credentials
if ! aws sts get-caller-identity > /dev/null 2>&1; then
    echo -e "${RED}✗ AWS credentials not configured or expired${NC}"
    echo "Run: aws configure"
    exit 1
fi
echo -e "${GREEN}✓ AWS credentials valid${NC}"

# Check if Lambda function exists
if ! aws lambda get-function --function-name $FUNCTION_NAME --region $REGION > /dev/null 2>&1; then
    echo -e "${RED}✗ Lambda function not found: $FUNCTION_NAME${NC}"
    echo "Run initial deployment first: ./deployment_scripts/deploy_all.sh"
    exit 1
fi
echo -e "${GREEN}✓ Lambda function exists${NC}"

echo ""

# ============================================
# Step 2: Login to ECR
# ============================================
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Step 2/6: Login to ECR${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

aws ecr get-login-password --region $REGION | docker login --username AWS --password-stdin $ECR_URI

echo -e "${GREEN}✓ Logged into ECR${NC}"
echo ""

# ============================================
# Step 3: Build Docker Image
# ============================================
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Step 3/6: Build Docker Image${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

echo "Building Docker image..."
docker build \
  --platform linux/arm64 \
  --provenance=false \
  --sbom=false \
  -t $REPOSITORY_NAME:latest \
  -f deployment/Dockerfile \
  . 2>&1 | grep -E "^Step|^Successfully|ERROR" || true

if [ ${PIPESTATUS[0]} -ne 0 ]; then
    echo -e "${RED}✗ Docker build failed${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Docker image built${NC}"
echo ""

# ============================================
# Step 4: Push to ECR
# ============================================
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Step 4/6: Push to ECR${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

echo "Tagging image..."
docker tag $REPOSITORY_NAME:latest $ECR_URI:latest

echo "Pushing to ECR..."
docker push $ECR_URI:latest 2>&1 | grep -E "Pushed|digest:" || true

if [ ${PIPESTATUS[0]} -ne 0 ]; then
    echo -e "${RED}✗ Docker push failed${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Image pushed to ECR${NC}"
echo ""

# ============================================
# Step 5: Update Lambda Function
# ============================================
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Step 5/6: Update Lambda Function${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

echo "Updating Lambda function code..."
aws lambda update-function-code \
  --function-name $FUNCTION_NAME \
  --image-uri $ECR_URI:latest \
  --region $REGION \
  --query 'LastUpdateStatus' \
  --output text

echo "Waiting for function to update..."
aws lambda wait function-updated --function-name $FUNCTION_NAME --region $REGION

echo -e "${GREEN}✓ Lambda function updated${NC}"
echo ""

# ============================================
# Step 6: Test Deployment
# ============================================
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Step 6/6: Test Deployment${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

# Get API key if it exists
API_KEY=""
if [ -f "API_KEY.txt" ]; then
    API_KEY=$(cat API_KEY.txt)
    echo "Using API key from API_KEY.txt (redacted for security)"
else
    echo -e "${YELLOW}⚠ No API key found - testing without authentication${NC}"
fi
echo ""

TESTS_PASSED=0
TESTS_FAILED=0

# Test 1: Health Check
echo "Test 1: Health Check"
if [ -n "$API_KEY" ]; then
    RESPONSE=$(curl -s -w "\n%{http_code}" -H "x-api-key: $API_KEY" "$API_ENDPOINT/api/v1/health")
else
    RESPONSE=$(curl -s -w "\n%{http_code}" "$API_ENDPOINT/api/v1/health")
fi

HTTP_CODE=$(echo "$RESPONSE" | tail -n1)
BODY=$(echo "$RESPONSE" | sed '$d')

if [ "$HTTP_CODE" == "200" ]; then
    echo -e "${GREEN}✓ Health check passed (HTTP $HTTP_CODE)${NC}"
    echo "  Response: $BODY"
    TESTS_PASSED=$((TESTS_PASSED + 1))
else
    echo -e "${RED}✗ Health check failed (HTTP $HTTP_CODE)${NC}"
    echo "  Response: $BODY"
    TESTS_FAILED=$((TESTS_FAILED + 1))
fi
echo ""

# Test 2: API Info
echo "Test 2: API Info"
if [ -n "$API_KEY" ]; then
    RESPONSE=$(curl -s -w "\n%{http_code}" -H "x-api-key: $API_KEY" "$API_ENDPOINT/api/v1/info")
else
    RESPONSE=$(curl -s -w "\n%{http_code}" "$API_ENDPOINT/api/v1/info")
fi

HTTP_CODE=$(echo "$RESPONSE" | tail -n1)
BODY=$(echo "$RESPONSE" | sed '$d')

if [ "$HTTP_CODE" == "200" ]; then
    echo -e "${GREEN}✓ API info passed (HTTP $HTTP_CODE)${NC}"
    echo "  Version: $(echo "$BODY" | grep -o '"version":"[^"]*"' | cut -d'"' -f4)"
    TESTS_PASSED=$((TESTS_PASSED + 1))
else
    echo -e "${RED}✗ API info failed (HTTP $HTTP_CODE)${NC}"
    echo "  Response: $BODY"
    TESTS_FAILED=$((TESTS_FAILED + 1))
fi
echo ""

# Test 3: 404 Handling
echo "Test 3: 404 Handling"
if [ -n "$API_KEY" ]; then
    RESPONSE=$(curl -s -w "\n%{http_code}" -H "x-api-key: $API_KEY" "$API_ENDPOINT/api/v1/invalid")
else
    RESPONSE=$(curl -s -w "\n%{http_code}" "$API_ENDPOINT/api/v1/invalid")
fi

HTTP_CODE=$(echo "$RESPONSE" | tail -n1)

if [ "$HTTP_CODE" == "404" ]; then
    echo -e "${GREEN}✓ 404 handling works (HTTP $HTTP_CODE)${NC}"
    TESTS_PASSED=$((TESTS_PASSED + 1))
else
    echo -e "${RED}✗ 404 handling failed (expected 404, got $HTTP_CODE)${NC}"
    TESTS_FAILED=$((TESTS_FAILED + 1))
fi
echo ""

# Test 4: Video Analysis (if test video exists)
if [ -f "data/test-video.mp4" ]; then
    echo "Test 4: Video Analysis"
    if [ -n "$API_KEY" ]; then
        RESPONSE=$(curl -s -w "\n%{http_code}" -X POST \
          -H "x-api-key: $API_KEY" \
          -F "video=@data/test-video.mp4" \
          "$API_ENDPOINT/api/v1/analyze" 2>&1)
    else
        RESPONSE=$(curl -s -w "\n%{http_code}" -X POST \
          -F "video=@data/test-video.mp4" \
          "$API_ENDPOINT/api/v1/analyze" 2>&1)
    fi
    
    HTTP_CODE=$(echo "$RESPONSE" | tail -n1)
    BODY=$(echo "$RESPONSE" | sed '$d')
    
    if [ "$HTTP_CODE" == "200" ]; then
        echo -e "${GREEN}✓ Video analysis passed (HTTP $HTTP_CODE)${NC}"
        echo "  Health Score: $(echo "$BODY" | grep -o '"health_score":[0-9]*' | cut -d':' -f2)"
        TESTS_PASSED=$((TESTS_PASSED + 1))
    else
        echo -e "${RED}✗ Video analysis failed (HTTP $HTTP_CODE)${NC}"
        echo "  Response: $(echo "$BODY" | head -c 200)"
        TESTS_FAILED=$((TESTS_FAILED + 1))
    fi
    echo ""
else
    echo "Test 4: Video Analysis - SKIPPED (no test video)"
    echo ""
fi

# ============================================
# Summary
# ============================================
END_TIME=$(date +%s)
DURATION=$((END_TIME - START_TIME))
MINUTES=$((DURATION / 60))
SECONDS=$((DURATION % 60))

echo ""
echo "=========================================="
if [ $TESTS_FAILED -eq 0 ]; then
    echo -e "${GREEN}🎉 Deployment Update Complete! 🎉${NC}"
else
    echo -e "${YELLOW}⚠️  Deployment Update Complete with Warnings${NC}"
fi
echo "=========================================="
echo ""
echo "Time taken: ${MINUTES}m ${SECONDS}s"
echo ""
echo "Test Results:"
echo "  ✓ Passed: $TESTS_PASSED"
if [ $TESTS_FAILED -gt 0 ]; then
    echo "  ✗ Failed: $TESTS_FAILED"
fi
echo ""
echo "Deployment Details:"
echo "  Function: $FUNCTION_NAME"
echo "  Image: $ECR_URI:latest"
echo "  API Endpoint: $API_ENDPOINT/api/v1"
echo ""

if [ -n "$API_KEY" ]; then
    echo "API Key: [REDACTED - See API_KEY.txt]"
    echo ""
fi

echo "Quick Test Commands:"
if [ -n "$API_KEY" ]; then
    echo "  curl -H \"x-api-key: \$(cat API_KEY.txt)\" \\"
    echo "    $API_ENDPOINT/api/v1/health"
else
    echo "  curl $API_ENDPOINT/api/v1/health"
fi
echo ""

echo "View Logs:"
echo "  aws logs tail /aws/lambda/$FUNCTION_NAME --follow --region $REGION"
echo ""

if [ $TESTS_FAILED -gt 0 ]; then
    echo -e "${YELLOW}⚠️  Some tests failed - check logs for details${NC}"
    exit 1
fi

echo -e "${GREEN}✓ All tests passed - deployment successful!${NC}"
echo ""


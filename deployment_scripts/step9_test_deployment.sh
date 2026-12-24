#!/bin/bash
# Step 9: Test Deployment

set -e

echo "=========================================="
echo "Step 9: Test Deployment"
echo "=========================================="
echo ""

FUNCTION_NAME="${FUNCTION_NAME:-facetohealth-api}"
API_NAME="${API_NAME:-${FUNCTION_NAME}-api}"
REGION="${AWS_REGION:-us-east-1}"

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

API_ID=$(aws apigatewayv2 get-apis --query "Items[?Name=='$API_NAME'].ApiId" --output text)
API_ENDPOINT=$(aws apigatewayv2 get-api --api-id $API_ID --region $REGION --query 'ApiEndpoint' --output text)

echo "Testing API: $API_ENDPOINT"
echo ""

ERRORS=0

# Test 1: Health endpoint
echo "Test 1: Health Check"
RESPONSE=$(curl -s -w "\n%{http_code}" "$API_ENDPOINT/api/v1/health")
HTTP_CODE=$(echo "$RESPONSE" | tail -n1)
BODY=$(echo "$RESPONSE" | head -n-1)

if [ "$HTTP_CODE" == "200" ]; then
    echo -e "${GREEN}✓ Health check passed${NC}"
    echo "$BODY" | python3 -m json.tool 2>/dev/null || echo "$BODY"
else
    echo -e "${RED}✗ Health check failed (HTTP $HTTP_CODE)${NC}"
    ERRORS=$((ERRORS + 1))
fi
echo ""

# Test 2: Info endpoint
echo "Test 2: API Info"
RESPONSE=$(curl -s -w "\n%{http_code}" "$API_ENDPOINT/api/v1/info")
HTTP_CODE=$(echo "$RESPONSE" | tail -n1)
BODY=$(echo "$RESPONSE" | head -n-1)

if [ "$HTTP_CODE" == "200" ]; then
    echo -e "${GREEN}✓ API info passed${NC}"
    echo "$BODY" | python3 -m json.tool 2>/dev/null || echo "$BODY"
else
    echo -e "${RED}✗ API info failed (HTTP $HTTP_CODE)${NC}"
    ERRORS=$((ERRORS + 1))
fi
echo ""

# Test 3: 404 handling
echo "Test 3: 404 Handling"
RESPONSE=$(curl -s -w "\n%{http_code}" "$API_ENDPOINT/api/v1/invalid")
HTTP_CODE=$(echo "$RESPONSE" | tail -n1)

if [ "$HTTP_CODE" == "404" ]; then
    echo -e "${GREEN}✓ 404 handling works${NC}"
else
    echo -e "${RED}✗ 404 handling failed (expected 404, got $HTTP_CODE)${NC}"
    ERRORS=$((ERRORS + 1))
fi
echo ""

echo "=========================================="
if [ $ERRORS -eq 0 ]; then
    echo -e "${GREEN}✓ All tests passed${NC}"
    echo "=========================================="
    echo ""
    echo "API Endpoint: $API_ENDPOINT/api/v1"
    echo ""
    echo "Available endpoints:"
    echo "  GET  $API_ENDPOINT/api/v1/health"
    echo "  GET  $API_ENDPOINT/api/v1/info"
    echo "  POST $API_ENDPOINT/api/v1/analyze"
    echo "  GET  $API_ENDPOINT/api/v1/reports/<filename>"
    echo ""
    echo "Next step: Run step10_setup_monitoring.sh"
    exit 0
else
    echo -e "${RED}✗ $ERRORS test(s) failed${NC}"
    echo "=========================================="
    echo ""
    echo "Check CloudWatch logs:"
    echo "  aws logs tail /aws/lambda/$FUNCTION_NAME --region $REGION"
    exit 1
fi

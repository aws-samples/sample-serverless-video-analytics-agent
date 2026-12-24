#!/bin/bash
# Step 8: Create and Configure API Gateway

set -e

echo "=========================================="
echo "Step 8: Create API Gateway"
echo "=========================================="
echo ""

FUNCTION_NAME="${FUNCTION_NAME:-facetohealth-api}"
API_NAME="${API_NAME:-${FUNCTION_NAME}-api}"
REGION="${AWS_REGION:-us-east-1}"

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

echo "Configuration:"
echo "  API Name: $API_NAME"
echo "  Function: $FUNCTION_NAME"
echo ""

# Check if API exists
API_ID=$(aws apigatewayv2 get-apis --query "Items[?Name=='$API_NAME'].ApiId" --output text 2>/dev/null || echo "")

if [ -n "$API_ID" ]; then
    echo -e "${YELLOW}API Gateway already exists${NC}"
    echo "API ID: $API_ID"
else
    echo "Creating API Gateway..."
    API_ID=$(aws apigatewayv2 create-api \
        --name $API_NAME \
        --protocol-type HTTP \
        --region $REGION \
        --query 'ApiId' \
        --output text)
    echo -e "${GREEN}✓ API created${NC}"
    echo "API ID: $API_ID"
fi
echo ""

# Create integration
echo "Creating Lambda integration..."
INTEGRATION_ID=$(aws apigatewayv2 create-integration \
    --api-id $API_ID \
    --integration-type AWS_PROXY \
    --integration-uri arn:aws:lambda:$REGION:$ACCOUNT_ID:function:$FUNCTION_NAME \
    --payload-format-version 2.0 \
    --region $REGION \
    --query 'IntegrationId' \
    --output text 2>/dev/null || \
    aws apigatewayv2 get-integrations --api-id $API_ID --region $REGION --query 'Items[0].IntegrationId' --output text)
echo -e "${GREEN}✓ Integration created${NC}"
echo "Integration ID: $INTEGRATION_ID"
echo ""

# Create route
echo "Creating default route..."
ROUTE_ID=$(aws apigatewayv2 create-route \
    --api-id $API_ID \
    --route-key '$default' \
    --target integrations/$INTEGRATION_ID \
    --region $REGION \
    --query 'RouteId' \
    --output text 2>/dev/null || \
    aws apigatewayv2 get-routes --api-id $API_ID --region $REGION --query 'Items[0].RouteId' --output text)
echo -e "${GREEN}✓ Route created${NC}"
echo "Route ID: $ROUTE_ID"
echo ""

# Add Lambda permission
echo "Adding Lambda permission..."
aws lambda add-permission \
    --function-name $FUNCTION_NAME \
    --statement-id apigateway-invoke-$API_ID \
    --action lambda:InvokeFunction \
    --principal apigateway.amazonaws.com \
    --source-arn "arn:aws:execute-api:$REGION:$ACCOUNT_ID:$API_ID/*/*" \
    --region $REGION 2>/dev/null || echo -e "${YELLOW}Permission already exists${NC}"
echo -e "${GREEN}✓ Permission added${NC}"
echo ""

# Create stage
echo "Creating default stage..."
aws apigatewayv2 create-stage \
    --api-id $API_ID \
    --stage-name '$default' \
    --auto-deploy \
    --region $REGION 2>/dev/null || echo -e "${YELLOW}Stage already exists${NC}"
echo -e "${GREEN}✓ Stage created${NC}"
echo ""

API_ENDPOINT=$(aws apigatewayv2 get-api --api-id $API_ID --region $REGION --query 'ApiEndpoint' --output text)

echo "=========================================="
echo -e "${GREEN}Step 8 Complete${NC}"
echo "=========================================="
echo ""
echo "API Gateway ID: $API_ID"
echo "API Endpoint: $API_ENDPOINT"
echo ""
echo "Test endpoint:"
echo "  curl $API_ENDPOINT/api/v1/health"
echo ""
echo "Next step: Run step9_test_deployment.sh"

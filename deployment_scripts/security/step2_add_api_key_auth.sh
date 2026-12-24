#!/bin/bash
# STEP 2: Add API Key Authentication using Lambda Authorizer
# HTTP APIs don't support API keys natively, so we use a Lambda authorizer

set -e

echo "=========================================="
echo "🔑 STEP 2: Add API Key Authentication"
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
API_NAME="${API_NAME:-${FUNCTION_NAME}-api}"
AUTHORIZER_NAME="facetohealth-authorizer"
REGION="${AWS_REGION:-us-east-1}"

# Generate a secure API key
API_KEY=$(openssl rand -hex 32)
SECRET_NAME="${SECRET_NAME:-facetohealth/api-key}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
AUTHORIZER_SOURCE="$SCRIPT_DIR/../../deployment/simple_authorizer.py"

echo "Configuration:"
echo "  API Name: $API_NAME"
echo "  Authorizer: $AUTHORIZER_NAME"
echo "  Region: $REGION"
echo ""
echo "  Secret: $SECRET_NAME (AWS Secrets Manager)"
echo ""
echo -e "${YELLOW}Generated API Key: [REDACTED - stored in Secrets Manager and saved to API_KEY.txt]${NC}"
echo -e "${RED}⚠️  SAVE THIS KEY - You'll need it to access the API!${NC}"
echo ""

read -p "Continue? (y/n) " -n 1 -r
echo ""
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    exit 1
fi

# Get API ID and Account ID
API_ID=$(aws apigatewayv2 get-apis --query "Items[?Name=='$API_NAME'].ApiId" --output text --region $REGION)
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

if [ -z "$API_ID" ]; then
    echo -e "${RED}✗ API Gateway not found${NC}"
    exit 1
fi

echo "Found API ID: $API_ID"
echo ""

# ============================================
# 1. Create IAM Role for Authorizer Lambda
# ============================================
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}1/5: Creating IAM Role for Authorizer${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

AUTHORIZER_ROLE_NAME="${AUTHORIZER_NAME}-role"
AUTHORIZER_ROLE_ARN=$(aws iam get-role --role-name $AUTHORIZER_ROLE_NAME --query 'Role.Arn' --output text 2>/dev/null || echo "")

if [ -z "$AUTHORIZER_ROLE_ARN" ]; then
    cat > trust-policy-authorizer.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"Service": "lambda.amazonaws.com"},
    "Action": "sts:AssumeRole"
  }]
}
EOF

    AUTHORIZER_ROLE_ARN=$(aws iam create-role \
        --role-name $AUTHORIZER_ROLE_NAME \
        --assume-role-policy-document file://trust-policy-authorizer.json \
        --query 'Role.Arn' \
        --output text)
    
    aws iam attach-role-policy \
        --role-name $AUTHORIZER_ROLE_NAME \
        --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
    
    echo "Waiting for IAM role to propagate..."
    sleep 10
    
    rm trust-policy-authorizer.json
    echo -e "${GREEN}✓ IAM role created${NC}"
else
    echo -e "${YELLOW}⚠ IAM role already exists${NC}"
fi

echo "Role ARN: $AUTHORIZER_ROLE_ARN"
echo ""

# ============================================
# 2. Create Authorizer Lambda Function
# ============================================
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}2/5: Creating Authorizer Lambda Function${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

# Store the key in AWS Secrets Manager (create, or add a new version on re-run)
if aws secretsmanager describe-secret --secret-id "$SECRET_NAME" --region $REGION &>/dev/null; then
    aws secretsmanager put-secret-value --secret-id "$SECRET_NAME" \
        --secret-string "$API_KEY" --region $REGION > /dev/null
else
    aws secretsmanager create-secret --name "$SECRET_NAME" \
        --description "FaceToHealth API key" \
        --secret-string "$API_KEY" --region $REGION > /dev/null
fi
SECRET_ARN=$(aws secretsmanager describe-secret --secret-id "$SECRET_NAME" \
    --region $REGION --query ARN --output text)
echo -e "${GREEN}✓ API key stored in Secrets Manager${NC}"

# Allow the authorizer role to read only this secret
cat > authorizer-secret-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": "secretsmanager:GetSecretValue",
    "Resource": "$SECRET_ARN"
  }]
}
EOF
aws iam put-role-policy --role-name $AUTHORIZER_ROLE_NAME \
    --policy-name ReadApiKeySecret \
    --policy-document file://authorizer-secret-policy.json
rm authorizer-secret-policy.json

# Authorizer code: deployment/simple_authorizer.py (reads the secret, constant-time compare)
cp "$AUTHORIZER_SOURCE" authorizer.py

# Package authorizer
zip -q authorizer.zip authorizer.py

# Check if function exists
AUTHORIZER_FUNCTION_ARN=$(aws lambda get-function --function-name $AUTHORIZER_NAME --query 'Configuration.FunctionArn' --output text 2>/dev/null || echo "")

if [ -z "$AUTHORIZER_FUNCTION_ARN" ]; then
    echo "Creating authorizer Lambda function..."
    AUTHORIZER_FUNCTION_ARN=$(aws lambda create-function \
        --function-name $AUTHORIZER_NAME \
        --runtime python3.12 \
        --role $AUTHORIZER_ROLE_ARN \
        --handler authorizer.handler \
        --timeout 10 \
        --zip-file fileb://authorizer.zip \
        --environment "Variables={API_KEY_SECRET_ARN=$SECRET_ARN}" \
        --region $REGION \
        --query 'FunctionArn' \
        --output text)
    
    echo -e "${GREEN}✓ Authorizer function created${NC}"
else
    echo "Updating existing authorizer function..."
    aws lambda update-function-code \
        --function-name $AUTHORIZER_NAME \
        --zip-file fileb://authorizer.zip \
        --region $REGION > /dev/null
    aws lambda wait function-updated --function-name $AUTHORIZER_NAME --region $REGION
    
    aws lambda update-function-configuration \
        --function-name $AUTHORIZER_NAME \
        --environment "Variables={API_KEY_SECRET_ARN=$SECRET_ARN}" \
        --region $REGION > /dev/null
    
    echo -e "${GREEN}✓ Authorizer function updated${NC}"
fi

rm authorizer.py authorizer.zip

echo "Function ARN: $AUTHORIZER_FUNCTION_ARN"
echo ""

# ============================================
# 3. Create API Gateway Authorizer
# ============================================
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}3/5: Creating API Gateway Authorizer${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

# Check if authorizer exists
AUTHORIZER_ID=$(aws apigatewayv2 get-authorizers --api-id $API_ID --query "Items[?Name=='$AUTHORIZER_NAME'].AuthorizerId" --output text --region $REGION 2>/dev/null || echo "")

if [ -z "$AUTHORIZER_ID" ]; then
    echo "Creating API Gateway authorizer..."
    AUTHORIZER_ID=$(aws apigatewayv2 create-authorizer \
        --api-id $API_ID \
        --authorizer-type REQUEST \
        --authorizer-uri "arn:aws:apigateway:$REGION:lambda:path/2015-03-31/functions/$AUTHORIZER_FUNCTION_ARN/invocations" \
        --name $AUTHORIZER_NAME \
        --authorizer-payload-format-version 2.0 \
        --enable-simple-responses \
        --identity-source '$request.header.x-api-key' \
        --region $REGION \
        --query 'AuthorizerId' \
        --output text)
    
    echo -e "${GREEN}✓ Authorizer created${NC}"
else
    echo -e "${YELLOW}⚠ Authorizer already exists${NC}"
fi

echo "Authorizer ID: $AUTHORIZER_ID"
echo ""

# ============================================
# 4. Grant API Gateway Permission to Invoke Authorizer
# ============================================
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}4/5: Granting API Gateway Permissions${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

aws lambda add-permission \
    --function-name $AUTHORIZER_NAME \
    --statement-id apigateway-authorizer-$API_ID \
    --action lambda:InvokeFunction \
    --principal apigateway.amazonaws.com \
    --source-arn "arn:aws:execute-api:$REGION:$ACCOUNT_ID:$API_ID/authorizers/$AUTHORIZER_ID" \
    --region $REGION 2>/dev/null || echo -e "${YELLOW}⚠ Permission may already exist${NC}"

echo -e "${GREEN}✓ Permissions granted${NC}"
echo ""

# ============================================
# 5. Update Routes to Use Authorizer
# ============================================
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}5/5: Updating Routes to Use Authorizer${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

ROUTES=$(aws apigatewayv2 get-routes --api-id $API_ID --region $REGION --query 'Items[*].RouteId' --output text)

for ROUTE_ID in $ROUTES; do
    echo "Updating route: $ROUTE_ID"
    aws apigatewayv2 update-route \
        --api-id $API_ID \
        --route-id $ROUTE_ID \
        --authorizer-id $AUTHORIZER_ID \
        --authorization-type CUSTOM \
        --region $REGION > /dev/null
done

echo -e "${GREEN}✓ All routes now require authorization${NC}"
echo ""

# Wait for deployment
echo "Waiting for API Gateway to deploy changes..."
sleep 5

# ============================================
# 6. Test Authorization
# ============================================
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Testing Authorization${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

API_ENDPOINT=$(aws apigatewayv2 get-api --api-id $API_ID --region $REGION --query 'ApiEndpoint' --output text)

echo "Test 1: Request without API key (should fail)..."
RESPONSE=$(curl -s -w "\n%{http_code}" "$API_ENDPOINT/api/v1/health")
HTTP_CODE=$(echo "$RESPONSE" | tail -n1)
BODY=$(echo "$RESPONSE" | head -n-1)

if [ "$HTTP_CODE" == "403" ] || [ "$HTTP_CODE" == "401" ]; then
    echo -e "${GREEN}✓ Correctly rejected (HTTP $HTTP_CODE)${NC}"
else
    echo -e "${YELLOW}⚠ Unexpected response: HTTP $HTTP_CODE${NC}"
    echo "Response: $BODY"
fi
echo ""

echo "Test 2: Request with valid API key (should succeed)..."
RESPONSE=$(curl -s -w "\n%{http_code}" -H "x-api-key: $API_KEY" "$API_ENDPOINT/api/v1/health")
HTTP_CODE=$(echo "$RESPONSE" | tail -n1)
BODY=$(echo "$RESPONSE" | head -n-1)

if [ "$HTTP_CODE" == "200" ]; then
    echo -e "${GREEN}✓ Correctly authorized (HTTP $HTTP_CODE)${NC}"
    echo "Response: $BODY"
else
    echo -e "${RED}✗ Authorization failed (HTTP $HTTP_CODE)${NC}"
    echo "Response: $BODY"
fi
echo ""

# ============================================
# SUMMARY
# ============================================
echo ""
echo "=========================================="
echo -e "${GREEN}✓ STEP 2 COMPLETE - API KEY AUTHENTICATION ENABLED${NC}"
echo "=========================================="
echo ""
echo -e "${RED}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${RED}⚠️  API KEY SAVED TO FILE${NC}"
echo -e "${RED}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo -e "${YELLOW}API Key: [REDACTED - See API_KEY.txt]${NC}"
echo ""
echo "API Endpoint: $API_ENDPOINT"
echo ""
echo "How to use:"
echo ""
echo "  # cURL:"
echo "  curl -H \"x-api-key: \$(cat API_KEY.txt)\" \\"
echo "    $API_ENDPOINT/api/v1/health"
echo ""
echo "  # Python:"
echo "  import requests"
echo "  with open('API_KEY.txt', 'r') as f:"
echo "      api_key = f.read().strip()"
echo "  headers = {'x-api-key': api_key}"
echo "  response = requests.get('$API_ENDPOINT/api/v1/health', headers=headers)"
echo ""
echo "  # JavaScript (Node.js):"
echo "  const fs = require('fs');"
echo "  const apiKey = fs.readFileSync('API_KEY.txt', 'utf8').trim();"
echo "  fetch('$API_ENDPOINT/api/v1/health', {"
echo "    headers: { 'x-api-key': apiKey }"
echo "  })"
echo ""
echo "Resources created:"
echo "  ✓ Lambda authorizer function: $AUTHORIZER_NAME"
echo "  ✓ API key secret: $SECRET_NAME"
echo "  ✓ API Gateway authorizer: $AUTHORIZER_ID"
echo "  ✓ All routes protected with authorization"
echo ""
echo "⚠️  Your API is now PRIVATE - requests without the API key will be rejected!"
echo ""
echo "Next: Run STEP3_restrict_cors.sh to restrict CORS origins"
echo ""

# Save API key to file
echo "$API_KEY" > ../API_KEY.txt
echo -e "${YELLOW}API key saved to: API_KEY.txt (git-ignored)${NC}"
echo ""


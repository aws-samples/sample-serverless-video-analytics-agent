#!/bin/bash
# STEP 1: Add Monitoring & Rate Limiting (15 minutes)
# Run this first to add basic protections

set -e

echo "=========================================="
echo "🔒 STEP 1: Add Monitoring & Rate Limiting"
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
REGION="${AWS_REGION:-us-east-1}"

echo "Configuration:"
echo "  Function: $FUNCTION_NAME"
echo "  API Name: $API_NAME"
echo "  Region: $REGION"
echo ""

# Verify AWS credentials
echo "Verifying AWS credentials..."
if ! aws sts get-caller-identity > /dev/null 2>&1; then
    echo -e "${RED}✗ AWS credentials not configured or expired${NC}"
    echo "Run: aws configure"
    exit 1
fi
echo -e "${GREEN}✓ AWS credentials valid${NC}"
echo ""

# Get API ID
echo "Finding API Gateway..."
API_ID=$(aws apigatewayv2 get-apis --query "Items[?Name=='$API_NAME'].ApiId" --output text --region $REGION)

if [ -z "$API_ID" ]; then
    echo -e "${RED}✗ API Gateway not found${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Found API: $API_ID${NC}"
echo ""

# ============================================
# 1. Add Rate Limiting
# ============================================
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}1/5: Adding Rate Limiting${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo "Configuring throttling:"
echo "  Burst Limit: 20 requests"
echo "  Rate Limit: 10 requests/second"
echo ""

aws apigatewayv2 update-stage \
  --api-id $API_ID \
  --stage-name '$default' \
  --route-settings '$default={ThrottleSettings={BurstLimit=20,RateLimit=10}}' \
  --region $REGION > /dev/null

echo -e "${GREEN}✓ Rate limiting enabled${NC}"
echo ""

# ============================================
# 2. Create SNS Topic for Alerts
# ============================================
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}2/5: Creating SNS Topic for Alerts${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

SNS_TOPIC_ARN=$(aws sns create-topic \
  --name facetohealth-security-alerts \
  --region $REGION \
  --query 'TopicArn' \
  --output text 2>/dev/null || \
  aws sns list-topics --region $REGION --query "Topics[?contains(TopicArn, 'facetohealth-security-alerts')].TopicArn" --output text)

echo "SNS Topic: $SNS_TOPIC_ARN"
echo ""

# Subscribe email
read -p "Enter your email for security alerts: " EMAIL
if [ -n "$EMAIL" ]; then
    aws sns subscribe \
      --topic-arn $SNS_TOPIC_ARN \
      --protocol email \
      --notification-endpoint $EMAIL \
      --region $REGION > /dev/null
    
    echo -e "${YELLOW}⚠ Check your email ($EMAIL) to confirm subscription${NC}"
else
    echo -e "${YELLOW}⚠ No email provided - skipping email subscription${NC}"
fi
echo ""

# ============================================
# 3. Create Cost Alert
# ============================================
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}3/5: Creating Cost Alert${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

echo "Creating cost alarm (threshold: \$50)..."
aws cloudwatch put-metric-alarm \
  --alarm-name facetohealth-cost-alert \
  --alarm-description "Alert when estimated charges exceed \$50" \
  --metric-name EstimatedCharges \
  --namespace AWS/Billing \
  --statistic Maximum \
  --period 21600 \
  --evaluation-periods 1 \
  --threshold 50 \
  --comparison-operator GreaterThanThreshold \
  --alarm-actions $SNS_TOPIC_ARN \
  --region us-east-1

echo -e "${GREEN}✓ Cost alert created (threshold: \$50)${NC}"
echo ""

# ============================================
# 4. Create Lambda Invocation Alarm
# ============================================
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}4/5: Creating Lambda Invocation Alarm${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

echo "Creating alarm for high Lambda invocations (>100 in 5 min)..."
aws cloudwatch put-metric-alarm \
  --alarm-name facetohealth-high-invocations \
  --alarm-description "Alert when Lambda invocations exceed 100 in 5 minutes" \
  --metric-name Invocations \
  --namespace AWS/Lambda \
  --statistic Sum \
  --dimensions Name=FunctionName,Value=$FUNCTION_NAME \
  --period 300 \
  --evaluation-periods 1 \
  --threshold 100 \
  --comparison-operator GreaterThanThreshold \
  --alarm-actions $SNS_TOPIC_ARN \
  --region $REGION

echo -e "${GREEN}✓ Invocation alarm created${NC}"
echo ""

# ============================================
# 5. Create Lambda Error Alarm
# ============================================
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}5/5: Creating Lambda Error Alarm${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

echo "Creating alarm for Lambda errors (>5 in 5 min)..."
aws cloudwatch put-metric-alarm \
  --alarm-name facetohealth-errors \
  --alarm-description "Alert when Lambda errors exceed 5 in 5 minutes" \
  --metric-name Errors \
  --namespace AWS/Lambda \
  --statistic Sum \
  --dimensions Name=FunctionName,Value=$FUNCTION_NAME \
  --period 300 \
  --evaluation-periods 1 \
  --threshold 5 \
  --comparison-operator GreaterThanThreshold \
  --alarm-actions $SNS_TOPIC_ARN \
  --region $REGION

echo -e "${GREEN}✓ Error alarm created${NC}"
echo ""
# 4XX alarm: repeated 401/403/404 responses can indicate key guessing or scanning
echo "Creating alarm for API 4XX responses (>20 in 5 min)..."
aws cloudwatch put-metric-alarm \
  --alarm-name facetohealth-4xx \
  --alarm-description "Alert when API Gateway 4XX responses exceed 20 in 5 minutes" \
  --metric-name 4xx \
  --namespace AWS/ApiGateway \
  --statistic Sum \
  --dimensions Name=ApiId,Value=$API_ID \
  --period 300 \
  --evaluation-periods 1 \
  --threshold 20 \
  --comparison-operator GreaterThanThreshold \
  --treat-missing-data notBreaching \
  --alarm-actions $SNS_TOPIC_ARN \
  --region $REGION
echo -e "${GREEN}✓ 4XX alarm created${NC}"
echo ""

# ============================================
# SUMMARY
# ============================================
echo ""
echo "=========================================="
echo -e "${GREEN}✓ STEP 1 COMPLETE${NC}"
echo "=========================================="
echo ""
echo "What was configured:"
echo "  ✓ Rate limiting: 10 req/sec, burst 20"
echo "  ✓ Cost alert: \$50 threshold"
echo "  ✓ Invocation alert: 100 req/5min"
echo "  ✓ Error alert: 5 errors/5min"
echo "  ✓ 4XX alert: 20 responses/5min"
echo "  ✓ Email notifications: $EMAIL"
echo ""
echo "⚠️  IMPORTANT: Check your email to confirm SNS subscription!"
echo ""
echo "Next: Run STEP2_add_api_key.sh to add API key authentication"
echo ""


#!/bin/bash
# Step 11: Expose the Lambda function to AI agents through Amazon Bedrock AgentCore Gateway
#
# Creates:
#   - IAM service role that lets the gateway invoke the Lambda function
#   - AgentCore Gateway (MCP protocol, AWS_IAM inbound authorization)
#   - Lambda target with three tools (deployment/agentcore_tool_schema.json)
#
# The same Lambda function and container image serve API Gateway and the gateway.
# Amazon Bedrock Agents (classic) is closed to new customers, so this path uses
# AgentCore. Any MCP-capable agent can then call the tools.
set -e
echo "=========================================="
echo "Step 11: Create AgentCore Gateway"
echo "=========================================="
echo ""

FUNCTION_NAME="${FUNCTION_NAME:-facetohealth-api}"
GATEWAY_NAME="${GATEWAY_NAME:-facetohealth-gateway}"
TARGET_NAME="${TARGET_NAME:-FaceToHealth}"
GATEWAY_ROLE_NAME="${GATEWAY_ROLE_NAME:-${GATEWAY_NAME}-role}"
REGION="${AWS_REGION:-us-east-1}"

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TOOL_SCHEMA_FILE="$SCRIPT_DIR/../deployment/agentcore_tool_schema.json"
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
FUNCTION_ARN="arn:aws:lambda:$REGION:$ACCOUNT_ID:function:$FUNCTION_NAME"

echo "Configuration:"
echo "  Gateway: $GATEWAY_NAME"
echo "  Target:  $TARGET_NAME"
echo "  Lambda:  $FUNCTION_ARN"
echo "  Region:  $REGION"
echo ""

aws lambda get-function --function-name "$FUNCTION_NAME" --region "$REGION" > /dev/null || {
    echo "Lambda function $FUNCTION_NAME not found. Run step7 first."
    exit 1
}

# ---- 1. Gateway service role -------------------------------------------
echo "1/3: Gateway service role"
ROLE_ARN=$(aws iam get-role --role-name "$GATEWAY_ROLE_NAME" --query 'Role.Arn' --output text 2>/dev/null || echo "")
if [ -z "$ROLE_ARN" ]; then
    cat > /tmp/gateway-trust.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"Service": "bedrock-agentcore.amazonaws.com"},
    "Action": "sts:AssumeRole",
    "Condition": {"StringEquals": {"aws:SourceAccount": "$ACCOUNT_ID"}}
  }]
}
EOF
    ROLE_ARN=$(aws iam create-role --role-name "$GATEWAY_ROLE_NAME" \
        --assume-role-policy-document file:///tmp/gateway-trust.json \
        --query 'Role.Arn' --output text)
    rm -f /tmp/gateway-trust.json
    echo -e "${GREEN}✓ Role created${NC}"
else
    echo -e "${YELLOW}Role already exists${NC}"
fi

cat > /tmp/gateway-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": "lambda:InvokeFunction",
    "Resource": "$FUNCTION_ARN"
  }]
}
EOF
aws iam put-role-policy --role-name "$GATEWAY_ROLE_NAME" \
    --policy-name InvokeFaceToHealthLambda \
    --policy-document file:///tmp/gateway-policy.json
rm -f /tmp/gateway-policy.json
echo "Waiting for IAM role to propagate (10 seconds)..."
sleep 10
echo ""

# ---- 2. Gateway --------------------------------------------------------
echo "2/3: Gateway"
GATEWAY_ID=$(aws bedrock-agentcore-control list-gateways --region "$REGION" \
    --query "items[?name=='$GATEWAY_NAME'].gatewayId | [0]" --output text)
if [ -z "$GATEWAY_ID" ] || [ "$GATEWAY_ID" == "None" ]; then
    GATEWAY_ID=$(aws bedrock-agentcore-control create-gateway \
        --name "$GATEWAY_NAME" \
        --description "FaceToHealth video analysis tools" \
        --role-arn "$ROLE_ARN" \
        --protocol-type MCP \
        --authorizer-type AWS_IAM \
        --region "$REGION" \
        --query 'gatewayId' --output text)
    echo -e "${GREEN}✓ Gateway created: $GATEWAY_ID${NC}"
else
    echo -e "${YELLOW}Gateway already exists: $GATEWAY_ID${NC}"
fi

echo "Waiting for gateway to become READY..."
for i in $(seq 1 30); do
    STATUS=$(aws bedrock-agentcore-control get-gateway --gateway-identifier "$GATEWAY_ID" \
        --region "$REGION" --query status --output text)
    [ "$STATUS" == "READY" ] && break
    sleep 5
done
echo "Status: $STATUS"
echo ""

# ---- 3. Lambda target ----------------------------------------------------
echo "3/3: Lambda target"
TARGET_ID=$(aws bedrock-agentcore-control list-gateway-targets --gateway-identifier "$GATEWAY_ID" \
    --region "$REGION" --query "items[?name=='$TARGET_NAME'].targetId | [0]" --output text)

TARGET_CONFIG=$(python3 - "$FUNCTION_ARN" "$TOOL_SCHEMA_FILE" <<'PY'
import json, sys
arn, schema_file = sys.argv[1], sys.argv[2]
print(json.dumps({"mcp": {"lambda": {
    "lambdaArn": arn,
    "toolSchema": {"inlinePayload": json.load(open(schema_file))}}}}))
PY
)

if [ -z "$TARGET_ID" ] || [ "$TARGET_ID" == "None" ]; then
    aws bedrock-agentcore-control create-gateway-target \
        --gateway-identifier "$GATEWAY_ID" \
        --name "$TARGET_NAME" \
        --target-configuration "$TARGET_CONFIG" \
        --credential-provider-configurations '[{"credentialProviderType":"GATEWAY_IAM_ROLE"}]' \
        --region "$REGION" --no-cli-pager > /dev/null
    echo -e "${GREEN}✓ Target created${NC}"
else
    aws bedrock-agentcore-control update-gateway-target \
        --gateway-identifier "$GATEWAY_ID" \
        --target-id "$TARGET_ID" \
        --name "$TARGET_NAME" \
        --target-configuration "$TARGET_CONFIG" \
        --credential-provider-configurations '[{"credentialProviderType":"GATEWAY_IAM_ROLE"}]' \
        --region "$REGION" --no-cli-pager > /dev/null
    echo -e "${GREEN}✓ Target updated${NC}"
fi
echo ""

GATEWAY_URL=$(aws bedrock-agentcore-control get-gateway --gateway-identifier "$GATEWAY_ID" \
    --region "$REGION" --query gatewayUrl --output text)

echo "=========================================="
echo -e "${GREEN}Step 11 Complete${NC}"
echo "=========================================="
echo ""
echo "Gateway ID:  $GATEWAY_ID"
echo "MCP URL:     $GATEWAY_URL"
echo ""
echo "Tools are named ${TARGET_NAME}___get_upload_url, ${TARGET_NAME}___analyze_video"
echo "and ${TARGET_NAME}___get_report_url. Callers sign MCP requests with SigV4"
echo "(service bedrock-agentcore). Test with: python tests/test_agentcore_gateway.py"
echo ""
echo "  export GATEWAY_URL=$GATEWAY_URL"

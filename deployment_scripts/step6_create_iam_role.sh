#!/bin/bash
# Step 6: Create IAM Role for Lambda

set -e

echo "=========================================="
echo "Step 6: Create IAM Role"
echo "=========================================="
echo ""

FUNCTION_NAME="${FUNCTION_NAME:-facetohealth-api}"
ROLE_NAME="${ROLE_NAME:-${FUNCTION_NAME}-role}"
S3_BUCKET="${S3_BUCKET:-facetohealth-storage-$(whoami)}"
REGION="${AWS_REGION:-us-east-1}"

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo "Configuration:"
echo "  Role: $ROLE_NAME"
echo "  S3 Bucket: $S3_BUCKET"
echo ""

ROLE_ARN=$(aws iam get-role --role-name $ROLE_NAME --query 'Role.Arn' --output text 2>/dev/null || echo "")

if [ -n "$ROLE_ARN" ]; then
    echo -e "${YELLOW}Role already exists${NC}"
    echo "Role ARN: $ROLE_ARN"
else
    echo "Creating trust policy..."
    cat > /tmp/trust-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"Service": "lambda.amazonaws.com"},
    "Action": "sts:AssumeRole"
  }]
}
EOF

    echo "Creating IAM role..."
    ROLE_ARN=$(aws iam create-role \
        --role-name $ROLE_NAME \
        --assume-role-policy-document file:///tmp/trust-policy.json \
        --query 'Role.Arn' \
        --output text)
    echo -e "${GREEN}✓ Role created${NC}"
    echo ""

    echo "Attaching Lambda execution policy..."
    aws iam attach-role-policy \
        --role-name $ROLE_NAME \
        --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
    echo -e "${GREEN}✓ Lambda policy attached${NC}"
    echo ""

    echo "Creating S3 access policy..."
    cat > /tmp/s3-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"],
    "Resource": "arn:aws:s3:::${S3_BUCKET}/*"
  }]
}
EOF

    aws iam put-role-policy \
        --role-name $ROLE_NAME \
        --policy-name S3Access \
        --policy-document file:///tmp/s3-policy.json
    echo -e "${GREEN}✓ S3 policy attached${NC}"
    echo ""

    echo "Waiting for IAM role to propagate (10 seconds)..."
    sleep 10
fi

echo ""
echo "=========================================="
echo -e "${GREEN}Step 6 Complete${NC}"
echo "=========================================="
echo ""
echo "Role ARN: $ROLE_ARN"
echo ""
echo "Next step: Run step7_create_lambda_function.sh"

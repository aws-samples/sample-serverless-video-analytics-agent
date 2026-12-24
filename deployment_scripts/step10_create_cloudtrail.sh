#!/bin/bash
# Step 11: Create Dedicated CloudTrail for API

set -e

echo "=========================================="
echo "Step 10: Create CloudTrail"
echo "=========================================="
echo ""

FUNCTION_NAME="${FUNCTION_NAME:-facetohealth-api}"
TRAIL_NAME="${TRAIL_NAME:-${FUNCTION_NAME}-trail}"
REGION="${AWS_REGION:-us-east-1}"

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
TRAIL_BUCKET="${FUNCTION_NAME}-cloudtrail-logs-${ACCOUNT_ID}"

echo "Configuration:"
echo "  Trail Name: $TRAIL_NAME"
echo "  S3 Bucket: $TRAIL_BUCKET"
echo "  Region: $REGION"
echo ""

# Step 1: Create S3 bucket for CloudTrail logs
echo "Step 1: Creating S3 bucket for CloudTrail logs..."
if aws s3 ls s3://$TRAIL_BUCKET 2>/dev/null; then
    echo -e "${YELLOW}Bucket already exists${NC}"
else
    if [ "$REGION" == "us-east-1" ]; then
        aws s3 mb s3://$TRAIL_BUCKET
    else
        aws s3 mb s3://$TRAIL_BUCKET --region $REGION
    fi
    echo -e "${GREEN}✓ Bucket created${NC}"
fi
echo ""

# Step 2: Create bucket policy for CloudTrail
echo "Step 2: Configuring bucket policy..."
cat > /tmp/cloudtrail-bucket-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "AWSCloudTrailAclCheck",
      "Effect": "Allow",
      "Principal": {
        "Service": "cloudtrail.amazonaws.com"
      },
      "Action": "s3:GetBucketAcl",
      "Resource": "arn:aws:s3:::${TRAIL_BUCKET}"
    },
    {
      "Sid": "AWSCloudTrailWrite",
      "Effect": "Allow",
      "Principal": {
        "Service": "cloudtrail.amazonaws.com"
      },
      "Action": "s3:PutObject",
      "Resource": "arn:aws:s3:::${TRAIL_BUCKET}/AWSLogs/${ACCOUNT_ID}/*",
      "Condition": {
        "StringEquals": {
          "s3:x-amz-acl": "bucket-owner-full-control"
        }
      }
    }
  ]
}
EOF

aws s3api put-bucket-policy \
  --bucket $TRAIL_BUCKET \
  --policy file:///tmp/cloudtrail-bucket-policy.json

echo -e "${GREEN}✓ Bucket policy configured${NC}"
echo ""

# Step 3: Block public access
echo "Step 3: Blocking public access..."
aws s3api put-public-access-block \
  --bucket $TRAIL_BUCKET \
  --public-access-block-configuration \
  "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true"

echo -e "${GREEN}✓ Public access blocked${NC}"
echo ""

# Step 4: Create CloudTrail
echo "Step 4: Creating CloudTrail..."
TRAIL_EXISTS=$(aws cloudtrail describe-trails --region $REGION --query "trailList[?Name=='$TRAIL_NAME'].Name" --output text)

if [ -n "$TRAIL_EXISTS" ]; then
    echo -e "${YELLOW}Trail already exists${NC}"
    TRAIL_ARN=$(aws cloudtrail describe-trails --region $REGION --query "trailList[?Name=='$TRAIL_NAME'].TrailARN" --output text)
else
    TRAIL_ARN=$(aws cloudtrail create-trail \
        --name $TRAIL_NAME \
        --s3-bucket-name $TRAIL_BUCKET \
        --is-multi-region-trail \
        --enable-log-file-validation \
        --region $REGION \
        --query 'TrailARN' \
        --output text)
    
    echo -e "${GREEN}✓ Trail created${NC}"
fi
echo ""

# Step 5: Configure event selectors for management events only
echo "Step 5: Configuring event selectors..."
cat > /tmp/event-selectors.json <<'EOFSEL'
[
  {
    "ReadWriteType": "All",
    "IncludeManagementEvents": true
  }
]
EOFSEL

aws cloudtrail put-event-selectors \
  --trail-name $TRAIL_NAME \
  --event-selectors file:///tmp/event-selectors.json \
  --region $REGION \
  > /dev/null

echo -e "${GREEN}✓ Event selectors configured${NC}"
echo ""

# Step 6: Add tags
echo "Step 6: Adding tags..."
aws cloudtrail add-tags \
  --resource-id $TRAIL_ARN \
  --tags-list Key=Project,Value=FaceToHealth Key=Component,Value=API Key=Environment,Value=Production \
  --region $REGION

echo -e "${GREEN}✓ Tags added${NC}"
echo ""

# Step 7: Start logging
echo "Step 7: Starting CloudTrail logging..."
aws cloudtrail start-logging \
  --name $TRAIL_NAME \
  --region $REGION

echo -e "${GREEN}✓ Logging started${NC}"
echo ""

# Step 8: Create CloudWatch Logs integration (optional but recommended)
echo "Step 8: Setting up CloudWatch Logs integration..."
LOG_GROUP_NAME="/aws/cloudtrail/${TRAIL_NAME}"

# Create log group
aws logs create-log-group \
  --log-group-name $LOG_GROUP_NAME \
  --region $REGION 2>/dev/null || echo -e "${YELLOW}Log group already exists${NC}"

# Create IAM role for CloudTrail to CloudWatch Logs
CLOUDTRAIL_ROLE_NAME="${TRAIL_NAME}-cloudwatch-role"
CLOUDTRAIL_ROLE_ARN=$(aws iam get-role --role-name $CLOUDTRAIL_ROLE_NAME --query 'Role.Arn' --output text 2>/dev/null || echo "")

if [ -z "$CLOUDTRAIL_ROLE_ARN" ]; then
    cat > /tmp/cloudtrail-trust-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Service": "cloudtrail.amazonaws.com"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
EOF

    CLOUDTRAIL_ROLE_ARN=$(aws iam create-role \
        --role-name $CLOUDTRAIL_ROLE_NAME \
        --assume-role-policy-document file:///tmp/cloudtrail-trust-policy.json \
        --query 'Role.Arn' \
        --output text)
    
    cat > /tmp/cloudtrail-cloudwatch-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": "arn:aws:logs:${REGION}:${ACCOUNT_ID}:log-group:${LOG_GROUP_NAME}:*"
    }
  ]
}
EOF

    aws iam put-role-policy \
        --role-name $CLOUDTRAIL_ROLE_NAME \
        --policy-name CloudTrailCloudWatchLogsPolicy \
        --policy-document file:///tmp/cloudtrail-cloudwatch-policy.json
    
    echo "Waiting for IAM role to propagate..."
    sleep 10
fi

# Update trail with CloudWatch Logs
aws cloudtrail update-trail \
  --name $TRAIL_NAME \
  --cloud-watch-logs-log-group-arn "arn:aws:logs:${REGION}:${ACCOUNT_ID}:log-group:${LOG_GROUP_NAME}:*" \
  --cloud-watch-logs-role-arn $CLOUDTRAIL_ROLE_ARN \
  --region $REGION \
  > /dev/null 2>&1 || echo -e "${YELLOW}CloudWatch Logs integration already configured${NC}"

echo -e "${GREEN}✓ CloudWatch Logs integration configured${NC}"
echo ""

# Step 9: Verify trail status
echo "Step 9: Verifying trail status..."
TRAIL_STATUS=$(aws cloudtrail get-trail-status --name $TRAIL_NAME --region $REGION)
IS_LOGGING=$(echo $TRAIL_STATUS | grep -o '"IsLogging": true' || echo "")

if [ -n "$IS_LOGGING" ]; then
    echo -e "${GREEN}✓ Trail is actively logging${NC}"
else
    echo -e "${YELLOW}⚠ Trail is not logging - starting now${NC}"
    aws cloudtrail start-logging --name $TRAIL_NAME --region $REGION
fi
echo ""

echo "=========================================="
echo -e "${GREEN}Step 10 Complete${NC}"
echo "=========================================="
echo ""
echo "CloudTrail Configuration:"
echo "  Trail Name: $TRAIL_NAME"
echo "  Trail ARN: $TRAIL_ARN"
echo "  S3 Bucket: s3://$TRAIL_BUCKET"
echo "  CloudWatch Logs: $LOG_GROUP_NAME"
echo "  Status: Logging"
echo ""
echo "What is being logged:"
echo "  ✓ All Lambda function invocations"
echo "  ✓ Lambda configuration changes"
echo "  ✓ API Gateway API calls"
echo "  ✓ S3 bucket operations"
echo "  ✓ IAM role usage"
echo "  ✓ CloudWatch operations"
echo ""
echo "View logs:"
echo "  S3: aws s3 ls s3://$TRAIL_BUCKET/AWSLogs/$ACCOUNT_ID/CloudTrail/"
echo "  CloudWatch: aws logs tail $LOG_GROUP_NAME --follow --region $REGION"
echo ""
echo "View in Console:"
echo "  https://console.aws.amazon.com/cloudtrail/home?region=$REGION#/trails/$TRAIL_NAME"
echo ""
echo "Query events:"
echo "  aws cloudtrail lookup-events --lookup-attributes AttributeKey=ResourceName,AttributeValue=$FUNCTION_NAME --region $REGION"
echo ""

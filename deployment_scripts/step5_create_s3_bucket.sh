#!/bin/bash
# Step 5: Create S3 Bucket for Storage

set -e

echo "=========================================="
echo "Step 5: Create S3 Bucket"
echo "=========================================="
echo ""

S3_BUCKET="${S3_BUCKET:-facetohealth-storage-$(whoami)}"
REGION="${AWS_REGION:-us-east-1}"

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo "Configuration:"
echo "  Bucket: $S3_BUCKET"
echo "  Region: $REGION"
echo ""

if aws s3 ls s3://$S3_BUCKET 2>/dev/null; then
    echo -e "${YELLOW}Bucket already exists${NC}"
else
    echo "Creating S3 bucket..."
    if [ "$REGION" == "us-east-1" ]; then
        aws s3 mb s3://$S3_BUCKET
    else
        aws s3 mb s3://$S3_BUCKET --region $REGION
    fi
    echo -e "${GREEN}✓ Bucket created${NC}"
fi
echo ""

echo "Blocking public access..."
aws s3api put-public-access-block \
  --bucket $S3_BUCKET \
  --public-access-block-configuration \
  "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true"
echo -e "${GREEN}✓ Public access blocked${NC}"
echo ""
echo "Enabling default encryption (SSE-S3)..."
aws s3api put-bucket-encryption \
  --bucket $S3_BUCKET \
  --server-side-encryption-configuration \
  '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"},"BucketKeyEnabled":true}]}'
echo -e "${GREEN}✓ Default encryption enabled${NC}"
echo ""
echo "Requiring TLS for all requests..."
cat > /tmp/bucket-policy.json <<POLICY
{
  "Version": "2012-10-17",
  "Statement": [{
    "Sid": "DenyInsecureTransport",
    "Effect": "Deny",
    "Principal": "*",
    "Action": "s3:*",
    "Resource": ["arn:aws:s3:::${S3_BUCKET}", "arn:aws:s3:::${S3_BUCKET}/*"],
    "Condition": {"Bool": {"aws:SecureTransport": "false"}}
  }]
}
POLICY
aws s3api put-bucket-policy --bucket $S3_BUCKET --policy file:///tmp/bucket-policy.json
rm -f /tmp/bucket-policy.json
echo -e "${GREEN}✓ TLS-only bucket policy applied${NC}"
echo ""
# Facial video and vital-sign reports are sensitive: expire them automatically.
# Uploaded videos are also deleted by the Lambda function right after analysis.
UPLOAD_RETENTION_DAYS="${UPLOAD_RETENTION_DAYS:-1}"
REPORT_RETENTION_DAYS="${REPORT_RETENTION_DAYS:-7}"
echo "Applying lifecycle rules (uploads: ${UPLOAD_RETENTION_DAYS}d, reports: ${REPORT_RETENTION_DAYS}d)..."
cat > /tmp/lifecycle.json <<LIFECYCLE
{
  "Rules": [
    {
      "ID": "expire-uploaded-videos",
      "Status": "Enabled",
      "Filter": {"Prefix": "uploads/"},
      "Expiration": {"Days": ${UPLOAD_RETENTION_DAYS}},
      "AbortIncompleteMultipartUpload": {"DaysAfterInitiation": 1}
    },
    {
      "ID": "expire-reports",
      "Status": "Enabled",
      "Filter": {"Prefix": "reports/"},
      "Expiration": {"Days": ${REPORT_RETENTION_DAYS}}
    }
  ]
}
LIFECYCLE
aws s3api put-bucket-lifecycle-configuration \
  --bucket $S3_BUCKET --lifecycle-configuration file:///tmp/lifecycle.json
rm -f /tmp/lifecycle.json
echo -e "${GREEN}✓ Lifecycle rules applied${NC}"
echo ""

echo "=========================================="
echo -e "${GREEN}Step 5 Complete${NC}"
echo "=========================================="
echo ""
echo "S3 Bucket: $S3_BUCKET"
echo ""
echo "Save this for next steps:"
echo "  export S3_BUCKET=$S3_BUCKET"
echo ""
echo "Next step: Run step6_create_iam_role.sh"

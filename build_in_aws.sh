#!/bin/bash
# Build Docker Image in AWS using CodeBuild (No Local Docker Required)

set -e

echo "=========================================="
echo "🚀 Build ARM64 Image in AWS"
echo "=========================================="
echo ""

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Configuration
PROJECT_NAME="${PROJECT_NAME:-facetohealth-build}"
REPOSITORY_NAME="${REPOSITORY_NAME:-facetohealth-api}"
REGION="${AWS_REGION:-us-east-1}"

ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
ECR_URI="$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/$REPOSITORY_NAME"

echo "Configuration:"
echo "  Account: $ACCOUNT_ID"
echo "  Region: $REGION"
echo "  ECR Repository: $REPOSITORY_NAME"
echo "  ECR URI: $ECR_URI"
echo ""

# ============================================
# Step 1: Create buildspec.yml
# ============================================
echo -e "${BLUE}Step 1/5: Creating buildspec.yml${NC}"
echo ""

cat > buildspec.yml << 'EOF'
version: 0.2

phases:
  pre_build:
    commands:
      - echo Logging in to Amazon ECR...
      - aws ecr get-login-password --region $AWS_DEFAULT_REGION | docker login --username AWS --password-stdin $ECR_URI
      - COMMIT_HASH=$(echo $CODEBUILD_RESOLVED_SOURCE_VERSION | cut -c 1-7)
      - IMAGE_TAG=${COMMIT_HASH:=latest}
  build:
    commands:
      - echo Build started on `date`
      - echo Building the Docker image for ARM64...
      - docker build --platform linux/arm64 --provenance=false --sbom=false -t $REPOSITORY_NAME:latest -f deployment/Dockerfile .
      - docker tag $REPOSITORY_NAME:latest $ECR_URI:latest
      - docker tag $REPOSITORY_NAME:latest $ECR_URI:$IMAGE_TAG
  post_build:
    commands:
      - echo Build completed on `date`
      - echo Pushing the Docker images...
      - docker push $ECR_URI:latest
      - docker push $ECR_URI:$IMAGE_TAG
      - echo Image pushed to $ECR_URI:latest

artifacts:
  files:
    - '**/*'
EOF

echo -e "${GREEN}✓ buildspec.yml created${NC}"
echo ""

# ============================================
# Step 2: Create S3 bucket for source code
# ============================================
echo -e "${BLUE}Step 2/5: Preparing source code${NC}"
echo ""

BUCKET_NAME="facetohealth-build-$ACCOUNT_ID"

# Check if bucket exists
if aws s3 ls "s3://$BUCKET_NAME" 2>&1 | grep -q 'NoSuchBucket'; then
    echo "Creating S3 bucket: $BUCKET_NAME"
    aws s3 mb "s3://$BUCKET_NAME" --region $REGION
    echo -e "${GREEN}✓ Bucket created${NC}"
else
    echo -e "${GREEN}✓ Bucket already exists${NC}"
fi
echo ""

# Zip source code
echo "Packaging source code..."
zip -r source.zip . -x "*.git*" "*.venv*" "*__pycache__*" "*.DS_Store" "data/*" "logs/*" > /dev/null
echo -e "${GREEN}✓ Source code packaged${NC}"
echo ""

# Upload to S3
echo "Uploading to S3..."
aws s3 cp source.zip "s3://$BUCKET_NAME/source.zip"
echo -e "${GREEN}✓ Source uploaded${NC}"
echo ""

# ============================================
# Step 3: Create IAM role for CodeBuild
# ============================================
echo -e "${BLUE}Step 3/5: Setting up IAM role${NC}"
echo ""

ROLE_NAME="CodeBuildServiceRole-facetohealth"

# Check if role exists
if aws iam get-role --role-name $ROLE_NAME 2>&1 | grep -q 'NoSuchEntity'; then
    echo "Creating IAM role..."
    
    cat > trust-policy.json << EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Service": "codebuild.amazonaws.com"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
EOF

    aws iam create-role \
      --role-name $ROLE_NAME \
      --assume-role-policy-document file://trust-policy.json \
      --output text > /dev/null

    # Attach policies
    aws iam attach-role-policy \
      --role-name $ROLE_NAME \
      --policy-arn arn:aws:iam::aws:policy/AmazonEC2ContainerRegistryPowerUser

    aws iam attach-role-policy \
      --role-name $ROLE_NAME \
      --policy-arn arn:aws:iam::aws:policy/CloudWatchLogsFullAccess

    aws iam attach-role-policy \
      --role-name $ROLE_NAME \
      --policy-arn arn:aws:iam::aws:policy/AmazonS3ReadOnlyAccess

    echo -e "${GREEN}✓ IAM role created${NC}"
    echo "Waiting 10 seconds for IAM propagation..."
    sleep 10
else
    echo -e "${GREEN}✓ IAM role already exists${NC}"
fi
echo ""

ROLE_ARN="arn:aws:iam::$ACCOUNT_ID:role/$ROLE_NAME"

# ============================================
# Step 4: Create CodeBuild project
# ============================================
echo -e "${BLUE}Step 4/5: Creating CodeBuild project${NC}"
echo ""

# Check if project exists
if aws codebuild batch-get-projects --names $PROJECT_NAME --region $REGION 2>&1 | grep -q '"projects": \[\]'; then
    echo "Creating CodeBuild project..."
    
    cat > codebuild-project.json << EOF
{
  "name": "$PROJECT_NAME",
  "source": {
    "type": "S3",
    "location": "$BUCKET_NAME/source.zip"
  },
  "artifacts": {
    "type": "NO_ARTIFACTS"
  },
  "environment": {
    "type": "ARM_CONTAINER",
    "image": "aws/codebuild/amazonlinux2-aarch64-standard:3.0",
    "computeType": "BUILD_GENERAL1_SMALL",
    "privilegedMode": true,
    "environmentVariables": [
      {
        "name": "ECR_URI",
        "value": "$ECR_URI"
      },
      {
        "name": "REPOSITORY_NAME",
        "value": "$REPOSITORY_NAME"
      },
      {
        "name": "AWS_DEFAULT_REGION",
        "value": "$REGION"
      },
      {
        "name": "AWS_ACCOUNT_ID",
        "value": "$ACCOUNT_ID"
      }
    ]
  },
  "serviceRole": "$ROLE_ARN"
}
EOF

    aws codebuild create-project \
      --cli-input-json file://codebuild-project.json \
      --region $REGION \
      --output text > /dev/null

    echo -e "${GREEN}✓ CodeBuild project created${NC}"
else
    echo -e "${GREEN}✓ CodeBuild project already exists${NC}"
    echo "Updating source location..."
    aws codebuild update-project \
      --name $PROJECT_NAME \
      --source type=S3,location="$BUCKET_NAME/source.zip" \
      --region $REGION \
      --output text > /dev/null
fi
echo ""

# ============================================
# Step 5: Start build
# ============================================
echo -e "${BLUE}Step 5/5: Starting build${NC}"
echo ""

echo "Starting CodeBuild..."
BUILD_ID=$(aws codebuild start-build \
  --project-name $PROJECT_NAME \
  --region $REGION \
  --query 'build.id' \
  --output text)

echo -e "${GREEN}✓ Build started${NC}"
echo "Build ID: $BUILD_ID"
echo ""

echo "Monitoring build progress..."
echo "This will take 3-5 minutes..."
echo ""

# Monitor build
while true; do
    BUILD_STATUS=$(aws codebuild batch-get-builds \
      --ids $BUILD_ID \
      --region $REGION \
      --query 'builds[0].buildStatus' \
      --output text)
    
    if [ "$BUILD_STATUS" == "SUCCEEDED" ]; then
        echo -e "${GREEN}✓ Build completed successfully!${NC}"
        break
    elif [ "$BUILD_STATUS" == "FAILED" ] || [ "$BUILD_STATUS" == "FAULT" ] || [ "$BUILD_STATUS" == "TIMED_OUT" ] || [ "$BUILD_STATUS" == "STOPPED" ]; then
        echo -e "${RED}✗ Build failed with status: $BUILD_STATUS${NC}"
        echo ""
        echo "View logs:"
        echo "  aws codebuild batch-get-builds --ids $BUILD_ID --region $REGION"
        exit 1
    else
        echo "Status: $BUILD_STATUS (waiting...)"
        sleep 10
    fi
done

echo ""

# ============================================
# Step 6: Update Lambda function
# ============================================
echo -e "${BLUE}Updating Lambda function${NC}"
echo ""

FUNCTION_NAME="facetohealth-api"

if aws lambda get-function --function-name $FUNCTION_NAME --region $REGION > /dev/null 2>&1; then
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
else
    echo -e "${YELLOW}⚠ Lambda function not found - skipping update${NC}"
    echo "Deploy Lambda manually or run deployment scripts"
fi
echo ""

# ============================================
# Cleanup
# ============================================
echo "Cleaning up temporary files..."
rm -f buildspec.yml trust-policy.json codebuild-project.json source.zip
echo -e "${GREEN}✓ Cleanup complete${NC}"
echo ""

# ============================================
# Summary
# ============================================
echo "=========================================="
echo -e "${GREEN}🎉 Build Complete!${NC}"
echo "=========================================="
echo ""
echo "ARM64 Image Details:"
echo "  URI: $ECR_URI:latest"
echo "  Architecture: linux/arm64"
echo ""
echo "View build logs:"
echo "  aws codebuild batch-get-builds --ids $BUILD_ID --region $REGION"
echo ""
echo "View in AWS Console:"
echo "  https://console.aws.amazon.com/codesuite/codebuild/projects/$PROJECT_NAME/history?region=$REGION"
echo ""
echo "Test Lambda function:"
echo "  aws lambda invoke --function-name $FUNCTION_NAME --region $REGION response.json"
echo ""

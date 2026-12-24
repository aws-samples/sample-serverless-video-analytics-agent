# Step 2: Create ECR Repository

## Purpose
Create an Amazon Elastic Container Registry (ECR) repository to store the Docker container image for the Lambda function.

## What This Step Does
1. Checks if ECR repository already exists
2. Creates new ECR repository if needed
3. Returns the repository URI for use in subsequent steps

## Why This Step Is Important
- **Container Storage**: Lambda functions using Docker need a place to store container images
- **AWS Integration**: ECR is AWS's native container registry, optimized for Lambda
- **Version Control**: ECR maintains image versions and tags
- **Security**: ECR provides image scanning and access control

## AWS Service: Amazon ECR

### What is ECR?
Amazon Elastic Container Registry (ECR) is a fully managed Docker container registry that makes it easy to store, manage, and deploy Docker container images.

### Key Features
- **Private Repositories**: Secure storage for container images
- **Image Scanning**: Automatic vulnerability scanning
- **Lifecycle Policies**: Automatic cleanup of old images
- **IAM Integration**: Fine-grained access control
- **High Availability**: Replicated across multiple availability zones

### Pricing
- **Storage**: $0.10 per GB/month
- **Data Transfer**: $0.09 per GB (out to internet)
- **Typical Cost**: ~$0.10-0.50/month for this project

## How to Run
```bash
cd facetohealth-api/deployment_scripts
chmod +x step2_create_ecr_repository.sh
./step2_create_ecr_repository.sh
```

## Configuration Options
```bash
# Custom repository name
export REPOSITORY_NAME="my-custom-name"
./step2_create_ecr_repository.sh

# Custom region
export AWS_REGION="us-west-2"
./step2_create_ecr_repository.sh
```

## Expected Output
```
==========================================
Step 2: Create ECR Repository
==========================================

Configuration:
  Repository: facetohealth-api
  Region: us-east-1

AWS Account: {YOUR_ACCOUNT_ID}

Checking if ECR repository exists...
Creating ECR repository...
✓ Repository created

==========================================
Step 2 Complete
==========================================

Repository URI: {YOUR_ACCOUNT_ID}.dkr.ecr.us-east-1.amazonaws.com/facetohealth-api

Save this for next steps:
  export ECR_URI={YOUR_ACCOUNT_ID}.dkr.ecr.us-east-1.amazonaws.com/facetohealth-api

Next step: Run step3_build_docker_image.sh
```

## What Gets Created

### ECR Repository
- **Name**: `facetohealth-api`
- **Type**: Private
- **Region**: `us-east-1`
- **URI Format**: `{account-id}.dkr.ecr.{region}.amazonaws.com/{repository-name}`

## Verification
```bash
# List ECR repositories
aws ecr describe-repositories --region us-east-1

# Get repository details
aws ecr describe-repositories \
  --repository-names facetohealth-api \
  --region us-east-1
```

## Troubleshooting

### Permission Denied
**Error**: `AccessDeniedException: User is not authorized to perform: ecr:CreateRepository`

**Solution**:
- Ensure your AWS user has ECR permissions
- Required IAM permissions:
  - `ecr:CreateRepository`
  - `ecr:DescribeRepositories`

### Repository Already Exists
**Message**: `Repository already exists`

**Action**: This is normal - the script will use the existing repository. No action needed.

### Region Not Available
**Error**: `Could not connect to the endpoint URL`

**Solution**:
- Verify the region is correct
- Check your AWS CLI configuration: `aws configure get region`

## Cleanup
To delete the repository (WARNING: This will delete all images):
```bash
aws ecr delete-repository \
  --repository-name facetohealth-api \
  --region us-east-1 \
  --force
```

## What Happens Next
The repository URI will be used in Step 3 to push the Docker image.

## Architecture Context
```
┌─────────────────────────────────────┐
│   Step 2: ECR Repository            │
│                                     │
│   ┌─────────────────────────────┐  │
│   │  Amazon ECR                 │  │
│   │  - Repository Created       │  │
│   │  - Ready for images         │  │
│   └─────────────────────────────┘  │
│                                     │
│   Next: Build & Push Image ──────> │
└─────────────────────────────────────┘
```

## Related AWS Documentation
- [Amazon ECR User Guide](https://docs.aws.amazon.com/ecr/)
- [ECR Pricing](https://aws.amazon.com/ecr/pricing/)
- [ECR Best Practices](https://docs.aws.amazon.com/AmazonECR/latest/userguide/best-practices.html)

## Time Required
~30 seconds

## Dependencies
- Step 1: Prerequisites verified
- AWS CLI configured
- IAM permissions for ECR

## Next Step
→ [Step 3: Build Docker Image](step3_build_docker_image.md)

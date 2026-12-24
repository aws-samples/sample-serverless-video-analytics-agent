# Step 1: Verify Prerequisites

## Purpose
This step verifies that all required tools and credentials are properly configured before starting the deployment process.

## What This Step Does
1. Checks if Docker is installed and running
2. Verifies AWS CLI is installed
3. Validates AWS credentials are configured
4. Checks Python installation

## Why This Step Is Important
- **Docker**: Required to build the Lambda container image
- **AWS CLI**: Needed to interact with AWS services
- **AWS Credentials**: Must be configured to create AWS resources
- **Python**: Used for testing and validation scripts

## Prerequisites
- macOS or Linux operating system
- Administrator/sudo access for installations
- AWS account with appropriate permissions
- Internet connection

## How to Run
```bash
cd facetohealth-api/deployment_scripts
chmod +x step1_verify_prerequisites.sh
./step1_verify_prerequisites.sh
```

## Expected Output
```
==========================================
Step 1: Verify Prerequisites
==========================================

Checking Docker...
✓ Docker installed: Docker version 24.0.0
✓ Docker is running

Checking AWS CLI...
✓ AWS CLI installed: aws-cli/2.13.0

Checking AWS Credentials...
✓ AWS credentials configured
  Account ID: {YOUR_ACCOUNT_ID}
  User ARN: arn:aws:iam::{YOUR_ACCOUNT_ID}:user/{YOUR_USERNAME}

Checking Python...
✓ Python installed: Python 3.9.0

==========================================
✓ All prerequisites verified
==========================================

Next step: Run step2_create_ecr_repository.sh
```

## Troubleshooting

### Docker Not Installed
**Error**: `✗ Docker not installed`

**Solution**:
```bash
# macOS
brew install --cask docker

# Then start Docker Desktop from Applications
```

### Docker Not Running
**Error**: `✗ Docker is not running`

**Solution**:
- Open Docker Desktop application
- Wait for Docker to start (whale icon in menu bar)
- Run the script again

### AWS CLI Not Installed
**Error**: `✗ AWS CLI not installed`

**Solution**:
```bash
# macOS
brew install awscli

# Verify installation
aws --version
```

### AWS Credentials Not Configured
**Error**: `✗ AWS credentials not configured`

**Solution**:
```bash
# Configure AWS credentials
aws configure

# You'll need:
# - AWS Access Key ID
# - AWS Secret Access Key
# - Default region (us-east-1)
# - Default output format (json)
```

Get AWS credentials from:
https://console.aws.amazon.com/

## What Happens Next
Once all prerequisites are verified, you can proceed to Step 2: Create ECR Repository.

## AWS Services Used
None - this is a local verification step only.

## Cost
$0 - No AWS resources are created in this step.

## Time Required
~1 minute

## Related Documentation
- [Docker Installation](https://docs.docker.com/get-docker/)
- [AWS CLI Installation](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html)
- [AWS Credentials Configuration](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-files.html)

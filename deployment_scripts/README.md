# Deployment Scripts - Organization Guide

## 📁 Folder Structure

```
deployment_scripts/
├── README.md                          # This file
├── deploy_all.sh                      # Main deployment script (initial setup)
│
├── Initial Deployment (Steps 1-10)    # Run these ONCE for initial setup
│   ├── step1_verify_prerequisites.sh  # Check Docker, AWS CLI, credentials
│   ├── step2_create_ecr_repository.sh # Create container registry
│   ├── step3_build_docker_image.sh    # Build Lambda container
│   ├── step4_push_to_ecr.sh           # Push image to ECR
│   ├── step5_create_s3_bucket.sh      # Create storage bucket
│   ├── step6_create_iam_role.sh       # Create Lambda IAM role
│   ├── step7_create_lambda_function.sh # Deploy Lambda function
│   ├── step8_create_api_gateway.sh    # Create API Gateway
│   ├── step9_test_deployment.sh       # Test deployment
│   └── step10_create_cloudtrail.sh    # Enable audit logging
│
└── security/                          # Security hardening scripts
    ├── deploy_security.sh             # Main security script (run all)
    ├── step1_add_monitoring.sh        # Add rate limiting & alarms
    ├── step2_add_api_key_auth.sh      # Add API key authentication
    └── step3_restrict_cors.sh         # Restrict CORS origins
```

---

## 🚀 Quick Start

### First Time Deployment (New API)

Run the main deployment script:
```bash
cd deployment_scripts
./deploy_all.sh
```

This will:
1. Verify prerequisites
2. Create all AWS resources
3. Deploy Lambda function
4. Configure API Gateway
5. Enable CloudTrail logging

**Time**: ~10-15 minutes  
**Result**: Working API (but unsecured)

---

### Secure Your API (After Initial Deployment)

Run the security deployment script:
```bash
cd deployment_scripts/security
./deploy_security.sh
```

This will:
1. Add rate limiting & monitoring
2. Add API key authentication
3. Optionally restrict CORS

**Time**: ~15-20 minutes  
**Result**: Secured API with authentication

---

## 📋 Detailed Usage

### Initial Deployment Scripts

#### 1. Verify Prerequisites
```bash
./step1_verify_prerequisites.sh
```
Checks:
- Docker installed and running
- AWS CLI installed
- AWS credentials configured
- Python installed

#### 2. Create ECR Repository
```bash
./step2_create_ecr_repository.sh
```
Creates: Container registry for Docker images

#### 3. Build Docker Image
```bash
./step3_build_docker_image.sh
```
Builds: Lambda container with all dependencies

#### 4. Push to ECR
```bash
./step4_push_to_ecr.sh
```
Uploads: Docker image to ECR

#### 5. Create S3 Bucket
```bash
./step5_create_s3_bucket.sh
```
Creates: Private S3 bucket for reports

#### 6. Create IAM Role
```bash
./step6_create_iam_role.sh
```
Creates: IAM role with Lambda + S3 permissions

#### 7. Create Lambda Function
```bash
./step7_create_lambda_function.sh
```
Deploys: Lambda function from ECR image

#### 8. Create API Gateway
```bash
./step8_create_api_gateway.sh
```
Creates: HTTP API with Lambda integration

#### 9. Test Deployment
```bash
./step9_test_deployment.sh
```
Tests: Health, info, and 404 endpoints

#### 10. Create CloudTrail
```bash
./step10_create_cloudtrail.sh
```
Enables: Audit logging for all API calls

---

### Security Scripts

#### Main Security Script
```bash
cd security
./deploy_security.sh
```
Runs all security steps in sequence with prompts.

#### Individual Security Steps

**Step 1: Add Monitoring**
```bash
cd security
./step1_add_monitoring.sh
```
Adds:
- Rate limiting (10 req/sec)
- Cost alert ($50 threshold)
- CloudWatch alarms (4 alarms)
- SNS topic for notifications

**Step 2: Add API Key Authentication**
```bash
cd security
./step2_add_api_key_auth.sh
```
Adds:
- Lambda authorizer function
- API key generation
- Route protection
- Authorization testing

**Step 3: Restrict CORS**
```bash
cd security
./step3_restrict_cors.sh
```
Updates:
- Lambda code with CORS restrictions
- Rebuilds and redeploys Docker image
- Sets ALLOWED_ORIGIN environment variable

---

## 🔄 Common Workflows

### Update API Code
```bash
./step3_build_docker_image.sh
./step4_push_to_ecr.sh
./step7_create_lambda_function.sh
./step9_test_deployment.sh
```

### Add Security to Existing API
```bash
cd security
./deploy_security.sh
```

### Update API Key
```bash
# Generate new key
NEW_KEY=$(openssl rand -hex 32)

# Store it in AWS Secrets Manager (the authorizer reads the secret; its cache refreshes within 5 minutes)
aws secretsmanager put-secret-value \
  --secret-id facetohealth/api-key \
  --secret-string "$NEW_KEY" \
  --region us-east-1

# Save new key
echo $NEW_KEY > ../API_KEY.txt
```

### View Monitoring
```bash
# View alarms
aws cloudwatch describe-alarms --alarm-name-prefix facetohealth --region us-east-1

# View logs
aws logs tail /aws/lambda/facetohealth-api --follow --region us-east-1

# View CloudTrail
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=ResourceName,AttributeValue=facetohealth-api \
  --region us-east-1
```

---

## 🎯 Deployment Scenarios

### Scenario 1: Brand New Deployment
```bash
# 1. Initial deployment
./deploy_all.sh

# 2. Add security
cd security
./deploy_security.sh
```

### Scenario 2: Already Deployed, Need Security
```bash
cd security
./deploy_security.sh
```

### Scenario 3: Code Update Only
```bash
./step3_build_docker_image.sh
./step4_push_to_ecr.sh
./step7_create_lambda_function.sh
```

### Scenario 4: Security Update Only
```bash
cd security
# Run individual steps as needed
./step1_add_monitoring.sh
./step2_add_api_key_auth.sh
./step3_restrict_cors.sh
```

---

## 📊 Script Dependencies

### Initial Deployment Dependencies
```
step1 (prerequisites)
  ↓
step2 (ECR) → step3 (build) → step4 (push)
  ↓
step5 (S3)
  ↓
step6 (IAM)
  ↓
step7 (Lambda) ← requires: ECR image, S3, IAM role
  ↓
step8 (API Gateway) ← requires: Lambda
  ↓
step9 (test) ← requires: API Gateway
  ↓
step10 (CloudTrail)
```

### Security Dependencies
```
step1 (monitoring) ← requires: API Gateway, Lambda
  ↓
step2 (API key) ← requires: API Gateway
  ↓
step3 (CORS) ← requires: Lambda, ECR
```

---

## 🔧 Configuration

### Environment Variables
All scripts support these environment variables:

```bash
export FUNCTION_NAME="facetohealth-api"
export REPOSITORY_NAME="facetohealth-api"
export API_NAME="facetohealth-api"
export S3_BUCKET="facetohealth-storage-$(whoami)"
export AWS_REGION="us-east-1"
export ROLE_NAME="facetohealth-api-role"
```

### Custom Configuration
```bash
# Use custom names
export FUNCTION_NAME="my-custom-api"
export S3_BUCKET="my-custom-bucket"

# Run deployment
./deploy_all.sh
```

---

## 🐛 Troubleshooting

### Script Fails at Step X
```bash
# Fix the issue, then resume from that step
./stepX_*.sh
```

### AWS Credentials Expired
```bash
aws configure
# Or refresh SSO
aws sso login
```

### Docker Not Running
```bash
# macOS
open -a Docker

# Linux
sudo systemctl start docker
```

### Permission Denied
```bash
chmod +x *.sh
chmod +x security/*.sh
```

---

## 📝 Output Files

### Generated by Initial Deployment
- None (all resources in AWS)

### Generated by Security Deployment
- `../API_KEY.txt` - Your API key (keep secure!)
- `../SECURITY_IMPLEMENTATION_COMPLETE.md` - Implementation details
- `../API_QUICK_REFERENCE.md` - Quick reference guide

---

## 🔒 Security Notes

### API Key Storage
- The API key is stored in AWS Secrets Manager (`facetohealth/api-key`); the authorizer reads it at run time
- A local copy is saved in `API_KEY.txt`, which is git-ignored
- For production, replace API keys with a JWT (Amazon Cognito) or IAM authorizer

### CORS Configuration
- Default: `*` (all origins)
- Production: Restrict to your domain
- Update: Run `step3_restrict_cors.sh`

### Rate Limiting
- Default: 10 requests/second, burst 20
- Adjust in API Gateway console if needed

---

## 📚 Documentation

### Main Documentation
- `../README.md` - Project overview
- `../deployment/README.md` - Deployment guide
- `../deployment/ARCHITECTURE.md` - Architecture diagrams
- `../deployment/API_INTEGRATION_GUIDE.md` - REST API reference

### Security Documentation
- `../SECURITY.md` - Security guidance

---

## 🎓 Best Practices

1. **Always run step1** to verify prerequisites
2. **Test after each major step** (steps 7, 8, 9)
3. **Save your API key** immediately after generation
4. **Monitor CloudWatch alarms** regularly
5. **Review CloudTrail logs** for suspicious activity
6. **Update CORS** when you have a production domain
7. **Rotate API keys** periodically (monthly/quarterly)

---

## 🆘 Support

### Quick Help
```bash
# View script help
./script_name.sh --help

# Check AWS resources
aws lambda list-functions --region us-east-1
aws apigatewayv2 get-apis --region us-east-1
aws s3 ls
```

### Common Issues
See the **Common Issues & Solutions** section in the main `README.md` for detailed solutions.

---

**Last Updated**: January 8, 2026  
**Version**: 2.0 (Reorganized)

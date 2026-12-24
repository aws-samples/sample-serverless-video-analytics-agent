# Deployment Guide - For Local Testing Only

## ⚠️ IMPORTANT: Non-Production Use Only

**This deployment guide is for LOCAL TESTING and LEARNING purposes only.**

This sample is **NOT production-approved** and should **NOT** be deployed in:
- Production environments
- Networked environments accessible beyond localhost
- Any environment processing real patient data or PHI
- Clinical or healthcare settings

**Purpose:** Educational demonstration of AWS serverless deployment patterns.

**For Production:** This sample requires extensive security hardening, legal review, and compliance validation before any production use. See [SECURITY.md](../SECURITY.md) for details.

---

## 🚀 Quick Deployment (For Local Testing)

### From Git Clone to Secured API

```bash
# 1. Clone repository
git clone https://github.com/aws-samples/sample-serverless-video-analytics-agent.git
cd sample-serverless-video-analytics-agent

# 2. Ensure Docker is running
open -a Docker  # macOS (or start Docker Desktop manually)

# 3. Configure AWS credentials
aws configure  # Enter: Access Key ID, Secret Key, region (us-east-1), output (json)

# 4. Initial deployment
cd deployment_scripts
./deploy_all.sh

# 5. Add security (API key, rate limiting, monitoring)
cd security
./deploy_security.sh

# 6. Save API key
cat ../../API_KEY.txt  # SAVE THIS KEY!

# 7. Test API with authentication
curl -H "x-api-key: $(cat ../../API_KEY.txt)" \
  https://tq4p861k5j.execute-api.us-east-1.amazonaws.com/api/v1/health

# 8. Run full test suite
cd ../../deployment
python3 test_api.py
```

**Time**: 25-35 minutes (15 min initial + 15 min security)  
**Cost**: ~$2-3/month  
**Security Score**: 8.5/10

---

## 📋 Prerequisites Checklist

- ✅ Docker installed and running
- ✅ AWS CLI installed (`brew install awscli`)
- ✅ AWS account with admin permissions
- ✅ Python 3 installed
- ✅ Internet connection

---

## 🎯 Step-by-Step Deployment

### 1. Clone Repository
```bash
git clone https://github.com/aws-samples/sample-serverless-video-analytics-agent.git
cd sample-serverless-video-analytics-agent
```

### 2. Start Docker
```bash
# macOS
open -a Docker

# Linux
sudo systemctl start docker

# Windows
# Start Docker Desktop from Start Menu
```

### 3. Configure AWS
```bash
aws configure
# AWS Access Key ID: [your-key]
# AWS Secret Access Key: [your-secret]
# Default region name: us-east-1
# Default output format: json
```

**Verify**:
```bash
aws sts get-caller-identity
```

### 4. Deploy
```bash
cd deployment_scripts
chmod +x *.sh
./deploy_all.sh
```

**What happens**:
- ✅ Verifies prerequisites
- ✅ Creates ECR repository
- ✅ Builds Docker image (~2-3 min)
- ✅ Pushes to ECR (~1-2 min)
- ✅ Creates S3 bucket
- ✅ Creates IAM role
- ✅ Deploys Lambda function
- ✅ Configures API Gateway
- ✅ Tests deployment
- ✅ Creates CloudTrail

### 5. Get API Endpoint
```bash
# From deployment output, copy the API endpoint
# Example: https://abc123.execute-api.us-east-1.amazonaws.com
```

### 6. Test Health Endpoint
```bash
curl https://{your-api-id}.execute-api.us-east-1.amazonaws.com/api/v1/health
```

**Expected**:
```json
{
  "status": "healthy",
  "service": "FaceToHealth API",
  "version": "1.1.0",
  "environment": "AWS Lambda"
}
```

### 7. Test Info Endpoint
```bash
curl https://{your-api-id}.execute-api.us-east-1.amazonaws.com/api/v1/info
```

### 8. Run Automated Tests
```bash
cd ../deployment
python3 test_api.py
```

**Expected**:
```
✓ Health Check - PASSED
✓ API Info - PASSED
✓ Invalid Endpoint (404) - PASSED
✓ Video Analysis - PASSED

Results: 4 passed, 0 failed
```

### 9. Test Video Upload
```bash
./test_upload_video.sh ../data/test-video.mp4
```

### 10. Update UI Configuration
```python
# In facetohealth-ui/config.py
API_BASE_URL = 'https://{your-api-id}.execute-api.us-east-1.amazonaws.com/api/v1'
```

---

## 📦 What Gets Deployed

### AWS Resources Created
1. **ECR Repository** - `facetohealth-api` (container registry)
2. **Docker Image** - ~1.2 GB Lambda container
3. **S3 Bucket** - `facetohealth-storage-{username}` (private)
4. **IAM Role** - `facetohealth-api-role` (Lambda permissions)
5. **Lambda Function** - `facetohealth-api` (3 GB, 5 min timeout)
6. **API Gateway** - HTTP API with Lambda integration
7. **CloudTrail** - `facetohealth-api-trail` (audit logging)

### Security Resources (After security setup)
8. **Lambda Authorizer** - `facetohealth-authorizer` (API key validation)
9. **Rate Limiting** - 10 req/sec, burst 20
10. **CloudWatch Alarms** - 4 alarms (cost, invocations, errors, 4XX)
11. **API Key** - Stored in `API_KEY.txt` (keep secure!)

### Monitoring
- **CloudWatch Logs** - `/aws/lambda/facetohealth-api`
- **CloudTrail Logs** - `/aws/cloudtrail/facetohealth-api-trail`
- **CloudTrail S3** - `facetohealth-api-cloudtrail-logs-{account-id}`
- **CloudWatch Alarms** - Cost, invocations, errors, 4XX monitoring

---

## 🧪 Testing Commands

### Health Check
```bash
# With API key (required after security setup)
curl -H "x-api-key: $(cat API_KEY.txt)" \
  https://tq4p861k5j.execute-api.us-east-1.amazonaws.com/api/v1/health
```

### API Info
```bash
curl -H "x-api-key: $(cat API_KEY.txt)" \
  https://tq4p861k5j.execute-api.us-east-1.amazonaws.com/api/v1/info
```

### Video Analysis
```bash
curl -X POST \
  -H "x-api-key: $(cat API_KEY.txt)" \
  -F "video=@data/test-video.mp4" \
  https://tq4p861k5j.execute-api.us-east-1.amazonaws.com/api/v1/analyze
```

### Automated Test Suite
```bash
cd deployment
python3 test_api.py
```

### Quick Upload Test
```bash
cd deployment
./test_upload_video.sh ../data/test-video.mp4
```

---

## 🔍 Monitoring Commands

### View Lambda Logs
```bash
aws logs tail /aws/lambda/facetohealth-api --follow --region us-east-1
```

### View CloudTrail Logs
```bash
aws logs tail /aws/cloudtrail/facetohealth-api-trail --follow --region us-east-1
```

### Query CloudTrail Events
```bash
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=ResourceName,AttributeValue=facetohealth-api \
  --max-results 10 \
  --region us-east-1
```

### Check Lambda Status
```bash
aws lambda get-function --function-name facetohealth-api --region us-east-1
```

### Check API Gateway
```bash
aws apigatewayv2 get-apis --region us-east-1 --query "Items[?Name=='facetohealth-api-api']"
```

---

## 🔄 Update Deployment

### Single-Click Update (Recommended)
```bash
./update_deployment.sh
```
**Time**: 3-5 minutes  
**What it does**: Build, push, update Lambda, run tests

### Manual Update Steps
```bash
cd deployment_scripts
./step3_build_docker_image.sh
./step4_push_to_ecr.sh
./step7_create_lambda_function.sh
./step9_test_deployment.sh
```

### Full Redeployment
```bash
cd deployment_scripts
./deploy_all.sh
```

---

## 🐛 Troubleshooting

### Docker Not Running
```bash
# macOS
open -a Docker
# Wait for Docker to start (whale icon in menu bar)
```

### AWS Not Configured
```bash
aws configure
# Enter your credentials
```

### Permission Denied
```bash
chmod +x deployment_scripts/*.sh
```

### API Returns 404
```bash
cd deployment_scripts
./step8_create_api_gateway.sh
./step9_test_deployment.sh
```

### View Errors
```bash
aws logs tail /aws/lambda/facetohealth-api --since 1h --region us-east-1
```

---

## 💰 Cost Estimate

For 1000 requests/month:

| Service | Monthly Cost |
|---------|--------------|
| Lambda | $0.50 |
| API Gateway | $0.001 |
| S3 | $0.10 |
| ECR | $0.12 |
| CloudWatch Logs | $0.50 |
| CloudTrail | $1.00 |
| **Total** | **$2-3** |

---

## 🗑️ Cleanup (Delete Everything)

```bash
# Delete Lambda
aws lambda delete-function --function-name facetohealth-api --region us-east-1

# Delete API Gateway
API_ID=$(aws apigatewayv2 get-apis --query "Items[?Name=='facetohealth-api-api'].ApiId" --output text)
aws apigatewayv2 delete-api --api-id $API_ID --region us-east-1

# Delete S3 bucket (WARNING: Deletes all data)
aws s3 rb s3://facetohealth-storage-$(whoami) --force

# Delete ECR repository (WARNING: Deletes all images)
aws ecr delete-repository --repository-name facetohealth-api --region us-east-1 --force

# Delete IAM role
aws iam delete-role-policy --role-name facetohealth-api-role --policy-name S3Access
aws iam detach-role-policy --role-name facetohealth-api-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
aws iam delete-role --role-name facetohealth-api-role

# Delete CloudTrail
aws cloudtrail stop-logging --name facetohealth-api-trail --region us-east-1
aws cloudtrail delete-trail --name facetohealth-api-trail --region us-east-1
aws s3 rb s3://facetohealth-api-cloudtrail-logs-$(aws sts get-caller-identity --query Account --output text) --force
aws logs delete-log-group --log-group-name /aws/cloudtrail/facetohealth-api-trail --region us-east-1
aws iam delete-role-policy --role-name facetohealth-api-trail-cloudwatch-role --policy-name CloudTrailCloudWatchLogsPolicy
aws iam delete-role --role-name facetohealth-api-trail-cloudwatch-role
```

---

## 📁 Folder Structure

```
facetohealth-api/
├── src/                     # Core application code
│   ├── api.py               # Flask API server
│   ├── config.py            # Configuration
│   ├── video_processor.py   # Video processing
│   ├── face_detector.py     # Face detection
│   ├── vitals_analytics.py  # Health metrics
│   └── report_generator.py  # Report generation
│
├── util/                    # Utility scripts
│   ├── setup.sh             # Environment setup
│   ├── run_api.sh           # Run local API
│   ├── test_api.py          # Local test suite
│   └── validate_paths.py    # Path validation
│
├── deployment/              # AWS deployment files
│   ├── lambda_handler.py    # Lambda entry point
│   ├── Dockerfile           # Container definition
│   ├── simple_authorizer.py # API key authorizer
│   ├── requirements.txt     # Dependencies
│   ├── test_api.py          # AWS test suite
│   └── *.md                 # Documentation
│
├── deployment_scripts/      # Automated deployment
│   ├── deploy_all.sh        # Initial deployment
│   ├── step1-10.sh          # Individual steps
│   └── security/            # Security scripts
│       ├── deploy_security.sh
│       ├── step1_add_monitoring.sh
│       ├── step2_add_api_key_auth.sh
│       └── step3_restrict_cors.sh
│
├── docs/                    # Documentation
│   ├── SECURITY_ANALYSIS.md
│   ├── API_QUICK_REFERENCE.md
│   └── *.md
│
├── update_deployment.sh     # Single-click update
└── API_KEY.txt              # API key (keep secure!)
```

---

## 📚 Documentation

### In This Folder
- **[API_INTEGRATION_GUIDE.md](API_INTEGRATION_GUIDE.md)** - Complete API docs for UI engineers
- **[COMPLETE_DEPLOYMENT_STEPS.md](COMPLETE_DEPLOYMENT_STEPS.md)** - Detailed deployment history
- **[ARCHITECTURE.md](ARCHITECTURE.md)** - System architecture diagrams

### In deployment_scripts/
- **[README.md](../deployment_scripts/README.md)** - Deployment scripts overview
- **[QUICKSTART.md](../deployment_scripts/QUICKSTART.md)** - 3-step quick start
- **[DEPLOYMENT_GUIDE.md](../deployment_scripts/DEPLOYMENT_GUIDE.md)** - Complete walkthrough
- **[ARCHITECTURE.md](../deployment_scripts/ARCHITECTURE.md)** - Architecture diagrams
- **[INDEX.md](../deployment_scripts/INDEX.md)** - File navigation
- **[SUMMARY.md](../deployment_scripts/SUMMARY.md)** - Package summary

---

## 🎯 Quick Reference

### Deploy
```bash
# Initial deployment
cd deployment_scripts && ./deploy_all.sh

# Add security
cd security && ./deploy_security.sh
```

### Update
```bash
# Single-click update
./update_deployment.sh
```

### Test
```bash
# With API key
curl -H "x-api-key: $(cat API_KEY.txt)" \
  https://tq4p861k5j.execute-api.us-east-1.amazonaws.com/api/v1/health

# Full test suite
cd deployment && python3 test_api.py
```

### Monitor
```bash
aws logs tail /aws/lambda/facetohealth-api --follow
```

### Cleanup
```bash
# See cleanup section above
```

---

## ✅ Success Checklist

After deployment, verify:

- [ ] Initial deployment completed (`./deployment_scripts/deploy_all.sh`)
- [ ] Security setup completed (`./deployment_scripts/security/deploy_security.sh`)
- [ ] API key saved from `API_KEY.txt`
- [ ] `curl -H "x-api-key: KEY" {api-endpoint}/api/v1/health` returns `{"status": "healthy"}`
- [ ] `python3 deployment/test_api.py` shows 4/4 tests passed
- [ ] CloudWatch alarms created (4 alarms)
- [ ] Rate limiting active (10 req/sec)
- [ ] CloudWatch logs show invocations
- [ ] CloudTrail is logging events

---

## 🆘 Support

### View Logs
```bash
aws logs tail /aws/lambda/facetohealth-api --follow --region us-east-1
```

### Check Status
```bash
aws lambda get-function --function-name facetohealth-api --region us-east-1
```

### Get Help
1. Check **Common Issues & Solutions** in main `README.md`
2. Review CloudWatch logs
3. Check [deployment_scripts/](../deployment_scripts/) documentation

---

**Version**: 2.0  
**Last Updated**: January 8, 2026  
**Status**: ⚠️ Sample Code - Local Testing Only (NOT Production-Approved)  
**Deployment Time**: 25-35 minutes (initial + security)  
**Monthly Cost**: $2-3 (1000 requests) - for testing/learning purposes only  
**Security Level**: Demonstration only - requires hardening for any real use

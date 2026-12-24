# Security Scripts

## 🔒 Overview

These scripts add security features to your FaceToHealth API after initial deployment.

**Run these AFTER completing the initial deployment (steps 1-10).**

---

## 🚀 Quick Start

### Run All Security Steps
```bash
./deploy_security.sh
```

This will:
1. Add rate limiting & monitoring (5 min)
2. Add API key authentication (10 min)
3. Optionally restrict CORS (5 min)

**Total Time**: 15-20 minutes

---

## 📋 Individual Steps

### Step 1: Add Monitoring & Rate Limiting
```bash
./step1_add_monitoring.sh
```

**What it does:**
- Adds rate limiting (10 req/sec, burst 20)
- Creates cost alert ($50 threshold)
- Creates 4 CloudWatch alarms:
  - High invocations (>100 in 5 min)
  - Errors (>5 in 5 min)
  - 4XX errors (>10 in 5 min)
  - Cost alert (>$50)
- Creates SNS topic for notifications
- Prompts for email to receive alerts

**Time**: ~5 minutes

**Result**: API has rate limiting and monitoring

---

### Step 2: Add API Key Authentication
```bash
./step2_add_api_key_auth.sh
```

**What it does:**
- Generates secure API key (64 characters)
- Creates Lambda authorizer function
- Creates IAM role for authorizer
- Creates API Gateway authorizer
- Updates all routes to require authorization
- Tests authorization
- Saves API key to `../../API_KEY.txt`

**Time**: ~10 minutes

**Result**: API requires API key for all requests

**⚠️ IMPORTANT**: Save the generated API key!

---

### Step 3: Restrict CORS
```bash
./step3_restrict_cors.sh
```

**What it does:**
- Prompts for allowed origin domain
- Updates Lambda code with CORS restriction
- Rebuilds Docker image
- Pushes to ECR
- Updates Lambda function
- Sets ALLOWED_ORIGIN environment variable

**Time**: ~5 minutes

**Result**: API only accepts requests from specified origin

**Note**: This requires Docker to be running

---

## 🎯 Usage Scenarios

### Scenario 1: Full Security Setup
```bash
# Run all steps
./deploy_security.sh
```

### Scenario 2: Just Monitoring
```bash
# Only add monitoring, skip authentication
./step1_add_monitoring.sh
```

### Scenario 3: Add Authentication Later
```bash
# Already ran step1, now add authentication
./step2_add_api_key_auth.sh
```

### Scenario 4: Update CORS After Deployment
```bash
# Change CORS settings
./step3_restrict_cors.sh
```

---

## 🔑 API Key Management

### View Current API Key
```bash
cat ../../API_KEY.txt
```

### Generate New API Key
```bash
# Generate new key
NEW_KEY=$(openssl rand -hex 32)
echo $NEW_KEY

# Store it in AWS Secrets Manager (the authorizer reads the secret; its cache refreshes within 5 minutes)
aws secretsmanager put-secret-value \
  --secret-id facetohealth/api-key \
  --secret-string "$NEW_KEY" \
  --region us-east-1

# Save new key
echo $NEW_KEY > ../../API_KEY.txt
```

### Test API Key
```bash
API_KEY=$(cat ../../API_KEY.txt)
API_ENDPOINT="https://<api-id>.execute-api.<region>.amazonaws.com"

# Should succeed
curl -H "x-api-key: $API_KEY" "$API_ENDPOINT/api/v1/health"

# Should fail
curl "$API_ENDPOINT/api/v1/health"
```

---

## 📊 Monitoring

### View CloudWatch Alarms
```bash
aws cloudwatch describe-alarms \
  --alarm-name-prefix facetohealth \
  --region us-east-1
```

### View Lambda Logs
```bash
# Main API logs
aws logs tail /aws/lambda/facetohealth-api --follow --region us-east-1

# Authorizer logs
aws logs tail /aws/lambda/facetohealth-authorizer --follow --region us-east-1
```

### Check Alarm Status
```bash
aws cloudwatch describe-alarms \
  --alarm-names facetohealth-cost-alert \
  --query 'MetricAlarms[0].StateValue' \
  --output text
```

---

## 🔧 Configuration

### Environment Variables
```bash
export FUNCTION_NAME="facetohealth-api"
export API_NAME="facetohealth-api"
export AUTHORIZER_NAME="facetohealth-authorizer"
export AWS_REGION="us-east-1"
```

### Custom Configuration
```bash
# Use custom names
export FUNCTION_NAME="my-api"
export AUTHORIZER_NAME="my-authorizer"

# Run scripts
./step2_add_api_key_auth.sh
```

---

## 🛡️ Security Features

### After Running All Steps

| Feature | Status | Details |
|---------|--------|---------|
| **Authentication** | ✅ Enabled | API key required |
| **Authorization** | ✅ Enabled | Lambda authorizer |
| **Rate Limiting** | ✅ Enabled | 10 req/sec |
| **Cost Protection** | ✅ Enabled | $50 alert |
| **Error Monitoring** | ✅ Enabled | 4 alarms |
| **CORS** | ⚠️ Optional | Configurable |

---

## 🐛 Troubleshooting

### API Key Not Working
```bash
# Check authorizer logs
aws logs tail /aws/lambda/facetohealth-authorizer --region us-east-1

# Verify API key in environment
aws lambda get-function-configuration \
  --function-name facetohealth-authorizer \
  --query 'Environment.Variables.API_KEY' \
  --output text
```

### Rate Limiting Too Strict
```bash
# Update throttling settings
aws apigatewayv2 update-stage \
  --api-id <api-id> \
  --stage-name '$default' \
  --route-settings '$default={ThrottlingBurstLimit=50,ThrottlingRateLimit=25}' \
  --region us-east-1
```

### CORS Issues
```bash
# Check current CORS setting
aws lambda get-function-configuration \
  --function-name facetohealth-api \
  --query 'Environment.Variables.ALLOWED_ORIGIN' \
  --output text

# Update CORS
aws lambda update-function-configuration \
  --function-name facetohealth-api \
  --environment "Variables={S3_BUCKET=facetohealth-storage-{YOUR_USERNAME},ALLOWED_ORIGIN=*}" \
  --region us-east-1
```

### Alarms Not Triggering
```bash
# Check alarm configuration
aws cloudwatch describe-alarms \
  --alarm-names facetohealth-cost-alert \
  --region us-east-1

# Check SNS subscription
aws sns list-subscriptions-by-topic \
  --topic-arn arn:aws:sns:us-east-1:{YOUR_ACCOUNT_ID}:facetohealth-security-alerts \
  --region us-east-1
```

---

## 📝 Output Files

### Generated Files
- `../../API_KEY.txt` - Your API key (keep secure!)
- `../../SECURITY_IMPLEMENTATION_COMPLETE.md` - Implementation details
- `../../API_QUICK_REFERENCE.md` - Quick reference

### Temporary Files (Cleaned Up)
- `trust-policy-authorizer.json` - IAM trust policy
- `authorizer.py` - Authorizer code
- `authorizer.zip` - Authorizer package

---

## 🔄 Rollback

### Remove API Key Authentication
```bash
# Delete authorizer
aws apigatewayv2 delete-authorizer \
  --api-id <api-id> \
  --authorizer-id gaviui \
  --region us-east-1

# Delete Lambda function
aws lambda delete-function \
  --function-name facetohealth-authorizer \
  --region us-east-1

# Delete IAM role
aws iam delete-role \
  --role-name facetohealth-authorizer-role
```

### Remove Rate Limiting
```bash
aws apigatewayv2 update-stage \
  --api-id <api-id> \
  --stage-name '$default' \
  --route-settings '$default={}' \
  --region us-east-1
```

### Remove Alarms
```bash
aws cloudwatch delete-alarms \
  --alarm-names facetohealth-cost-alert \
    facetohealth-high-invocations \
    facetohealth-errors \
    facetohealth-api-4xx-errors \
  --region us-east-1
```

---

## 📚 Documentation

- `../../SECURITY_ANALYSIS.md` - Security audit report
- `../../SECURITY_IMPLEMENTATION_COMPLETE.md` - Implementation details
- `../../API_QUICK_REFERENCE.md` - Quick commands
- `../README.md` - Main deployment scripts guide

---

## 🎓 Best Practices

1. **Always save the API key** immediately after generation
2. **Test authentication** before updating UI
3. **Monitor alarms** regularly
4. **Rotate API keys** periodically (monthly/quarterly)
5. **Restrict CORS** when you have a production domain
6. **Review CloudTrail logs** for suspicious activity
7. **Set up email notifications** for alarms

---

## 🆘 Support

### Quick Commands
```bash
# Test API
curl -H "x-api-key: $(cat ../../API_KEY.txt)" \
  https://<api-id>.execute-api.<region>.amazonaws.com/api/v1/health

# View logs
aws logs tail /aws/lambda/facetohealth-api --follow --region us-east-1

# Check alarms
aws cloudwatch describe-alarms --alarm-name-prefix facetohealth --region us-east-1
```

### Get Help
- See **Common Issues & Solutions** in main `README.md` for detailed solutions
- Check CloudWatch logs for errors
- Review `../../docs/SECURITY_ANALYSIS.md` for security recommendations

---

**Last Updated**: January 8, 2026  
**Version**: 1.0

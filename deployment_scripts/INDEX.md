# Deployment Scripts - Quick Index

## 📁 File Organization

```
deployment_scripts/
├── 📖 README.md                       ← Start here for detailed guide
├── 📖 INDEX.md                        ← This file (quick reference)
│
├── 🚀 Initial Deployment
│   ├── deploy_all.sh                  ← Run this for complete initial setup
│   ├── step1_verify_prerequisites.sh
│   ├── step2_create_ecr_repository.sh
│   ├── step3_build_docker_image.sh
│   ├── step4_push_to_ecr.sh
│   ├── step5_create_s3_bucket.sh
│   ├── step6_create_iam_role.sh
│   ├── step7_create_lambda_function.sh
│   ├── step8_create_api_gateway.sh
│   ├── step9_test_deployment.sh
│   └── step10_create_cloudtrail.sh
│
└── 🔒 security/
    ├── 📖 README.md                   ← Security scripts guide
    ├── deploy_security.sh             ← Run this for complete security setup
    ├── step1_add_monitoring.sh
    ├── step2_add_api_key_auth.sh
    └── step3_restrict_cors.sh
```

---

## ⚡ Quick Commands

### First Time Setup (New API)
```bash
./deploy_all.sh
```

### Add Security (After Initial Setup)
```bash
cd security
./deploy_security.sh
```

### Update Code Only
```bash
./step3_build_docker_image.sh
./step4_push_to_ecr.sh
./step7_create_lambda_function.sh
```

---

## 📊 Script Summary

| Script | Purpose | Time | Prerequisites |
|--------|---------|------|---------------|
| **Initial Deployment** |
| `deploy_all.sh` | Complete initial setup | 10-15 min | Docker, AWS CLI |
| `step1_verify_prerequisites.sh` | Check requirements | 1 min | None |
| `step2_create_ecr_repository.sh` | Create container registry | 1 min | AWS credentials |
| `step3_build_docker_image.sh` | Build Lambda container | 2-3 min | Docker running |
| `step4_push_to_ecr.sh` | Upload to ECR | 1-2 min | ECR repository |
| `step5_create_s3_bucket.sh` | Create storage | 1 min | AWS credentials |
| `step6_create_iam_role.sh` | Create permissions | 1 min | AWS credentials |
| `step7_create_lambda_function.sh` | Deploy function | 2 min | ECR image, IAM role |
| `step8_create_api_gateway.sh` | Create API | 1 min | Lambda function |
| `step9_test_deployment.sh` | Test API | 1 min | API Gateway |
| `step10_create_cloudtrail.sh` | Enable logging | 2 min | AWS credentials |
| **Security** |
| `security/deploy_security.sh` | Complete security setup | 15-20 min | Deployed API |
| `security/step1_add_monitoring.sh` | Add monitoring | 5 min | API Gateway |
| `security/step2_add_api_key_auth.sh` | Add authentication | 10 min | API Gateway |
| `security/step3_restrict_cors.sh` | Restrict CORS | 5 min | Docker, ECR |

---

## 🎯 Common Workflows

### Workflow 1: Brand New Deployment
```bash
# 1. Initial deployment
./deploy_all.sh

# 2. Add security
cd security
./deploy_security.sh
```

### Workflow 2: Code Update
```bash
./step3_build_docker_image.sh
./step4_push_to_ecr.sh
./step7_create_lambda_function.sh
./step9_test_deployment.sh
```

### Workflow 3: Security Only
```bash
cd security
./deploy_security.sh
```

### Workflow 4: Individual Steps
```bash
# Run any step individually
./step7_create_lambda_function.sh
```

---

## 📖 Documentation Map

| Document | Purpose |
|----------|---------|
| `README.md` | Comprehensive guide to all scripts |
| `INDEX.md` | This file - quick reference |
| `security/README.md` | Security scripts detailed guide |
| `../README.md` | Main project README |
| `../deployment/README.md` | Deployment overview |
| `../deployment/ARCHITECTURE.md` | Architecture diagrams |
| `../deployment/COMPLETE_DEPLOYMENT_STEPS.md` | Detailed deployment history |
| `../SECURITY_ANALYSIS.md` | Security audit report |
| `../SECURITY_IMPLEMENTATION_COMPLETE.md` | Security implementation details |
| `../API_QUICK_REFERENCE.md` | API usage quick reference |

---

## 🔍 Find What You Need

### I want to...

**Deploy for the first time**
→ Run `./deploy_all.sh`

**Secure my API**
→ Run `cd security && ./deploy_security.sh`

**Update my code**
→ Run steps 3, 4, 7

**Add monitoring only**
→ Run `security/step1_add_monitoring.sh`

**Add API key only**
→ Run `security/step2_add_api_key_auth.sh`

**Change CORS settings**
→ Run `security/step3_restrict_cors.sh`

**Test my deployment**
→ Run `./step9_test_deployment.sh`

**View logs**
→ `aws logs tail /aws/lambda/facetohealth-api --follow`

**Check alarms**
→ `aws cloudwatch describe-alarms --alarm-name-prefix facetohealth`

**Get my API key**
→ `cat ../API_KEY.txt`

---

## 🆘 Troubleshooting

### Script fails?
1. Check **Common Issues & Solutions** in main `README.md`
2. View logs: `aws logs tail /aws/lambda/facetohealth-api`
3. Verify AWS credentials: `aws sts get-caller-identity`

### Need help?
1. Read `README.md` for detailed information
2. Check `security/README.md` for security-specific help
3. Review CloudWatch logs for errors

---

## 📞 Quick Links

- **Main README**: `README.md`
- **Security README**: `security/README.md`
- **API Reference**: `../docs/API_QUICK_REFERENCE.md`
- **Security Report**: `../docs/SECURITY_IMPLEMENTATION_COMPLETE.md`

---

**Last Updated**: January 8, 2026

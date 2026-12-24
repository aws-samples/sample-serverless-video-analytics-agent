# Security Policy

## ⚠️ CRITICAL: Non-Production Use Only

**This is a demonstration sample and is NOT approved for production deployment.**

This project is intended for:
- ✅ Educational purposes and learning AWS patterns
- ✅ Local development and testing
- ✅ Proof-of-concept demonstrations
- ❌ **NOT for production use**
- ❌ **NOT for processing real patient data or PHI**
- ❌ **NOT for clinical or diagnostic purposes**

## 🔬 Biometric Data & Health Information Handling

### Data Processing Scope
This sample processes facial video to estimate wellness metrics (heart rate, respiratory rate). This involves:
- **Biometric data:** Facial video frames
- **Derived metrics:** Heart rate, HRV, respiratory rate estimates
- **Health indicators:** Wellness scores (NOT medical diagnoses)

### Critical Limitations
- ❌ **Not HIPAA-compliant** - Do not use with PHI (Protected Health Information)
- ❌ **Not FDA-approved** - Not a medical device
- ❌ **Not clinically validated** - Wellness estimates only, not diagnostic
- ❌ **Not for patient care** - Educational demonstration only

### Data Handling Requirements
If you choose to use this sample (for local testing only):

1. **No Real Patient Data**
   - Use only synthetic or anonymized test data
   - Never upload videos of actual patients
   - Do not process PHI under any circumstances

2. **Local Processing Only**
   - Keep all data on your local machine (localhost binding)
   - Do not transmit biometric data over networks
   - Delete test data immediately after use

3. **Data Retention**
   - Videos: Delete immediately after processing
   - Reports: Local storage only, delete regularly
   - No long-term retention of biometric data

4. **Privacy by Default**
   ```python
   # Default configuration (do not change)
   STORE_VIDEO_FRAMES = False
   STORE_FACE_DATA = False
   ```

## 🔒 Security Requirements Before Any Use

### Mandatory Security Hardening (if deploying even for local testing)

1. **Disable Flask Debug Mode** ✅ FIXED
   - Debug mode MUST be disabled (allows arbitrary code execution)
   - Bind to localhost only (127.0.0.1, not 0.0.0.0)
   
2. **Add Authentication**
   - No endpoints are currently authenticated
   - Add API key or OAuth before any networked deployment
   - Implement rate limiting

3. **Input Validation**
   - Validate all user inputs
   - Use secure_filename() for file uploads (already implemented)
   - Add timeout to all HTTP requests

4. **Dependency Management**
   - Pin exact versions (use == not >=)
   - Scan regularly for CVEs: `pip-audit -r requirements.txt`
   - Keep dependencies updated

5. **Network Security**
   - Bind to 127.0.0.1 for local use only
   - Use reverse proxy with explicit binding for any networked deployment
   - Never expose directly to internet

## 🚫 Known Security Limitations (local Flask app)

The local development server (`src/api.py`, `util/run_api.sh`) has these intentional limitations.
The AWS deployment adds API key authentication (key in AWS Secrets Manager), API Gateway
throttling, HTTPS, an encrypted TLS-only S3 bucket, and lifecycle expiry of videos and reports.

| Issue | Impact | Status |
|-------|--------|--------|
| **No authentication** | Anyone can access endpoints | By design (localhost only) |
| **No authorization** | No user/role management | By design (demo) |
| **Binds to localhost** | Not network-accessible | By design (security) |
| **No rate limiting** | Potential DoS | Add before networked use |
| **No encryption** | Data in transit not encrypted | Use HTTPS in any deployment |
| **Unpinned dependencies** | Supply chain risk | Pin versions before use |
| **innerHTML rendering** | Potential XSS if extended | Document limitation |

## 🔍 Security Debt (Document & Address Within 90 Days if Deployed)

### D1: innerHTML Rendering (ui/static/js/app.js:761)
**Issue:** Using innerHTML could allow XSS if user-controlled fields are added

**Recommendation:** Build DOM with `createElement` + `textContent`, or sanitize inputs

**Mitigation:** Currently all content is system-generated, not user-controlled

### D2: Binds to 0.0.0.0 ✅ FIXED
**Issue:** Binding to all interfaces exposes to network

**Fix Applied:** Changed to bind 127.0.0.1 (localhost only)

### D3: Requests Without Timeout ✅ FIXED

**Issue:** HTTP requests could hang indefinitely

**Fix Applied:** All `requests.*` calls pass `timeout=`

**Example:**
```python
response = requests.get(url, timeout=30)
```

### D4: Unpinned Dependencies
**Issue:** Using `>=` allows automatic minor/patch updates that could introduce vulnerabilities

**Recommendation:** Pin exact versions with `==` or use `uv.lock` for reproducible builds

**Example:**
```
# Instead of:
flask>=3.0.0

# Use:
flask==3.0.3
```

### D5: No HIPAA/PHI Guidance ✅ ADDED
**Status:** Added comprehensive "Data Handling & Privacy" section above

### D6: .gitignore Misses data/reports ✅ FIXED
**Status:** Added proper patterns to prevent committing biometric data

### D7: No Auth on Endpoints
**Issue:** No authentication or authorization

**Recommendation:** Add API key authentication and rate limiting before any networked deployment

**Status:** The local app is localhost-only. The AWS deployment protects every route with a Lambda
authorizer that validates an API key stored in AWS Secrets Manager. For production, use a JWT
(for example Amazon Cognito) or IAM authorizer instead of API keys.

---

## 🐛 Reporting Security Issues

If you discover a potential security issue in this project, notify AWS Security through the
[vulnerability reporting page](https://aws.amazon.com/security/vulnerability-reporting/).
Do **not** create a public GitHub issue.
**Please include:**
- Description of the vulnerability
- Steps to reproduce
- Potential impact
- Suggested remediation (if any)

---

## ✅ What's Already Secure

This sample follows several security best practices:

- ✅ **No hardcoded secrets** - All secrets in environment variables or config files (not committed)
- ✅ **No eval/exec** - No unsafe code execution patterns
- ✅ **Secure filename handling** - Uses `secure_filename()` for uploads
- ✅ **File type validation** - Validates upload MIME types and extensions
- ✅ **File size limits** - Enforces maximum upload sizes
- ✅ **Privacy by default** - `STORE_VIDEO_FRAMES=False`, `STORE_FACE_DATA=False`
- ✅ **No dependency CVEs** - All dependencies scanned and clean
- ✅ **Inclusive language** - No offensive or exclusionary terms
- ✅ **SSRF protection** - Added filename validation for report downloads

---

## 📋 Security Checklist

Before using this sample (even locally):

### Pre-Deployment
- [ ] Flask debug mode disabled
- [ ] Binding to localhost only (127.0.0.1)
- [ ] All dependencies scanned for CVEs
- [ ] Test data only (no real patient data)
- [ ] Understand non-production limitations

### If Extending Beyond Localhost
- [ ] Add authentication (API key minimum)
- [ ] Add authorization and RBAC
- [ ] Implement rate limiting
- [ ] Add request timeouts
- [ ] Use HTTPS/TLS
- [ ] Add input sanitization
- [ ] Implement logging and monitoring
- [ ] Add CORS restrictions
- [ ] Review and harden all endpoints

### Data Handling
- [ ] Confirmed no PHI will be processed
- [ ] Confirmed no real patient data
- [ ] Data retention policy documented
- [ ] Data deletion procedures in place
- [ ] Privacy policy reviewed

### Legal & Compliance
- [ ] Confirmed wellness-only framing (not medical)
- [ ] No diagnostic or treatment claims
- [ ] Appropriate disclaimers in place
- [ ] Legal review completed (if applicable)
- [ ] No HIPAA/FDA requirements triggered

---

## 🔄 Security Update Process

### Dependency Scanning

Check for vulnerabilities regularly:

```bash
# Python dependencies
pip install pip-audit
pip-audit -r requirements.txt

# Check for outdated packages
pip list --outdated
```

### Update Schedule
- **Critical vulnerabilities:** Immediate
- **High severity:** Within 7 days
- **Medium/Low:** Within 30 days
- **Regular updates:** Monthly review

---

## 📚 Security Resources

### AWS Security Best Practices
- [AWS Well-Architected Security Pillar](https://docs.aws.amazon.com/wellarchitected/latest/security-pillar/)
- [AWS Security Best Practices](https://aws.amazon.com/architecture/security-identity-compliance/)

### Application Security
- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [Flask Security Best Practices](https://flask.palletsprojects.com/en/latest/security/)

### Privacy & Compliance
- [HIPAA on AWS](https://aws.amazon.com/compliance/hipaa-compliance/) (if applicable)
- [AWS Compliance Programs](https://aws.amazon.com/compliance/programs/)

---

## ⚖️ Regulatory & Legal Considerations

### NOT A MEDICAL DEVICE

This sample is **not intended, designed, or approved** for:
- Medical diagnosis
- Treatment decisions
- Clinical care
- Patient monitoring
- FDA-regulated use
- HIPAA-covered activities

### Wellness vs. Medical Claims

**Acceptable (Wellness):**
- "Estimates wellness metrics for educational purposes"
- "Demonstrates video analytics patterns"
- "Wellness score for learning"

**Unacceptable (Medical):**
- ❌ "Diagnoses medical conditions"
- ❌ "Detects disease"
- ❌ "For clinical use"
- ❌ "Monitors patient health"

### Legal Review Required For:
- Any production deployment
- Processing real user data
- Commercial use
- Healthcare-adjacent applications

---

**Last Updated:** January 2026  
**Version:** 2.0 (Post-PCSR Review)  
**Classification:** Non-Production Sample Code Only

**Remember:** This is a demonstration and learning tool. It is NOT approved for production use, especially not with real patient data or in clinical settings. Always obtain appropriate legal, medical, and security reviews before deploying healthcare-related applications.

### 1. Authentication & Authorization

**Current State (Demo):**
- Basic API key authentication via Lambda Authorizer
- Single shared API key
- No user management

**Production Recommendations:**
- ✅ Use **AWS Cognito** for user authentication and authorization
- ✅ Implement **IAM roles** with least-privilege policies
- ✅ Store API keys in **AWS Secrets Manager** (not environment variables)
- ✅ Rotate credentials regularly (30-90 days)
- ✅ Implement **multi-factor authentication (MFA)**
- ✅ Use **IAM Identity Center** for workforce access
- ✅ Consider **OAuth 2.0** or **OpenID Connect** for API access

### 2. Network Security

**Current State (Demo):**
- Lambda has public internet access
- S3 buckets have default networking
- No VPC isolation

**Production Recommendations:**
- ✅ Deploy Lambda in **private VPC subnets**
- ✅ Use **VPC endpoints** for S3, ECR, and other AWS services
- ✅ Configure **Security Groups** with minimal inbound/outbound rules
- ✅ Enable **VPC Flow Logs** for network monitoring
- ✅ Use **AWS WAF** to protect API Gateway endpoints
- ✅ Implement **AWS Shield** for DDoS protection
- ✅ Use **AWS PrivateLink** where applicable

### 3. Data Protection

**Current State (Demo):**
- S3 buckets with default encryption
- No data classification
- Temporary video storage

**Production Recommendations:**
- ✅ Enable **encryption at rest** for all data stores (the sample enables SSE-S3 on its bucket)
- ✅ Use **AWS KMS** customer-managed keys (CMKs)
- ✅ Enforce **encryption in transit** (HTTPS/TLS 1.2+ only)
- ✅ Implement **data retention policies** and lifecycle rules
- ✅ Enable **S3 Object Lock** for compliance
- ✅ Use **S3 Block Public Access** at account level
- ✅ Implement **data classification** and tagging
- ✅ Enable **S3 versioning** for critical data

**Critical:**
- ❌ **Never** process PHI (Protected Health Information) without HIPAA compliance
- ❌ **Never** process PII without proper data protection controls
- ❌ **Never** use demo/test data in production

### 4. Monitoring & Logging

**Current State (Demo):**
- Basic CloudWatch Logs
- Simple CloudWatch Alarms
- Optional CloudTrail

**Production Recommendations:**
- ✅ Enable **AWS CloudTrail** in all regions with log file validation
- ✅ Centralize logs in **dedicated security account**
- ✅ Configure **CloudWatch Alarms** for security events:
  - Unauthorized API calls
  - IAM policy changes
  - Root account usage
  - Console login failures
- ✅ Enable **AWS GuardDuty** for threat detection
- ✅ Use **AWS Security Hub** for security posture management
- ✅ Implement **Amazon Macie** for sensitive data discovery
- ✅ Set up **AWS Config** rules for compliance monitoring
- ✅ Send logs to **SIEM** (Security Information and Event Management) system
- ✅ Configure **SNS** notifications for critical alerts

### 5. Input Validation & Sanitization

**Current State (Demo):**
- Basic file type validation
- Size limits
- Minimal input sanitization

**Production Recommendations:**
- ✅ Implement **comprehensive input validation** at API Gateway and Lambda
- ✅ Use **AWS WAF** with managed rule sets (OWASP Top 10)
- ✅ Validate **file signatures** (not just extensions)
- ✅ Implement **request throttling** and rate limiting
- ✅ Sanitize all user inputs
- ✅ Use **AWS WAF** to block malicious patterns
- ✅ Implement **allowlist** validation (not just blocklist)

### 6. Least Privilege Access

**Current State (Demo):**
- Broad IAM policies for simplicity
- Lambda has S3 full access

**Production Recommendations:**
- ✅ Apply **least-privilege** IAM policies
- ✅ Use **IAM Access Analyzer** to refine policies
- ✅ Implement **resource-based policies** where applicable
- ✅ Use **IAM conditions** to restrict access:
  - Source IP restrictions
  - MFA requirements
  - Time-based access
- ✅ Regular **access reviews** and audits
- ✅ Use **AWS Organizations SCPs** for guardrails

### 7. Container Security

**Current State (Demo):**
- ARM64 Lambda container
- Basic Dockerfile
- Public ECR repository

**Production Recommendations:**
- ✅ Use **ECR image scanning** for vulnerabilities
- ✅ Implement **minimal base images** (distroless or Alpine)
- ✅ Run containers as **non-root user**
- ✅ Keep dependencies **updated** and patched
- ✅ Use **ECR lifecycle policies** to remove old images
- ✅ Enable **ECR encryption** with KMS
- ✅ Scan images with **Trivy** or **Clair** in CI/CD
- ✅ Sign images with **AWS Signer** or **Notary**

### 8. API Security

**Current State (Demo):**
- API Gateway with basic auth
- CORS enabled
- Rate limiting configured

**Production Recommendations:**
- ✅ Implement **request/response validation** at API Gateway
- ✅ Use **API Gateway usage plans** and API keys per client
- ✅ Configure **throttling** based on actual capacity
- ✅ Implement **AWS WAF** rules for API protection
- ✅ Use **Lambda authorizers** with token validation
- ✅ Restrict **CORS** to specific domains (not "*")
- ✅ Enable **API Gateway logging** (execution and access logs)
- ✅ Use **AWS X-Ray** for request tracing

---

## 🐛 Reporting Security Issues

If you discover a potential security issue in this project, notify AWS Security through the
[vulnerability reporting page](https://aws.amazon.com/security/vulnerability-reporting/).
Do **not** create a public GitHub issue.
**Please include:**
- Description of the vulnerability
- Steps to reproduce
- Potential impact
- Suggested remediation (if any)

---
## 🔍 Known Limitations

This demo has intentional limitations for simplicity:

### Authentication
- ❌ Single API key (not per-user authentication)
- ❌ No token expiration
- ❌ No refresh token mechanism
- ❌ No MFA

### Authorization
- ❌ No role-based access control (RBAC)
- ❌ No fine-grained permissions
- ❌ All authenticated users have same access

### Data Protection
- ❌ No field-level encryption
- ❌ No data masking
- ⚠ Retention is enforced only by S3 lifecycle rules (uploads 1 day, reports 7 days) and deletion of each video after analysis
- ❌ No audit trail for data access

### Network Security
- ❌ No VPC isolation
- ❌ No private endpoints
- ❌ Public internet access

### Compliance
- ❌ **NOT HIPAA-compliant** (do not use with PHI)
- ❌ **NOT PCI-DSS compliant** (do not use with payment data)
- ❌ **NOT SOC 2 compliant**
- ❌ No data residency controls

---

## 🔄 Security Update Process

### Dependency Updates

**Check for vulnerabilities regularly:**

```bash
# Python dependencies
pip install pip-audit
pip-audit -r requirements.txt
pip-audit -r deployment/requirements.txt

# Container images
docker pull python:3.9-slim
trivy image python:3.9-slim

# AWS SDK
pip list --outdated | grep boto3
```

**Update schedule:**
- Check weekly for critical vulnerabilities
- Update monthly for security patches
- Review quarterly for major version updates

### Security Scanning

**Run these scans before deployment:**

```bash
# Python static analysis
bandit -r src deployment agent_integration.py

# Dependency audit
pip-audit -r requirements.txt

# Container scan
trivy image your-image:tag

# AWS CloudFormation (if using)
cfn_nag_scan --input-path template.yaml
```

---

## 📋 Security Checklist

Before deploying to any AWS account:

### Pre-Deployment
- [ ] All dependencies scanned for vulnerabilities
- [ ] IAM policies follow least privilege
- [ ] Secrets moved to AWS Secrets Manager
- [ ] CloudTrail enabled in all regions
- [ ] GuardDuty enabled
- [ ] Security Hub enabled
- [ ] Config rules configured

### Post-Deployment
- [ ] API endpoint is HTTPS only
- [ ] CORS restricted to specific domains
- [ ] Rate limiting configured and tested
- [ ] CloudWatch Alarms configured
- [ ] SNS notifications tested
- [ ] Backup and recovery tested
- [ ] Incident response plan documented

### Ongoing
- [ ] Weekly vulnerability scans
- [ ] Monthly access reviews
- [ ] Quarterly security audits
- [ ] Regular credential rotation
- [ ] Log review and monitoring
- [ ] Security training completed

---

## 📚 Security Resources

### AWS Security Best Practices
- [AWS Well-Architected Security Pillar](https://docs.aws.amazon.com/wellarchitected/latest/security-pillar/)
- [AWS Security Best Practices](https://aws.amazon.com/architecture/security-identity-compliance/)
- [AWS Lambda Security Best Practices](https://docs.aws.amazon.com/lambda/latest/dg/lambda-security.html)
- [API Gateway Security](https://docs.aws.amazon.com/apigateway/latest/developerguide/security.html)

### AWS Security Services
- [AWS Security Hub](https://aws.amazon.com/security-hub/)
- [AWS GuardDuty](https://aws.amazon.com/guardduty/)
- [AWS CloudTrail](https://aws.amazon.com/cloudtrail/)
- [AWS Config](https://aws.amazon.com/config/)
- [AWS WAF](https://aws.amazon.com/waf/)

### Compliance
- [AWS Compliance Programs](https://aws.amazon.com/compliance/programs/)
- [HIPAA on AWS](https://aws.amazon.com/compliance/hipaa-compliance/)
- [AWS Artifact](https://aws.amazon.com/artifact/)

### Training
- [AWS Security Fundamentals](https://aws.amazon.com/training/learn-about/security/)
- [AWS Security Learning Plan](https://explore.skillbuilder.aws/learn/learning_plan/view/91/security-learning-plan)

---

## ⚖️ Compliance Considerations

### HIPAA (Health Insurance Portability and Accountability Act)
**Status:** ❌ This demo is **NOT HIPAA-compliant**

If you need HIPAA compliance:
- Sign AWS Business Associate Agreement (BAA)
- Use HIPAA-eligible AWS services only
- Implement audit controls
- Enable access logging
- Encrypt all PHI at rest and in transit
- Implement data retention and disposal policies
- Conduct regular risk assessments
- Document security controls

**Do NOT use this demo with PHI without proper HIPAA controls.**

### GDPR (General Data Protection Regulation)
For EU data processing:
- Implement data subject rights (access, deletion, portability)
- Document data processing activities
- Implement privacy by design
- Conduct Data Protection Impact Assessment (DPIA)
- Ensure data residency requirements
- Implement consent management

---

## 🛡️ Incident Response

If you suspect a security incident:

### 1. Immediate Actions
- Isolate affected resources
- Preserve evidence (logs, snapshots)
- Document timeline
- Notify security team

### 2. Investigation
- Review CloudTrail logs
- Check GuardDuty findings
- Analyze CloudWatch Logs
- Identify scope and impact

### 3. Remediation
- Patch vulnerabilities
- Rotate compromised credentials
- Update security controls
- Document lessons learned

### 4. Post-Incident
- Conduct post-mortem
- Update incident response plan
- Implement preventive controls
- Communicate to stakeholders

---

## ✅ Secure Configuration Example

Example of production-hardened IAM policy for Lambda:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:PutObject",
        "s3:DeleteObject"
      ],
      "Resource": [
        "arn:aws:s3:::<your-bucket>/uploads/*",
        "arn:aws:s3:::<your-bucket>/reports/*"
      ],
      "Condition": {
        "StringEquals": {
          "s3:x-amz-server-side-encryption": "aws:kms"
        }
      }
    },
    {
      "Effect": "Allow",
      "Action": [
        "kms:Decrypt",
        "kms:GenerateDataKey"
      ],
      "Resource": "arn:aws:kms:us-east-1:123456789012:key/your-key-id"
    },
    {
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": "arn:aws:logs:us-east-1:123456789012:log-group:/aws/lambda/your-function:*"
    }
  ]
}
```

---

**Last Updated:** January 2026  
**Version:** 1.0  
**Classification:** Public (Demo/PoC)

**Remember:** This is a demonstration. Real-world deployments require comprehensive security hardening, regular audits, and ongoing monitoring.

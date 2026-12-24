# Serverless Video Analytics with Dual Operating Modes

**⚠️ NON-PRODUCTION SAMPLE CODE** - For educational and demonstration purposes only.

A serverless video analytics sample demonstrating AWS best practices for ML/AI video processing with **two distinct operating modes**.

**Pattern:** Serverless ML/AI Video Processing  
**Architecture:** AWS Lambda (Container) + API Gateway + Amazon Bedrock AgentCore Gateway  
**Key Innovation:** ONE serverless backend serving TWO interfaces (REST API + AI agent tools)

[![AWS](https://img.shields.io/badge/AWS-Lambda-orange)](https://aws.amazon.com/lambda/)
[![Architecture](https://img.shields.io/badge/Architecture-Serverless-blue)](https://aws.amazon.com/serverless/)
[![Bedrock](https://img.shields.io/badge/Bedrock-AgentCore-purple)](https://aws.amazon.com/bedrock/)

---

## ⚠️ Important Disclaimers

### 🔬 Demonstration & Educational Purpose Only
This is a **proof-of-concept**, **sample code**, and **reference architecture** for demonstrating AWS serverless patterns. 

**❌ NOT FOR PRODUCTION USE ❌**

This sample is **NOT**:
- ❌ Production-ready or production-approved
- ❌ A medical device or diagnostic tool
- ❌ Intended for clinical healthcare applications
- ❌ Suitable for processing real patient data or PHI (Protected Health Information)
- ❌ Approved for regulatory use (FDA, HIPAA, etc.)
- ❌ Suitable for deployment in any networked or production environment

**Purpose:** Demonstrate AWS architecture patterns for video analytics using serverless technologies **for local testing and learning only**.

### 🔐 Security Notice
- This reference architecture requires proper security hardening before production use
- API keys must be rotated regularly and stored in AWS Secrets Manager
- Apply least-privilege IAM policies for all AWS resources
- Enable AWS CloudTrail, GuardDuty, and Security Hub for production deployments
- Review [AWS Well-Architected Framework Security Pillar](https://docs.aws.amazon.com/wellarchitected/latest/security-pillar/welcome.html)
- See [SECURITY.md](SECURITY.md) for detailed security best practices

### 🏥 Health Data & Privacy
- **No PHI:** Do not use with protected health information or real patient data
- **Demo Data Only:** Use synthetic or anonymized test data
- **Not for Medical Use:** Consult qualified healthcare professionals for medical advice
- **Educational Only:** All metrics are estimations for educational purposes
- **Consent:** Get explicit consent from every person whose face is recorded, and tell them how long data is kept
- **Deletion:** Uploaded videos are deleted right after analysis. Reports expire after 7 days (`REPORT_RETENTION_DAYS`). To delete a report sooner: `aws s3 rm s3://$S3_BUCKET/reports/<file>`

### ☁️ AWS Account Usage
- Developed in a non-production AWS account for demonstration purposes
- Not intended for use with customer data or production workloads
- Requires proper AWS account setup and security controls for any deployment

**No Warranty:** This software is provided "as is" without warranty of any kind. See LICENSE for details.

---

## 🎯 Dual Operating Modes

This project demonstrates **ONE serverless backend serving TWO distinct interfaces**, maximizing flexibility and reusability:

### Mode 1: API Mode (Traditional REST)
**For:** Web/Mobile UI Integration  
**Interface:** API Gateway + Lambda Authorizer  
**Format:** JSON RESTful responses  
**Use Cases:** Mobile apps, web dashboards, batch processing  

```bash
# 1. Request a pre-signed upload (videos never pass through API Gateway)
curl -X POST "$API_ENDPOINT/api/v1/upload-url" \
  -H "x-api-key: $(cat API_KEY.txt)" -H "Content-Type: application/json" \
  -d '{"filename": "face.mp4"}'
# -> {"s3_key": "uploads/<id>_face.mp4", "upload": {"url": "...", "fields": {...}}}

# 2. Upload the file to S3 with the returned url and fields (multipart form POST)
curl -X POST "<upload.url>" -F key=... <other upload.fields as -F name=value> -F file=@face.mp4

# 3. Analyze (the uploaded video is deleted after analysis)
curl -X POST "$API_ENDPOINT/api/v1/analyze" \
  -H "x-api-key: $(cat API_KEY.txt)" -H "Content-Type: application/json" \
  -d '{"s3_key": "uploads/<id>_face.mp4"}'
```
Response (abridged): `analysis.heart_rate`, `analysis.hrv`, `analysis.respiratory_rate`,
`reports`, and `report_urls` (pre-signed, expire in 1 hour).
Videos under about 4 MB can still be sent as `multipart/form-data` directly to `/analyze`.

**Limits:** HTTP API integrations time out at 30 seconds and synchronous Lambda requests are
capped at 6 MB. Analysis must finish within 30 seconds on this path. Use direct S3 upload for
anything larger than a few MB.

### Mode 2: Agent Mode (Conversational AI)
**For:** Natural Language Interaction  
**Interface:** Amazon Bedrock AgentCore Gateway (MCP tools) called by an agent on an Active Amazon Bedrock model  
**Format:** Conversational dialogue with context  
**Use Cases:** AI-powered analytics, trend analysis, natural language queries  

```text
User:  "Can you analyze my video?"
Agent: calls get_upload_url -> returns a pre-signed upload for the user's client
User:  (uploads face.mp4, then) "Done"
Agent: calls analyze_video(s3_key) -> summarizes heart rate, respiratory rate, HRV
```
Tool payloads stay small: the agent passes an S3 key, never video bytes.
Tool schema: `deployment/agentcore_tool_schema.json`. Deploy with
`deployment_scripts/step11_create_agentcore_gateway.sh`.

### Shared Processing Core
- **Same Lambda function** processes both modes
- **Same video analytics engine** (computer vision, ML inference)
- **Same AWS services** (S3, Secrets Manager, CloudWatch)
- **Different interfaces** for different user experiences

---

## 🏗️ Architecture Overview

### High-Level Architecture

```
 Web / mobile app                       AI agent (any MCP client)
       │ HTTPS + x-api-key                       │ MCP over HTTPS, SigV4
       ▼                                         ▼
 API Gateway HTTP API                    AgentCore Gateway (AWS_IAM)
       │                                         │
 Lambda authorizer ── Secrets Manager            │
       │                                         │
       └──────────────┐          ┌───────────────┘
                      ▼          ▼
              Core Lambda (container, arm64)
              frame extraction -> face detection -> PPG -> HR / RR / HRV
                      │
          ┌───────────┼─────────────┐
          ▼           ▼             ▼
   S3 (private,   CloudWatch     CloudTrail
   encrypted,     logs/alarms    audit trail
   lifecycle)
```

Video upload (both paths): client -> pre-signed S3 POST -> `uploads/`. The function reads
the video from S3, writes reports to `reports/`, deletes the video, and returns
pre-signed report URLs.

### AWS Services Used

| Service | Purpose | Configuration |
|---------|---------|---------------|
| **AWS Lambda** | Video processing engine | 3GB RAM, 5min timeout, ARM64 |
| **Amazon ECR** | Container image storage | Docker with ML libraries |
| **API Gateway** | HTTP API endpoints | Rate limiting, CORS |
| **Lambda Authorizer** | API authentication | API key from AWS Secrets Manager |
| **Amazon Bedrock AgentCore Gateway** | Exposes the Lambda as MCP tools for agents | AWS_IAM inbound auth |
| **Amazon S3** | Temporary video uploads and reports | SSE-S3, TLS only, lifecycle expiry |
| **CloudWatch** | Monitoring & logging | Metrics, alarms |

---

## ✨ Key Features

### Core Capabilities
- **Dual Interface Modes** - REST API and AI Agent from one backend
- **Serverless Architecture** - Auto-scaling, pay-per-use, zero infrastructure management
- **Container-Based Lambda** - Support for ML libraries (OpenCV, NumPy, SciPy) beyond the 250 MB zip limit
- **ARM64 Graviton** - About 20% lower Lambda compute cost than x86
- **Security basics** - API key in Secrets Manager, encrypted private bucket, audit logging
- **Real-Time Monitoring** - CloudWatch metrics, alarms, and dashboards

### Technical Highlights
- **Auto-scaling** with Lambda concurrency (account quotas apply)
- **Cost-optimized** with ARM64 architecture and pay-per-invocation pricing
- **Cold starts** of several seconds for the ~1.2 GB image
- **Single-region** deployment

---
## 📊 Cost Estimate

Estimate for 1,000 analyses per month in us-east-1, excluding Amazon Bedrock model usage:

| Item | Assumption | Approx. monthly cost |
|------|------------|----------------------|
| Lambda compute | arm64, 3 GB, 20 s average per analysis (60,000 GB-s) | ~$0.80 |
| API Gateway HTTP API | 3,000 requests | < $0.01 |
| Amazon ECR | 1.2 GB image | ~$0.12 |
| CloudWatch alarms and logs | 4 alarms, under 1 GB logs | ~$0.60 |
| AWS Secrets Manager | 1 secret | ~$0.40 |
| Amazon S3 | Reports and videos expire within days | < $0.10 |
| **Total** | | **~$2-3** |

An always-on t3.medium instance costs about $30 per month (730 hours at $0.0416) before
storage, load balancing, and patching. The 20-second average is an assumption: measure
your own workload and use the AWS Pricing Calculator. Prices change.

---
## 🚀 Quick Start

### Prerequisites

```bash
# Check prerequisites
aws --version          # AWS CLI configured
docker --version       # Docker installed
python --version       # Python 3.12+
```

### Local Development

```bash
# 1. Clone repository
git clone https://github.com/aws-samples/sample-serverless-video-analytics-agent.git
cd sample-serverless-video-analytics-agent

# 2. Install dependencies
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 3. Run local API server
./util/run_api.sh

# 4. Test endpoints
curl http://localhost:8000/api/v1/health
```

### AWS Deployment

```bash
# 1. Deploy all infrastructure (10-15 minutes)
./deployment_scripts/deploy_all.sh

# 2. Add security & monitoring (15-20 minutes)
./deployment_scripts/security/deploy_security.sh

# 3. (Optional) Expose the Lambda to AI agents through AgentCore Gateway
./deployment_scripts/step11_create_agentcore_gateway.sh

# 4. Test deployment
./deployment_scripts/step9_test_deployment.sh
python tests/test_agentcore_gateway.py   # needs GATEWAY_URL from step 3
```
### Update Deployment
```bash
# Rebuild, push, and update the function code
./deployment_scripts/step3_build_docker_image.sh
./deployment_scripts/step4_push_to_ecr.sh
./deployment_scripts/step7_create_lambda_function.sh
```
---

## 📖 Documentation

### Main Documentation
- **[Quick Start](docs/QUICK_START.md)** - Get started quickly
- **[Architecture](docs/architecture/)** - System design and diagrams
- **[API Guides](docs/api-guides/)** - Complete API documentation
- **[Deployment](docs/deployment/)** - AWS deployment procedures
- **[Security](docs/security/)** - Security implementation

### Innovation Ideas
- **[AWS Cost Optimizer](docs/hackathon-ideas/AWS_COST_OPTIMIZER_SOLUTION.md)** - AI-powered cost management
- **[IAM Policy Advisor](docs/hackathon-ideas/AWS_IAM_POLICY_ADVISOR_SOLUTION.md)** - Least privilege security
- **[DeploySense](docs/hackathon-ideas/AWS_DEPLOYSENSE_SOLUTION.md)** - Post-deploy decision engine

---

## 🔧 Technical Implementation

### Container Image (Lambda)

```dockerfile
FROM public.ecr.aws/lambda/python:3.12
RUN dnf install -y mesa-libGL libgomp && dnf clean all
COPY requirements.txt ${LAMBDA_TASK_ROOT}/
RUN pip install --no-cache-dir -r ${LAMBDA_TASK_ROOT}/requirements.txt
# application code and deployment/lambda_handler.py are copied next
CMD ["lambda_handler.handler"]
```
The image is built with `--platform linux/arm64`. See `deployment/Dockerfile`.

### Lambda Configuration

```yaml
Function:
  Name: video-analytics-api
  Runtime: Container Image
  Memory: 3072 MB
  Timeout: 300 seconds
  Architecture: arm64
  Ephemeral storage: 2048 MB
  Environment:
    S3_BUCKET: <your bucket>   # prefixes: uploads/ (videos), reports/
    ALLOWED_ORIGIN: <your UI origin>
    LOG_LEVEL: INFO
```

### API Gateway Setup

```yaml
HTTPApi:
  Name: video-analytics-api
  ProtocolType: HTTP
  Routes:
    - POST /api/v1/upload-url
    - POST /api/v1/analyze
    - GET /api/v1/reports/{filename}
    - GET /api/v1/health
  Authorizer: Lambda (API key read from Secrets Manager)
  Throttling: 10 req/sec, burst 20 (stage default)
  Integration timeout: 30 seconds (HTTP API maximum)
```

### AgentCore Gateway Configuration
`step11_create_agentcore_gateway.sh` creates a gateway (MCP, `AWS_IAM` inbound auth), a
service role limited to `lambda:InvokeFunction` on this function, and a Lambda target with
the tools in `deployment/agentcore_tool_schema.json`. The tools are named
`FaceToHealth___get_upload_url`, `FaceToHealth___analyze_video`, and
`FaceToHealth___get_report_url`. `lambda_handler.py` detects gateway calls from the Lambda
context and strips the target prefix.

Amazon Bedrock Agents (classic) is closed to new customers, so this sample uses AgentCore.
Choose an **Active** model for your agent from the
[Amazon Bedrock model lifecycle page](https://docs.aws.amazon.com/bedrock/latest/userguide/model-lifecycle.html);
the Lambda function does not depend on any specific model.

---

## 🔒 Security

### Security Features
- ✅ **API Key Authentication** - Lambda authorizer, key stored in AWS Secrets Manager, constant-time comparison
- ✅ **Rate Limiting** - 10 requests/second, burst 20 (API Gateway stage throttling)
- ✅ **Input Validation** - File extension allowlist, 100 MB upload limit enforced in the pre-signed POST policy, strict `s3_key` pattern
- ✅ **Encryption** - TLS in transit, SSE-S3 at rest, TLS-only bucket policy
- ✅ **Data minimization** - Uploaded videos are deleted after analysis; S3 lifecycle rules expire `uploads/` after 1 day and `reports/` after 7 days
- ✅ **Audit Logging** - CloudTrail records API activity
- ✅ **IAM Least Privilege** - Function role limited to Get/Put/DeleteObject on the bucket
- ✅ **No request bodies in logs** - Handler logs method, path, and tool name only

For production, prefer a JWT (for example Amazon Cognito) or IAM authorizer over API keys.

### API Key Management

```bash
# Rotate the API key (the authorizer cache refreshes within 5 minutes)
NEW_KEY=$(openssl rand -hex 32)
aws secretsmanager put-secret-value \
  --secret-id facetohealth/api-key --secret-string "$NEW_KEY"
echo "$NEW_KEY" > API_KEY.txt   # git-ignored; store securely
```
---

## 📊 Monitoring & Operations

### CloudWatch Metrics

```yaml
Key Metrics:
  - Lambda.Invocations
  - Lambda.Duration
  - Lambda.Errors (target: < 1%)
  - Lambda.ConcurrentExecutions
  - APIGateway.Count
  - APIGateway.4XXError
  - APIGateway.5XXError
```

### Alarms

```bash
# Error rate alarm
aws cloudwatch put-metric-alarm \
  --alarm-name video-analytics-errors \
  --metric-name Errors \
  --namespace AWS/Lambda \
  --statistic Average \
  --period 300 \
  --threshold 5 \
  --comparison-operator GreaterThanThreshold

# Cost alarm
aws cloudwatch put-metric-alarm \
  --alarm-name video-analytics-cost \
  --metric-name EstimatedCharges \
  --namespace AWS/Billing \
  --threshold 100
```

### View Logs

```bash
# Real-time logs
aws logs tail /aws/lambda/video-analytics-api --follow

# Query logs
aws logs filter-log-events \
  --log-group-name /aws/lambda/video-analytics-api \
  --filter-pattern "ERROR"
```

---

## 🧪 Testing

### Local Testing

```bash
# Run test suite
python -m pytest tests/

# Test specific endpoints
python tests/test_local_api.py
```

### AWS Testing

```bash
# Test deployed API
./deployment_scripts/step9_test_deployment.sh

# Load testing
python tests/test_load.py --concurrent 10 --duration 60
```

### Offline unit tests
```bash
pip install boto3 werkzeug pytest
python -m pytest tests/test_lambda_handler.py
```
---

## 🎯 Use Cases

### Industry Applications

**1. Healthcare & Telemedicine**
- Remote patient monitoring
- Diagnostic support
- Therapy progress tracking

**2. Security & Surveillance**
- Video analytics and alerting
- Anomaly detection
- Real-time monitoring

**3. Media & Entertainment**
- Content analysis and tagging
- Quality control
- Automated processing

**4. Retail & Marketing**
- Customer behavior analysis
- A/B testing
- Engagement metrics

**5. Manufacturing & Quality Control**
- Defect detection
- Process monitoring
- Compliance verification

---

## 📦 Project Structure

```
serverless-video-analytics/
├── src/                    # Core application code
│   ├── api.py              # Flask API server
│   ├── video_processor.py  # Video processing engine
│   └── vitals_analytics.py # PPG signal analytics
│
├── deployment/             # AWS deployment
│   ├── Dockerfile          # Container definition
│   ├── lambda_handler.py   # Lambda entry point (API Gateway + AgentCore)
│   ├── agentcore_tool_schema.json  # MCP tool definitions
│   └── requirements.txt    # Lambda dependencies
│
├── deployment_scripts/     # Deployment automation
│   ├── deploy_all.sh       # Initial deployment
│   └── security/           # Security scripts
│
├── docs/                   # Documentation
│   ├── apg/                # APG pattern submission
│   ├── api-guides/         # API documentation
│   ├── architecture/       # Architecture diagrams
│   ├── deployment/         # Deployment guides
│   └── security/           # Security docs
│
├── tests/                  # Test suite
├── util/                   # Utility scripts
├── README.md               # This file
└── requirements.txt        # Python dependencies
```

---

## 🤝 Contributing

### Development Workflow

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Run tests (`pytest tests/`)
5. Commit changes (`git commit -m 'Add amazing feature'`)
6. Push to branch (`git push origin feature/amazing-feature`)
7. Open a Pull Request

### Code Standards

- Follow PEP 8 for Python code
- Add tests for new features
- Update documentation
- Ensure all tests pass
- No hardcoded secrets or credentials

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- **AWS** for serverless services and documentation
- **Amazon Bedrock** for generative AI capabilities
- **OpenCV** community for computer vision libraries
- **Python** community for excellent ML/AI ecosystem

---

## 📞 Support

### Getting Help
- Check [Documentation](docs/) for guides and tutorials
- Open an issue for bugs or feature requests

### Resources
- [AWS Lambda Documentation](https://docs.aws.amazon.com/lambda/)
- [Amazon Bedrock Documentation](https://docs.aws.amazon.com/bedrock/)
- [API Gateway Documentation](https://docs.aws.amazon.com/apigateway/)
- [AWS Well-Architected Framework](https://aws.amazon.com/architecture/well-architected/)

---

## 🌟 Key Differentiators

### Why This Pattern?

1. **Dual Operating Modes** - One backend, two interfaces (API + agent tools)
2. **Cost-Optimized** - Pay per invocation, no idle compute
3. **Agent-Ready** - Amazon Bedrock AgentCore Gateway integration
4. **Fully Serverless** - Zero infrastructure management
5. **Container-Based** - Support for libraries over the 250 MB zip limit
6. **ARM64 Graviton** - Lower cost
7. **Security basics** - Secrets Manager, encrypted private bucket, data expiry

---

**Version:** 2.0  
**Last Updated:** January 2026  
**Status:** ⚠️ Sample Code - Non-Production (Local Testing Only)  
**Architecture:** Serverless with Dual Operating Modes  
**AWS Well-Architected:** Demonstrates 6 Pillars

Made with ❤️ for the serverless community - For learning and demonstration purposes

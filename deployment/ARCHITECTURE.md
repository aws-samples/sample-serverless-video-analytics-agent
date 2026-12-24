# FaceToHealth API - Architecture Diagram

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          FaceToHealth API Architecture                   │
│                                                                          │
│  ┌────────────┐                                                         │
│  │   Client   │  (UI, Mobile App, curl, Postman)                       │
│  │  Browser   │                                                         │
│  └──────┬─────┘                                                         │
│         │                                                                │
│         │ HTTPS                                                          │
│         │                                                                │
│         ▼                                                                │
│  ┌─────────────────────────────────────────────────────────────┐       │
│  │              API Gateway (HTTP API)                          │       │
│  │  ┌────────────────────────────────────────────────────────┐ │       │
│  │  │  Endpoint: tq4p861k5j.execute-api.us-east-1.amazonaws  │ │       │
│  │  │  Protocol: HTTPS                                        │ │       │
│  │  │  Type: HTTP API (Payload Format 2.0)                   │ │       │
│  │  │  Routes:                                                │ │       │
│  │  │    - $default (catch-all)                              │ │       │
│  │  │  Stage: $default (auto-deploy)                         │ │       │
│  │  └────────────────────────────────────────────────────────┘ │       │
│  └──────────────────────────┬──────────────────────────────────┘       │
│                             │                                            │
│                             │ AWS_PROXY Integration                      │
│                             │ (Payload Format 2.0)                       │
│                             ▼                                            │
│  ┌─────────────────────────────────────────────────────────────┐       │
│  │              AWS Lambda Function                             │       │
│  │  ┌────────────────────────────────────────────────────────┐ │       │
│  │  │  Name: facetohealth-api                                │ │       │
│  │  │  Runtime: Container (Python 3.13)                      │ │       │
│  │  │  Memory: 3008 MB (3 GB)                                │ │       │
│  │  │  Timeout: 300 seconds (5 minutes)                      │ │       │
│  │  │  Ephemeral Storage: 2048 MB (2 GB)                     │ │       │
│  │  │                                                         │ │       │
│  │  │  Container Image:                                       │ │       │
│  │  │  ┌──────────────────────────────────────────────────┐ │ │       │
│  │  │  │  Base: AWS Lambda Python 3.13                    │ │ │       │
│  │  │  │  ├─ System: mesa-libGL, libgomp                  │ │ │       │
│  │  │  │  ├─ Python: OpenCV, NumPy, SciPy, Flask          │ │ │       │
│  │  │  │  ├─ App: video_processor, face_detector          │ │ │       │
│  │  │  │  │       vitals_analytics, report_generator      │ │ │       │
│  │  │  │  └─ Handler: lambda_handler.py                   │ │ │       │
│  │  │  └──────────────────────────────────────────────────┘ │ │       │
│  │  │                                                         │ │       │
│  │  │  Endpoints:                                             │ │       │
│  │  │    GET  /api/v1/health    - Health check              │ │       │
│  │  │    GET  /api/v1/info      - API information           │ │       │
│  │  │    POST /api/v1/analyze   - Video analysis            │ │       │
│  │  │    GET  /api/v1/reports/* - Download reports          │ │       │
│  │  └────────────────────────────────────────────────────────┘ │       │
│  └──────────────────────────┬──────────────────────────────────┘       │
│                             │                                            │
│                             │ boto3 SDK                                  │
│                             ▼                                            │
│  ┌─────────────────────────────────────────────────────────────┐       │
│  │              Amazon S3 Bucket                                │       │
│  │  ┌────────────────────────────────────────────────────────┐ │       │
│  │  │  Name: facetohealth-storage-{YOUR_USERNAME}                  │ │       │
│  │  │  Purpose: Store analysis reports                       │ │       │
│  │  │  Access: Private (public access blocked)              │ │       │
│  │  │                                                         │ │       │
│  │  │  Structure:                                             │ │       │
│  │  │    /reports/                                            │ │       │
│  │  │      ├─ health_report_*.txt                            │ │       │
│  │  │      └─ health_report_*.json                           │ │       │
│  │  └────────────────────────────────────────────────────────┘ │       │
│  └─────────────────────────────────────────────────────────────┘       │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│                        Supporting Services                               │
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────┐       │
│  │              Amazon ECR (Container Registry)                 │       │
│  │  ┌────────────────────────────────────────────────────────┐ │       │
│  │  │  Repository: facetohealth-api                          │ │       │
│  │  │  Image: {YOUR_ACCOUNT_ID}.dkr.ecr.us-east-1.amazonaws.com  │ │       │
│  │  │  Size: ~1.2 GB                                         │ │       │
│  │  │  Tags: latest                                          │ │       │
│  │  └────────────────────────────────────────────────────────┘ │       │
│  └─────────────────────────────────────────────────────────────┘       │
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────┐       │
│  │              AWS IAM (Identity & Access Management)          │       │
│  │  ┌────────────────────────────────────────────────────────┐ │       │
│  │  │  Role: facetohealth-api-role                           │ │       │
│  │  │  Policies:                                              │ │       │
│  │  │    - AWSLambdaBasicExecutionRole (CloudWatch Logs)    │ │       │
│  │  │    - S3Access (Read/Write to S3 bucket)               │ │       │
│  │  │  Trust: lambda.amazonaws.com                           │ │       │
│  │  └────────────────────────────────────────────────────────┘ │       │
│  └─────────────────────────────────────────────────────────────┘       │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│                    Monitoring & Observability                            │
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────┐       │
│  │              Amazon CloudWatch Logs                          │       │
│  │  ┌────────────────────────────────────────────────────────┐ │       │
│  │  │  Lambda Logs:                                           │ │       │
│  │  │    /aws/lambda/facetohealth-api                        │ │       │
│  │  │    - Automatic logging of all invocations              │ │       │
│  │  │    - Error logs and stack traces                       │ │       │
│  │  │    - Custom application logs                           │ │       │
│  │  │                                                         │ │       │
│  │  │  CloudTrail Logs:                                       │ │       │
│  │  │    /aws/cloudtrail/facetohealth-api-trail              │ │       │
│  │  │    - Real-time streaming of CloudTrail events          │ │       │
│  │  │    - Searchable via CloudWatch Logs Insights           │ │       │
│  │  └────────────────────────────────────────────────────────┘ │       │
│  └─────────────────────────────────────────────────────────────┘       │
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────┐       │
│  │              AWS CloudTrail                                  │       │
│  │  ┌────────────────────────────────────────────────────────┐ │       │
│  │  │  Trail: facetohealth-api-trail                         │ │       │
│  │  │  Type: Multi-region trail                              │ │       │
│  │  │  Log File Validation: Enabled                          │ │       │
│  │  │                                                         │ │       │
│  │  │  What is logged:                                        │ │       │
│  │  │    ✓ All Lambda function invocations                   │ │       │
│  │  │    ✓ Lambda configuration changes                      │ │       │
│  │  │    ✓ API Gateway API calls                             │ │       │
│  │  │    ✓ S3 bucket operations                              │ │       │
│  │  │    ✓ IAM role usage                                    │ │       │
│  │  │    ✓ All management events                             │ │       │
│  │  │                                                         │ │       │
│  │  │  Storage:                                               │ │       │
│  │  │    S3: facetohealth-api-cloudtrail-logs-*              │ │       │
│  │  │    CloudWatch: /aws/cloudtrail/facetohealth-api-trail  │ │       │
│  │  └────────────────────────────────────────────────────────┘ │       │
│  └─────────────────────────────────────────────────────────────┘       │
│                                                                          │
│  Note: No CloudWatch Alarms or Dashboards configured                    │
│        Manual monitoring via logs only                                  │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘
```

## Request Flow

### 1. Health Check Request
```
Client → API Gateway → Lambda → Response
  │         │            │
  │         │            └─ Returns: {"status": "healthy", ...}
  │         │
  │         └─ Routes to Lambda via $default route
  │
  └─ GET https://tq4p861k5j.execute-api.us-east-1.amazonaws.com/api/v1/health
```

### 2. Video Analysis Request
```
Client → API Gateway → Lambda → S3
  │         │            │       │
  │         │            │       └─ Stores: health_report_*.txt/json
  │         │            │
  │         │            └─ Processes video:
  │         │                 1. Extract frames
  │         │                 2. Detect faces
  │         │                 3. Extract PPG signal
  │         │                 4. Calculate vitals
  │         │                 5. Generate report
  │         │                 6. Upload to S3
  │         │                 7. Return analysis
  │         │
  │         └─ Forwards multipart/form-data
  │
  └─ POST https://tq4p861k5j.execute-api.us-east-1.amazonaws.com/api/v1/analyze
     Body: video file (mp4, avi, mov, mkv)
```

### 3. Report Download Request
```
Client → API Gateway → Lambda → S3
  │         │            │       │
  │         │            │       └─ Generates pre-signed URL
  │         │            │
  │         │            └─ Returns: {"download_url": "https://s3...", ...}
  │         │
  │         └─ Routes request
  │
  └─ GET https://tq4p861k5j.execute-api.us-east-1.amazonaws.com/api/v1/reports/health_report_*.txt

Client → S3 (via pre-signed URL) → Downloads file
```

## Data Flow

```
┌──────────────┐
│ Video Upload │
└──────┬───────┘
       │
       ▼
┌──────────────────────────────────────┐
│ API Gateway                          │
│ - Receives multipart/form-data       │
│ - Forwards to Lambda                 │
└──────┬───────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────┐
│ Lambda Function                      │
│ 1. Parse multipart data              │
│ 2. Save to /tmp/video_*.mp4          │
│ 3. Process video:                    │
│    ├─ Extract frames (OpenCV)        │
│    ├─ Detect faces (Haar Cascade)    │
│    ├─ Extract ROI (forehead)         │
│    ├─ Calculate mean RGB per frame   │
│    ├─ Apply bandpass filter          │
│    ├─ FFT analysis                   │
│    ├─ Calculate HR, HRV, RR          │
│    └─ Generate health assessment     │
│ 4. Create reports (txt, json)        │
│ 5. Upload to S3                      │
│ 6. Clean up /tmp                     │
│ 7. Return analysis                   │
└──────┬───────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────┐
│ S3 Bucket                            │
│ - Store reports                      │
│ - Generate pre-signed URLs           │
└──────────────────────────────────────┘
```

## Security Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      Security Layers                         │
│                                                              │
│  1. Transport Security                                       │
│     ├─ HTTPS only (TLS 1.2+)                                │
│     └─ API Gateway enforces HTTPS                           │
│                                                              │
│  2. Access Control                                           │
│     ├─ IAM Role for Lambda                                  │
│     ├─ Least privilege permissions                          │
│     └─ S3 bucket: Private (public access blocked)           │
│                                                              │
│  3. Network Security                                         │
│     ├─ Lambda: No VPC (public internet only)                │
│     ├─ API Gateway: Public endpoint                         │
│     └─ S3: Pre-signed URLs (time-limited)                   │
│                                                              │
│  4. Data Security                                            │
│     ├─ Data in transit: HTTPS                               │
│     ├─ Data at rest: S3 default encryption                  │
│     └─ Temporary data: /tmp (ephemeral)                     │
│                                                              │
│  5. Monitoring & Audit                                       │
│     ├─ CloudWatch Logs: All Lambda invocations              │
│     ├─ CloudTrail: All API calls and changes                │
│     └─ Manual monitoring via logs                           │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

## Scalability & Performance

```
┌─────────────────────────────────────────────────────────────┐
│                   Scalability Characteristics                │
│                                                              │
│  API Gateway                                                 │
│  ├─ Auto-scales to handle any request volume                │
│  ├─ No configuration needed                                 │
│  └─ Throttling: 10,000 requests/second (default)            │
│                                                              │
│  Lambda Function                                             │
│  ├─ Concurrent executions: 1000 (default account limit)     │
│  ├─ Auto-scales based on incoming requests                  │
│  ├─ Cold start: ~3-5 seconds (container image)              │
│  ├─ Warm start: ~100-200 ms                                 │
│  └─ Processing time: 20-60 seconds per video                │
│                                                              │
│  S3 Bucket                                                   │
│  ├─ Unlimited storage                                       │
│  ├─ Auto-scales for any request volume                      │
│  └─ 99.999999999% durability                                │
│                                                              │
│  Performance Optimization                                    │
│  ├─ Lambda: 3 GB memory (more CPU)                          │
│  ├─ Lambda: 2 GB ephemeral storage                          │
│  ├─ API Gateway: HTTP API (lower latency than REST API)     │
│  └─ Container: Optimized layers for fast cold starts        │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

## Cost Structure

```
┌─────────────────────────────────────────────────────────────┐
│                      Cost Breakdown                          │
│                                                              │
│  Lambda                                                      │
│  ├─ Requests: $0.20 per 1M requests                         │
│  ├─ Duration: $0.0000166667 per GB-second                   │
│  └─ Estimated: ~$0.50/month (1000 requests)                 │
│                                                              │
│  API Gateway                                                 │
│  ├─ Requests: $1.00 per 1M requests                         │
│  └─ Estimated: ~$0.001/month (1000 requests)                │
│                                                              │
│  S3                                                          │
│  ├─ Storage: $0.023 per GB/month                            │
│  ├─ Requests: $0.0004 per 1000 PUT, $0.0004 per 1000 GET   │
│  └─ Estimated: ~$0.10/month (100 reports)                   │
│                                                              │
│  ECR                                                         │
│  ├─ Storage: $0.10 per GB/month                             │
│  └─ Estimated: ~$0.12/month (1.2 GB image)                  │
│                                                              │
│  CloudWatch Logs                                             │
│  ├─ Ingestion: $0.50 per GB                                 │
│  ├─ Storage: $0.03 per GB/month                             │
│  └─ Estimated: ~$0.50/month                                 │
│                                                              │
│  CloudTrail                                                  │
│  ├─ Management Events: First trail free                     │
│  ├─ S3 Storage: $0.023 per GB/month                         │
│  └─ Estimated: ~$1.00/month                                 │
│                                                              │
│  Total Estimated Cost: ~$2-3/month (1000 requests)          │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

## Deployment Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                   Deployment Pipeline                        │
│                                                              │
│  Local Development                                           │
│  ├─ Write code                                              │
│  ├─ Test locally                                            │
│  └─ Commit to Git                                           │
│       │                                                      │
│       ▼                                                      │
│  Build Docker Image                                          │
│  ├─ docker build (linux/amd64)                              │
│  ├─ Include all dependencies                                │
│  └─ Tag as latest                                           │
│       │                                                      │
│       ▼                                                      │
│  Push to ECR                                                 │
│  ├─ docker login (ECR)                                      │
│  ├─ docker tag                                              │
│  └─ docker push                                             │
│       │                                                      │
│       ▼                                                      │
│  Update Lambda                                               │
│  ├─ aws lambda update-function-code                         │
│  └─ Wait for function to be active                          │
│       │                                                      │
│       ▼                                                      │
│  Test Deployment                                             │
│  ├─ curl health endpoint                                    │
│  ├─ curl info endpoint                                      │
│  └─ Test video analysis                                     │
│       │                                                      │
│       ▼                                                      │
│  Monitor                                                     │
│  ├─ CloudWatch Logs                                         │
│  ├─ CloudTrail                                              │
│  └─ Manual log review                                       │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

## Region: us-east-1 (N. Virginia)

All resources are deployed in the `us-east-1` region for:
- Lower latency to US East Coast users
- Availability of all AWS services
- Cost optimization
- Compliance with data residency requirements

## High Availability

- **API Gateway**: Multi-AZ by default
- **Lambda**: Multi-AZ by default
- **S3**: Multi-AZ by default (99.99% availability)
- **ECR**: Multi-AZ by default

## Disaster Recovery

- **RTO (Recovery Time Objective)**: < 1 hour
- **RPO (Recovery Point Objective)**: < 1 hour
- **Backup Strategy**:
  - Docker images: Versioned in ECR
  - S3 data: Versioning enabled (optional)
  - Infrastructure: Code-based (reproducible)

## Future Enhancements

1. **Authentication**: Add API Gateway authorizer (Cognito, API keys)
2. **Custom Domain**: Route 53 + ACM certificate
3. **Caching**: API Gateway caching for /info endpoint
4. **Rate Limiting**: API Gateway throttling per client
5. **Multi-Region**: Deploy to multiple regions for global access
6. **CI/CD**: GitHub Actions or AWS CodePipeline
7. **VPC**: Move Lambda to VPC for enhanced security
8. **Database**: Add DynamoDB for user data and history

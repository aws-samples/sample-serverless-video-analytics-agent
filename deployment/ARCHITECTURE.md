# Architecture

**Non-production sample.** Vital sign values are estimates and are not clinically validated.
Do not use real patient data or protected health information (PHI).

## Components

| Layer | Component | Configuration |
|-------|-----------|---------------|
| Interface | Amazon API Gateway HTTP API | Payload format 2.0, `$default` route, AWS_PROXY integration, throttling 10 requests/second (burst 20), 30-second integration timeout |
| Interface | Lambda authorizer (`simple_authorizer.py`) | Python 3.12 zip, validates `x-api-key` against an AWS Secrets Manager secret with a constant-time comparison |
| Interface | Amazon Bedrock AgentCore Gateway | MCP protocol, `AWS_IAM` inbound authorization, Lambda target with the tools in `agentcore_tool_schema.json` |
| Processing | AWS Lambda function (`lambda_handler.py`) | Container image from `public.ecr.aws/lambda/python:3.12`, arm64, 3072 MB memory, 300-second timeout, 2048 MB ephemeral storage |
| Processing | Amazon ECR | Private repository for the ~1.2 GB image |
| Storage | Amazon S3 (one bucket) | `uploads/` for videos, `reports/` for reports; public access blocked, SSE-S3, TLS-only bucket policy, lifecycle expiry (uploads 1 day, reports 7 days) |
| Security | AWS IAM | Function role: CloudWatch Logs plus `s3:GetObject`, `s3:PutObject`, `s3:DeleteObject` on the bucket objects. Gateway role: `lambda:InvokeFunction` on the function only |
| Observability | Amazon CloudWatch, AWS CloudTrail | Alarms on cost, invocations, Lambda errors and API 4XX responses; multi-Region trail with log file validation |

## Request flow

The numbers match the callouts in the APG pattern diagram.

```
 Web / mobile app                              AI agent (MCP client)
   │ (1) HTTPS + x-api-key        (1b)/(4b)       │ (4) MCP over HTTPS, SigV4
   ▼                         upload video         ▼
 API Gateway HTTP API ──(2)── Lambda authorizer   AgentCore Gateway
   │ (3) AWS_PROXY             │                   │ (5) invoke Lambda target
   │                      Secrets Manager          │
   └───────────────┐                   ┌───────────┘
                   ▼                   ▼
          Lambda function (container, arm64)  ◄── (6) image from Amazon ECR on cold start
          (7) download video, run CV/PPG pipeline
          (8) delete video, write reports, return pre-signed report URLs
                   │
     ┌─────────────┼───────────────┐
     ▼             ▼               ▼
  Amazon S3     CloudWatch (9)   CloudTrail (9)
  uploads/, reports/
```

**Path A (REST API)**

1. The app calls `POST /api/v1/upload-url` with the API key. The function returns an S3 key and a
   pre-signed POST (15-minute expiry, 100 MB limit). The app uploads the video directly to S3.
2. API Gateway calls the Lambda authorizer for every request. Invalid or missing keys are rejected.
3. The app calls `POST /api/v1/analyze` with `{"s3_key": ...}`. The request must finish within the
   30-second HTTP API integration timeout.

**Path B (AI agent)**

4. The agent calls the `get_upload_url` tool through the AgentCore Gateway, the user's client uploads
   the video to S3 with the pre-signed POST, and the agent calls `analyze_video` with the S3 key.
5. The gateway assumes its service role and invokes the same Lambda function. The function detects
   a gateway call from `context.client_context.custom['bedrockAgentCoreToolName']`. Path B is limited
   by the 300-second Lambda timeout, not by the 30-second API Gateway timeout.

**Shared**

6. On a cold start, Lambda loads the container image from Amazon ECR.
7. The function downloads the video to a private temporary directory and runs frame extraction,
   Haar Cascade face detection, forehead region-of-interest selection, PPG signal construction,
   FFT heart rate, Butterworth-filtered respiratory rate, and HRV.
8. The function deletes the uploaded video, writes JSON and text reports to `reports/`, and returns
   the results with pre-signed report URLs (1-hour expiry).
9. Logs and metrics go to CloudWatch. CloudTrail records API activity.

## Why video bytes never pass through API Gateway or the agent

| Limit | Value | Effect |
|-------|-------|--------|
| Synchronous Lambda request and response | 6 MB each | A base64-encoded video over about 4 MB fails |
| HTTP API integration timeout | 30 seconds | Path A analysis must finish within 30 seconds |
| AgentCore Gateway invocation timeout | 15 minutes | Path B is bounded by the 300-second Lambda timeout |
| Pre-signed POST policy | 100 MB | Enforced by S3 with `content-length-range` |

Direct `multipart/form-data` upload to `/analyze` still works for videos under about 4 MB.

## Data lifecycle

| Data | Location | Removed |
|------|----------|---------|
| Uploaded video | `s3://<bucket>/uploads/` | Deleted by the function after analysis; lifecycle rule expires leftovers after 1 day |
| Temporary files | Lambda ephemeral storage | Private directory removed at the end of each request |
| Reports | `s3://<bucket>/reports/` | Lifecycle rule expires them after 7 days |
| Report links | Pre-signed URLs | Expire after 1 hour |
| Logs | CloudWatch Logs | Set a retention period; request bodies and videos are not logged |

## Possible extensions

- JWT (Amazon Cognito) or IAM authorizer instead of API keys
- SSE-KMS with a customer managed key and S3 access logging
- An asynchronous flow (Amazon SQS or AWS Step Functions) for analyses longer than 30 seconds on Path A
- Persistent result storage for trends across sessions, with deletion on request
- AWS WAF in front of API Gateway

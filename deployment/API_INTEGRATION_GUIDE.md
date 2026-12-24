# API Integration Guide

REST API (Path A) reference for web and mobile clients. For AI agents, use the AgentCore Gateway
tools described in [../README.md](../README.md) and `agentcore_tool_schema.json`.

**Non-production sample.** Results are estimates and are not clinically validated. Use only
synthetic or consented test videos. Do not send real patient data or PHI.

## Base URL and authentication

```
https://<api-id>.execute-api.<region>.amazonaws.com/api/v1
```

`deployment_scripts/step8_create_api_gateway.sh` prints the endpoint. After
`deployment_scripts/security/step2_add_api_key_auth.sh`, every request needs the header
`x-api-key: <key>`. The key is stored in AWS Secrets Manager (`facetohealth/api-key`) and saved
locally to `API_KEY.txt` (git-ignored). Never embed the key in browser code. Call the API from
your backend, or replace API keys with a JWT authorizer for user-facing apps.

## Limits

| Limit | Value |
|-------|-------|
| Integration timeout (HTTP API) | 30 seconds per request |
| Request payload (Lambda, synchronous) | 6 MB, so about 4 MB of video in a direct multipart upload |
| Upload through pre-signed POST | 100 MB per video, URL valid for 15 minutes |
| Report URLs | Valid for 1 hour |
| Throttling | 10 requests per second, burst 20 |
| Formats | mp4, avi, mov, mkv |

## Endpoints

### GET /health

Returns `{"status": "healthy", ...}`.

### GET /info

Returns the service version, endpoints, supported formats, and size limits.

### POST /upload-url

Request a pre-signed S3 upload for one video.

```bash
curl -X POST "$BASE/upload-url" -H "x-api-key: $KEY" -H "Content-Type: application/json" \
  -d '{"filename": "face.mp4"}'
```

```json
{
  "success": true,
  "s3_key": "uploads/3f2c..._face.mp4",
  "upload": {"url": "https://<bucket>.s3.amazonaws.com/", "fields": {"key": "...", "policy": "...", "...": "..."}},
  "expires_in": 900,
  "max_size_bytes": 104857600
}
```

Upload the file with a multipart form POST to `upload.url`. Send every field in `upload.fields`
unchanged and put the file field last. S3 returns HTTP 204 on success.

```bash
# Python example
requests.post(upload["url"], data=upload["fields"], files={"file": open("face.mp4", "rb")}, timeout=120)
```

Errors: `400` for a missing or unsupported file name.

### POST /analyze

Analyze an uploaded video.

```bash
curl -X POST "$BASE/analyze" -H "x-api-key: $KEY" -H "Content-Type: application/json" \
  -d '{"s3_key": "uploads/3f2c..._face.mp4"}'
```

The function downloads the video, runs the analysis, deletes the video from S3, and returns:

```json
{
  "success": true,
  "disclaimer": "Estimates for demonstration only. Not clinically validated.",
  "analysis": {
    "health_score": 82, "grade": "B",
    "heart_rate": {"value": 72.4, "unit": "BPM", "classification": "Normal", "range": "60-100", "status": "Normal"},
    "hrv": {"sdnn": 45.2, "rmssd": 38.1, "unit": "ms", "classification": "Normal", "range": "...", "status": "Normal"},
    "respiratory_rate": {"value": 14.2, "unit": "breaths/min", "classification": "Normal", "range": "12-20", "status": "Normal"},
    "data_quality": {"percentage": 92.0, "classification": "Good", "total_frames": 450, "face_detected_frames": 414}
  },
  "conditions": [],
  "recommendations": "...",
  "reports": {"text_filename": "health_report_20260101_120000.txt", "json_filename": "health_report_20260101_120000.json"},
  "report_urls": {"text_filename": "https://...", "json_filename": "https://..."},
  "report_url_expires_in": 3600
}
```

Small videos (under about 4 MB) can also be sent directly as `multipart/form-data` with a
`video` file field. Use the S3 flow for anything larger.

| Status | Meaning |
|--------|---------|
| 400 | Invalid `s3_key` or content type |
| 404 | Video not found (not uploaded, or already analyzed and deleted) |
| 500 | Processing error (details are in CloudWatch Logs only) |
| 503 | Analysis exceeded the 30-second API Gateway timeout |

### GET /reports/{filename}

Returns a new pre-signed URL (1 hour) for a report that still exists. Reports expire from S3
after 7 days.

```json
{"success": true, "download_url": "https://...", "filename": "health_report_...txt", "expires_in": 3600}
```

## Client example

`agent_integration.py` implements the full flow:

```python
import os
os.environ["FACETOHEALTH_API_URL"] = "https://<api-id>.execute-api.<region>.amazonaws.com"
from agent_integration import FaceToHealthAPI

api = FaceToHealthAPI()            # reads API_KEY.txt
print(api.get_health_summary("face.mp4"))
```

## Error handling guidance

- Retry `503` and `5xx` responses with backoff. Do not retry `400` or `404`.
- Treat report URLs as secrets until they expire. Anyone with the URL can download the report.

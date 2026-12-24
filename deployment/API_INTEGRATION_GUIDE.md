# FaceToHealth API - Integration Guide for UI Engineers

## Overview

This document provides all the information needed to integrate the FaceToHealth UI with the deployed API on AWS Lambda.

---

## API Configuration

### Base URL
```
https://tq4p861k5j.execute-api.us-east-1.amazonaws.com/api/v1
```

### Environment
- **Platform**: AWS Lambda (Serverless)
- **Region**: us-east-1
- **Protocol**: HTTPS only
- **Authentication**: API Key (required)
- **CORS**: Enabled for specific origins
- **Rate Limiting**: 10 req/sec, burst 20

### Authentication
All API requests require an API key in the `x-api-key` header:

```bash
curl -H "x-api-key: YOUR_API_KEY" \
  https://tq4p861k5j.execute-api.us-east-1.amazonaws.com/api/v1/health
```

**Get API Key**: Contact API administrator or check `API_KEY.txt` file

### Update UI Config
In your `facetohealth-ui/config.py`, update:

```python
API_BASE_URL = 'https://tq4p861k5j.execute-api.us-east-1.amazonaws.com/api/v1'
API_KEY = 'your-api-key-here'  # Store securely, don't commit to git!
```

---

## API Endpoints

### 1. Health Check

**Endpoint**: `GET /health`

**Purpose**: Check if API is running

**Authentication**: Required (API key)

**Request**:
```bash
curl -H "x-api-key: YOUR_API_KEY" \
  https://tq4p861k5j.execute-api.us-east-1.amazonaws.com/api/v1/health
```

**Response** (200 OK):
```json
{
  "status": "healthy",
  "service": "FaceToHealth API",
  "version": "1.1.0",
  "environment": "AWS Lambda",
  "timestamp": "2026-01-08T12:00:00.000000"
}
```

**Response** (401 Unauthorized - missing or invalid API key):
```json
{
  "message": "Unauthorized"
}
```

**UI Integration**:
```python
import requests

API_KEY = 'your-api-key-here'
HEADERS = {'x-api-key': API_KEY}

def check_api_health():
    response = requests.get(f"{API_BASE_URL}/health", headers=HEADERS)
    if response.status_code == 401:
        raise Exception("Invalid API key")
    return response.json()['status'] == 'healthy'
```

---

### 2. API Information

**Endpoint**: `GET /info`

**Purpose**: Get API capabilities and metadata

**Request**:
```bash
curl https://tq4p861k5j.execute-api.us-east-1.amazonaws.com/api/v1/info
```

**Response** (200 OK):
```json
{
  "service": "FaceToHealth Backend API",
  "version": "1.1.0",
  "description": "REST API for health monitoring analysis using facial video",
  "environment": "AWS Lambda",
  "endpoints": {
    "health": "/api/v1/health",
    "info": "/api/v1/info",
    "analyze": "/api/v1/analyze",
    "reports": "/api/v1/reports/<filename>"
  },
  "supported_formats": ["avi", "mov", "mkv", "mp4"],
  "max_file_size_mb": 100,
  "storage": "S3",
  "note": "Webcam capture not available in Lambda - upload videos only"
}
```

**UI Integration**:
```python
def get_api_info():
    response = requests.get(f"{API_BASE_URL}/info")
    return response.json()
```

---

### 3. Video Analysis (Primary Endpoint)

**Endpoint**: `POST /analyze`

**Purpose**: Upload and analyze video for vital signs

**Request Headers**:
```
Content-Type: multipart/form-data
x-api-key: YOUR_API_KEY
```

**Request Body**:
- `video` (file, required): Video file (mp4, avi, mov, mkv)
- `duration` (int, optional): Analysis duration in seconds

**Supported Formats**: mp4, avi, mov, mkv  
**Max File Size**: 100 MB  
**Processing Time**: 20-60 seconds depending on video length

**cURL Example**:
```bash
curl -X POST \
  -H "x-api-key: YOUR_API_KEY" \
  -F "video=@/path/to/video.mp4" \
  https://tq4p861k5j.execute-api.us-east-1.amazonaws.com/api/v1/analyze
```

**Python Example**:
```python
import requests

API_KEY = 'your-api-key-here'
HEADERS = {'x-api-key': API_KEY}

def analyze_video(video_path):
    url = f"{API_BASE_URL}/analyze"
    
    with open(video_path, 'rb') as video_file:
        files = {'video': video_file}
        response = requests.post(url, files=files, headers=HEADERS, timeout=120)
    
    if response.status_code == 401:
        raise Exception("Invalid API key")
    
    return response.json()
```

**Response** (200 OK):
```json
{
  "success": true,
  "timestamp": "2026-01-07T12:00:00.000000",
  "analysis": {
    "health_score": 55,
    "grade": "F - Critical",
    "heart_rate": {
      "value": 52.6,
      "unit": "BPM",
      "classification": "Low Normal",
      "range": "50-60",
      "status": "Normal"
    },
    "hrv": {
      "sdnn": 3.91,
      "rmssd": 3.91,
      "unit": "ms",
      "classification": "Very Low",
      "range": "0-20",
      "status": "Abnormal"
    },
    "respiratory_rate": {
      "value": 10.5,
      "unit": "breaths/min",
      "classification": "Low Normal",
      "range": "8-12",
      "status": "Abnormal"
    },
    "data_quality": {
      "percentage": 75.8,
      "classification": "Fair",
      "total_frames": 451,
      "face_detected_frames": 342
    }
  },
  "conditions": [
    {
      "condition": "Bradycardia (Low Heart Rate)",
      "severity": "low",
      "possible_causes": [
        "Athletic conditioning (normal)",
        "Hypothyroidism",
        "Heart block or conduction issues"
      ]
    }
  ],
  "recommendations": "Monitor regularly, consult doctor if symptomatic",
  "reports": {
    "text_filename": "health_report_20260107_120000.txt",
    "json_filename": "health_report_20260107_120000.json"
  }
}
```

**Error Response** (401 Unauthorized):
```json
{
  "message": "Unauthorized"
}
```

**Error Response** (429 Too Many Requests):
```json
{
  "message": "Too Many Requests"
}
```

**Error Response** (400 Bad Request):
```json
{
  "error": "Invalid file type",
  "message": "Allowed formats: mp4, avi, mov, mkv"
}
```

**Error Response** (500 Internal Server Error):
```json
{
  "error": "Processing error",
  "message": "Error details here"
}
```

---

### 4. Download Report

**Endpoint**: `GET /reports/<filename>`

**Purpose**: Get pre-signed S3 URL to download report

**Request**:
```bash
curl https://tq4p861k5j.execute-api.us-east-1.amazonaws.com/api/v1/reports/health_report_20260107_120000.txt
```

**Response** (200 OK):
```json
{
  "success": true,
  "download_url": "https://s3.amazonaws.com/...",
  "filename": "health_report_20260107_120000.txt",
  "expires_in": 3600
}
```

**UI Integration**:
```python
def download_report(filename):
    url = f"{API_BASE_URL}/reports/{filename}"
    response = requests.get(url)
    
    if response.status_code == 200:
        data = response.json()
        download_url = data['download_url']
        
        # Download the actual file
        report_response = requests.get(download_url)
        return report_response.content
    
    return None
```

**Error Response** (404 Not Found):
```json
{
  "error": "File not found",
  "message": "Report file does not exist"
}
```

---

## Complete UI Integration Example

### Flask UI Integration

```python
# facetohealth-ui/app.py

import requests
from flask import Flask, request, jsonify, render_template
from werkzeug.utils import secure_filename
import os

app = Flask(__name__)

# API Configuration
API_BASE_URL = 'https://tq4p861k5j.execute-api.us-east-1.amazonaws.com/api/v1'
UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

@app.route('/')
def index():
    # Check API health
    try:
        health = requests.get(f"{API_BASE_URL}/health", timeout=5)
        api_status = "online" if health.status_code == 200 else "offline"
    except:
        api_status = "offline"
    
    return render_template('index.html', api_status=api_status)

@app.route('/upload', methods=['POST'])
def upload_video():
    if 'video' not in request.files:
        return jsonify({'error': 'No video file'}), 400
    
    video = request.files['video']
    
    if video.filename == '':
        return jsonify({'error': 'Empty filename'}), 400
    
    # Save temporarily
    filename = secure_filename(video.filename)
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    video.save(filepath)
    
    try:
        # Send to API
        with open(filepath, 'rb') as f:
            files = {'video': f}
            response = requests.post(
                f"{API_BASE_URL}/analyze",
                files=files,
                timeout=120
            )
        
        # Clean up
        os.remove(filepath)
        
        if response.status_code == 200:
            return jsonify(response.json())
        else:
            return jsonify({
                'error': 'Analysis failed',
                'details': response.json()
            }), response.status_code
    
    except Exception as e:
        # Clean up on error
        if os.path.exists(filepath):
            os.remove(filepath)
        
        return jsonify({
            'error': 'Upload failed',
            'message': str(e)
        }), 500

@app.route('/download-report/<filename>')
def download_report(filename):
    try:
        response = requests.get(f"{API_BASE_URL}/reports/{filename}")
        
        if response.status_code == 200:
            data = response.json()
            return jsonify(data)
        else:
            return jsonify({'error': 'Report not found'}), 404
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)
```

### JavaScript/Fetch Integration

```javascript
// Frontend JavaScript example

const API_BASE_URL = 'https://tq4p861k5j.execute-api.us-east-1.amazonaws.com/api/v1';

// Check API health
async function checkAPIHealth() {
    try {
        const response = await fetch(`${API_BASE_URL}/health`);
        const data = await response.json();
        return data.status === 'healthy';
    } catch (error) {
        console.error('API health check failed:', error);
        return false;
    }
}

// Upload and analyze video
async function analyzeVideo(videoFile) {
    const formData = new FormData();
    formData.append('video', videoFile);
    
    try {
        const response = await fetch(`${API_BASE_URL}/analyze`, {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        return data;
    } catch (error) {
        console.error('Video analysis failed:', error);
        throw error;
    }
}

// Download report
async function downloadReport(filename) {
    try {
        const response = await fetch(`${API_BASE_URL}/reports/${filename}`);
        const data = await response.json();
        
        if (data.success) {
            // Open pre-signed URL in new tab
            window.open(data.download_url, '_blank');
        }
    } catch (error) {
        console.error('Report download failed:', error);
    }
}

// Example usage
document.getElementById('uploadForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const videoInput = document.getElementById('videoInput');
    const videoFile = videoInput.files[0];
    
    if (!videoFile) {
        alert('Please select a video file');
        return;
    }
    
    // Show loading
    document.getElementById('loading').style.display = 'block';
    
    try {
        const result = await analyzeVideo(videoFile);
        
        // Display results
        document.getElementById('results').innerHTML = `
            <h3>Analysis Results</h3>
            <p>Health Score: ${result.analysis.health_score}</p>
            <p>Heart Rate: ${result.analysis.heart_rate.value} ${result.analysis.heart_rate.unit}</p>
            <p>HRV SDNN: ${result.analysis.hrv.sdnn} ${result.analysis.hrv.unit}</p>
            <p>Respiratory Rate: ${result.analysis.respiratory_rate.value} ${result.analysis.respiratory_rate.unit}</p>
        `;
    } catch (error) {
        alert('Analysis failed: ' + error.message);
    } finally {
        document.getElementById('loading').style.display = 'none';
    }
});
```

---

## Response Data Structure

### Analysis Object Fields

| Field | Type | Description |
|-------|------|-------------|
| `success` | boolean | Whether analysis succeeded |
| `timestamp` | string | ISO 8601 timestamp |
| `analysis.health_score` | number | Overall health score (0-100) |
| `analysis.grade` | string | Health grade (A+ to F) |
| `analysis.heart_rate.value` | number | Heart rate in BPM |
| `analysis.heart_rate.classification` | string | Classification (e.g., "Low Normal") |
| `analysis.heart_rate.status` | string | "Normal" or "Abnormal" |
| `analysis.hrv.sdnn` | number | HRV SDNN in milliseconds |
| `analysis.hrv.rmssd` | number | HRV RMSSD in milliseconds |
| `analysis.respiratory_rate.value` | number | Breaths per minute |
| `analysis.data_quality.percentage` | number | Face detection rate (0-100) |
| `conditions` | array | List of potential health conditions |
| `recommendations` | string | Health recommendations |
| `reports.text_filename` | string | Text report filename |
| `reports.json_filename` | string | JSON report filename |

---

## Error Handling

### HTTP Status Codes

| Code | Meaning | Action |
|------|---------|--------|
| 200 | Success | Process response data |
| 400 | Bad Request | Check request format/parameters |
| 401 | Unauthorized | Check API key is valid and included in headers |
| 404 | Not Found | Endpoint or resource doesn't exist |
| 413 | Payload Too Large | Video file exceeds 100 MB |
| 429 | Too Many Requests | Rate limit exceeded (10 req/sec), retry after delay |
| 500 | Internal Server Error | Retry or contact support |
| 504 | Gateway Timeout | Video processing took too long |

### Error Response Format

All errors return JSON:
```json
{
  "error": "Error type",
  "message": "Detailed error message"
}
```

### Recommended Error Handling

```python
def safe_api_call(url, **kwargs):
    # Add API key to headers
    headers = kwargs.get('headers', {})
    headers['x-api-key'] = API_KEY
    kwargs['headers'] = headers
    
    try:
        response = requests.request(**kwargs)
        response.raise_for_status()
        return response.json()
    
    except requests.exceptions.Timeout:
        return {'error': 'Request timeout', 'message': 'API took too long to respond'}
    
    except requests.exceptions.ConnectionError:
        return {'error': 'Connection error', 'message': 'Could not connect to API'}
    
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 401:
            return {'error': 'Unauthorized', 'message': 'Invalid or missing API key'}
        elif e.response.status_code == 413:
            return {'error': 'File too large', 'message': 'Video must be under 100 MB'}
        elif e.response.status_code == 429:
            return {'error': 'Rate limit exceeded', 'message': 'Too many requests, please slow down'}
        return e.response.json()
    
    except Exception as e:
        return {'error': 'Unknown error', 'message': str(e)}
```

---

## Testing

### Quick Test Commands

```bash
# Test health endpoint
curl -H "x-api-key: YOUR_API_KEY" \
  https://tq4p861k5j.execute-api.us-east-1.amazonaws.com/api/v1/health

# Test info endpoint
curl -H "x-api-key: YOUR_API_KEY" \
  https://tq4p861k5j.execute-api.us-east-1.amazonaws.com/api/v1/info

# Test video upload
curl -X POST \
  -H "x-api-key: YOUR_API_KEY" \
  -F "video=@/path/to/video.mp4" \
  https://tq4p861k5j.execute-api.us-east-1.amazonaws.com/api/v1/analyze
```

### Automated Test Script

Run the provided test script:
```bash
cd facetohealth-api/deployment
python3 test_api.py
```

Or test video upload:
```bash
./test_upload_video.sh ../data/test-video.mp4
```

---

## Performance Considerations

### Timeouts
- **Health/Info endpoints**: 5-10 seconds
- **Video analysis**: 60-120 seconds (depending on video length)
- **Report download**: 10 seconds

### File Size Limits
- **Maximum**: 100 MB per video
- **Recommended**: 10-50 MB for faster processing
- **Optimal duration**: 15-30 seconds of video

### Processing Time
- **Short videos (10-15s)**: ~20-30 seconds
- **Medium videos (30-60s)**: ~40-60 seconds
- **Long videos (60s+)**: ~60-90 seconds

### Best Practices
1. Show loading indicator during video upload
2. Set appropriate timeout values (120s for analyze endpoint)
3. Validate file size before upload
4. Handle network errors gracefully
5. Cache API info response (changes rarely)

---

## Security Notes

### Current State
- ✅ HTTPS only (TLS 1.2+)
- ✅ API key authentication (required for all endpoints)
- ✅ Rate limiting (10 req/sec, burst 20)
- ✅ CORS enabled (restricted to specific origins)
- ✅ CloudWatch monitoring (4 alarms)
- ✅ CloudTrail audit logging

### Security Score: 8.5/10 (GOOD)

### API Key Management
1. **Storage**: Store API key securely (environment variables, secrets manager)
2. **Never commit**: Don't commit API key to version control
3. **Rotation**: Contact API admin to rotate keys periodically
4. **Sharing**: Don't share API key publicly

### Best Practices
1. Always use HTTPS
2. Include API key in `x-api-key` header
3. Handle 401 errors (invalid API key)
4. Handle 429 errors (rate limit exceeded)
5. Implement exponential backoff for retries
6. Cache responses when appropriate
7. Validate file sizes before upload

### Recommendations for Production
1. Add user authentication (Cognito/OAuth)
2. Implement request signing
3. Add WAF rules
4. Monitor API usage
5. Set up alerts for unusual activity

---

## Support & Troubleshooting

### Common Issues

**Issue**: "Connection refused" or timeout
- **Solution**: Check API health endpoint first
- **Check**: Network connectivity, firewall rules, API key validity

**Issue**: "Unauthorized" (401 error)
- **Solution**: Verify API key is correct and included in `x-api-key` header
- **Check**: API key hasn't expired or been rotated

**Issue**: "Too Many Requests" (429 error)
- **Solution**: Implement rate limiting in your client (max 10 req/sec)
- **Implement**: Exponential backoff and retry logic

**Issue**: "File too large" error
- **Solution**: Compress video or reduce duration
- **Limit**: 100 MB maximum

**Issue**: "Invalid file type"
- **Solution**: Use mp4, avi, mov, or mkv format
- **Convert**: Use ffmpeg to convert video

**Issue**: Analysis takes too long
- **Solution**: Use shorter videos (15-30 seconds optimal)
- **Timeout**: Set to at least 120 seconds

### Getting Help

1. Check API health: `GET /health`
2. Review error message in response
3. Check CloudWatch logs (for API team)
4. Contact: {YOUR_USERNAME} (API owner)

---

## Changelog

### Version 1.0 (January 7, 2026)
- Initial deployment to AWS Lambda
- All endpoints tested and validated
- S3 storage for reports
- CORS enabled for cross-origin requests

---

## Quick Reference

```
Base URL: https://tq4p861k5j.execute-api.us-east-1.amazonaws.com/api/v1
Authentication: API Key (x-api-key header)
Rate Limit: 10 req/sec, burst 20

GET  /health              - Health check
GET  /info                - API information
POST /analyze             - Upload and analyze video
GET  /reports/<filename>  - Download report

Max file size: 100 MB
Supported formats: mp4, avi, mov, mkv
Timeout: 120 seconds for /analyze
Security Score: 8.5/10 (GOOD)
```

---

**Document Version**: 2.0  
**Last Updated**: January 8, 2026  
**API Version**: 1.1.0  
**Security**: API Key Required  
**Contact**: {YOUR_USERNAME}

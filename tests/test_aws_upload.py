#!/usr/bin/env python3
"""
Quick test script for AWS API video upload flow
"""

import os
import requests
import json
from pathlib import Path

# AWS API Configuration
API_ENDPOINT = os.environ.get("API_ENDPOINT", "https://<api-id>.execute-api.<region>.amazonaws.com").rstrip("/") + "/api/v1"

# Load API key
API_KEY = Path("API_KEY.txt").read_text().strip()

# Headers
HEADERS = {'x-api-key': API_KEY}

print("=" * 70)
print("FaceToHealth AWS API - Upload Flow Test")
print("=" * 70)
print(f"API Endpoint: {API_ENDPOINT}")
print(f"API Key: {API_KEY[:20]}...")
print("=" * 70)

# Test 1: Health Check
print("\n1. Testing Health Check...")
response = requests.get(f"{API_ENDPOINT}/health", headers=HEADERS, timeout=30)
print(f"   Status: {response.status_code}")
print(f"   Response: {response.json()}")

if response.status_code != 200:
    print("   ❌ Health check failed!")
    exit(1)
print("   ✅ Health check passed!")

# Test 2: Upload and Analyze Video
print("\n2. Testing Video Upload & Analysis...")

# Find test video
test_video = Path("data/test-video.mp4")
if not test_video.exists():
    print(f"   ❌ Test video not found at {test_video}")
    print("   Please ensure data/test-video.mp4 exists")
    exit(1)

print(f"   Video: {test_video.name} ({test_video.stat().st_size / 1024 / 1024:.2f} MB)")
print("   Uploading... (this may take 30-60 seconds)")

with open(test_video, 'rb') as f:
    files = {'video': (test_video.name, f, 'video/mp4')}
    response = requests.post(
        f"{API_ENDPOINT}/analyze",
        files=files,
        headers=HEADERS,
        timeout=120
    )

print(f"   Status: {response.status_code}")

if response.status_code == 200:
    data = response.json()
    print("   ✅ Upload successful!")
    print("\n   Analysis Results:")
    print(f"   {json.dumps(data, indent=6)}")
    
    # Extract key metrics
    if data.get('success'):
        analysis = data.get('analysis', {})
        print("\n   Key Metrics:")
        print(f"   - Health Score: {analysis.get('health_score', {}).get('total_score', 'N/A')}")
        print(f"   - Heart Rate: {analysis.get('heart_rate', {}).get('value', 'N/A')} BPM")
        print(f"   - HRV SDNN: {analysis.get('hrv', {}).get('sdnn', 'N/A')} ms")
        print(f"   - Respiratory Rate: {analysis.get('respiratory_rate', {}).get('value', 'N/A')} /min")
        print(f"   - Data Quality: {analysis.get('data_quality', {}).get('percentage', 'N/A')}%")
else:
    print(f"   ❌ Upload failed!")
    print(f"   Response: {response.text}")
    exit(1)

print("\n" + "=" * 70)
print("✅ All tests passed! AWS API is working correctly.")
print("=" * 70)

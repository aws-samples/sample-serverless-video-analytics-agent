#!/bin/bash
# Quick test script for AWS API video upload flow

API_ENDPOINT="${API_ENDPOINT:?Set API_ENDPOINT to https://<api-id>.execute-api.<region>.amazonaws.com}/api/v1"
API_KEY=$(cat API_KEY.txt)

echo "======================================================================"
echo "FaceToHealth AWS API - Upload Flow Test"
echo "======================================================================"
echo "API Endpoint: $API_ENDPOINT"
echo "API Key: ${API_KEY:0:20}..."
echo "======================================================================"

# Test 1: Health Check
echo ""
echo "1. Testing Health Check..."
HEALTH_RESPONSE=$(curl -s -w "\n%{http_code}" -H "x-api-key: $API_KEY" "$API_ENDPOINT/health")
HTTP_CODE=$(echo "$HEALTH_RESPONSE" | tail -n1)
BODY=$(echo "$HEALTH_RESPONSE" | sed '$d')

echo "   Status: $HTTP_CODE"
echo "   Response: $BODY"

if [ "$HTTP_CODE" != "200" ]; then
    echo "   ❌ Health check failed!"
    exit 1
fi
echo "   ✅ Health check passed!"

# Test 2: Upload and Analyze Video
echo ""
echo "2. Testing Video Upload & Analysis..."

TEST_VIDEO="data/test-video.mp4"
if [ ! -f "$TEST_VIDEO" ]; then
    echo "   ❌ Test video not found at $TEST_VIDEO"
    exit 1
fi

VIDEO_SIZE=$(du -h "$TEST_VIDEO" | cut -f1)
echo "   Video: test-video.mp4 ($VIDEO_SIZE)"
echo "   Uploading... (this may take 30-60 seconds)"

UPLOAD_RESPONSE=$(curl -s -w "\n%{http_code}" \
  -H "x-api-key: $API_KEY" \
  -F "video=@$TEST_VIDEO" \
  "$API_ENDPOINT/analyze")

HTTP_CODE=$(echo "$UPLOAD_RESPONSE" | tail -n1)
BODY=$(echo "$UPLOAD_RESPONSE" | sed '$d')

echo "   Status: $HTTP_CODE"

if [ "$HTTP_CODE" == "200" ]; then
    echo "   ✅ Upload successful!"
    echo ""
    echo "   Analysis Results:"
    echo "$BODY" | python3 -m json.tool 2>/dev/null || echo "$BODY"
else
    echo "   ❌ Upload failed!"
    echo "   Response: $BODY"
    exit 1
fi

echo ""
echo "======================================================================"
echo "✅ All tests passed! AWS API is working correctly."
echo "======================================================================"

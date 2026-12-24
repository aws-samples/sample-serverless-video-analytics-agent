#!/bin/bash
# Quick script to test video upload and analysis

API_ENDPOINT="${API_ENDPOINT:?Set API_ENDPOINT to https://<api-id>.execute-api.<region>.amazonaws.com}/api/v1"

# Check if video file provided
if [ -z "$1" ]; then
    echo "Usage: ./test_upload_video.sh <path-to-video.mp4>"
    echo ""
    echo "Example:"
    echo "  ./test_upload_video.sh ../data/test-video.mp4"
    echo ""
    exit 1
fi

VIDEO_FILE="$1"

# Check if file exists
if [ ! -f "$VIDEO_FILE" ]; then
    echo "Error: Video file not found: $VIDEO_FILE"
    exit 1
fi

echo "=========================================="
echo "FaceToHealth API - Video Upload Test"
echo "=========================================="
echo "Video: $VIDEO_FILE"
echo "Size: $(du -h "$VIDEO_FILE" | cut -f1)"
echo "API: $API_ENDPOINT/analyze"
echo ""
echo "Uploading and analyzing... (this may take 30-60 seconds)"
echo ""

# Upload and analyze
RESPONSE=$(curl -s -w "\n###HTTP_CODE###%{http_code}" -X POST \
  "$API_ENDPOINT/analyze" \
  -F "video=@$VIDEO_FILE")

# Extract status code
HTTP_CODE=$(echo "$RESPONSE" | grep "###HTTP_CODE###" | sed 's/.*###HTTP_CODE###//')
# Extract body
BODY=$(echo "$RESPONSE" | sed 's/###HTTP_CODE###.*//')

echo "$BODY" | python3 -m json.tool
echo ""
echo "HTTP Status: $HTTP_CODE"

echo ""
echo "=========================================="
echo "Test Complete"
echo "=========================================="

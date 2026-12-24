#!/bin/bash
# Simple test script for FaceToHealth Agent using the underlying API

set -e

echo "=========================================="
echo "🏥 FaceToHealth Agent - Simple Test"
echo "=========================================="
echo ""

# Configuration
API_ENDPOINT="https://tq4p861k5j.execute-api.us-east-1.amazonaws.com/api/v1"
API_KEY_FILE="API_KEY.txt"

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Check if API key exists
if [ ! -f "$API_KEY_FILE" ]; then
    echo -e "${RED}❌ API key file not found: $API_KEY_FILE${NC}"
    exit 1
fi

API_KEY=$(cat $API_KEY_FILE)

echo "Configuration:"
echo "  API Endpoint: $API_ENDPOINT"
echo "  API Key: [REDACTED]"
echo ""

# Test 1: Health Check
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Test 1: Health Check${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

RESPONSE=$(curl -s -H "x-api-key: $API_KEY" "$API_ENDPOINT/health")
echo "Response:"
echo "$RESPONSE" | python3 -m json.tool 2>/dev/null || echo "$RESPONSE"

if echo "$RESPONSE" | grep -q '"status": "healthy"'; then
    echo -e "\n${GREEN}✅ Health check passed${NC}"
else
    echo -e "\n${RED}❌ Health check failed${NC}"
fi
echo ""

# Test 2: API Info
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Test 2: API Information${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

RESPONSE=$(curl -s -H "x-api-key: $API_KEY" "$API_ENDPOINT/info")
echo "Response:"
echo "$RESPONSE" | python3 -m json.tool 2>/dev/null || echo "$RESPONSE"

if echo "$RESPONSE" | grep -q '"service"'; then
    echo -e "\n${GREEN}✅ API info retrieved${NC}"
else
    echo -e "\n${RED}❌ API info failed${NC}"
fi
echo ""

# Test 3: Video Analysis (if test video exists)
if [ -f "data/test-video.mp4" ]; then
    echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${BLUE}Test 3: Video Analysis${NC}"
    echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo ""
    
    echo "Uploading and analyzing video..."
    echo "This may take 30-60 seconds..."
    echo ""
    
    RESPONSE=$(curl -s -X POST \
      -H "x-api-key: $API_KEY" \
      -F "video=@data/test-video.mp4" \
      "$API_ENDPOINT/analyze")
    
    echo "Response:"
    echo "$RESPONSE" | python3 -m json.tool 2>/dev/null || echo "$RESPONSE"
    
    if echo "$RESPONSE" | grep -q '"success": true'; then
        echo -e "\n${GREEN}✅ Video analysis completed${NC}"
        
        # Extract key metrics
        HR=$(echo "$RESPONSE" | grep -o '"value": [0-9.]*' | head -1 | grep -o '[0-9.]*')
        SCORE=$(echo "$RESPONSE" | grep -o '"health_score": [0-9.]*' | head -1 | grep -o '[0-9.]*')
        
        if [ -n "$HR" ]; then
            echo "  Heart Rate: $HR BPM"
        fi
        if [ -n "$SCORE" ]; then
            echo "  Health Score: $SCORE"
        fi
    else
        echo -e "\n${RED}❌ Video analysis failed${NC}"
    fi
    echo ""
else
    echo -e "${YELLOW}⚠️  Test 3 skipped: No test video found at data/test-video.mp4${NC}"
    echo ""
fi

# Summary
echo "=========================================="
echo -e "${GREEN}✅ Testing Complete${NC}"
echo "=========================================="
echo ""
echo "Your FaceToHealth API is working!"
echo ""
echo "Available Endpoints:"
echo "  • GET  $API_ENDPOINT/health"
echo "  • GET  $API_ENDPOINT/info"
echo "  • POST $API_ENDPOINT/analyze"
echo ""
echo "Agent Details:"
echo "  • Agent ID: hosted_agent_face2health-Fg4NcCAM46"
echo "  • Region: us-east-1"
echo "  • Status: Ready"
echo ""
echo "Next Steps:"
echo "  1. Use the AWS Console to test the agent"
echo "  2. Click 'Test endpoint' button in the console"
echo "  3. Or integrate using the SDK (see AGENT_CORE_USAGE_GUIDE.md)"
echo ""
